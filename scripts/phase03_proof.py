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


def prove(folder, out):
    def image(stem):
        pixels = read_png(folder / (stem + ".png"))
        require(pixels.dtype == np.uint16 and pixels.shape == (2160, 3840, 3), stem)
        return pixels

    out.mkdir(exist_ok=True, parents=True)
    stats = {}
    for name in sorted(PAIRS):
        a = silhouette(image(name))
        b = silhouette(image(name + "_white"), True)
        diff = int(np.count_nonzero(a != b))
        require(diff == 0, f"{name} has {diff} unequal mask pixels")
        stats[name] = diff
    print("Unequal silhouette pixels", stats)
    sky = image("P00_sky")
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
        "mask_differences": stats,
        "scene_delta_xywh": bounds,
        "changed_outside_cover": outside,
    }
    key_path = folder / "K00_master_key_art.png"
    if key_path.exists():
        from verify_phase01 import block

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
    args = parser.parse_args()
    prove(args.plates, args.out_dir)
