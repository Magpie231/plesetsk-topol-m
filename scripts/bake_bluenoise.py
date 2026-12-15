#!/usr/bin/env python3
"""Generate four independently seeded, periodic void-and-cluster rank maps."""
import argparse
from pathlib import Path

import numpy as np

from baker_io import DRY, register, require, save_json, save_png, seam_metrics

SEED = 0xB10E2026


def ranks(size, seed):
    """Ulichney void-and-cluster. Integer energies keep ties reproducible."""
    require(32 <= size <= 256 and size % 2 == 0, "expected an even size in [32,256]")
    n = size**2
    radius = 7
    offsets = np.arange(-radius, radius + 1)
    r2 = offsets[:, None]**2 + offsets**2
    kernel = np.rint(1_000_000 * np.exp(-r2 / (2 * 1.5**2))).astype(np.int32)
    # The occupancy bias exceeds the whole stencil. The global min must be a
    # void and the global max a cluster, without a second masked array.
    kernel[radius, radius] += int(kernel.sum()) + 1
    neighbors = (np.arange(size)[:, None] + offsets) % size
    energy = np.zeros((size, size), np.int32)

    def change(i, sign):
        y, x = divmod(i, size)
        energy[neighbors[y, :, None], neighbors[x]] += sign * kernel

    count = n // 10
    for i in np.random.default_rng(seed).choice(n, count, replace=False):
        change(i, 1)
    for _ in range(n):
        cluster = energy.argmax()
        change(cluster, -1)
        void = energy.argmin()
        # Keep the previous point at equal energy to avoid cycling.
        if energy.flat[void] == energy.flat[cluster]:
            change(cluster, 1)
            break
        change(void, 1)
    else:
        raise ValueError("prototype did not converge")

    prototype = energy.copy()
    result = np.full(n, -1, np.int32)
    for rank in range(count-1, -1, -1):
        index = energy.argmax()
        result[index] = rank
        change(index, -1)
    energy[:] = prototype
    # Above half coverage, the tightest cluster of holes is exactly the
    # minimum of the original density (the wrapped kernel sum is constant).
    for rank in range(count, n):
        index = energy.argmin()
        result[index] = rank
        change(index, 1)
    require(np.array_equal(np.sort(result), np.arange(n)), "invalid rank permutation")
    return result.reshape(size, size)


def spectrum(channel):
    n = len(channel)
    f = np.fft.fftfreq(n) * n
    ring = np.rint(np.hypot(f[:, None], f)).astype(int).ravel()
    power = abs(np.fft.fft2(channel-channel.mean()))**2
    radial = (np.bincount(ring, weights=power.ravel()) / np.bincount(ring))[:n//2]
    require(radial.mean() > 0, "empty spectrum")
    radial /= radial.mean()
    ratio = radial[1:n//8].mean() / radial[n//3:].mean()
    require(ratio < .1, f"insufficient low-frequency suppression: {ratio}")
    return {"low_high_ratio": float(ratio), "radial_power": radial.tolist()}


def generate(size=256, seed=SEED):
    streams = np.random.SeedSequence(seed).spawn(4)
    return np.stack([(ranks(size, s)*256 // size**2).astype(np.uint8)
                     for s in streams], axis=-1)


def bake(out, seed=SEED):
    data = generate(seed=seed)
    stats = [spectrum(ch) for ch in data.transpose(2, 0, 1)]
    cross = np.corrcoef(data.reshape(-1, 4).T)
    require(np.max(abs(cross-np.eye(4))) < .04, "correlated channels")
    doc = dict(seed=seed, filter="nearest", mipmaps=False, wrap="repeat", channels=stats,
               correlation=cross.tolist(), seam=seam_metrics(data))
    save_png(out/"bluenoise_256.png", data)
    save_json(out/"bluenoise_256.json", doc)
    # A standalone, dependency-free plot for the Phase 4 report.
    top = max(max(s["radial_power"]) for s in stats)
    lines = ['<svg xmlns="http://www.w3.org/2000/svg" width="720" height="306">',
             '<rect width="720" height="306" fill="#101820"/>',
             '<g fill="#eef2f6" font-family="sans-serif" font-size="15">',
             '<text x="24" y="25">Radial power / mean · RGBA</text>',
             '<text x="24" y="288">0</text><text x="570" y="288">127 cycles / tile</text>',
             f'<text x="8" y="55">{top:.1f}</text></g>']
    for s, colour in zip(stats, ("#ff7878", "#69dba7", "#76acff", "#fff2b3")):
        points = " ".join(f"{40+i*5.1:.1f},{264-v*215/top:.2f}"
                          for i, v in enumerate(s["radial_power"]))
        lines.append(f'<polyline points="{points}" fill="none" stroke="{colour}" stroke-width="1.6"/>')
    (out/"bluenoise_power.svg").write_text("\n".join(lines+["</svg>"]))
    register(out, __file__, [("bluenoise_256.png", "blue_noise", f"void-cluster:{seed}",
                             True, ["bluenoise_256.json", "bluenoise_power.svg"])])
    print("PASS blue noise low/high power", [round(s["low_high_ratio"], 6) for s in stats])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", type=Path, default=DRY)
    parser.add_argument("--seed", type=int, default=SEED)
    args = parser.parse_args()
    bake(args.out_dir, args.seed)
