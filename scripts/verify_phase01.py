#!/usr/bin/env python3
"""Check the three canonical Markdown blocks against the local reference and report."""
import hashlib
import json
import math
from pathlib import Path
import re
import struct
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw
import yaml

ROOT = Path(__file__).resolve().parents[1]
MEDIA = ROOT / "refs/aLLJIVimP7M.mkv"
FRAMES = MEDIA.parent / "frames"
SHEET = ROOT / "qa/phase01/phase01_anchors_samples.png"
SIZE = (1280, 720)


def require(ok, message):
    if not ok:
        raise ValueError(message)


class CanonicalLoader(yaml.SafeLoader):
    """Reject duplicate keys instead of silently accepting the last one."""

    def construct_mapping(self, node, deep=False):
        value = super().construct_mapping(node, deep=deep)
        require(len(value) == len(node.value), f"duplicate key near {node.start_mark}")
        return value


def block(tag):
    name = "CONTRACT" if tag == "anchors" else "TIMELINE_CUES"
    doc = (ROOT / f"docs/{name}.md").read_text(encoding="utf-8")
    matches = re.findall(rf"^```yaml {tag}\n(.*?)^```$", doc, re.M | re.S)
    require(len(matches) == 1, f"expected exactly one yaml {tag} block")
    data = yaml.load(matches[0], Loader=CanonicalLoader)
    require(isinstance(data, dict), f"{tag} must be a mapping")
    return data


def digest(path):
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def inventory():
    fields = "width,height,r_frame_rate,nb_read_frames,color_space,color_range,color_transfer"
    info = subprocess.check_output([
        "ffprobe", "-v", "error", "-select_streams", "v:0", "-count_frames",
        "-show_entries", "stream=" + fields, "-of", "json", MEDIA,
    ])
    stream, = json.loads(info)["streams"]
    require((stream["width"], stream["height"]) == SIZE and stream["r_frame_rate"] == "25/1",
            "expected 1280x720 at 25 fps")
    require([stream[k] for k in ("color_space", "color_range", "color_transfer")]
            == ["bt709", "tv", "bt709"], "unexpected primary colour metadata")
    count = int(stream["nb_read_frames"])
    require(count > 0 and {p.name for p in FRAMES.glob("*.png")} ==
            {f"{i:05d}.png" for i in range(count)}, "incomplete or extra PNG sequence")
    for path in FRAMES.glob("*.png"):
        with path.open("rb") as image:
            header = image.read(26)
        require(header[:8] == b"\x89PNG\r\n\x1a\n" and
                header[12:] == b"IHDR" + struct.pack(">IIBB", *SIZE, 16, 2),
                f"{path.name} must be RGB48 at reference size")
    return count


def shots(rows, count):
    cursor = 0
    index = {}
    for i, row in enumerate(rows, 1):
        key = f"S{i:02d}"
        start, end = row["first_frame"], row["last_frame"]
        require(row["id"] == key and type(start) is type(end) is int and
                start == cursor and start <= end < count, f"{key} expected at frame {cursor}")
        require(isinstance(row["camera"], str) and row["camera"].strip() and
                row["use"] and set(row["use"]) <= {"timing", "colour", "motion"},
                f"{key} invalid camera or use")
        index[key] = (start, end)
        cursor = end + 1
    require(cursor == count, f"shot coverage ends at {cursor - 1}, expected {count - 1}")
    return index


def reference(row, index):
    lo, hi = index[row["shot"]]
    frame = row["frame"]
    require(type(frame) is int and lo <= frame <= hi, f"frame {frame} outside {row['shot']}")
    minutes, ms = divmod(frame * 40, 60000)
    require(row["ts"] == f"{minutes:02d}:{ms // 1000:02d}.{ms % 1000:03d}",
            f"timestamp mismatch at frame {frame}")


def number(value):
    return type(value) in (float, int) and math.isfinite(value)


def pair(value):
    return isinstance(value, list) and len(value) == 2 and all(
        number(v) and 0 <= v <= 1 for v in value)


def geometry(row):
    kind = row["type"]
    if kind == "point":
        return pair(row["xy"])
    if kind == "segment":
        return pair(row["a"]) and pair(row["b"]) and row["a"] != row["b"]
    if kind in ("points", "polyline"):
        return len(row["xy"]) >= (2 if kind == "polyline" else 1) and all(map(pair, row["xy"]))
    if kind == "rect" and isinstance(row["xywh"], list) and len(row["xywh"]) == 4:
        x, y, w, h = row["xywh"]
        return pair([x, y]) and pair([w, h]) and w > 0 and h > 0 and x+w <= 1 and y+h <= 1
    if kind == "ellipse":
        return (pair(row["center"]) and number(row["rot_deg"]) and
                all(number(row[k]) and row[k] > 0 for k in ("rx_px", "ry_px")))
    return False


def anchors(data):
    require(data["canvas"] == dict(output="DP-1", width_px=3840, height_px=2160, space="S"),
            "wrong scene canvas")
    rows = data["anchors"]
    types = "point segment ellipse points rect ellipse point points polyline".split()
    expected = {f"A{i:02d}": kind for i, kind in enumerate(types, 1)}
    require(len(rows) == 9 and {k.split("_")[0]: v["type"] for k, v in rows.items()}
            == expected, "expected A01–A09 with their specified types")
    invalid = [k[:3] for k, v in rows.items() if not geometry(v)]
    require(not invalid, f"missing or invalid geometry: {', '.join(invalid)}")


def camera(data):
    scale, cam = data["scale"]["px_per_m"], data["camera"]
    require(number(scale) and scale > 0 and pair(cam["principal_point"]) and
            number(cam["horizon_y"]) and 0 <= cam["horizon_y"] <= 1 and
            number(cam["vfov_deg"]) and 0 < cam["vfov_deg"] < 180 and
            number(cam["height_m"]) and cam["height_m"] > 0, "scale or camera incomplete")


def cues(data, index, names):
    require(data["schema"] == 1 and data["clock"] ==
            dict(tick_hz=120, ref_fps=25, ref_id=MEDIA.stem), "wrong clock or schema")
    rows = data["cues"]
    require([r["id"] for r in rows] == [f"C{i:02d}" for i in range(18)], "expected C00–C17")
    ticks = [r["tick"] for r in rows]
    require(all(type(t) is int for t in ticks) and ticks[0] == 0 and ticks == sorted(ticks),
            "ticks must be integers in non-decreasing order from zero")
    for row in rows:
        key = row["id"]
        require(type(row["dur_ticks"]) is int and row["dur_ticks"] >= 0 and
                type(row["tol_ticks"]) is int and row["tol_ticks"] >= 0 and
                (not row["audio"] or row["tol_ticks"] == 1), f"{key} duration or tolerance")
        require(row["anchor"] is None or row["anchor"] in names, f"{key} unknown anchor")
        require(isinstance(row["params"], dict) and None not in row["params"].values(),
                f"{key} incomplete parameters")
        require(type(row["derived"]) is bool and (row["derived"] or row["ref"] is not None),
                f"{key} needs a source or derivation")
        if row["ref"] is not None:
            reference(row["ref"], index)
    for i in (0, 1, 2, 16, 17):
        require(rows[i]["derived"] is True, f"{rows[i]['id']} must be derived")
    display_caps(rows)
    reset(rows)


def display_caps(rows):
    """Enforce the display effect limits on declarations and local keyframes."""
    limits = {"shock_px": 6, "haze_px": 2, "bloom_k": 0.15}
    for row in rows:
        params = row["params"]
        for name, cap in limits.items():
            maximum = params.get(name + "_max", cap)
            require(number(maximum) and 0 <= maximum <= cap, f"{row['id']} invalid {name} cap")
            if name not in params:
                continue
            keys = params[name]
            require(isinstance(keys, list) and len(keys) >= 2 and
                    params.get("curve") in ("smoothstep", "linear", "hermite"),
                    f"{row['id']} invalid {name} envelope")
            last = -1
            for tick, value in keys:
                require(type(tick) is int and last < tick <= row["dur_ticks"] and
                        number(value) and 0 <= value <= maximum, f"{row['id']} invalid {name} key")
                last = tick


def reset(rows):
    close, idle = rows[-2:]
    keys = close["params"]["angle_curve"]
    require(close["phase"] == 6 and close["audio"] == "a03_hatch_hydraulics" and
            close["anchor"] == "A02_lid_hinge_axis" and len(keys) >= 2 and
            keys[0][0] == 0 and keys[0][1] > 0 and keys[-1] == [close["dur_ticks"], 0]
            and all(a[0] < b[0] for a, b in zip(keys, keys[1:])), "invalid close animation")
    require(close["name"] == "lid_close" and close["derived"] and close["dur_ticks"] > 0
            and idle["name"] == "return_to_idle" and idle["dur_ticks"] == 0 and
            all(r["tick"] + r["dur_ticks"] <= close["tick"] for r in rows[14:16])
            and close["tick"] + close["dur_ticks"] == idle["tick"], "invalid reset boundary")


def pixels(frame):
    raw = subprocess.check_output([
        "ffmpeg", "-v", "error", "-i", FRAMES / f"{frame:05d}.png",
        "-frames:v", "1", "-pix_fmt", "rgb48le", "-f", "rawvideo", "-",
    ])
    rgb = np.frombuffer(raw, "<u2").reshape(SIZE[1], SIZE[0], 3)
    return ((rgb.astype(np.uint32) + 128) // 257).astype(np.uint8)


def polygon_mask(row):
    key = row["id"]
    points = [tuple(point) for point in row["polygon_px"]]
    require(len(set(points)) >= 3 and all(
        type(x) is type(y) is int and 0 <= x < SIZE[0] and 0 <= y < SIZE[1]
        for x, y in points), f"{key} invalid polygon")
    require(sum(x*v-y*u for (x, y), (u, v) in zip(points, points[1:] + points[:1])) != 0,
            f"{key} zero-area polygon")
    mask = Image.new("L", SIZE)
    ImageDraw.Draw(mask).polygon(points, fill=1)
    return np.asarray(mask, dtype=bool)


def clipping(row):
    key = row["id"]
    mask = polygon_mask(row)
    selected = pixels(row["frame"])[mask]
    n = int((selected.max(axis=1) >= 250).sum())
    pct = row["clipped_pct"]
    require(number(pct) and 0 <= pct <= 100 and pct == round(100*n/len(selected), 6),
            f"{key} wrong clipped_pct ({n}/{len(selected)})")
    require(row["use"] not in ("lut_mid", "lut_smoke") or n == 0, f"{key} clipped LUT")
    return n, len(selected)


def samples(rows, index):
    require(rows and len({r["id"] for r in rows}) == len(rows), "empty or duplicate samples")
    for row in rows:
        require(re.fullmatch(r"R[0-9]{2,}", row["id"]) and row["use"] in
                {"lut_core", "lut_mid", "lut_smoke", "fold", "puddle", "sabot", "lid"},
                "invalid sample id or use")
        reference(row, index)
        n, total = clipping(row)
        print(f"  {row['id']} {row['use']}: {n}/{total} clipped")


def colour_coverage(rows):
    # The lead's frame substitution is specific to these IDs and uses.
    by_id = {r["id"]: r for r in rows}
    for key, use in (("R02", "lut_mid"), ("R03", "fold")):
        row = by_id.get(key, {})
        require((row.get("use"), row.get("shot"), row.get("frame"), row.get("ts")) ==
                (use, "S03", 614, "00:24.560"), f"{key} requires {use} at S03 frame 614")
    targets = {("lut_mid", 750), ("lut_smoke", 800), ("fold", 800)}
    missing = targets - {(r["use"], r["frame"]) for r in rows}
    uses = {"lut_core", "puddle"} - {r["use"] for r in rows}
    require(not (missing or uses), f"missing colour targets {sorted(missing)} {sorted(uses)}")


def coverage(rows):
    colour_coverage(rows)
    missing = {"sabot", "lid"} - {r["use"] for r in rows}
    require(not missing, f"missing sample categories {sorted(missing)}")


def evidence():
    report = SHEET.with_name("REPORT.md").read_text(encoding="utf-8")
    for path in (MEDIA, MEDIA.parent / "Sarmat-launch.webm", SHEET, SHEET.with_name("phase01_look.png")):
        label = str(path.relative_to(ROOT))
        require(f"{digest(path)}  {label}" in report, f"unrecorded or changed {label}")


def main():
    a, c, s = (block(k) for k in ("anchors", "cues", "samples"))
    count = inventory()
    index = shots(c["shots"], count)
    print(f"PASS {count} RGB48 frames, {len(index)} contiguous ranges at 25 fps")
    checks = {
        "locks": lambda: require(c.get("basis") != "artistic_preview" and
                                 all(d["locked"] is True and type(d["version"]) is int
                                     and d["version"] == 1 for d in (a, c, s)),
                                 "requires measured evidence, locked: true and version: 1 in all three blocks"),
        "anchor geometry": lambda: anchors(a),
        "camera": lambda: camera(a),
        "cue structure": lambda: cues(c, index, a["anchors"]),
        "polygons": lambda: samples(s["samples"], index),
        "colour coverage": lambda: colour_coverage(s["samples"]),
        "sample coverage": lambda: coverage(s["samples"]),
        "evidence hashes": evidence,
    }
    failed = 0
    for name, check in checks.items():
        try:
            check()
        except (ValueError, KeyError, TypeError, IndexError, OSError, subprocess.CalledProcessError) as exc:
            print(f"FAIL {name}: {exc}")
            failed += 1
        else:
            print(f"PASS {name}")
    if failed:
        sys.exit(f"Phase 1 incomplete: {failed} checks failed")
    print("PASS Phase 1 automated checks (manual review and sign-off separate)")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, TypeError, IndexError, OSError, yaml.YAMLError, subprocess.CalledProcessError) as exc:
        sys.exit(f"FAIL Phase 1: {exc}")
