# WO-016 · Phase 5 final verification

**Owner Fable · 16 December 2026 · for Astra 6.3's audit**

Branch `phase05-07/scene-calibration` from `main` `5d5e960`, Contract v1.11. Everything below
ran on a clean build against the signed `assets/processed/` on `main` (default asset directory,
no `--assets`). Host: `DP-1` 3840×2160@120, scale 1, Vulkan, Qt 6.11.2.

**Result: 9 of the 10 Phase 5 items pass, one of them (idle GPU) on a host that was not
quiet. One is verified only in part:** the live right-click and icon behaviour outside `A05`
(no pointer-injection tool; only the protocol-level input region is verified).

**One defect was found and fixed here: the output dither was not reaching the screen.** G.3
failed on the sky at first (1.42 % constant blocks). See §2.

| Phase 5 item | Result |
|---|---|
| Widget surface per CONTRACT §7.1 | **Pass** (`focus-smoke.sh`, `snap-stage.sh`) |
| G.6 resolution asserts, 3840×2160 still in `qa/phase05/` | **Pass** |
| Idle composite matches `P01_pad_dormant` | **Pass.** Mean ΔE2000 0.014, 99th percentile 0.031 |
| Linear FP16 chain, single sRGB decode (round trip) | **Pass** (`ctest` `pipeline` test, G.5) |
| Negotiated HDR format logged | **Pass.** scRGB FP16, no SDR fallback |
| Tone mapper is AgX | **Pass** (unchanged, `output.frag`) |
| **G.3** on the vignette and sky masks | **Pass after the fix**, 0 constant blocks on both |
| **G.5** premultiplied edge, LUT entries, 16-bit precision | **Pass** |
| Idle micro-life; **G.6** idle GPU increase < 2 % | **Pass, host not quiet.** +0.12 points against a 36 % baseline |
| Clicks outside `A05` behave as if the widget were absent | **Part.** Input region is `A05` only; right-click and icons not exercised |

## 1. Native resolution and HDR (`tools/snap-stage.sh`)

```
PASS DP-1 mode: 3840x2160@120 (want 3840x2160@120)
PASS DP-1 scale: 1 (want 1)
PASS widget output: DP-1
PASS widget surface buffer: 3840x2160
PASS widget device pixel ratio: 1
INFO backend=Vulkan swapchain="HDRExtendedSrgbLinear (scRGB, FP16)" hdr=yes surface_colour_space=ext-linear-sRGB (requested via QtWayland) minNits=0 maxNits=1000
PASS offline frame(t) size: 3840x2160
PASS PNG size on disk: 3840x2160
INFO tick 0 -> qa/phase05/stage_t0000.png  sha256 359d6855faeb5214550050ce24806536533cb16b018ccee0c016b66c4f57581a
PASS snap-stage: native 3840x2160 throughout
```

Still: `qa/phase05/stage_t0000.png`, sha256
`359d6855faeb5214550050ce24806536533cb16b018ccee0c016b66c4f57581a`. The same frame rendered
with `--offline --tick 0` (`qa/phase05/idle_offline_3840x2160.png`) is byte-identical to it.

## 2. G.3 banding, and the dither defect

`scripts/audit_runtime_gates.py --check-g3` on the 8-bit dormant still:

| Mask | Constant 9 × 9 blocks | Eligible | Fraction | Limit | |
|---|---|---|---|---|---|
| `sky` | 0 | 3 901 691 | 0.000 % | < 0.5 % | pass |
| `vignette` | 0 | 166 763 | 0.000 % | < 0.5 % | pass |

`sky` is where `P02`'s alpha is 0, eroded by 9 px. `vignette` is where the vignette removes at
least 10 % of the unvignetted frame (compared after a 31 px blur, so the mask is solid).
I looked at both +3 EV crops at reduced size: no contours in the vignette. The sky crop clips
to white at +3 EV, so it shows nothing either way; the block count is the evidence there.

**The first run failed: sky 1.42 % (55 004 blocks), vignette 0.16 %.** Cause, as far as I
traced it:

- In `output.frag` the dither sampler `noise` was at binding 3 and the haze flow map `flow` at
  binding 4. Reading each sampler back as colour showed **both returning the flow map**. The
  dither was therefore a smooth, mostly negative offset, not blue noise, on every surface.
- With the two declarations in the other order (`flow` at 3, `noise` at 4), each sampler reads
  its own texture: the noise read-back matches `bluenoise_256.png` exactly and the flow
  read-back is the curl map. That is the fix in this branch.
- **I did not find the root cause.** The QML wiring, the texture items, the images they hand
  to the renderer and the compiled shader's reflection are all correct in the failing order. I
  ruled out the texture wrap mode, id shadowing and declaration order of the items.
- The defect came in with the `flow` sampler in WO-013; G.3 was not run on a scene frame then.
  The idle match was unaffected because it compares scene-linear values before the output stage.
- **Other effects are unchecked for the same fault.** `smoke.frag`, `pad.frag` and
  `sprite.frag` also bind several textures. Their output looks right (LUT colours, material
  ids, the idle match), but I did not read each of their samplers back.

## 3. G.5 and the idle match

- `--self-check`: all G.5 lines PASS. Edge texel (1769, 1613) error 0.001 LSB16 through
  RGBA32F and 5.333 LSB16 through RGBA16F (limit 32.5); LUT entries to 4e-8 relative;
  `P03_lid_closed_albedo` through RGBA16F max error 20.8 LSB16 over every texel (limit 32.5).
- `--idle-match`: `P02` + `P03` closed, relighting off, against `P01_pad_dormant` over
  4 152 153 pixels: mean ΔE2000 **0.014** (limit 2), 99th percentile **0.031** (limit 5).
  The worst single pixel is 38.5.

## 4. Idle GPU (G.6)

`gpu_busy_percent` at 10 Hz for 60 s, three times in a row: without the widget, with the widget
idle (micro-life at 10 Hz), without it again.

```
load before: 29.24 28.84 20.62
without widget: mean 36.12 %, median 36 %, p90 45 %, max 56 % (600 samples, 10 Hz)
widget idle (10 Hz micro-life): mean 35.87 %, median 36 %, p90 44 %, max 61 % (600 samples, 10 Hz)
without widget, after: mean 35.38 %, median 35 %, p90 41 %, max 59 % (600 samples, 10 Hz)
load after: 2.33 16.15 17.15
```

- With the widget idle the mean is 35.87 %. The mean of the two runs without it is 35.75 %, so
  the increase is **+0.12 points** (limit 2). The two baseline runs differ from each other by
  0.74 points, which is the noise floor of this measurement.
- **The host was not quiet, which the gate asks for.** The desktop itself keeps the GPU about
  36 % busy at 4K 120 Hz with two more monitors, and another session's emulators had the CPU
  load average at 29 when the first run started (2 by the end). The figure is below the limit
  with room to spare, but an auditor who wants the gate's own condition should repeat it with
  the browser and other GPU clients closed.
- Micro-life ran at its 10 Hz default. I did not judge "judder-free" by eye in this session;
  the three `check-stalls` runs show no dormant-surface frames and no clock gap over 3.0 ms.

## 5. Click-through outside `A05`

- `tools/focus-smoke.sh`: 4 layer surfaces, keyboard interactivity 0 on all, 0 window
  activations, 0 `wl_keyboard.enter`, 0 `wl_pointer.enter`, and one non-empty input region, the
  widget's, equal to `A05` (3360, 1836, 384, 216). The compositor therefore delivers every
  pointer event outside `A05` to whatever is below.
- **Not verified: a real right-click menu and icon interaction on the live desktop.** That
  needs a pointer; there is no Wayland input-injection tool on this host and I did not take
  over the pointer of a desktop in use. It wants thirty seconds of a person's time.

## 6. Handoff checks for the whole branch

| Check | Result |
|---|---|
| Clean Ninja build | 0 warnings, 0 errors |
| `ctest` | 4 of 4 |
| `tools/check-cues.py` | 12 of 12 |
| `tools/check-audio.py` | 23 of 23; longest visual clock gap 4.8 ms |
| `tools/check-stalls.sh -n 3` | 3 of 3; 0 stalls over 8.33 ms, longest clock gap 3.0 ms, 0 frames while dormant, scene cost mean 1.15 ms, longest 2.24 ms |
| G.9 grep of `src/` (`refs/`, `assets/motion_studies`, `K00`; video decoders) | 0 hits, 0 hits |

The timing checks are sensitive to what else the machine is doing. An earlier `check-audio`
run in this session, while another session's emulators were starting, failed 3 of 23: one
visual clock gap of 12 to 14 ms in each of its three modes. An earlier `check-stalls` run at a
load average of 34 failed with 64 stalls. Neither repeated on the quiet host.

`src/tests/test_audio.cpp` had five expectations from before the stems were remastered
(`a04_mortar_thump` and `a05_motor_roar` lengths and transient offsets, the `C06` and `C09`
start samples, and the mix peak). They now match the stems on `main`; that test was the one
failing of four.

The build still needs PipeWire's development files. On this host they are not installed and I
built against an unpacked copy (`PKG_CONFIG_PATH`); `sudo apt install libpipewire-0.3-dev`
removes the need.

## 7. Evidence

Under `qa/phase05/`, gitignored.

| File | SHA-256 |
|---|---|
| `stage_t0000.png` | `359d6855faeb5214550050ce24806536533cb16b018ccee0c016b66c4f57581a` |
| `idle_offline_3840x2160.png` | `359d6855faeb5214550050ce24806536533cb16b018ccee0c016b66c4f57581a` |
| `mask_sky.png` | `2989ca940901f8c49ee79d95045a2460f71ca43a4e8f1b39b699191871feb44e` |
| `mask_vignette.png` | `733de2b6533fa77d89ac8be23b92639854dc3a283c0c60f049cefbd534bafa9d` |

```sh
tools/snap-stage.sh
build/src/plesetsk-topol-m --self-check
build/src/plesetsk-topol-m --idle-match
python3 scripts/audit_runtime_gates.py --check-g3 --capture qa/phase05/stage_t0000.png --bits 8 \
  --mask vignette=qa/phase05/mask_vignette.png --mask sky=qa/phase05/mask_sky.png --out-dir /tmp/g3
tools/focus-smoke.sh
tools/check-stalls.sh -n 3
python3 tools/check-audio.py
```
