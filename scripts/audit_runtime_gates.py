#!/usr/bin/env python3
"""Offline runtime evidence checks. See scripts/runtime_gates.md for capture conventions."""

import argparse
import csv
import json
import math
import re
import subprocess
import sys
from decimal import Decimal, InvalidOperation
from pathlib import Path

import audit_audio_mix as mixer
import cv2
import numpy as np
import OpenEXR
import phase01_look as look
from baker_io import LUMA, read_png, require, save_json, save_png, sha
from PIL import Image
from scipy.signal import correlate
from verify_assets import decode, display

MASKS = {"vignette", "sky", "smoke_dissipation", "spill_falloff"}
MAX_GAP_US = 12500
TICK = mixer.PER_TICK
RATE = mixer.RATE


def named(items, allowed=None):
    result = {}
    for item in items:
        name, sep, path = item.partition("=")
        require(
            sep and name and path and name not in result, f"expected unique NAME=PATH, got {item}"
        )
        require(allowed is None or name in allowed, f"unknown name {name}")
        result[name] = Path(path)
    return result


def png(path):
    with path.open("rb") as f:
        require(f.read(8) == b"\x89PNG\r\n\x1a\n", f"expected PNG {path}")
    return read_png(path)


def mask(path, shape):
    data = png(path)
    require(data.shape == shape and data.any(), f"empty or mismatched grayscale mask {path}")
    return data != 0


def output_codes(image, bits, packing):
    if bits == 8:
        require(image.dtype == np.uint8, "8-bit capture required")
        return image
    require(bits == 10 and image.dtype == np.uint16, "10-bit codes require a 16-bit PNG")
    if packing == "lsb":
        require(image.max() <= 1023, "invalid right-aligned codes")
        return image
    if packing == "msb":
        require(not np.any(image & 63), "invalid left-aligned codes")
        return image >> 6
    require(packing == "scaled", "specify 10-bit packing")
    return np.rint(image * (1023.0 / 65535)).astype(np.uint16)


def banding(codes, region, maximum):
    """Each fully masked 9x9 window counts once. Compare the full code tuple."""
    require(codes.shape[:2] == region.shape, "banding shape mismatch")
    kernel = np.ones((9, 9), np.uint8)
    valid = cv2.erode(
        region.astype(np.uint8), kernel, borderType=cv2.BORDER_CONSTANT, borderValue=0
    ).astype(bool)
    uniform = cv2.erode(codes, kernel) == cv2.dilate(codes, kernel)
    if codes.ndim == 3:
        uniform = uniform.all(2)
        clipped = (codes == 0).all(2) | (codes == maximum).all(2)
    else:
        clipped = (codes == 0) | (codes == maximum)
    valid &= ~(uniform & clipped)
    total = int(valid.sum())
    require(total > 0, "no eligible 9x9 windows")
    flat = int((valid & uniform).sum())
    return {
        "eligible": total,
        "constant": flat,
        "ratio": flat / total,
        "passed": flat * 200 < total,
    }


def check_g3(args):
    paths = named(args.mask, MASKS)
    require(paths, "supply at least one named gradient mask")
    image = png(args.capture)
    if image.ndim == 3:
        image = image[:, :, :3]
    codes = output_codes(image, args.bits, args.packing)
    maximum = (1 << args.bits) - 1
    results = {}
    for name, path in paths.items():
        region = mask(path, codes.shape[:2])
        x, y, w, h = cv2.boundingRect(region.astype(np.uint8))
        crop = codes[y : y + h, x : x + w].astype(np.float32) / maximum
        boosted = display(8 * decode(crop))
        output = args.out_dir / f"{name}_plus3ev.png"
        save_png(output, np.rint(boosted * 65535).astype(np.uint16))
        results[name] = dict(**banding(codes, region, maximum), crop=output.name, xywh=[x, y, w, h])
    return results


def linear_image(path):
    if path.suffix.lower() == ".exr":
        with OpenEXR.File(str(path), separate_channels=True) as f:
            channels = f.channels()
            a = np.stack([channels[k].pixels for k in "RGB"], axis=2)
    else:
        require(path.suffix.lower() == ".npy", "expected a linear RGB(A) EXR or FP16/FP32 NPY")
        a = np.load(path, allow_pickle=False)
    require(
        a.dtype in (np.float16, np.float32) and a.ndim == 3 and a.shape[2] in (3, 4),
        f"expected float RGB(A) in {path}",
    )
    a = a[:, :, :3].astype(np.float32, copy=False)
    require(a.size > 0 and np.isfinite(a).all(), f"empty or non-finite frame {path}")
    return a


def luminance(image):
    return image @ LUMA.astype(np.float32)


def bloom(before, after, regions):
    require(before.shape == after.shape, "bloom resolution mismatch")
    require(set(regions) == {"core", "puddle"}, "both HDR masks required")
    require(not (regions["core"] & regions["puddle"]).any(), "HDR peak masks overlap")
    total = float(luminance(before).sum(dtype=np.float64))
    require(total > 0, "no source luminance")
    ratio = float(luminance(after).sum(dtype=np.float64)) / total
    result = {"energy": {"ratio": ratio, "passed": 0.98 <= ratio <= 1.02}}
    for name, region in regions.items():
        require(region.shape == before.shape[:2] and region.any(), f"empty or unregistered {name}")
        peak = float(before[region].max())
        result[name] = {"peak": peak, "post_peak": float(after[region].max()), "passed": peak > 1}
    return result


def contrast(clear, fog):
    """Least-squares contrast gain along the original, signed Sobel edge field."""
    require(clear.shape == fog.shape and min(clear.shape[:2]) >= 3, "fog crop mismatch")
    a, b = map(luminance, (clear, fog))
    numerator = denominator = 0.0
    for axis in ((1, 0), (0, 1)):
        base = cv2.Sobel(a, cv2.CV_64F, *axis)
        test = cv2.Sobel(b, cv2.CV_64F, *axis)
        numerator += float(np.sum(base * test))
        denominator += float(np.sum(base * base))
    require(denominator > 0, "fog-off crop has no measurable edge")
    return numerator / denominator


def fog_image(path):
    if path.suffix.lower() == ".png":
        a = png(path)
        require(a.ndim == 3, "RGB fog crops required")
        return decode(a[:, :, :3].astype(np.float32) / np.iinfo(a.dtype).max)
    return linear_image(path)


def check_g7(args):
    off = named(args.fog_off, {"mast", "treeline"})
    on = named(args.fog_on, {"mast", "treeline"})
    require(
        off.keys() == on.keys() == {"mast", "treeline"}, "paired mast and treeline crops required"
    )
    before = linear_image(args.before)
    masks = {
        k: mask(path, before.shape[:2]) for k, path in named(args.mask, {"core", "puddle"}).items()
    }
    results = bloom(before, linear_image(args.after), masks)
    for name in off:
        gain = contrast(fog_image(off[name]), fog_image(on[name]))
        results[name] = {"retention": gain, "passed": gain >= 0.85}
    return results


def csv_rows(path, header):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = csv.reader(stream, strict=True)
        require(next(rows, None) == header, f"{path} must have columns {header}")
        for line, row in enumerate(rows, 2):
            require(len(row) == len(header), f"{path}:{line} malformed record")
            yield row


def frame_times(path):
    """qa_cast.py writes seconds since the first frame, with six decimal places."""
    times = []
    for index, value in csv_rows(path, ["frame", "seconds"]):
        require(int(index) == len(times), "skipped or repeated frame number")
        us = Decimal(value) * 1000000
        require(us.is_finite() and us == int(us), "invalid microsecond timestamp")
        require(us > times[-1] if times else us == 0, "timestamps must increase from zero")
        times.append(int(us))
    require(len(times) >= 3, "short frame sidecar")
    return np.array(times, dtype=np.int64)


def cadence(times):
    gaps = np.diff(times)
    late = np.flatnonzero(gaps > MAX_GAP_US) + 1
    return {
        "frames": len(times),
        "median_ms": float(np.median(gaps) / 1000),
        "max_ms": int(gaps.max()) / 1000,
        "late_frames": late.tolist(),
        "passed": not len(late),
    }


def qsg_check(path, window, times):
    """Qt deltas describe frame pacing. Render duration alone is not a frame interval."""
    deltas = []
    stamps = []
    durations = []
    surfaces = set()
    for line in path.read_text().splitlines():
        target = re.search(r"\[window (0x[0-9a-f]+)\]", line, re.IGNORECASE)
        if window and (not target or target[1] != window):
            continue
        delta = re.search(
            r"\b(?:perWindowFrameDelta|frameDelta)\s*=\s*(-?[\d.]+)", line, re.IGNORECASE
        )
        render = re.search(r"frame rendered.*? in ([\d.]+)\s*ms", line, re.IGNORECASE)
        if not (delta or render):
            continue
        if target:
            surfaces.add(target[1])
        if delta:
            value = float(delta[1])
            if value > 0:
                deltas.append(value)
        if render:
            durations.append(float(render[1]))
            stamp = re.search(r"\b(\d\d):(\d\d):(\d\d)[.,](\d{3,6})\b", line)
            if stamp:
                h, m, s, frac = stamp.groups()
                stamps.append((int(h) * 3600 + int(m) * 60 + int(s) + float("0." + frac)) * 1000)
    require(len(surfaces) <= 1, "select one surface with --qsg-window")
    require(deltas or durations, "no QSG timing records for selected surface")
    if not deltas and len(stamps) == len(durations) and len(stamps) >= 2:
        deltas = np.diff(stamps).round(6).tolist()
        require(min(deltas) > 0, "non-monotonic QSG timestamps")
    values = deltas or durations
    require(np.isfinite(values).all(), "invalid QSG timing")
    late = [i + 1 for i, v in enumerate(values) if v > 12.5]
    matches = []
    if deltas:
        elapsed = np.cumsum(deltas)
        capture_late = times[1:][np.diff(times) > MAX_GAP_US] / 1000
        matches = [int(i) for i in late if np.any(abs(capture_late - elapsed[i - 1]) <= 1000 / 120)]
    return {
        "mode": "frame intervals" if deltas else "render durations only",
        "samples": len(values),
        "max_ms": max(values),
        "over_12_5ms": late,
        "late_intervals_near_capture_gap": matches,
        "interval_crosscheck": bool(deltas),
        "passed": not late,
    }


def visual_marks(path, times):
    marks = {}
    for key, index in csv_rows(path, ["cue", "frame"]):
        require(
            key in mixer.CUES and key not in marks and 0 <= int(index) < len(times),
            "invalid cue frame",
        )
        marks[key] = int(times[int(index)])
    require(set(marks) == set(mixer.CUES), "supply all six observed cue frames")
    require(
        all(marks[a] < marks[b] for a, b in zip(mixer.CUES, mixer.CUES[1:])),
        "unordered observations",
    )
    return marks


def read_capture(path):
    """Use only decoded audio. Do not use the muxer's video timestamps."""
    probe = subprocess.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-select_streams",
            "a:0",
            "-show_entries",
            "stream=sample_rate,channels",
            "-of",
            "json",
            str(path),
        ]
    )
    (info,) = json.loads(probe)["streams"]
    require(
        int(info["sample_rate"]) == RATE and info["channels"] in (1, 2),
        "expected 48 kHz mono/stereo",
    )
    raw = subprocess.check_output(
        [
            "ffmpeg",
            "-nostdin",
            "-v",
            "error",
            "-xerror",
            "-i",
            str(path),
            "-map",
            "0:a:0",
            "-f",
            "f32le",
            "-",
        ]
    )
    data = np.frombuffer(raw, "<f4").reshape(-1, info["channels"]).mean(1, dtype=float)
    require(data.size and np.isfinite(data).all(), "invalid capture audio")
    return data


def locate(audio, template, expected):
    """Local normalized matched filter. Recover sample zero even for a slow fade."""
    n = len(template)
    start = max(0, round(expected) - RATE // 4)
    end = min(len(audio), round(expected) + n + RATE // 4)
    require(end - start >= n, "capture does not cover template")
    a = audio[start:end]
    b = template - template.mean()
    cross = correlate(a, b, mode="valid", method="fft")

    def sums(v):
        s = np.cumsum(np.r_[0.0, v], dtype=float)
        return s[n:] - s[:-n]

    power = np.maximum(0, sums(a * a) - sums(a) ** 2 / n)
    denom = np.sqrt(power * np.dot(b, b))
    scores = np.divide(cross, denom, out=np.zeros_like(cross), where=denom > 1.0e-10)
    peak = int(np.argmax(np.abs(scores)))
    return start + peak, float(np.clip(scores[peak], -1, 1)), float(cross[peak] / np.dot(b, b))


def alignment(samples, marks, audio_start_ms, correction_ms):
    trial, cues, stems, _ = mixer.inputs()
    offset = (audio_start_ms + correction_ms) * RATE / 1000
    require(math.isfinite(offset), "non-finite clock offset")
    signal = samples.copy()
    measured = {}
    for key, _, marker, data in mixer.placements(trial, cues, stems):
        # Remove already matched stems from overlaps, especially C09 under C10.
        # The first 0.75 s usually precedes the next event. C00 has 0.18 s.
        length = min(len(data), int(RATE * (0.18 if key == "C00" else 0.75)))
        mono = data.mean(1)
        # Compare on the PCM clock, so a rounded microsecond timestamp
        # cannot move an exact 400-frame offset outside the boundary.
        visual = round(marks[key] * RATE / 1.0e6)
        start, score, gain = locate(signal, mono[:length], visual - marker - offset)
        onset = start + marker
        error = onset + offset - visual
        confident = abs(score) >= 0.5
        if confident:
            count = min(len(mono), len(signal) - start)
            signal[start : start + count] -= gain * mono[:count]
        measured[key] = {
            "sample": onset,
            "correlation": score,
            "visual_us": marks[key],
            "error_ms": error * 1000 / RATE,
            "passed": bool(confident and abs(error) <= TICK + 1e-8),
        }
    return measured


def compare_colours(paths, refs, transfer):
    results = {}
    old = look.qa.FRAMES
    look.qa.FRAMES = refs
    look.reference_image.cache_clear()
    try:
        for key, path in paths.items():
            frame = int(key)
            with Image.open(path) as capture:
                require(
                    capture.format == "PNG"
                    and capture.mode == "RGB"
                    and capture.size in ((1280, 720), (3840, 2160)),
                    "expected flattened SDR RGB PNG at 720p or 2160p",
                )
                image = np.array(capture)
            scale = image.shape[1] // 1280
            regions = list(look.grading_regions(frame))
            require(regions, f"no grading regions at reference frame {frame}")
            for row, patch, valid in regions:
                x, y, right, bottom = (v * scale for v in row["box"])
                delta = look.compare(patch, valid, image[y:bottom, x:right], transfer)
                require(row["id"] not in results, "repeated reference region")
                results[row["id"]] = {"frame": frame, "delta_e00": delta, "passed": delta <= 6}
    finally:
        look.qa.FRAMES = old
        look.reference_image.cache_clear()
    return results


def check_phase10(args):
    times = frame_times(args.frames_csv)
    result = {"sidecar": cadence(times)}
    if args.qsg_log:
        result["qsg"] = qsg_check(args.qsg_log, args.qsg_window, times)
    if args.audio:
        marks = visual_marks(args.visual_cues, times)
        audio = alignment(
            read_capture(args.audio), marks, args.audio_start_ms, args.av_correction_ms
        )
        result.update(audio)
        if args.loopback:
            acoustic = alignment(
                read_capture(args.loopback),
                marks,
                args.loopback_start_ms,
                args.loopback_correction_ms,
            )
            for key, row in acoustic.items():
                difference = abs(row["error_ms"] - audio[key]["error_ms"])
                row["agreement_ms"] = difference
                row["passed"] &= difference <= 1000 / 120 + 1e-9
                result["loopback_" + key] = row
    if args.colour:
        result.update(compare_colours(named(args.colour), args.refs, args.transfer))
    return result


def evidence(args):
    files = [
        path
        for k, path in vars(args).items()
        if isinstance(path, Path) and k not in {"refs", "out_dir"}
    ]
    for group in (args.mask, args.fog_off, args.fog_on, args.colour):
        files.extend(named(group).values())
    for reference in named(args.colour):
        files.append(args.refs / f"{int(reference):05d}.png")
    return {str(p): sha(p) for p in files}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check-g3", action="store_true")
    mode.add_argument("--check-g7", action="store_true")
    mode.add_argument("--check-phase10", action="store_true")
    parser.add_argument("--out-dir", type=Path, required=True)
    parser.add_argument("--mask", action="append", default=[], metavar="NAME=PNG")
    parser.add_argument("--capture", type=Path)
    parser.add_argument("--bits", type=int, choices=(8, 10), default=8)
    parser.add_argument("--packing", choices=("lsb", "msb", "scaled"), default="lsb")
    for name in ("before", "after", "frames-csv", "qsg-log", "audio", "visual-cues", "loopback"):
        parser.add_argument("--" + name, type=Path)
    for name in ("fog-off", "fog-on", "colour"):
        parser.add_argument("--" + name, action="append", default=[], metavar="NAME=FILE")
    for name in (
        "audio-start-ms",
        "av-correction-ms",
        "loopback-start-ms",
        "loopback-correction-ms",
    ):
        parser.add_argument("--" + name, type=float)
    parser.add_argument("--qsg-window")
    parser.add_argument("--refs", type=Path, default=look.qa.FRAMES)
    parser.add_argument("--transfer", choices=("srgb", "bt1886"), default="srgb")
    args = parser.parse_args(argv)
    if args.check_g3:
        name, run = "g3", check_g3
        if not args.capture:
            parser.error("G.3 requires --capture")
    elif args.check_g7:
        name, run = "g7", check_g7
        if not args.before or not args.after:
            parser.error("G.7 requires --before and --after")
    else:
        name, run = "phase10", check_phase10
        if args.capture:
            parser.error("use --colour REF=PNG for Phase 10 stills and --audio for recorded media")
        if not args.frames_csv:
            parser.error("Phase 10 requires --frames-csv")
        if args.qsg_window and not args.qsg_log:
            parser.error("--qsg-window needs --qsg-log")
        for group in [
            (args.audio, args.visual_cues, args.audio_start_ms, args.av_correction_ms),
            (args.loopback, args.loopback_start_ms, args.loopback_correction_ms),
        ]:
            if any(v is not None for v in group) and (None in group or not args.audio):
                parser.error(
                    "supply visual cue frames, audio, start offsets and signed corrections together"
                )
    try:
        results = run(args)
        failed = [k for k, v in results.items() if not v["passed"]]
        report = {"check": name, "results": results, "failed": failed, "passed": not failed}
        report["input_sha256"] = evidence(args)
        if args.check_phase10:
            if args.audio:
                report["audio_start_ms"] = args.audio_start_ms
                report["av_correction_ms"] = args.av_correction_ms
            if args.loopback:
                report["loopback_start_ms"] = args.loopback_start_ms
                report["loopback_correction_ms"] = args.loopback_correction_ms
            report["omitted"] = [
                label
                for label, value in (
                    ("QSG", args.qsg_log),
                    ("A/V", args.audio),
                    ("loopback", args.loopback),
                    ("colour", args.colour),
                )
                if not value
            ]
    except (
        OSError,
        ValueError,
        KeyError,
        RuntimeError,
        InvalidOperation,
        OverflowError,
        csv.Error,
        subprocess.CalledProcessError,
        cv2.error,
    ) as error:
        report = {"check": name, "passed": False, "error": str(error)}
    save_json(args.out_dir / (name + ".json"), report)
    print(json.dumps(report, indent=2, allow_nan=False))
    print("PASS" if report["passed"] else "FAIL", name, "requested checks")
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
