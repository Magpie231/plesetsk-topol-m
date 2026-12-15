#!/usr/bin/env python3
"""Convert Phase 3 PNGs and Cycles AOVs to linear native PBR stacks outside the source tree."""

import argparse
import json
import os
import subprocess
import tempfile
from pathlib import Path

import cv2
import numpy as np
import OpenEXR
from audit_inputs import PAIRS, PLATES
from baker_io import DRY, ROOT, read_png, register, require, save_json, save_png, sha
from plate_color import (
    SRGB,
    acrylic_tint,
    lanczos3,
    limit_fringe,
    nearest,
    push_pull,
    type_mask,
    unmatte,
)
from plate_materials import TABLE
from verify_phase01 import block

RAW = ROOT / "assets/raw_plates"
FONTS = Path("/usr/share/fonts/truetype/noto")
NAMES = sorted(name for name in PLATES if name.startswith("P") and not name.endswith("_white"))
LOCK = block("anchors")
HEIGHT = (-4.0, 28.0)
# Hand-traced, shallow streaks on S01 f0000 and f0240, in 720p. Use the
# registered R07 highlight as the core on the right. Never threshold albedo.
FILMS = [
    [(218, 551), (246, 543), (298, 540), (352, 541), (392, 545), (349, 549), (270, 547)],
    [(56, 589), (110, 569), (190, 566), (208, 569), (176, 572), (130, 574), (75, 590)],
    [(132, 618), (178, 610), (279, 604), (298, 606), (217, 616), (175, 616)],
    [(23, 698), (130, 664), (252, 657), (231, 669), (136, 676), (113, 686)],
    [(608, 703), (709, 692), (828, 689), (887, 695), (830, 699), (688, 702)],
    [(776, 534), (861, 536), (917, 543), (865, 547), (832, 541), (785, 540)],
    [
        (868, 598),
        (955, 575),
        (1003, 574),
        (1066, 570),
        (1095, 572),
        (1022, 593),
        (928, 606),
        (965, 596),
    ],
    [(957, 636), (1030, 614), (1155, 605), (1109, 615), (1037, 622), (1022, 628)],
    [(1054, 692), (1130, 659), (1178, 654), (1169, 661), (1094, 686)],
]


def wet_mask(shape):
    (sample,) = [r for r in block("samples")["samples"] if r["id"] == "R07"]
    mask = np.zeros(shape, np.uint8)
    for pts in FILMS + [sample["polygon_px"]]:
        cv2.fillPoly(mask, [np.int32(pts) * 3], 1)
    return mask.astype(bool)


def encode(a):
    return np.rint(np.clip(a, 0, 1) * 65535).astype(np.uint16)


def normalize(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1.0e-10)


def read_passes(path, region):
    with OpenEXR.File(str(path), separate_channels=True) as exr:
        channels = {k: ch.pixels for part in exr.parts for k, ch in part.channels.items()}

        def get(key):
            return channels["Plate." + key][region].copy()

        def xyz(key):
            return np.stack([get(key + "." + axis) for axis in "XYZ"], axis=2)

        return (
            get("Combined.A"),
            get("Combined.R"),
            get("Material Index.X").astype(np.uint8),
            xyz("Position"),
            xyz("Normal"),
        )


def probes(coverage, region, world=None, position=None):
    """Sample raw world normals and view vectors, independent of the PNG transform."""
    active = np.flatnonzero(coverage > 0.5)
    pixels = active[np.linspace(0, len(active) - 1, min(len(active), 1024), dtype=int)]
    yy, xx = np.unravel_index(pixels, coverage.shape)
    xyz = np.tile([0, -1, 0], (len(xx), 1)) if world is None else world[yy, xx]
    eye = np.tile([0, -1, 0], (len(xx), 1)) if position is None else -position[yy, xx]
    return np.column_stack([xx + region[1].start, yy + region[0].start, xyz, eye])


def geometry(name, path, region, shape):
    if name.startswith("P00"):
        normal = np.zeros((*shape, 3), np.float32)
        normal[..., 2] = 1
        return (
            np.ones(shape, np.float32),
            np.ones(shape, np.float32),
            np.full(shape, 11, np.uint8),
            np.zeros(shape, np.float32),
            normal,
            probes(normal[..., 2], region),
        )
    cov, ambient, idx, pos, world = read_passes(path, region)
    require(
        cov.shape == shape and np.isfinite(pos).all() and np.isfinite(world).all(), "invalid passes"
    )
    # Cycles samples material index and position on the centre ray only.
    # Extend actual surface samples into uncovered centres at AA boundaries.
    missing = (cov > 0) & (idx == 0)
    if missing.any():
        donors = nearest(idx != 0, missing)
        idx[missing] = idx[donors]
        pos[missing] = pos[donors]
    ao = np.clip(ambient / np.maximum(cov, 1.0e-8), 0, 1)
    ao[cov == 0] = 1.0
    camera = LOCK["camera"]
    height = pos[..., 2].copy()
    if name.startswith("P06"):
        # The inventory portrait is orthographic. Register the bottom at zero.
        scale = LOCK["scale"]["hull_length_m"]
        height = (height / 5.66 + 0.5) * scale
        normal = world[..., [0, 2, 1]]
        normal[..., 2] *= -1
    else:
        # The billboard's tangent points right, bitangent up, normal to
        # the eye. World-space Z remains the vertical height above the apron.
        pos[..., 2] -= camera["height_m"]
        eye = normalize(-pos)
        tangent = normalize(np.stack([-eye[..., 1], eye[..., 0], np.zeros_like(height)], 2))
        up = np.cross(eye, tangent)
        normal = np.stack([(world * b).sum(2) for b in (tangent, up, eye)], 2)
    normal = normalize(normal)
    normal[(cov == 0) | (np.linalg.norm(normal, axis=2) < 0.5)] = (0, 0, 1)
    height[cov == 0] = 0
    require(np.min(height) >= HEIGHT[0] and np.max(height) <= HEIGHT[1], "height range overflow")
    if name[:3] in ("P01", "P02"):
        water = wet_mask((2160, 3840))[region] & (idx == 2)
        require(water.any(), "no registered puddles")
        idx[water] = 1
    controls = probes(cov, region, world, None if name.startswith("P06") else pos)
    return cov, ao, idx, height, normal, controls


def process(name, raw, aovs, out, fonts, inputs):
    key = name[:3]
    black = read_png(raw / (name + ".png"))
    shape = black.shape[:2]
    expected = (3840, 2160) if key == "P06" else (2160, 3840)
    require(black.dtype == np.uint16 and shape == expected, "invalid native plate")
    # Keep a tight working rectangle plus a clear sample margin. Reinsert
    # transparent zeroes after premultiplication for the full native canvas.
    x, y, w, h = cv2.boundingRect(black.any(2).astype(np.uint8))
    region = np.s_[max(0, y - 4) : y + h + 4, max(0, x - 4) : x + w + 4]
    black = black[region].copy()
    cov, ao, idx, height, normal, controls = geometry(
        name, aovs / (name + ".exr"), region, black.shape[:2]
    )
    white = None
    sources = [name]
    if name in PAIRS:
        sources.append(name + "_white")
        white = read_png(raw / (sources[-1] + ".png"))[region].copy()
    rgb, alpha = unmatte(black, cov, white)
    del white, black
    require(np.array_equal(alpha > 0, idx > 0), f"{name} AOV registration mismatch")
    extra = {}
    if key in ("P01", "P02", "P03", "P08"):
        mask, font = type_mask(key, shape, fonts)
        mask = mask[region]
        require(mask.max() == 1 and np.all(alpha[mask > 0] == 1), "unregistered text")
        extra["fonts"] = [font]
        if key == "P08":
            pigment = SRGB[np.array([206, 220, 186]) * 257]
        else:
            pigment = SRGB[np.array([177, 174, 140]) * 257]
            mask *= 0.56
        rgb += (pigment - rgb) * mask[..., None]
        idx[mask > 0.3] = 10
    if key in ("P09", "P10"):
        acrylic_tint(rgb, idx == 7)
    limit_fringe(rgb, alpha)
    rgb = push_pull(rgb, alpha)
    rgb = lanczos3(rgb, alpha.shape)
    alpha = np.clip(lanczos3(alpha, alpha.shape), 0, 1)
    records = []
    metadata = {}
    hashes = {p: inputs[p]["sha256"] for p in sources}

    def write(suffix, data, background=0, **kwargs):
        filename = f"{name}_{suffix}.png"
        if data.shape[:2] != shape:
            canvas = np.empty((*shape, *data.shape[2:]), data.dtype)
            canvas[...] = background
            canvas[region] = data
            data = canvas
        save_png(out / filename, data)
        records.append((filename, "pbr_" + suffix, name, False, []))
        metadata[filename] = dict(raw_sha256=hashes, **kwargs)

    probes_file = name + "_normals.json"
    save_json(
        out / probes_file,
        {"space": "pixel XY, Cycles normal XYZ, eye XYZ", "samples": controls.tolist()},
    )
    write("normal", encode(normal * 0.5 + 0.5), [32768, 32768, 65535], convention="OpenGL +Y")
    records[-1][-1].append(probes_file)
    del normal
    write(
        "height",
        encode((height - HEIGHT[0]) / (HEIGHT[1] - HEIGHT[0])),
        int(encode(0.125)),
        metres_min=HEIGHT[0],
        metres_max=HEIGHT[1],
        origin="apron",
    )
    write("ao", encode(ao), 65535)
    write("shadowcatch", encode(cov * ((idx != 11) & (idx != 7))))
    write("matid", idx)
    write("metal", np.array([row[3] * 255 for row in TABLE.values()], np.uint8)[idx])
    low, high = np.array([row[1:3] for row in TABLE.values()], np.float32).T
    texture = np.clip(0.68 + (0.1 - rgb.mean(2)) * 1.8, 0.05, 0.95)
    rough = low[idx] + (high[idx] - low[idx]) * texture
    write("rough", encode(rough), 65535)
    if key == "P08":
        write("emissive", encode(mask), **extra)
    rgba = np.empty((*alpha.shape, 4), np.uint16)
    rgba[..., :3] = encode(rgb * alpha[..., None])
    rgba[..., 3] = encode(alpha)
    write("albedo", rgba, alpha="premultiplied", blend="opaque", **extra)
    register(out, __file__, records, metadata=metadata)
    print("PROCESSED", name, len(records), flush=True)


def export(aovs, blender):
    env = os.environ.copy()
    if env.get("BLENDER_DEPS"):
        env["PYTHONPATH"] = env["BLENDER_DEPS"]
    subprocess.run(
        [
            blender,
            "--python-use-system-env",
            "-b",
            "--factory-startup",
            "--python-exit-code",
            "1",
            "-P",
            str(Path(__file__).with_name("export_plate_aovs.py")),
            "--",
            "--out-dir",
            str(aovs),
        ],
        env=env,
        check=True,
    )


def bake(raw, out, aovs, fonts=FONTS):
    require(not out.resolve().is_relative_to(raw.resolve()), "refusing to overwrite raw plates")
    inputs = {e["id"]: e for e in json.loads((raw / "MANIFEST.json").read_text())["assets"]}
    require(set(inputs) == PLATES, "incomplete raw manifest")
    for name, entry in inputs.items():
        if name.startswith("P"):
            require(
                entry["file"] == name + ".png" and sha(raw / entry["file"]) == entry["sha256"],
                f"raw plate changed {name}",
            )
    out.mkdir(exist_ok=True, parents=True)
    for name in NAMES:
        process(name, raw, aovs, out, fonts, inputs)
    path = out / "MANIFEST.json"
    doc = json.loads(path.read_text())
    doc["materials"] = {
        str(i): {
            "name": v[0],
            "roughness": v[1:3],
            "metal": v[3],
            "f0": v[4] if v[4] is not None else "base_colour",
        }
        for i, v in TABLE.items()
    }
    save_json(path, doc)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw-dir", type=Path, default=RAW)
    parser.add_argument("--out-dir", type=Path, default=DRY)
    parser.add_argument(
        "--aov-dir", type=Path, help="Reuse an existing export instead of invoking Blender"
    )
    parser.add_argument("--fonts", type=Path, default=FONTS)
    parser.add_argument("--blender", default="/usr/bin/blender")
    parser.add_argument(
        "--all", action="store_true", help="Include noise, LUT, six-way smoke and complete QA"
    )
    parser.add_argument("--frames", type=Path, default=ROOT / "refs/frames")
    parser.add_argument(
        "--study", type=Path, default=ROOT / "assets/motion_studies/M01_smoke_folds.mp4"
    )
    args = parser.parse_args()
    cv2.setNumThreads(2)
    with tempfile.TemporaryDirectory(prefix="cycles-") as scratch:
        if args.aov_dir is None:
            export(Path(scratch), args.blender)
        bake(args.raw_dir, args.out_dir, args.aov_dir or Path(scratch), args.fonts)

    if args.all:
        import bake_bluenoise
        import bake_curl
        import bake_lut
        import bake_sixway
        from verify_assets import verify

        out = args.out_dir
        bake_bluenoise.bake(out)
        bake_curl.bake(out)
        bake_lut.bake(out, args.frames)
        bake_sixway.bake(out, args.study)
        # Keep QA sheets and reports outside the production manifest directory.
        qa = ROOT / "qa/phase04" if out.resolve() == ROOT / "assets/processed" else out
        if not verify(out / "MANIFEST.json", qa, raw=args.raw_dir, complete=True):
            raise SystemExit(1)
