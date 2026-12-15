# Runtime evidence checks

Run from the repository root with [the Phase 4 Python dependencies](requirements-phase04.txt), FFmpeg, ffprobe and Little CMS 2. Run `python3 scripts/test_audit_runtime_gates.py -v` for the fixtures. Each mode writes a JSON record to its output directory and returns nonzero on a failed check. Keep separate directories for separate captures. A pass covers only the evidence supplied. Live capture, visual review and sign-off remain separate.

## G.3 · Output banding

```sh
python3 scripts/audit_runtime_gates.py --check-g3 --capture idle.png --bits 8 \
  --mask vignette=vignette.png --mask sky=sky.png --out-dir /tmp/idle-check
```

Supply one or more of `vignette`, `sky`, `smoke_dissipation` and `spill_falloff` at the appropriate moments. Check all four before final review. A mask is a same-size grayscale PNG with nonzero values inside. Use the actual output codes. For a 10-bit capture stored in a 16-bit PNG use `--bits 10` and `--packing lsb` for codes 0–1023, `msb` for left-aligned codes or `scaled` for full-range expansion to 65535.

Every sliding 9 × 9 window wholly inside the mask counts once. Constant black or white windows are excluded from the denominator. Uniformity compares every colour channel. A fraction of 0.005 or greater fails. Inspect the 16-bit sRGB crops at native scale for visible contours. The preview applies +3 EV in linear light and leaves the measured codes unchanged.

## G.7 · Linear readbacks and paired crops

```sh
python3 scripts/audit_runtime_gates.py --check-g7 \
  --before pre.exr --after post.exr --mask core=core.png --mask puddle=puddle.png \
  --fog-off mast=mast-clear.exr --fog-on mast=mast-fog.exr \
  --fog-off treeline=trees-clear.exr --fog-on treeline=trees-fog.exr \
  --out-dir /tmp/hdr-check
```

Use the same pre-tonemap frame with bloom disabled and enabled. Readbacks accept RGB or RGBA half/float EXR or H × W × C NumPy arrays. The masks must be disjoint. Each masked maximum RGB channel must exceed 1 before bloom. The report includes post-bloom peaks. Full-frame Rec. 709 luminance sums must have a post/pre ratio in [0.98, 1.02].

Supply registered fog-off/on crops containing the target edges. These also accept sRGB PNGs. The contrast estimate projects the fogged luminance gradients onto the signed clear Sobel gradients. A uniform veil offset cancels. Unrelated edge directions cannot substitute for lost contrast. Either crop below 85% fails. A featureless baseline is invalid.

## Phase 10 · Capture cadence, A/V and colour

```sh
python3 scripts/audit_runtime_gates.py --check-phase10 \
  --frames-csv run.mkv.frames.csv --qsg-log run.log \
  --audio run.mkv --visual-cues observed.csv \
  --audio-start-ms "$AUDIO_START_MS" --av-correction-ms "$AV_CORRECTION_MS" \
  --loopback loop.wav --loopback-start-ms "$LOOP_START_MS" \
  --loopback-correction-ms "$LOOP_CORRECTION_MS" \
  --colour 0=idle.png --colour 240=apron.png --colour 614=folds.png \
  --colour 750=mid.png --colour 800=smoke.png --transfer srgb \
  --out-dir /tmp/capture-check
```

- For cadence alone, supply only `--frames-csv` and `--out-dir`. Use the original `frame,seconds` sidecar from `tools/qa-capture.sh`. Indices start at 0, the first timestamp is 0 and subsequent times must increase. Every gap above 12,500 µs fails. Each reported index identifies the frame following the gap.
- Trim the Qt log to the same start and run. Select one surface with `--qsg-window 0x…` if needed. The parser reads Qt frame deltas or clock-prefixed render records such as `12:34:56.123 [window 0x1] ... frame rendered in 4ms`. It pairs late intervals within one refresh of a capture gap. Untimed duration-only records can flag slow rendering but cannot establish presentation cadence. Check `interval_crosscheck` in the report.
- Supply independent visual observations in a CSV headed `cue,frame` with one capture-frame index each for C00, C02, C06, C09, C10 and C16. Match the events visually or with instrumentation. Inferring them from expected tick offsets would hide visual timing errors.
- Use 48 kHz mono/stereo audio or the recorded container. The audio start is the signed time of decoded sample zero relative to the first sidecar frame. Supply a signed correction from the measured PipeWire and display path. The comparison adds this correction to audio time before subtracting visual time. For example, a recording path that adds 12 ms needs −12 ms. Use 0 only when that correction has already been applied. Measure the loopback separately. Retain the measurements alongside the audit.
- The analyzer compares waveform templates over a ±250 ms search window, places each marked transient or unmarked stem origin on the audio clock, and removes matched audio from subsequent overlaps. Absolute normalized correlation below 0.5 fails as an unreliable match. Each corrected offset must be within 400 samples. The acoustic and monitor estimates must also agree within one tick when both are supplied.
- For each `--colour REF=PNG`, REF is a Phase 1 reference frame number and PNG is an independently aligned, flattened SDR capture still. Select by sidecar frame index. The default reference directory is `refs/frames/`. Override it with `--refs`. The comparison calls `phase01_look.py` with the locked masks, BT.1886 reference and declared capture transfer. Any region above ΔE00 6 fails. The fully clipped core has no usable chromaticity for this comparison.
- The report lists omitted checks. A complete G.10 run requires physical loopback. A complete Phase 10 review also requires the remaining checks in [QA_GATES.md](../docs/QA_GATES.md), including evidence of a native first-run capture and manual visual review.
