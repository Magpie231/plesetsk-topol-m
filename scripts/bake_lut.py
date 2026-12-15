#!/usr/bin/env python3
"""Fit display-decoded reference colours and archive a half-float HDR thermal LUT.

Relative bolometric blackbody exitance is proportional to T**4. The first
Hermite tangent on the measured log-Y curve equals the hot-side derivative
4 T'/T. Temperature labels are a rendering convention, not thermometry.
"""
import argparse
from pathlib import Path
import warnings

import numpy as np
import OpenEXR
from scipy.interpolate import CubicHermiteSpline, PchipInterpolator

from baker_io import LUMA, DRY, read_png, register, require, save_json, save_png, sha
from verify_phase01 import FRAMES, block, polygon_mask

N = 1024
JOIN = 0.35
HOT, KNEE, COOL = 4400., 2450., 800.


def unclipped(pixels):
    require(pixels.dtype == np.uint16, "expected RGB48 source")
    keep = ((pixels.astype(np.uint32) + 128) // 257 < 250).all(axis=1)
    return (pixels[keep].astype(float) / 65535.) ** 2.4


def collect(frames):
    doc = block("samples")
    require(doc["locked"] is True and doc["version"] == 1, "unlocked sample register")
    rows = {r["id"]: r for r in doc["samples"]}
    records, fit = [], {}
    for i in range(1, 7):
        row = rows[f"R{i:02d}"]
        path = frames / f"{row['frame']:05d}.png"
        rgb = read_png(path)
        require(rgb.shape == (720, 1280, 3), f"wrong reference frame size: {path}")
        selected = rgb[polygon_mask(row)]
        valid = unclipped(selected)
        clipped = len(selected)-len(valid)
        require(round(100*clipped / len(selected), 6) == row["clipped_pct"],
                f"clipping mismatch for {row['id']}")
        if row["use"] in ("lut_mid", "lut_smoke"):
            require(not clipped, f"clipped fit region {row['id']}")
            fit[row["id"]] = valid
        records.append(dict(id=row["id"], frame=row["frame"], shot=row["shot"], ts=row["ts"],
                            use=row["use"], sha256=sha(path), clipped=clipped, total=len(selected),
                            used_for_fit=row["id"] in fit))
    require(set(fit) == {"R02", "R04", "R05"}, "unexpected LUT roles")
    return records, fit


def core_chroma():
    # Planck spectrum integrated against the 1931 CMFs. No hardcoded RGB ramp.
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore", message='"Matplotlib" related.*')
        import colour
    xyz = colour.sd_to_XYZ(colour.sd_blackbody(HOT), method="Integration")
    linear = colour.XYZ_to_sRGB(xyz / xyz[1], apply_cctf_encoding=False)
    return linear / (linear @ LUMA)


class ThermalCurve:
    def __init__(self, fit):
        mid = np.concatenate([fit["R02"], fit["R04"]])
        bands = sorted([fit[name].mean(0) for name in ("R02", "R04")],
                       key=lambda x: x @ LUMA, reverse=True)
        rgb = np.stack([mid[np.argmax(mid @ LUMA)], *bands, fit["R05"].mean(0)])
        y = rgb @ LUMA
        require(np.all(np.diff(y) < 0) and y.min() > 0, "invalid luminance ordering")
        # Limit both endpoint derivatives to twice the first secant.
        # Moving its far knot keeps the physical hot-side derivative exact
        # even when the brightest sample is close to the first band mean.
        slope = 4*(KNEE-HOT) / (JOIN*KNEE)
        log_y = np.log(y)
        width = min(.15, 2*(log_y[1]-log_y[0])/slope)
        self.knots = np.array([JOIN, JOIN+width, .67, 1.])
        self.y0 = y[0]
        self.hot_chroma = core_chroma()
        self.chroma = rgb/y[:, None]
        self.chroma_fit = PchipInterpolator(self.knots, self.chroma, axis=0)
        slopes = PchipInterpolator(self.knots, log_y).derivative()(self.knots)
        slopes[0] = slope
        slopes[1] = max(slopes[1], 2*(log_y[1]-log_y[0])/width)
        self.log_fit = CubicHermiteSpline(self.knots, log_y, slopes)

    @staticmethod
    def temperature(u):
        return np.interp(u, [0, JOIN, 1], [HOT, KNEE, COOL])

    def evaluate(self, u):
        u = np.asarray(u, dtype=float)
        require(np.all((0 <= u) & (u <= 1)), "u outside LUT")
        measured = np.maximum(u, JOIN)
        y = np.where(u < JOIN, self.y0*(self.temperature(u)/KNEE)**4,
                     np.exp(self.log_fit(measured)))
        t = np.clip(1-u/JOIN, 0, 1)
        w = (t*t*(3-2*t))[..., None]
        chroma = self.chroma_fit(measured)*(1-w) + self.hot_chroma*w
        return chroma * (y/(chroma @ LUMA))[..., None]


def bake(out, frames=FRAMES):
    records, fit = collect(frames)
    curve = ThermalCurve(fit)
    u = np.linspace(0, 1, N)
    rgb = curve.evaluate(u)
    peak = float(rgb.max())
    require(peak > 1 and rgb.min() >= 0 and np.all(np.diff(rgb @ LUMA) < 0),
            "invalid HDR curve")
    save_png(out/"thermal_lut.png", np.rint(rgb[None]*65535/peak).astype(np.uint16))
    planes = {c: np.ascontiguousarray(rgb[None, :, i], dtype=np.float16)
              for i, c in enumerate("RGB")}
    OpenEXR.File({"compression": OpenEXR.ZIP_COMPRESSION}, planes).write(str(out/"thermal_lut.exr"))
    save_json(out/"thermal_lut.json", dict(
        peak_linear=peak, samples=N, transfer="linear", sources=records,
        source_frames=sorted({r["frame"] for r in records}), gamma=2.4, clip_code=250,
        join_u=JOIN, join_y=float(curve.y0), knots=curve.knots.tolist(),
        method="T^4 relative exitance, Hermite log-Y, PCHIP chroma, Planck hot endpoint",
        temperature_basis="art-directed rendering labels",
        kelvin_to_u=np.stack([curve.temperature(u), u], axis=1).tolist()))
    register(out, __file__, [("thermal_lut.png", "thermal_lut", "TIMELINE_CUES.md §5 R01–R06",
                             False, ["thermal_lut.json", "thermal_lut.exr"])])
    print(f"PASS thermal LUT: {N} samples, peak_linear={peak:.6f}")
    for record in records:
        print(record["id"], "clipped", record["clipped"], "/", record["total"],
              "fit" if record["used_for_fit"] else "excluded")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", type=Path, default=DRY)
    parser.add_argument("--frames", type=Path, default=FRAMES)
    args = parser.parse_args()
    bake(args.out_dir, args.frames)
