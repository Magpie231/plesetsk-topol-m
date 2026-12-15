# Phase 9 preparation · audio engine, cue defaults and capture tool (WO-010)

**Fable · 2026-12-16 · branch `phase09/audio-and-capture`**
Preparation notes. This is not the Phase 9 report and requests no sign-off.
Host `black`: PipeWire 1.6.12, WirePlumber 0.5.21, GStreamer 1.28.10, Qt 6.11.2, graph quantum
1024 at 48 kHz (`clock.min-quantum` 1024, untouched).

## 1. What needs a decision from the lead

| # | Item | Detail |
|---|---|---|
| D-1 | **The §8 start formula needs two more terms** | `t0 = click₂ + max(0, L_audio − L_video)` cuts the start of the detent thud. The engine adds the mix's 10 ms lead-in and one graph cycle (§3.2). On this host that makes `t0 = click₂ + 48.6 ms` instead of `15.3 ms`. |
| D-2 | **`L_audio` is 32 ms here, not the 150 ms in §8** | PipeWire reports 32.0 ms for the AIR 192\|4 sink on every probe. §8's figure counts the whole ALSA buffer. Nobody has measured the real sound-to-light delay yet (§3.3). |
| D-3 | **`L_video` is an assumed 16.7 ms** | Two refresh periods, as a starting value (`--video-latency-ms`). It needs a measurement. |
| D-4 | **C16's −2 dB and its gate are not in the canonical cues** | They come from the Phase 2 trial mix, so they are constants in `src/app/audio.cpp`. They belong in `TIMELINE_CUES.md`. |
| D-5 | **Mapping surfaces stalls the GUI thread** | 30 to 167 ms at C00 (overlay) and C09 (side flashes), with or without audio (§5). Phases 5 and 8 need to create those surfaces ahead of time. |
| D-6 | **The capture file's own timestamps are not exact** | `h265parse` shifts a few of them. Phase 10 timing work must use the `.frames.csv` written beside the file (§4). |

## 2. Verification

| Check | Command | Result |
|---|---|---|
| Clean build | `rm -rf build/src && cmake -S src -B build/src -G Ninja && cmake --build build/src` | 34 of 34 steps, 0 compiler warnings, 0 errors. |
| Unit tests | `ctest --test-dir build/src` | 3 of 3 pass: `cues`, `audio`, `pipeline`. |
| `CUES(t)` cross-check | `tools/check-cues.py` | 12 of 12 envelopes agree, over 2,663 ticks each (120 before C00). |
| Audio sync, sink drop, no daemon | `tools/check-audio.py` | 23 of 23 checks pass (§3). The sync part passed 4 of 4 further runs. |
| 10 s capture | `tools/qa-capture.sh -s 10` | Pass, 5 of 5 runs (§4). |
| Native 4K | `tools/snap-stage.sh -p -t 1040` | Pass. |
| G.9 Ban List grep | `git grep -nEi 'refs/\|assets/motion_studies/\|K00\|libav(codec\|format)\|Qt.*Multimedia\|gstreamer\|libvlc\|libmpv' -- src` | 0 hits. `ldd` shows no decoder library; the stems are read as plain WAV. |

**Build caveat.** `libpipewire-0.3-dev` is not installed on this host, and installing it needs
`sudo`. I built against the same package version unpacked into a scratch directory
(`PKG_CONFIG_PATH`, `PKG_CONFIG_SYSROOT_DIR`); the binary links the system
`libpipewire-0.3.so.0`. A plain build needs `sudo apt install libpipewire-0.3-dev`.

**Not done.** Nothing was played through the real DAC. Every audio test ran on a temporary
null sink. The real sink was only opened, silent, to read its latency.

## 3. Audio engine

### 3.1 Cue defaults (CONTRACT v1.7 D-4)

`opacity` is 1.0 before `C01`. `occlusion` is 0 before `C06`, 1.0 from `C06` (tick 1022) until
`C08` takes over at tick 1166, then follows its envelope. Every other envelope is 0 before its
first cue. `tools/check-cues.py` now checks `opacity` and `occlusion` against a second
evaluator written for the purpose, because the Phase 1 one rejects envelopes that start at 1.

### 3.2 Mix and scheduling

The six stems are read directly as 24-bit WAV. Each stem's `transient_sample` lands on its cue
tick (400 frames per tick):

```text
C00 a02_detent_thud        start     -480 length   24000 gain 1.0000
C02 a03_hatch_hydraulics   start     9600 length  376000 gain 1.0000   (× the C02 gain envelope)
C06 a04_mortar_thump       start   408296 length   91200 gain 1.0000
C09 a05_motor_roar         start   473898 length  288000 gain 1.0000
C10 a06_sub_bass           start   520400 length  201600 gain 1.0000
C16 a03_hatch_hydraulics   start   944800 length   72000 gain 0.7943   (−2 dB, 50 ms edges)
mix: 1,017,280 frames, t = 0 at frame 480, sample peak −2.158 dBFS
```

The peak equals the Phase 2 trial sum (−2.16 dBFS) and is under the −1 dBTP ceiling.

Playback is a native `pw_stream` at 48 kHz float stereo. No latency or quantum property is set.
Each buffer is placed from `CLOCK_MONOTONIC` and the delay PipeWire reports, so the visual clock
is the master and audio cannot block it. A buffer more than 5 ms from its place is repositioned
and counted.

**Start time.** At click 2 the engine reads `L_audio` and sets:

```text
t0 = click₂ + max(0, L_audio − L_video) + lead-in + one graph cycle + 2 ms
real DAC:   max(0, 32.0 − 16.7) + 10.0 + 21.3 + 2.0 = 48.6 ms
```

- The lead-in is the 480 frames of the thud before its marked onset.
- The graph cycle is there because audio can only be handed over at the next cycle. Without
  it the first buffer arrived after the thud should have started and the attack was lost:
  one run in two failed the sync test.

**Click 1.** `a01_guard_clack` plays at once, uncompensated. Until the Phase 6 guard exists,
`--fire-after` plays it 600 ms before click 2.

### 3.3 Results on a null sink (`tools/check-audio.py`)

The recording of the null sink's monitor is compared with a mix rebuilt independently in Python
from the stems, the manifest and the cues.

```text
PASS sync: sequence ran 21.184 s, nominal 21.183 s
PASS sync: recording equals the independent mix, largest sample difference 3.73e-09
PASS sync: the 480-frame lead-in before C00 is intact
PASS sync: C00 audio sits on tick 0 (frame 0 after C00)
PASS sync: C02 audio sits on tick 24 (frame 9600 after C00)
PASS sync: C06 audio sits on tick 1022 (frame 408800 after C00)
PASS sync: C09 audio sits on tick 1186 (frame 474400 after C00)
PASS sync: C10 audio sits on tick 1301 (frame 520400 after C00)
PASS sync: C16 audio sits on tick 2362 (frame 944800 after C00)
PASS sync: 0 resyncs during the run
PASS sync: Click 1 clack present before click 2
```

- **This proves the spacing between cues, sample for sample. It does not prove that sound and
  image meet.** That needs a capture of both at once, with `L_audio` and `L_video` measured.
- A null sink reports `L_audio = 0`, so the compensation term was exercised only at zero.

### 3.4 Resilience

```text
drop:      null sink removed 8 s into the sequence
           ptm.audio WARNING stream error: target not found; the launch continues silent
           SEQUENCE finished: ran 21.184 s (nominal 21.183 s)
           AUDIO summary: state=unconnected played=7.829 s of 21.193 s, resyncs=0
nodaemon:  ptm.audio WARNING cannot start the PipeWire stream; running silent
           SEQUENCE finished: ran 21.185 s (nominal 21.183 s)
```

Both runs exit 0 and finish on time. The drop test tells the stream not to move to another
sink. Without that, WirePlumber would move it to the next sink and the launch would carry on
there; I did not test that path, because it would have played through the DAC.
A missing or unreadable stem is also reported and the launch runs silent.

### 3.5 Micro-impulse

18 ticks (150 ms) after `C06` and after `C10`. Each window follows its stem's own loudness
envelope (per-tick RMS after the onset), under a cosine window, as a 20 Hz vertical motion with
a small sideways part. The phase comes from the `micro` seed.

- Peak 2.51 px at 4K, hard cap 4 px. Starting amplitudes are 3 px (`a04`) and 4 px (`a06`).
- Unit-tested: zero outside the two windows, never above the cap, identical on rebuild.
- It moves scene content inside the render chain. No window moves.
- **Whole pixels only for now.** Between ticks 1021 and 1025 an offline frame shifted by
  (−1, −2) px where the table says (−0.69, −2.41). Sub-pixel motion needs a shader offset in
  Phase 9.

## 4. `tools/qa-capture.sh`

Portal ScreenCast → PipeWire → GStreamer, hardware H.265, FLAC audio from the default sink's
monitor, Matroska. It verifies the file and exits non-zero on any failure.

```text
PASS video size: 3840,2160
PASS audio rate and channels: 48000,2
PASS decoder errors, video: 0
PASS decoder errors, audio: 0
PASS decoded frames = captured frames: 1054
PASS encoded frames = captured frames: 1054
PASS frames whose lost timestamp was restored: 20
INFO timestamps restored after h265parse: 20, of which approximate: 20
INFO stream: video/x-raw(memory:DMABuf), drm-format=(string)AR24:0x0200000028a01f04, format=(str…
INFO frames 1054 in 9.842 s = 106.99 fps; interval median 8.334 ms, max 49.999 ms
INFO intervals over 12.5 ms: 133 (12.63 %)
INFO …/c.mkv  85 MB  sha256 85fc207c…aab4eea8
PASS qa-capture
```

Five consecutive 10 s runs of the final version all passed: 1,054 to 1,212 frames each, every
frame decoded.

What was wrong, and the fixes:

| Problem | Cause | Fix |
|---|---|---|
| Frames with missing references | `h265parse` drops the presentation time on a few frames (0 to 49 per 10 s). `matroskamux` discards a frame without one, and every frame up to the next keyframe then fails. | The worker restores the time on those frames. No B-frames, one reference frame, a keyframe every 120 frames. |
| About 600 Mbit/s files | The encoder's automatic bitrate. | Constant 100 Mbit/s (`-b`). |
| Mono 44.1 kHz audio | No caps on the audio branch. | `audio/x-raw,rate=48000,channels=2` on the named monitor source. |
| The capture sometimes never stopped | End-of-stream sent from the main thread waits for a lock the 120 fps capture thread keeps retaking. | Each branch ends itself from its own thread. A watchdog ends the process if teardown blocks. |

Open items:

- **Late frames remain: 4 to 13 % of intervals exceed 12.5 ms.** As in WO-007, this cannot be
  attributed until the scaffold reports its own presentation times. `-z` makes it a failure.
- **Container timestamps (D-6).** The restored times are set just after the previous frame,
  so they are off by up to one frame. The exact capture time of every frame is in
  `OUT.frames.csv`.
- AV1 (`-c av1`) decoded cleanly but reached only 58 fps.
- A/V sync was still not measured.
- Do not write captures to `/tmp` on this host: it is RAM.

## 5. Other findings

- **GUI-thread stalls when surfaces map (D-5).** The longest gap between two polls of the
  visual clock was 30 to 167 ms, always at tick 0 or tick 1186. The sequence still ends on
  time, because the tick comes from the clock, but frames are skipped at exactly the two
  moments that carry audio onsets. The audio thread is not affected.
- `tools/capture-spike.py` became `tools/qa_cast.py`, the worker behind `qa-capture.sh`.
