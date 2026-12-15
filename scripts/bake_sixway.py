#!/usr/bin/env python3
"""Bake view-integrated directional transmittance and thermal age from a moving volume."""

import argparse
import json
from pathlib import Path

import cv2
import numpy as np
from baker_io import (
    DRY,
    ROOT,
    read_png,
    register,
    require,
    save_json,
    save_png,
    seam_metrics,
    sha,
)
from scipy.ndimage import gaussian_filter, map_coordinates

GRID = (4, 6)
SEED = 0x504C4553
STUDY = ROOT / "assets/motion_studies"
NAMES = ("RLT", "BBF", "emissive", "density")


def envelope(path, count):
    """Measure normalised screen-space moments, never copy pixels to the atlas."""
    (entry,) = [
        e for e in json.loads((STUDY / "MANIFEST.json").read_text())["assets"] if e["id"] == "M01"
    ]
    require(sha(path) == entry["sha256"], "M01 digest mismatch")
    stream = cv2.VideoCapture(str(path))
    frames = np.rint(np.linspace(0, entry["num_frames"] - 1, count)).astype(int)
    y, x = np.mgrid[:108, :192] / np.array([108, 192])[:, None, None]
    samples = []
    try:
        for i in range(entry["num_frames"]):
            require(stream.grab(), "short M01")
            if i not in frames:
                continue
            ok, frame = stream.retrieve()
            require(ok, "undecodable study")
            rgb = cv2.resize(frame, (192, 108), interpolation=cv2.INTER_AREA)[:, :, ::-1] / 255.0
            red = rgb[:, :, 0]
            weight = np.clip((red - 0.035) * 5, 0, 1)
            mass = weight.sum()
            w = weight / max(mass, 1.0e-6)
            cy, cx = (float((c * w).sum()) if mass else 0.5 for c in (y, x))
            radius = np.sqrt((((y - cy) ** 2 + ((x - cx) * 16 / 9) ** 2) * w).sum())
            samples.append(
                {
                    "frame": i,
                    "cy": cy,
                    "cx": cx,
                    "radius": float(radius),
                    "area": float(weight.mean()),
                    "heat": float((red**2 * w).sum()),
                }
            )
    finally:
        stream.release()
    require(max(s["area"] for s in samples) > 0, "empty study")
    return entry, samples


def illuminate(tau):
    """Camera is at z=0. Integrate each incoming beam against visible scattering weight."""

    def ray(axis, reverse):
        d = np.flip(tau, axis) if reverse else tau
        depth = np.cumsum(d, axis=axis) - 0.5 * d
        return np.exp(-np.flip(depth, axis)) if reverse else np.exp(-depth)

    front = ray(0, False)
    visible = tau * front
    # Fade incident light in near-vacuum voxels instead of amplifying roundoff.
    weight = visible / np.maximum(visible.sum(0), 1.0 / 255)

    def response(axis, positive):
        step = tau.shape[0] / tau.shape[axis]
        return (weight * ray(axis, positive) ** step).sum(0)

    r, l, t, b = [
        response(axis, side) for axis, side in ((2, True), (2, False), (1, False), (1, True))
    ]
    back = (weight * ray(0, True)).sum(0)
    near = (weight * front).sum(0)
    return np.stack([r, l, t], 2), np.stack([b, back, near], 2), 1 - np.exp(-tau.sum(0))


def cells(flow, height, samples, seed=SEED, depth=32):
    n = height.shape[0]
    rng = np.random.default_rng(seed)
    volume = np.zeros((depth, n, n), np.float32)
    for i in range(5):
        sigma = n / 9 / 2**i
        layer = gaussian_filter(
            rng.standard_normal(volume.shape, dtype=np.float32),
            (max(0.45, sigma * depth / n), sigma, sigma),
            mode="wrap",
        )
        volume += layer / layer.std() * 0.57**i
    z, y, x = np.indices(volume.shape, dtype=np.float32)
    z = (z + 0.5) / depth - 0.5
    y = (y + 0.5) / n - 0.5
    x = (x + 0.5) / n - 0.5
    # A periodic support window joins opposite sides smoothly. The volume
    # rolls through that window on a torus rather than sliding a flat sprite.
    window = (np.cos(np.pi * x[0]) * np.cos(np.pi * y[0])) ** 3
    peak = {k: max(max(s[k] for s in samples), 1e-6) for k in ("radius", "heat", "area")}
    for i, s in enumerate(samples):
        t = i / max(1, len(samples) - 1)
        dx = 0.36 * (s["cx"] - 0.5)
        dy = 0.42 * (s["cy"] - 0.5)
        radius = 0.13 + 0.29 * s["radius"] / peak["radius"]
        hot = s["heat"] / peak["heat"]
        size = s["area"] / peak["area"]
        u = x - dx
        v = y - dy
        roll = 0.4 * t + 0.075 * np.sin(7 * z + 3 * t)
        # UV curl advection varies through depth. A second orthogonal shear
        # rotates the folds as the billow rises.
        coords = [
            depth * (z + 0.13 * t + 0.06 * np.sin(11 * u + 5 * t)),
            n * (v + 0.32 * t + roll * flow[..., 1] + 0.08 * z),
            n * (u + roll * flow[..., 0] + 0.06 * np.cos(9 * v + 3 * t)),
        ]
        cloud = map_coordinates(volume, coords, order=1, mode="grid-wrap")
        radial = (u * u + v * v + z * z) / radius**2
        density = np.clip(0.77 + 0.35 * cloud - 0.65 * radial - 0.5 * (height - 0.5), 0, 1)
        tau = density * window * (13 * np.sqrt(size) / depth)
        rlt, bbf, alpha = illuminate(tau)
        # Deeper folds retain heat. Temperature is a coordinate for thermal_lut.
        inner = (density * np.exp(-1.7 * radial)).max(0)
        age = 1 - np.clip((0.15 + 0.85 * hot) * inner * alpha, 0, 1)
        yield rlt, bbf, age, alpha


def bake(out, study):
    entry, samples = envelope(study, int(np.prod(GRID)))
    flow = read_png(out / "curl_flow.png")[..., :2].astype(np.float32) / 32767.5 - 1
    height = read_png(out / "curl_height.png").astype(np.float32) / 65535.0
    require(flow.shape[:2] == height.shape == (256, 256), "curl input mismatch")
    atlases = {}
    for i, frame in enumerate(cells(flow, height, samples)):
        y, x = divmod(i, GRID[1])
        for name, cell in zip(NAMES, frame, strict=True):
            encoded = np.rint(np.clip(cell, 0, 1) * 65535).astype(np.uint16)
            seam_metrics(encoded)
            if i == 0:
                atlases[name] = np.empty((256 * GRID[0], 256 * GRID[1]) + cell.shape[2:], np.uint16)
            atlases[name][y * 256 : (y + 1) * 256, x * 256 : (x + 1) * 256] = encoded
    meta = {
        "seed": SEED,
        "grid": GRID,
        "depth_samples": 32,
        "study_sha256": entry["sha256"],
        "samples": samples,
        "fps": entry["fps"],
        "sampling": "row-major, bilinear within cell, clamp time",
        "inputs": {p: sha(out / p) for p in ("curl_flow.png", "curl_height.png")},
        "RLT": ["right", "left", "top"],
        "BBF": ["bottom", "back", "front"],
        "emissive": "thermal_lut u, 0 hot, 1 cold",
        "density": "alpha",
    }
    save_json(out / "sixway.json", meta)
    records = []
    for name, img in atlases.items():
        filename = f"sixway_{name}.png"
        save_png(out / filename, img)
        records.append((filename, "sixway_" + name, "M01", True, ["sixway.json"]))
    register(out, __file__, records, metadata={f"sixway_{k}.png": {"grid": GRID} for k in NAMES})
    print("PASS six-way bake", len(samples), "frames, 4 atlases")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out-dir", type=Path, default=DRY)
    p.add_argument("--study", type=Path, default=STUDY / "M01_smoke_folds.mp4")
    args = p.parse_args()
    bake(args.out_dir, args.study)
