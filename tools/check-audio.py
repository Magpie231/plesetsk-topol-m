#!/usr/bin/env python3
"""Audio engine checks on a temporary null sink, so nothing is heard.

  sync     Run one full sequence into the null sink, record its monitor, and
           compare the recording with a mix rebuilt here, independently, from
           the stems, the manifest and the canonical cues. Every cue onset must
           sit on its tick relative to C00, sample for sample.
  drop     The same run, but the sink is removed part-way through. The stream
           is told not to move to another sink. The sequence must still finish
           on time with no stall.
  nodaemon Run with no reachable PipeWire daemon. The sequence must run silent
           and finish on time.

The null sink is created with `pactl load-module module-null-sink` and removed
again on exit. The surfaces are mapped but empty, so nothing is drawn.

Usage: tools/check-audio.py [sync|drop|nodaemon ...] [--build DIR] [--keep DIR]
"""
import argparse
import json
import os
import re
import signal
import subprocess
import sys
import tempfile
import time
import wave
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[1]
RATE, PER_TICK = 48000, 400
SINK = "ptm_check_audio"


def stem(path):
    with wave.open(str(path), "rb") as w:
        assert (w.getframerate(), w.getnchannels(), w.getsampwidth()) == (RATE, 2, 3), path
        raw = np.frombuffer(w.readframes(w.getnframes()), dtype=np.uint8).reshape(-1, 3).astype(np.int32)
    v = raw[:, 0] | (raw[:, 1] << 8) | (raw[:, 2] << 16)
    v = np.where(v >= 1 << 23, v - (1 << 24), v)
    return (v / 8388608.0).reshape(-1, 2)


def smooth(keys, local, curve):
    out = np.full(local.shape, float(keys[0][1]))
    out[local >= keys[-1][0]] = keys[-1][1]
    for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
        m = (local >= t0) & (local < t1)
        x = (local[m] - t0) / (t1 - t0)
        if curve == "smoothstep":
            x = x * x * (3 - 2 * x)
        out[m] = v0 + (v1 - v0) * x
    return out


def reference_mix():
    """Independent rebuild of the launch mix. Returns (samples, origin, onsets)."""
    text = (ROOT / "docs/TIMELINE_CUES.md").read_text()
    cues = yaml.safe_load(re.search(r"^```yaml cues\n(.*?)^```", text, re.S | re.M).group(1))["cues"]
    man = {a["file"][:-4]: a for a in json.loads((ROOT / "assets/audio/MANIFEST.json").read_text())["assets"]}
    parts, onsets = [], {}
    for c in cues:
        if not c.get("audio"):
            continue
        pcm = stem(ROOT / "assets/audio" / (c["audio"] + ".wav"))
        start = c["tick"] * PER_TICK - man[c["audio"]].get("transient_sample", 0)
        gain = np.ones(len(pcm))
        if "gain" in c["params"]:
            pcm = pcm[: c["dur_ticks"] * PER_TICK]
            local = (start + np.arange(len(pcm))) / PER_TICK - c["tick"]
            gain = smooth(c["params"]["gain"], local, c["params"]["curve"])
        elif "audio_gain_db" in c["params"] or "audio_fade_ms" in c["params"]:
            # Gated replay (C16): level and fade are read from the cue's params.
            pcm = pcm[: c["dur_ticks"] * PER_TICK]
            n = np.arange(len(pcm))
            edge = np.minimum(n, len(pcm) - 1 - n)
            fade = round(c["params"].get("audio_fade_ms", 0) * 48)
            shape = np.where(edge < fade, np.sin(0.5 * np.pi * edge / max(fade, 1)) ** 2, 1.0)
            gain = 10 ** (c["params"].get("audio_gain_db", 0) / 20) * shape
        parts.append((start, pcm * gain[: len(pcm), None]))
        onsets[c["id"]] = c["tick"] * PER_TICK
    first = min(0, min(s for s, _ in parts))
    last = max(cues[-1]["tick"] * PER_TICK, max(s + len(p) for s, p in parts))
    mix = np.zeros((last - first, 2))
    for s, p in parts:
        mix[s - first : s - first + len(p)] += p
    return mix.astype(np.float32), -first, onsets


class NullSink:
    def __enter__(self):
        self.module = subprocess.check_output(
            ["pactl", "load-module", "module-null-sink", f"sink_name={SINK}",
             f"sink_properties=device.description={SINK}", "rate=48000", "channels=2"], text=True).strip()
        time.sleep(0.4)
        return self

    def remove(self):
        if self.module:
            subprocess.run(["pactl", "unload-module", self.module], check=False)
            self.module = None

    def __exit__(self, *exc):
        self.remove()


def run_app(binary, extra, env=None, during=None):
    cmd = [str(binary), "--fire-after", "1500", "--quit-after-sequence", *extra]
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=env)
    began = time.monotonic()
    if during:
        during(began)
    try:
        out, _ = proc.communicate(timeout=40)
    except subprocess.TimeoutExpired:
        proc.kill()
        out, _ = proc.communicate()
        return None, out, time.monotonic() - began
    return proc.returncode, out, time.monotonic() - began


def timing(out):
    m = re.search(r"SEQUENCE finished: ran ([\d.]+) s \(nominal ([\d.]+) s\), longest clock gap ([\d.]+) ms after tick (\d+)", out)
    return (float(m[1]), float(m[2]), float(m[3]), int(m[4])) if m else None


def report(lines, out):
    for line in out.splitlines():
        if re.search(r"AUDIO|SYNC|SEQUENCE|ptm\.audio", line):
            lines.append("    " + re.sub(r"^\S+ ", "", line))


def check(ok, text, results):
    print(("PASS " if ok else "FAIL ") + text)
    results.append(ok)


def on_time(rc, out, results, label):
    t = timing(out)
    check(rc == 0, f"{label}: exit status {rc}", results)
    if not t:
        check(False, f"{label}: the sequence did not report its end", results)
        return
    ran, nominal, gap, tick = t
    check(0 <= ran - nominal <= 0.010, f"{label}: sequence ran {ran:.3f} s, nominal {nominal:.3f} s", results)
    # Mapping the overlay at C00 and the side-flash surfaces at C09 (tick 1186)
    # blocks the GUI thread for tens of milliseconds, with or without audio.
    # Those two stalls are a known scaffold finding and are not counted here;
    # a gap over two ticks anywhere else is.
    mapping = tick <= 2 or 1184 <= tick <= 1188
    note = " (surface mapping, not audio)" if mapping and gap > 16.7 else ""
    check(gap <= 16.7 or mapping, f"{label}: longest visual clock gap {gap:.1f} ms after tick {tick}{note}", results)


def load_float_wav(path):
    data = Path(path).read_bytes()
    at = data.index(b"data") + 8
    return np.frombuffer(data[at : at + (len(data) - at) // 8 * 8], dtype="<f4").reshape(-1, 2)


def test_sync(binary, keep, results):
    mix, origin, onsets = reference_mix()
    with NullSink(), tempfile.TemporaryDirectory() as tmp:
        wav = Path(keep or tmp) / "null_sink_monitor.wav"
        rec = subprocess.Popen(["parec", "-d", SINK + ".monitor", "--rate=48000", "--channels=2",
                                "--format=float32le", "--file-format=wav", str(wav)])
        time.sleep(0.5)
        rc, out, _ = run_app(binary, ["--audio-target", SINK, "--audio-no-reconnect"])
        time.sleep(0.5)
        rec.send_signal(signal.SIGINT)
        rec.wait(timeout=5)
        lines = []
        report(lines, out)
        print("\n".join(lines))
        on_time(rc, out, results, "sync")
        got = load_float_wav(wav)
    # Locate C00 in the recording: the thud's first 9,600 frames are unique.
    probe = mix[origin : origin + 9600, 0]
    seg = got[:, 0]
    corr = np.correlate(seg[: 48000 * 6], probe, mode="valid")
    at = int(np.argmax(corr))                      # recording index of t = 0
    check(corr[at] > 0.9 * float(probe @ probe), f"sync: C00 thud found in the recording at frame {at}", results)
    lo = at - origin
    span = min(len(got) - max(lo, 0), len(mix))
    a, b = got[max(lo, 0) : max(lo, 0) + span], mix[max(-lo, 0) : max(-lo, 0) + span]
    # The Click 1 clack is played 600 ms before click 2 and is not part of the
    # mix; compare from t = 0 on.
    a, b = a[origin:], b[origin:]
    err = np.abs(a[: len(b)] - b[: len(a)])
    worst = float(err.max())
    check(len(a) >= len(b) - 480, f"sync: recording covers the mix ({len(a)} of {len(b)} frames after t = 0)", results)
    check(worst < 1e-4, f"sync: recording equals the independent mix, largest sample difference {worst:.2e}", results)
    # The 10 ms lead-in before t = 0 (the thud's attack) must be there too.
    lead = float(np.abs(got[at - origin : at] - mix[:origin]).max()) if at >= origin else 1.0
    check(lead < 1e-4, f"sync: the {origin}-frame lead-in before C00 is intact, difference {lead:.1e}", results)
    for cue, frame in onsets.items():
        w = slice(frame, frame + 2400)
        e = float(np.abs(a[w] - b[w]).max()) if frame + 2400 <= len(a) else 1.0
        check(e < 1e-4, f"sync: {cue} audio sits on tick {frame // PER_TICK} (frame {frame} after C00), difference {e:.1e}", results)
    m = re.search(r"resyncs=(\d+)", out)
    check(bool(m) and m[1] == "0", f"sync: {m[1] if m else '?'} resyncs during the run", results)
    pre = got[max(0, at - 48000) : max(0, at - 2400), 0]
    check(float(np.abs(pre).max()) > 0.05, "sync: Click 1 clack present before click 2", results)


def test_drop(binary, results):
    with NullSink() as sink:
        def during(began):
            time.sleep(9.5)                         # about 8 s into the sequence
            sink.remove()
            print(f"    null sink removed {time.monotonic() - began:.1f} s after start")
        rc, out, _ = run_app(binary, ["--audio-target", SINK, "--audio-no-reconnect"], during=during)
    lines = []
    report(lines, out)
    print("\n".join(lines))
    on_time(rc, out, results, "drop")
    m = re.search(r"played=([\d.]+) s of ([\d.]+) s", out)
    check(bool(m) and 5.0 < float(m[1]) < 12.0,
          f"drop: audio stopped when the sink went ({m[1] if m else '?'} s of {m[2] if m else '?'} s played)", results)


def test_nodaemon(binary, results):
    env = dict(os.environ, PIPEWIRE_REMOTE="/nonexistent/pipewire-0")
    rc, out, _ = run_app(binary, [], env=env)
    lines = []
    report(lines, out)
    print("\n".join(lines))
    check("silent" in out, "nodaemon: the engine reported that it runs silent", results)
    on_time(rc, out, results, "nodaemon")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("tests", nargs="*", default=["sync", "drop", "nodaemon"])
    p.add_argument("--build", type=Path, default=ROOT / "build/src")
    p.add_argument("--keep", help="keep the monitor recording in this directory")
    args = p.parse_args()
    binary = args.build / "plesetsk-topol-m"
    results = []
    for t in args.tests:
        print(f"== {t}")
        if t == "sync":
            test_sync(binary, args.keep, results)
        elif t == "drop":
            test_drop(binary, results)
        elif t == "nodaemon":
            test_nodaemon(binary, results)
        else:
            sys.exit(f"unknown test {t}")
    print(("PASS" if all(results) else "FAIL"), f"{sum(results)} of {len(results)} checks")
    sys.exit(0 if all(results) else 1)


if __name__ == "__main__":
    main()
