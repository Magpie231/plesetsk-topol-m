#!/usr/bin/env python3
"""Grade reference colours and optionally compare a composition-matched SDR PNG."""
import argparse
import ctypes as ct
from ctypes.util import find_library
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image
import verify_phase01 as qa


def envelope(rows, name, limit):
    """Evaluate consecutive local smoothstep curves on the inclusive widget clock."""
    ticks = np.arange(rows[-1]["tick"] + 1)
    values = np.zeros_like(ticks, dtype=float)
    last = -1
    for row in rows:
        params = row["params"]
        if name not in params:
            continue
        keys = params[name]
        start = row["tick"]
        qa.require(params["curve"] == "smoothstep" and len(keys) >= 2 and
                   keys[0][0] == 0 and start >= last and keys[0][1] == values[start],
                   f"{row['id']} discontinuity in {name}")
        for (a, v), (b, w) in zip(keys, keys[1:]):
            qa.require(type(a) is type(b) is int and 0 <= a < b <= row["dur_ticks"]
                       and 0 <= w <= limit, f"{row['id']} invalid {name} key")
            t = np.clip((ticks[start+a:] - start - a) / (b - a), 0, 1)
            values[start+a:] = v + (w - v) * t*t*(3 - 2*t)
            values[start+b:] = w
            last = start + b
    qa.require(values.max() > 0 and values[-1] == 0, f"{name} absent or active at idle")
    return values


def preview():
    design, timeline = qa.block("anchors"), qa.block("cues")
    qa.anchors(design)
    framing = design.get("preview") or design.get("camera") or {}
    qa.require(qa.pair(framing.get("principal_point")) and
               qa.number(framing.get("horizon_y")) and 0 <= framing["horizon_y"] <= 1, "invalid framing")
    shot_index = {row["id"]: (row["first_frame"], row["last_frame"]) for row in timeline["shots"]}
    qa.cues(timeline, shot_index, design["anchors"])
    rows = timeline["cues"]
    qa.require(timeline.get("basis") in ("artistic_preview", "measured_lock") and
               all(r["tick"] + r["dur_ticks"] <= rows[-1]["tick"] for r in rows),
               "timeline cues must fit inside the widget loop")
    sprites = rows[7]["params"]
    delays = sprites["stagger_ticks"]
    qa.require(len(delays) == sprites["count"] and min(delays) == 0 and
               max(delays) + sprites["sprite_opacity"][-1][0] == rows[7]["dur_ticks"],
               "sprite envelope mismatch")
    curves = {k: envelope(rows, k, v) for k, v in
              dict(angle_curve=180, light=1, smoke=1, haze_px=2, veil=1, bloom_k=0.15,
                   shadow=1, shock_px=6, gain=1, sprite_opacity=1).items()}
    qa.require(all(np.all(v[rows[-2]["tick"]:] == 0)
                   for k, v in curves.items() if k != "angle_curve"),
               "effects still active at reset")
    return design, timeline, curves


@lru_cache(maxsize=2)
def reference_image(frame):
    return qa.pixels(frame)


def swatches(regions):
    qa.require(len(regions) == len({r["id"] for r in regions}) > 0, "duplicate or empty regions")
    for region in regions:
        x, y, r, b = region["box"]
        qa.require(0 <= x < r <= qa.SIZE[0] and 0 <= y < b <= qa.SIZE[1], "invalid look box")
        patch = reference_image(region["frame"])[y:b, x:r]
        valid = patch.max(axis=2) < 250
        qa.require(valid.any(), f"{region['id']} fully clipped")
        yield region, patch, valid


def grading_regions(frame=None):
    """Use the canonical polygon masks at their native resolution alongside look boxes."""
    regions = qa.block("look")["regions"]
    samples = qa.block("samples")["samples"]
    qa.colour_coverage(samples)
    if frame is not None:
        regions = [r for r in regions if r["frame"] == frame]
    if regions or frame is None:
        yield from swatches(regions)
    for row in samples:
        if row["use"] not in {"lut_mid", "lut_smoke", "fold", "puddle"}:
            continue
        if frame is not None and row["frame"] != frame:
            continue
        mask = qa.polygon_mask(row)
        xs, ys = zip(*row["polygon_px"])
        box = min(xs), min(ys), max(xs)+1, max(ys)+1
        x, y, r, b = box
        patch = reference_image(row["frame"])[y:b, x:r]
        inside = mask[y:b, x:r]
        valid = inside & (patch.max(axis=2) < 250)
        qa.require(valid.any(), f"{row['id']} fully clipped")
        if row["use"] in ("lut_mid", "lut_smoke"):
            qa.require(np.array_equal(valid, inside), f"{row['id']} clipped LUT")
        yield dict(row, box=box, name=row["use"]), patch, valid


def linear(rgb, transfer):
    rgb = rgb.astype(float) / 255
    if transfer == "bt1886":
        return rgb ** 2.4
    qa.require(transfer == "srgb", "unknown transfer")
    return np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055)**2.4)


def lab(rgb):
    """Linear Rec.709 primaries to CIE Lab under a common D65 reference white."""
    matrix = np.array([[0.4124564, 0.3575761, 0.1804375],
                       [0.2126729, 0.7151522, 0.0721750],
                       [0.0193339, 0.1191920, 0.9503041]])
    xyz = matrix @ rgb / matrix.sum(axis=1)
    d = 6 / 29
    x, y, z = np.where(xyz > d**3, np.cbrt(xyz), xyz/(3*d*d) + 4/29)
    return 116*y-16, 500*(x-y), 200*(y-z)


@lru_cache
def difference_function():
    library = find_library("lcms2")
    qa.require(library, "install Little CMS 2 to compare captures")
    fn = ct.CDLL(library).cmsCIE2000DeltaE
    fn.restype = ct.c_double
    fn.argtypes = [ct.POINTER(ct.c_double)]*2 + [ct.c_double]*3
    return fn


def delta_e(a, b):
    vector = ct.c_double * 3
    return difference_function()(vector(*a), vector(*b), 1, 1, 1)


def compare(patch, valid, candidate, transfer):
    """Compare mean linear colours at like locations, retaining any capture clipping."""
    s = candidate.shape[0] // patch.shape[0]
    qa.require(s in (1, 3) and candidate.shape == (patch.shape[0]*s, patch.shape[1]*s, 3),
               "capture must be 720p or 2160p")
    reference = linear(patch[valid], "bt1886").mean(axis=0)
    mask = valid.repeat(s, axis=0).repeat(s, axis=1)
    actual = linear(candidate[mask], transfer).mean(axis=0)
    return delta_e(lab(reference), lab(actual))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preview", action="store_true", help="also check the authored preview")
    parser.add_argument("--capture", type=Path, help="flattened RGB PNG, 1280x720 or 3840x2160")
    parser.add_argument("--frame", type=int, help="source composition for --capture")
    parser.add_argument("--transfer", choices=("srgb", "bt1886"), default="srgb")
    args = parser.parse_args()
    if bool(args.capture) != (args.frame is not None):
        parser.error("--capture and --frame must be specified together")
    if args.preview:
        design, timeline, curves = preview()
        print(f"Preview: {len(timeline['cues'])} cues, {len(design['anchors'])} anchors, "
              f"{len(curves)} envelopes, {len(curves['light'])-1} ticks")
    if args.capture:
        with Image.open(args.capture) as im:
            qa.require(im.format == "PNG" and im.mode == "RGB" and
                       im.size in (qa.SIZE, (3840, 2160)), "expected a flattened SDR RGB PNG")
            scale = im.width // qa.SIZE[0]
            capture = np.array(im)
    failed = []
    count = 0
    for row, patch, valid in grading_regions(args.frame):
        count += 1
        rgb = patch[valid]
        y = linear(rgb, "bt1886").mean(axis=0) @ [0.2126, 0.7152, 0.0722]
        result = f"{row['id']} {row['name']:<15} RGB median {np.median(rgb, axis=0)}  Y {y:.5f}"
        if args.capture:
            x, t, r, b = (v*scale for v in row["box"])
            error = compare(patch, valid, capture[t:b, x:r], args.transfer)
            result += f"  ΔE00 {error:.3f}"
            if error > 6:
                failed.append(row["id"])
        print(result)
    qa.require(count, "no grading regions for this frame")
    qa.require(not failed, f"regional colour difference exceeds 6: {failed}")
    print(f"PASS {count} grading regions" + (" compared to capture" if args.capture else " (no capture supplied)"))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, KeyError) as error:
        raise SystemExit(f"FAIL {error}")
