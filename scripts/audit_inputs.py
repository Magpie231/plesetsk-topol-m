"""File-level Phase 2 audio and Phase 3 matte checks for verify_assets."""
import json
import re
import subprocess

import cv2
import numpy as np

from baker_io import read_png, require, sha


def measure(path):
    probe = subprocess.check_output([
        "ffprobe", "-v", "error", "-show_streams", "-of", "json", str(path)])
    stream, = json.loads(probe)["streams"]
    codec = stream["codec_name"]
    depth = int(stream.get("bits_per_raw_sample") or stream["bits_per_sample"])
    require(int(stream["sample_rate"]) == 48000, f"{path}: expected 48 kHz")
    require((path.suffix.lower() == ".wav" and codec in ("pcm_s24le", "pcm_f32le"))
            or (path.suffix.lower() == ".flac" and codec == "flac" and depth in (24, 32)), f"{path}: bad codec")
    result = subprocess.run([
        "ffmpeg", "-nostdin", "-hide_banner", "-nostats", "-i", str(path),
        "-af", "ebur128=peak=true", "-f", "f32le", "-"],
        capture_output=True, check=True)
    pcm = np.frombuffer(result.stdout, "<f4").reshape(-1, stream["channels"])
    require(pcm.size and np.isfinite(pcm).all(), "empty or invalid PCM")
    summary = result.stderr.decode().split("Summary:")[-1]
    loudness = float(re.findall(r"I:\s*([-0-9.]+) LUFS", summary)[-1])
    peak = float(re.findall(r"Peak:\s*([-0-9.]+) dBFS", summary)[-1])
    tail = 20*np.log10(max(1e-15, float(abs(pcm[-2400:]).max())))
    dc = float(abs(pcm.mean(axis=0, dtype=float)).max())
    return dict(bit_depth=depth, channels=pcm.shape[1], num_samples=len(pcm),
                sample_rate_hz=48000, integrated_lufs=loudness, true_peak_dbtp=peak,
                tail_50ms_peak_dbfs=tail, dc_offset_max=dc)


def check_audio(path, entry, trial=False):
    m = measure(path)
    for key in ("integrated_lufs", "true_peak_dbtp"):
        require(abs(m[key]-entry[key]) <= .10001, f"{path}: inconsistent {key}")
    if trial:
        require(m["true_peak_dbtp"] <= -1., "trial sum exceeds -1.0 dBTP")
    else:
        for key in ("bit_depth", "channels", "num_samples", "sample_rate_hz"):
            require(entry[key] == m[key], f"{path}: inconsistent {key}")
        require(entry["width"] == entry["height"] == 0 and entry["alpha"] == "none"
                and entry["blend"] == "n/a" and entry["transfer"] == "linear", "audio schema")
        require(abs(entry["duration_s"]*48000-m["num_samples"]) <= 1, "duration mismatch")
        if entry["id"] in ("a01", "a02", "a04"):
            require(type(entry["transient_sample"]) is int and
                    0 <= entry["transient_sample"] < m["num_samples"], "invalid transient")
        require(m["tail_50ms_peak_dbfs"] < -60, f"{path}: loud tail")
        require(m["dc_offset_max"] < .001, f"{path}: DC offset")
    return (f'{m["integrated_lufs"]:.1f} LUFS, {m["true_peak_dbtp"]:.1f} dBTP, '
            f'last 50 ms {m["tail_50ms_peak_dbfs"]:.2f} dBFS, DC {m["dc_offset_max"]:.3g}')


def trial_sum(root, info, override):
    path = override or root.parent.parent / info["local_file"]
    require(path.is_file(), f"missing trial mix {path}, supply --trial-sum")
    require(sha(path) == info["local_sha256"], "trial mix checksum")
    return check_audio(path, info, trial=True)


PAIRS = {f"P07_sabot_{i}" for i in range(1, 6)} | {"P06_hull", "P09_guard_closed", "P10_guard_open"}
PLATES = PAIRS | {s+"_white" for s in PAIRS} | {
    "P00_sky", "P01_pad_dormant", "P02_pad_open", "P03_lid_closed", "P04_lid_open125",
    "P05_lid_edge", "P08_toggle_housing", "P11_switch_thrown", "K00_master_key_art"}


def silhouette(rgb, white=False, mask=None):
    """Test the exact background outside a four-pixel margin.

    Prefer an independent binary subject mask. In its absence infer the
    largest connected subject above a one-code noise floor and check the
    original, unthresholded pixels. Attached shadows still need visual QA.
    """
    maximum = np.iinfo(rgb.dtype).max
    diff = (maximum-rgb if white else rgb).max(axis=2)
    if mask is None:
        n, labels, stats, _ = cv2.connectedComponentsWithStats(
            (diff > maximum//255).astype(np.uint8), connectivity=8)
        require(n > 1, "empty matte")
        mask = labels == 1 + stats[1:, cv2.CC_STAT_AREA].argmax()
    require(mask.shape == diff.shape and mask.any(), "invalid subject mask")
    subject = mask.astype(np.uint8)
    require(not (subject[:4].any() or subject[-4:].any() or
                 subject[:, :4].any() or subject[:, -4:].any()), "no clear matte margin")
    outside = cv2.dilate(subject, np.ones((9, 9), np.uint8)) == 0
    require(not diff[outside].any(), "non-uniform background beyond 4 px")
    return subject


def check_pair(black, white, *, exact=False):
    require(black.shape == white.shape, "pair size mismatch")
    if exact:
        require(np.array_equal(black, white), "companion must match exactly")
        return
    # Compare filled outer contours, ignoring interior colour or transparency.
    def filled(a):
        contours, _ = cv2.findContours(a, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        return cv2.drawContours(np.zeros_like(a), contours, -1, 1, cv2.FILLED)
    a, b = filled(black), filled(white)
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
    for x, y in ((a, b), (b, a)):
        require(not np.any(x > cv2.dilate(y, kernel)), "companion displacement exceeds 1 px")


def check_plate(name, image, entry, root):
    require(max(image.shape[:2]) >= 2048, "plate long edge below 2048 px")
    require(image.ndim == 3 and image.shape[2] == 3, "expected RGB plate")
    require(entry["alpha"] == "none", "raw matte must be opaque")
    for key in ("model", "prompt"):
        require(isinstance(entry[key], str) and entry[key].strip(), f"missing {key}")
    require(entry.get("model_version") or entry.get("version") or
            re.search(r"\d", entry["model"]), "missing model version")
    if name.removesuffix("_white") == "P06_hull":
        require(image.shape[:2] == (3840, 2160), "P06 must be a 2160x3840 portrait")
        require(entry.get("upscale_factor") == 1., "P06 must be native scale")
    if name == "K00_master_key_art":
        require(entry["role"] == "look_target_only", "key art is reference only")
    elif name in {"P01_pad_dormant", "P02_pad_open"}:
        require(not image[:4].any() and image[4:].any(), "expected black sky margin")
    elif name != "P00_sky":
        mask = None
        if "subject_mask" in entry:
            require(entry["subject_mask"] in entry["sidecars"], "unregistered subject mask")
            mask = read_png(root/entry["subject_mask"]) != 0
        return silhouette(image, name.endswith("_white"), mask)
