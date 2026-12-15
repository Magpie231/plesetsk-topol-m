"""Create the WO-005 idle capture and record matte and colour measurements."""

import argparse
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np
from audit_inputs import PAIRS, silhouette
from baker_io import LUMA, ROOT, read_png, require, save_json, save_png, sha


def luminance(rgb):
    s = rgb.astype(np.float64) / 65535
    return np.where(s <= 0.04045, s / 12.92, ((s + 0.055) / 1.055) ** 2.4) @ LUMA


def prove(folder, out, coverage=None):
    from verify_phase01 import block

    anchors = block("anchors")

    def image(stem):
        pixels = read_png(folder / (stem + ".png"))
        shape = (3840, 2160, 3) if stem.startswith("P06_") else (2160, 3840, 3)
        require(pixels.dtype == np.uint16 and pixels.shape == shape, stem)
        return pixels

    out.mkdir(exist_ok=True, parents=True)
    stats = {}
    for name in sorted(PAIRS):
        black, white = image(name), image(name + "_white")
        require(np.all(black <= white), f"{name} white background darkened pixels")
        a = silhouette(black)
        b = silhouette(white, True)
        if name == "P06_hull":
            _, y, width, height = cv2.boundingRect(a)
            middle = a[y + height // 2 : y + 3 * height // 4].sum(axis=1)
            diameter = int(np.median(middle))
            scale = anchors["scale"]
            for measured, field in ((diameter, "hull_diameter_m"), (height, "hull_length_m")):
                expected = scale[field] * scale["px_per_m"]
                require(abs(measured - expected) <= 1.1, "portrait size mismatch")
            portrait = dict(width_px=width, length_px=height, middle_width_px=diameter)
            print("Portrait", portrait)
        del black, white
        diff = int(np.count_nonzero(a != b))
        require(diff == 0, f"{name} has {diff} unequal mask pixels")
        stats[name] = diff
    print("Unequal silhouette pixels", stats)
    edge = cv2.boundingRect(silhouette(image("P05_lid_edge")))
    print("Edge pose", edge)
    require(edge[2] * 6 < edge[3], "P05 still shows a broad face")
    sky = image("P00_sky")
    horizon = sky[972:1296].mean(axis=(0, 1)) / 257.0
    bottom = sky[-1].mean(axis=0) / 257.0
    print("Horizon mean", horizon, "bottom", bottom)
    base = image("P01_pad_dormant")
    opened = image("P02_pad_open")
    mask = base.max(axis=2) == 0
    require(np.array_equal(mask, opened.max(axis=2) == 0), "mismatched sky cutouts")
    different = (base != opened).any(axis=2)
    require(different.any(), "identical scene states")
    cover = image("P03_lid_closed").any(axis=2)
    outside = int(np.count_nonzero(different & ~cover))
    require(outside == 0, "differences outside cover")
    bounds = cv2.boundingRect(different.astype(np.uint8))
    print("Scene difference bounds", bounds, "outside cover", outside)
    idle = np.where(mask[..., None], sky, base)
    capture = out / "idle.png"
    save_png(capture, idle)
    print("Idle", sha(capture), flush=True)
    subprocess.run(
        [
            sys.executable,
            str(ROOT / "scripts" / "phase01_look.py"),
            "--frame",
            "0",
            "--capture",
            str(capture),
            "--transfer",
            "srgb",
        ],
        check=True,
    )
    report = {
        "capture_sha256": sha(capture),
        "portrait": portrait,
        "edge_xywh": edge,
        "horizon_mean": horizon.tolist(),
        "bottom_mean": bottom.tolist(),
        "mask_differences": stats,
        "scene_delta_xywh": bounds,
        "changed_outside_cover": outside,
    }
    if coverage is not None:
        active = read_png(coverage / "P01_pad_dormant.png")
        isolated = read_png(coverage / "P03_lid_closed.png")[:, :, 0]
        visible = active[:, :, 0]
        require(np.array_equal(cover, isolated > 0), "P03 coverage mismatch")
        require(not np.any(visible > isolated), "visible cover exceeds full silhouette")
        require(not np.any(different & (visible == 0)), "scene change behind holdout")
        x, y = anchors["anchors"]["A04_mast_bases"]["xy"][0]
        xy = (round(x * base.shape[1]), round(y * base.shape[0]))
        require(active[xy[1], xy[0], 1] > 0, "foreground mast base occluded")
        hidden = int(np.count_nonzero((isolated > 0) & (visible == 0)))
        partial = int(np.count_nonzero((visible > 0) & (visible < isolated)))
        report.update(fully_hidden=hidden, partly_hidden=partial, mast_pixel=xy)
        print("Fully hidden", hidden, "partly hidden", partial, "mast base visible", xy)
        # Coverage is encoded in the sRGB proofs. Export linear masks for QA.
        for name, pixels in (("isolated", isolated), ("visible", visible)):
            a = pixels.astype(np.float32) / 65535.0
            a = np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)
            save_png(out / (name + "_coverage.png"), np.rint(a * 65535).astype(np.uint16))
    key_path = folder / "K00_master_key_art.png"
    if key_path.exists():
        (region,) = [r for r in block("look")["regions"] if r["id"] == "L06"]
        l, t, r, b = (3 * v for v in region["box"])
        key = image(key_path.stem)[t:b, l:r]
        report["L06_median"] = np.median(key / 257.0, axis=(0, 1)).round(2).tolist()
        report["L06_lift"] = float(luminance(key).mean() / luminance(idle[t:b, l:r]).mean())
        print("K00 L06", report["L06_median"], "linear lift", report["L06_lift"])
    save_json(out / "proof.json", report)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plates", type=Path, default=ROOT / "assets/raw_plates")
    parser.add_argument("--out-dir", type=Path, default=Path("/tmp/phase03_self_audit"))
    parser.add_argument("--coverage-dir", type=Path)
    args = parser.parse_args()
    prove(args.plates, args.out_dir, args.coverage_dir)
