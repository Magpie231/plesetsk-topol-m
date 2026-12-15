#!/usr/bin/env python3
"""Rebuild the locked PCM trial and independently reproduce the 8229893 audit artifact."""

import argparse
import json
import wave
from pathlib import Path

import numpy as np
from audit_inputs import measure
from baker_io import ROOT, require, sha
from verify_phase01 import block

RATE = 48000
PER_TICK = 400
AUDIO = ROOT / "assets/audio"
CUES = ("C00", "C02", "C06", "C09", "C10", "C16")


def pcm(path):
    with wave.open(str(path), "rb") as stream:
        require(stream.getparams()[:3] == (2, 3, RATE), f"expected 24-bit stereo at 48 kHz: {path}")
        raw = np.frombuffer(stream.readframes(stream.getnframes()), np.uint8).reshape(-1, 2, 3)
        require(len(raw) == stream.getnframes(), "truncated PCM")
    # Pad at the low end to sign-extend packed little-endian PCM.
    signed = np.pad(raw, ((0, 0), (0, 0), (1, 0))).view("<i4")[..., 0]
    return signed.astype(np.float64) / 2**31


def write_trial(path, mix):
    require(np.isfinite(mix).all() and np.abs(mix).max() < 1, "clipped trial")
    codes = np.rint(mix * (2**23 - 1)).astype("<i4")
    with wave.open(str(path), "wb") as stream:
        stream.setparams((2, 3, RATE, 0, "NONE", "not compressed"))
        stream.writeframes(codes.view(np.uint8).reshape(-1, 3 + 1)[:, :3].tobytes())


def inputs():
    doc = json.loads((AUDIO / "MANIFEST.json").read_text())
    trial = doc["trial_sum"]
    timeline = block("cues")
    require(timeline["locked"] and timeline["clock"]["tick_hz"] == 120, "unexpected clock")
    cues = {r["id"]: r for r in timeline["cues"] if r["audio"]}
    require(tuple(cues) == CUES and set(trial["cues_used"]) == set(cues), "audio cue set changed")
    stems = {}
    for entry in doc["assets"]:
        path = AUDIO / entry["file"]
        require(sha(path) == entry["sha256"], f"{path} hash mismatch")
        data = pcm(path)
        require(len(data) == entry["num_samples"], "wrong sample count")
        if entry["id"] in ("a01", "a02", "a04", "a05"):
            require(
                entry["transient_sample"] == 480 and entry["transient_ms"] == 10, "marker mismatch"
            )
        stems[entry["id"]] = (entry, data)
    for key, row in cues.items():
        spec = trial["cues_used"][key]
        require(
            row["tick"] == spec["tick"] and row["audio"] + ".wav" == stems[spec["stem"]][0]["file"],
            f"{key} placement mismatch",
        )
        if "dur_ticks" in spec:
            require(row["dur_ticks"] == spec["dur_ticks"], f"{key} length mismatch")
    return trial, cues, stems, timeline["cues"][-1]["tick"]


def placements(trial, cues, stems, *, submitted=False):
    """Yield cue, start relative to C00, marker and stereo template."""
    for key, row in cues.items():
        spec = trial["cues_used"][key]
        entry, data = stems[spec["stem"]]
        marker = entry.get("transient_sample", 0)
        params = row["params"]
        if "dur_ticks" in spec:
            data = data[: row["dur_ticks"] * PER_TICK]
        frames = np.arange(len(data))
        if "gain" in params:
            keys = params["gain"]
            if submitted:
                # Historical C02 in the trial at 8229893. This is explicitly
                # separate from the canonical timing used for runtime checks.
                require(key == "C02" and row["dur_ticks"] == 940, "unknown trial envelope")
                keys = [[0, 0], [36, 1], [860, 1], [940, 0]]
            require(params["curve"] == "smoothstep", "unsupported gain interpolation")
            ticks, levels = np.asarray(keys).T
            t = frames / PER_TICK
            i = np.clip(np.searchsorted(ticks, t, side="right") - 1, 0, len(ticks) - 2)
            u = np.clip((t - ticks[i]) / (ticks[i + 1] - ticks[i]), 0, 1)
            gain = levels[i] + (levels[i + 1] - levels[i]) * u * u * (3 - 2 * u)
            data = data * gain[:, None]
        elif "audio_fade_ms" in params:
            fade = round(params["audio_fade_ms"] * RATE / 1000)
            edge = np.minimum(frames, frames[::-1])
            gain = (
                10 ** (params["audio_gain_db"] / 20)
                * np.sin(np.minimum(edge / fade, 1) * np.pi / 2) ** 2
            )
            data = data * gain[:, None]
        yield key, row["tick"] * PER_TICK - marker, marker, data


def render(trial, cues, stems, end, *, submitted=False):
    pre = trial["pre_roll_samples"]
    require(pre == stems["a02"][0]["transient_sample"], "C00 pre-roll")
    mix = np.zeros((end * PER_TICK + pre, 2))
    for key, start, marker, data in placements(trial, cues, stems, submitted=submitted):
        start += pre
        require(start >= 0 and start + len(data) <= len(mix), f"{key} truncated")
        mix[start : start + len(data)] += data
    return mix


def audit(folder):
    folder.mkdir(parents=True, exist_ok=True)
    trial, cues, stems, end = inputs()
    for key, (entry, data) in stems.items():
        magnitudes = abs(data).max(1)
        crossing = int(np.flatnonzero(magnitudes >= magnitudes.max() * 0.1)[0])
        require(magnitudes[0] == magnitudes[-1] == 0, f"{key} boundary")
        print(
            key,
            "marker",
            entry.get("transient_sample"),
            "first 10%",
            crossing,
            "max abs DC",
            float(abs(data.mean(0)).max()),
            "tail peak codes",
            round(magnitudes[-2400:].max() * 2**23),
        )
    for submitted, name in [(False, "locked"), (True, "submitted")]:
        path = folder / f"{name}.wav"
        write_trial(path, render(trial, cues, stems, end, submitted=submitted))
        stats = measure(path)
        print(name, sha(path), stats)
        require(stats["true_peak_dbtp"] <= -1.0, f"{name} exceeds ceiling")
        if submitted:
            require(sha(path) == trial["local_sha256"], "historical trial digest mismatch")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", type=Path, required=True)
    audit(parser.parse_args().out_dir)
