#!/usr/bin/env python3
"""Validate a directory manifest, its actual files and CPU-side QA metrics.

For a dry run use --out-dir /tmp/phase04_dryrun after running the bakers.
Use --manifest for a different input directory. Production QA output defaults
to qa/phase04. Audio and plate audits do not constitute full phase sign-off.
"""
import argparse
import json
from pathlib import Path
import re

import cv2
import numpy as np
import OpenEXR
from PIL import Image
from scipy.ndimage import distance_transform_edt

from audit_inputs import PAIRS, PLATES, check_audio, check_pair, check_plate, trial_sum
from baker_io import ROOT, LUMA, read_png, require, save_png, seam_metrics, sha

BACKGROUNDS = np.array([[0, 0, 0], [85, 85, 85], [255, 255, 255], [255, 136, 0]])/255
DATA_ROLES = {"blue_noise", "curl_flow", "curl_height", "thermal_lut"}


def display(linear):
    a = np.clip(linear, 0, 1)
    return np.where(a <= .0031308, 12.92*a, 1.055*a**(1/2.4)-.055)


def decode(a):
    return np.where(a <= .04045, a/12.92, ((a+.055)/1.055)**2.4)


def halo(rgba, sheet):
    """Row-major 2x2 sheet. Measure before quantising to display bytes."""
    maximum = np.iinfo(rgba.dtype).max
    h, w = rgba.shape[:2]
    # Opaque interiors pass their own reference exactly. Pure background
    # outside a padded subject rectangle cannot introduce a component.
    left, top, width, height = cv2.boundingRect(rgba.any(2).astype(np.uint8))
    x0, y0 = max(0, left-3), max(0, top-3)
    rgba = rgba[y0:top+height+3, x0:left+width+3]
    a = rgba[..., 3]
    band = cv2.dilate(((a > 0) & (a < maximum)).astype(np.uint8),
                      np.ones((5, 5), np.uint8)).astype(bool)
    if band.any():
        require((a == maximum).any(), "halo check requires an opaque interior")
        indices = distance_transform_edt(a != maximum, return_distances=False, return_indices=True)
        fg = display(rgba[indices[0][band], indices[1][band], :3]/maximum) @ LUMA
        del indices
    canvas = np.empty((2*h, 2*w, 3), dtype=np.uint8)
    rgb = rgba[..., :3].astype(np.float32)/maximum
    inv = 1-a[..., None].astype(np.float32)/maximum
    worst = []
    for i, bg in enumerate(BACKGROUNDS):
        frame = display(rgb + inv * decode(bg).astype(np.float32))
        y, x = (i//2)*h, (i%2)*w
        tile = canvas[y:y+h, x:x+w]
        tile[:] = np.rint(bg*255).astype(np.uint8)
        tile[y0:y0+a.shape[0], x0:x0+a.shape[1]] = np.rint(frame*255).astype(np.uint8)
        bad = np.zeros(a.shape, np.uint8)
        if band.any():
            observed = frame[band] @ LUMA
            bad[band] = ((observed < np.minimum(fg, bg @ LUMA)-2/255) |
                         (observed > np.maximum(fg, bg @ LUMA)+2/255))
        stats = cv2.connectedComponentsWithStats(bad, connectivity=8)[2]
        worst.append(int(stats[1:, cv2.CC_STAT_AREA].max(initial=0)))
    save_png(sheet, canvas, compression=1)
    require(max(worst) < 4, f"halo component areas {worst} px")
    return worst


def checked_file(root, name, digest):
    path = root / name
    require(not Path(name).is_absolute() and path.resolve().is_relative_to(root.resolve()),
            f"invalid path {name}")
    require(path.is_file() and sha(path) == digest, f"file or sha256 mismatch {name}")
    return path


def validate_entry(e, phase):
    for k in ("id", "file", "role", "source", "tool"):
        require(isinstance(e[k], str) and e[k].strip(), f"invalid {k}")
    require(re.fullmatch(r"[\w.-]+", e["id"]), "unsafe asset ID")
    require(e.get("version") or e.get("tool_version") or re.search(r"\d+\.\d+", e["tool"]),
            "missing tool version")
    require(type(e["phase"]) is int and e["phase"] == phase, "wrong phase")
    for k in ("width", "height", "bit_depth"):
        require(type(e[k]) is int and e[k] >= (0 if phase == 2 else 1), f"invalid {k}")
    require(e["transfer"] in ("srgb", "linear"), "invalid transfer")
    require(e["alpha"] in ("none", "straight", "premultiplied"), "invalid alpha")
    require(e["blend"] in ("n/a", "opaque", "opaque+additive"), "invalid blend")
    require(type(e.get("tileable", False)) is bool, "invalid tileable flag")
    factor = e.get("upscale_factor", 1)
    require(type(factor) in (float, int) and 0 < factor <= 2, "invalid upscale factor")
    if phase == 4 and re.match(r"^[PK]\d\d(?:_|$)", e["source"]):
        require("upscale_factor" in e, "missing upscale factor")


def read_image(path, e):
    with Image.open(path) as header:
        require(header.format == "PNG", "expected PNG")
        if "srgb" in header.info:
            require(e["transfer"] == "srgb", "sRGB tag mismatch")
        if "gamma" in header.info:
            expected = 1 if e["transfer"] == "linear" else .45455
            require(abs(header.info["gamma"]-expected) < .001, "gamma tag mismatch")
        header.verify()
    with path.open("rb") as stream:
        header = stream.read(26)
    pixels = read_png(path)
    require(pixels.shape[:2] == (e["height"], e["width"]), "dimension mismatch")
    require(header[24] == pixels.dtype.itemsize*8 == e["bit_depth"], "bit depth mismatch")
    require(header[25] in (0, 2, 6), "expected gray, RGB or RGBA PNG")
    return pixels


def validate_lut(path, data, entry):
    for suffix in (".json", ".exr"):
        require(str(Path(entry["file"]).with_suffix(suffix)) in entry["sidecars"],
                f"missing LUT {suffix}")
    meta = json.loads(path.with_suffix(".json").read_text())
    peak = meta["peak_linear"]
    table = np.array(meta["kelvin_to_u"])
    require(data.shape == (1, 1024, 3) and meta["samples"] == 1024 and peak > 1 and
            meta["transfer"] == "linear" and meta["source_frames"], "invalid LUT metadata")
    require(table.shape == (1024, 2) and np.all(np.diff(table[:, 0]) < 0)
            and np.allclose(table[:, 1], np.linspace(0, 1, 1024)), "invalid LUT mapping")
    master = OpenEXR.File(str(path.with_suffix(".exr"))).channels()["RGB"].pixels
    require(master.dtype == np.float16 and master.shape == data.shape and
            np.allclose(data * (peak/65535.), master, rtol=5e-4, atol=peak/65535),
            "PNG and EXR disagree")


def processed(path, data, entry, out):
    role = entry["role"]
    channels = data.shape[2] if data.ndim == 3 else 1
    suffix = path.stem.rsplit("_", 1)[-1]
    pbr = {"albedo": (4, [16]), "normal": (3, [16]), "rough": (1, [16]),
           "metal": (1, [8, 16]), "height": (1, [16]), "ao": (1, [16]),
           "shadowcatch": (1, [16]), "matid": (1, [8])}
    if suffix in pbr:
        count, depths = pbr[suffix]
        require(channels == count and entry["bit_depth"] in depths and
                entry["transfer"] == "linear", "invalid PBR format")
    if role == "blue_noise":
        from bake_bluenoise import spectrum
        require(data.shape == (256, 256, 4), "blue noise dimensions")
        for channel in data.transpose(2, 0, 1):
            spectrum(channel)
    elif suffix not in pbr or role in DATA_ROLES:
        require(data.dtype == np.uint16, "expected 16-bit processed image")
    if role in DATA_ROLES:
        require(entry["transfer"] == "linear" and entry["alpha"] == "none"
                and entry["blend"] == "n/a", "invalid data texture flags")
    if role == "thermal_lut":
        validate_lut(path, data, entry)
    if role in ("curl_flow", "curl_height"):
        require(channels == (3 if role == "curl_flow" else 1), "unexpected curl channels")
    if role == "blue_noise" or path.name.startswith(("curl_", "bluenoise_")):
        require(entry.get("tileable") is True, "unflagged tileable texture")
    results = []
    if entry.get("tileable"):
        rows, cols = entry.get("grid", [1, 1])
        h, w = data.shape[:2]
        require(rows > 0 and cols > 0 and h % rows == w % cols == 0, "bad tile grid")
        for tile in np.split(data, rows):
            for cell in np.split(tile, cols, axis=1):
                seam_metrics(cell)
        results.append(f"seam PASS ({rows*cols} cells)")
    if channels == 4 and role != "blue_noise" and entry["blend"] == "n/a":
        require(entry["alpha"] == "none" and entry.get("data_channels") == 4
                and role != "sprite" and not path.stem.endswith("_albedo"), "unflagged RGBA")
    elif channels == 4 and role != "blue_noise":
        require(entry["alpha"] == "premultiplied" and entry["transfer"] == "linear",
                "sprite must be linear premultiplied RGBA")
        if entry["blend"] != "opaque+additive":
            require(np.all(data[..., :3] <= data[..., 3:].astype(np.uint32)+1),
                    "premultiplication violation")
        worst = halo(data, out/"contact"/(entry["id"]+".png"))
        results.append(f"largest halo components {worst} px")
    else:
        require(entry["alpha"] == "none" and entry["blend"] != "opaque+additive"
                and role != "sprite" and not path.stem.endswith("_albedo"), "missing alpha")
    return ", ".join(results) or "file checks"


def unique(pairs):
    result = {}
    for k, v in pairs:
        require(k not in result, f"duplicate key {k}")
        result[k] = v
    return result


def verify(manifest, out, phase=4, trial=None, raw=None, complete=False):
    root = manifest.parent
    report, errors = [], []

    def failure(name, exc):
        errors.append(f"FAIL {name} — {exc}")

    try:
        doc = json.loads(manifest.read_text(), object_pairs_hook=unique)
        require(doc["schema"] == 1 and doc.get("phase", phase) == phase, "bad manifest version/phase")
        entries = doc["assets"]
        require(isinstance(entries, list) and entries, "empty asset list")
        ids, files, names, masks = set(), set(), set(), {}
        raw = raw or (root.parent/"raw_plates" if (root.parent/"raw_plates").is_dir()
                      else ROOT/"assets/raw_plates")
        upstream = None
        verified_sources = set()
        for e in entries:
            try:
                validate_entry(e, phase)
                require(e["id"] not in ids and e["file"] not in files, "duplicate asset")
                ids.add(e["id"])
                files.add(e["file"])
                path = checked_file(root, e["file"], e["sha256"])
                names.add(path.stem)
                for item, digest in e.get("sidecars", {}).items():
                    checked_file(root, item, digest)
                    files.add(item)
                if phase == 2:
                    detail = check_audio(path, e)
                else:
                    pixels = read_image(path, e)
                    if phase == 3:
                        mask = check_plate(path.stem, pixels, e, root)
                        if path.stem.removesuffix("_white") in PAIRS:
                            masks[path.stem] = mask
                        detail = "plate file checks"
                    else:
                        if re.match(r"^[PK]\d\d(?:_|$)", e["source"]):
                            if upstream is None:
                                rows = json.loads((raw/"MANIFEST.json").read_text())["assets"]
                                upstream = {p["id"]: p for p in rows}
                            name = e["source"]
                            expected = {name, name+"_white"} if name in PAIRS else {name}
                            require(set(e["raw_sha256"]) == expected, "incorrect source plates")
                            for source in expected:
                                record = upstream[source]
                                require(record["role"] == "raw_plate" and
                                        record["sha256"] == e["raw_sha256"][source],
                                        "invalid source plate")
                                if source not in verified_sources:
                                    checked_file(raw, record["file"], record["sha256"])
                                    verified_sources.add(source)
                        detail = processed(path, pixels, e, out)
                report.append(f'PASS {e["id"]} — {detail}')
            except Exception as exc:
                failure(e.get("id", "?") if isinstance(e, dict) else "entry", exc)
        if phase == 2:
            require(ids == {f"a{i:02}" for i in range(1, 7)}, "expected a01 through a06")
            report.append("PASS trial mix — "+trial_sum(root, doc["trial_sum"], trial))
        if phase == 3:
            require(names == PLATES, f"plate set mismatch {sorted(names ^ PLATES)}")
            for name in sorted(PAIRS):
                black, white = masks[name], masks[name+"_white"]
                check_pair(black, white, exact=name == "P06_hull")
                report.append(f"PASS {name} companion alignment")
        if phase == 4:
            from verify_pbr import check_inventory, verify_stacks, verify_smoke
            if complete:
                check_inventory(e["file"] for e in entries)
            verify_smoke(root, entries)
            report.extend(verify_stacks(root, doc))
        unknown = []
        for path in root.rglob("*"):
            if not path.is_file() or path == manifest or path.name == ".gitkeep":
                continue
            if path == out/"VERIFY.md" or path.is_relative_to(out/"contact"):
                continue
            if str(path.relative_to(root)) not in files:
                unknown.append(path.name)
        require(not unknown, f"unmanifested files {sorted(unknown)}")
    except Exception as exc:
        failure(manifest, exc)
    status = "FAIL" if errors else "PASS"
    lines = report+errors+[f"{status} Phase {phase} file audit, {len(errors)} failures"]
    print("\n".join(lines))
    out.mkdir(parents=True, exist_ok=True)
    (out/"VERIFY.md").write_text("# Asset verification\n\n"+"".join(f"- {s}\n" for s in lines))
    return not errors


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--audit-phase2", action="store_true")
    mode.add_argument("--audit-phase3", action="store_true")
    mode.add_argument("--complete", action="store_true", help="Require the full Phase 4 inventory")
    parser.add_argument("--manifest", type=Path)
    parser.add_argument("--raw-dir", type=Path)
    parser.add_argument("--trial-sum", type=Path)
    parser.add_argument("--out-dir", type=Path)
    args = parser.parse_args()
    phase = 2 if args.audit_phase2 else 3 if args.audit_phase3 else 4
    base = ROOT/"assets"/{2: "audio", 3: "raw_plates", 4: "processed"}[phase]
    if phase == 4 and args.out_dir and (args.out_dir/"MANIFEST.json").is_file():
        base = args.out_dir
    manifest = args.manifest or base/"MANIFEST.json"
    raise SystemExit(0 if verify(manifest, args.out_dir or ROOT/"qa/phase04", phase,
                                args.trial_sum, args.raw_dir, args.complete) else 1)
