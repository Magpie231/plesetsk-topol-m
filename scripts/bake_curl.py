#!/usr/bin/env python3
"""Bake tileable flow and erosion height from independent periodic potentials."""
import argparse
from pathlib import Path

import numpy as np

from baker_io import DRY, register, require, save_json, save_png, seam_metrics

SEED = 0x4355524C


def potential(size, rng):
    k = np.fft.fftfreq(size)*size
    radius = np.hypot(k[:, None], k)
    result = np.zeros_like(radius)
    for i in range(5):
        band = radius / (3 * 2**i)
        spectrum = np.fft.fft2(rng.standard_normal(radius.shape))
        field = np.fft.ifft2(spectrum * band**2 * np.exp(-band**2)).real
        result += field / field.std() * .44**i
    return result


def derivative(field, axis):
    return (np.roll(field, -1, axis) - np.roll(field, 1, axis)) * .5


def generate(size=256, seed=SEED):
    rng = np.random.default_rng(seed)
    stream, erosion = (potential(size, rng) for _ in range(2))
    vx, vy = derivative(stream, 0), -derivative(stream, 1)
    scale = np.hypot(vx, vy).max()
    height = (erosion-erosion.min()) / np.ptp(erosion)
    data = np.stack([.5 + .5*vx/scale, .5 + .5*vy/scale, height], axis=2)
    encoded = np.rint(data*65535).astype(np.uint16)

    # A torus has no preferred origin. Place both cuts on ordinary gradients
    # rather than a strong interior eddy. No edge painting or duplicate row.
    offsets = {}
    for key, channels in (("flow", slice(0, 2)), ("height", slice(2, 3))):
        origin = []
        for axis in (0, 1):
            a = np.moveaxis(encoded[..., channels].astype(float), axis, 0)
            diff = np.abs(a - np.roll(a, 1, 0))
            norm = diff.mean(axis=(0, 1)) + 3*diff.std(axis=(0, 1))
            origin.append(int((diff/norm).max(axis=(1, 2)).argmin()))
        offsets[key] = origin
        encoded[..., channels] = np.roll(encoded[..., channels], tuple(-i for i in origin), axis=(0, 1))
    flow = encoded[..., :2].astype(float)/32767.5 - 1
    divergence = float(abs(derivative(flow[..., 0], 1) + derivative(flow[..., 1], 0)).max())
    require(divergence < 1e-4, "curl divergence")
    return encoded, dict(seed=seed, octaves=5, origin=offsets, max_divergence=divergence,
                         seam=seam_metrics(encoded), wrap="repeat",
                         decode="screen XY = 2*RG - 1, +Y down; height = R in erosion map")


def bake(out, seed=SEED):
    data, meta = generate(seed=seed)
    save_png(out/"curl_flow.png", np.dstack([data[..., :2], np.zeros_like(data[..., 0])]))
    save_png(out/"curl_height.png", data[..., 2])
    save_json(out/"curl.json", meta)
    register(out, __file__, [(f"curl_{k}.png", f"curl_{k}", f"periodic-fbm:{seed}", True,
                              ["curl.json"]) for k in ("flow", "height")])
    print("PASS curl seam and divergence", meta["max_divergence"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", type=Path, default=DRY)
    parser.add_argument("--seed", type=int, default=SEED)
    args = parser.parse_args()
    bake(args.out_dir, args.seed)
