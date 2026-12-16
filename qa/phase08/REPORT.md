# WO-019 · Phase 8 breakout and side-monitor flash

**Owner Fable · 16 December 2026 · for Astra 6.3's audit**

Branch `phase06-09/polish-and-breakout`, Contract v1.11, host `black` (KWin 6.7.4 Wayland,
Qt 6.11.2, `DP-1` 3840×2160 at 120 Hz with HDR, `HDMI-A-1` and `DP-2` at 60 Hz).

**Result: 8 of the 10 items are verified. G.8 is verified only by the smoke test: the full
typing and click run was disturbed twice and is not established. G.6 is a CPU pass with GPU
time not measured. Two things need a Lead decision: the side flash ends in a one-frame cut at
C12, and the dormant side surface takes `DP-2` off direct scanout.**

The host was in use during all live runs (other agents building, the user working). Live
screenshots show the user's windows, so they stay in `~/.cache/plesetsk-topol-m/wo019/shots/`
and are not in git; this report gives their sha256 prefixes. PNG and EXR files under `qa/` are
git-ignored as before.

| # | Item | Result |
|---|---|---|
| 0 | WO-018 dither sampler rename, G.3 | **Pass** (offline, OpenGL) |
| 1 | Widget/overlay alignment, offset pattern | **Pass**, 0 px on 8 of 15 marks; 7 were hidden |
| 2 | No double draw, base against effects | **Pass** |
| 3 | Zero-halo breakout, `#000000` `#FFFFFF` `#FF8800`, panels | **Pass** on the test window; panel checked by eye only |
| 4 | Spill G.3 banding | **Pass**, 0 constant blocks |
| 5 | Side flash: edges, window, dither, rate, sync | **Pass**, with the C12 cut as a finding |
| 6 | G.8 focus and click-through | **Smoke test passes; full run not established** |
| 7 | G.6, four surfaces | **CPU pass; GPU time not measured** |
| 8 | Dormant after C17 | **Pass** |
| 9 | Direct scanout observation | **Observed; finding on `DP-2`** |

## 0. Dither sampler rename (WO-018)

`output.frag` declares `layout(binding = 4) uniform sampler2D blueNoiseTex` and `Pipeline.qml`
binds `property var blueNoiseTex`. Binding 4 is kept. The offline renderer runs on OpenGL
(`main.cpp` selects it for `--offline`), which is the backend the fault was on.

- Offline stills are byte-identical before and after the rename (tick 1301:
  `d8461c19fc781081` both times), so the WO-016 binding order had already made the sampler
  read the right texture here; the rename removes the dependence on that order.
- G.3 after the rename: sky 0 constant 9×9 blocks of 3 901 691, vignette 0 of 166 763, smoke
  dissipation (tick 1850) 0 of 7 370 663.
- I did not trace the GL calls myself to confirm that Qt's lookup of `blueNoiseTex` now
  succeeds; Astra's `apitrace` method in `qa/phase05/AUDIT.md` would show it.

## 1. Alignment

New `--align-marks dx,dy`: the widget draws 15 one-pixel green crosses, the overlay draws the
same crosses in magenta displaced by `dx,dy`. With `--align-marks 7,5`, one desktop screenshot:
every measured magenta cross is exactly (7, 5) from its green cross, **error 0 px**, on 8
marks. The other 7 green marks were under open windows (the widget is a bottom-layer surface)
and could not be measured. Shot `align.png` `4d78eb6d1f5431f3`.

## 2. No double draw

Tick 1301, scene-linear EXR before bloom: the effects list alone, the base list alone, and the
full frame.

- `fx + (1 − α_fx) · base` against the full frame: largest absolute difference 0.036, 99.9th
  percentile 0.0008; 183 of 8 294 400 pixels differ by more than 1 %, the worst by 5 %. They
  are half-float rounding at the brightest edges. Drawing anything twice would show as whole
  regions of doubled light.
- The effects still has no pad in it: beyond 2600 px from the emitter, where its alpha is 0,
  its colour is 0.
- Coverage: effects 5 667 481 px, base 8 152 054 px.

Files: `c10_fx_only.exr` `4cd04236e69c1cc9`, `c10_base_only.exr` `30462c14efcfe0ea`,
`qa/phase07/c10_pre_bloom.exr` `0c60d80cdd443e38`.

## 3. Halo

**Live.** A 1500×900 window with six vertical bands (`#000000`, `#FFFFFF`, `#FF8800`, twice)
was placed under the plume on `DP-1` for one sequence and the desktop was captured at about
ticks 1140, 1560, 1750 and 2000. For every pixel on a breakout edge (neither pure band colour
nor well inside the effect) I compared its luminance with the brightest and darkest pixel of
band or effect interior within 30 px. A halo is an edge pixel outside that range by more than
8 codes.

| Shot | Band | Edge pixels | Brighter than both sides | Darker than both sides |
|---|---|---|---|---|
| ~1140 (hull) | black / orange | 3 644 / 3 644 | 0 / 0 | 0 / 0 |
| ~1560 (fire and smoke) | white | 2 388 | 0 | 0 |
| ~1750 (smoke) | black / white / orange | 2 941 / 6 595 / 13 183 | 0 / 0 / 0 | 0 / 111 / 0 |
| ~2000 (thinning) | black / white / orange | 5 872 / 7 434 / 10 921 | 0 / 0 / 0 | 0 / 0 / 0 |

**No bright halo anywhere.** The 111 darker pixels over white at ~1750 (1.7 % of that band's
edge, worst 19 codes) sit where a dark crease of the smoke meets the edge; I looked at the
picture and see no fringe. Sheet `halo_live_test_window.png` `506e8a8080bad770`.

**Offline.** The overlay's own RGBA at ticks 1700, 1150 and 1233, partly covered pixels
against the fully covered ones beside them: median luminance ratio 1.00, 1.00 and 0.91; 0.20 %,
0 % and 0.18 % are more than twice as bright. Composites over the three colours:
`halo_over_test_colours.png` `e5fc89e27c03a224`.

**Panels.** `DP-1`'s bottom panel was under smoke and fire in the live shots at about ticks
1300 and 1700 (`live_t1300.png` `957b0b14d5f806d8`). The effect draws over it and I see no
outline. I did not measure it.

## 4. Spill

Tick 1301, effects only, over black; mask = pixels where the overlay's alpha is at most 2 of
255 and light is added, eroded by 7 px (2 399 543 px).
`audit_runtime_gates.py --check-g3 --mask spill_falloff=…`: **0 constant 9×9 blocks of
2 336 575, PASS.** The spill is radial about the emitter: mean 8-bit level 3.35, 3.11, 2.84 in
rings at 1300–1600, 1600–2000, 2000–2600 px, and 3.16, 3.16, 3.11, 3.16 in four sectors of the
ring at 1500–1900 px. Mean colour (4.0, 3.1, 2.0): amber. The spill is faint by design (gain
0.03), at most 6 codes here.

## 5. Side flash

- **Edges.** Log: `DP-2 … inner edge direction (1,0)`, `HDMI-A-1 … (−1,0)`, from output
  geometry at run time. Live shot at about tick 1300, light added against the idle shot, by
  column: `HDMI-A-1` 125.6 at its right edge falling to 7.7 at its left; `DP-2` 98.4 at its
  left edge falling to 7.4 at its right. Correct on both.
- **Window.** Live at tick 1186, dormant at tick 1464, on both, in every run.
- **Dither.** Same shot: 0 constant 9×9 blocks among the 25 560 lit blocks on each output.
- **Rate.** The gradient follows the `light` envelope: one rise and one fall, largest change
  per tick 1.3 % of peak. With the cut below that is 1 flash in 2.3 s. Limit 3 per second.
- **Sync.** Both surfaces went live in the same GUI-thread poll as tick 1186. Their longest
  frame gaps in three clean runs were 17.2–18.0 ms against a 16.7 ms refresh, so within one
  refresh. I did not measure photons.
- **Finding: the flash ends in a cut.** `sideWanted()` is C09 ≤ tick < C12, as specified, but
  at C12 the `light` envelope is still 0.564. The side gradient drops from 56 % to 0 in one
  frame. I left it as specified. Options for the Lead: fade over about 20 ticks before C12, or
  keep the surfaces live until `light` reaches 0 at tick 1680.

## 6. G.8

- **`tools/focus-smoke.sh`: PASS.** 0 window activations during the sequence, 0
  `wl_keyboard.enter`, 0 `wl_pointer.enter`, keyboard interactivity 0 on all 4 layer surfaces,
  one non-empty input region and it is A05 (3360, 1836, 384, 216).
- **`tools/check-g8.py` (new): not established.** It puts a full-screen catcher on `DP-1`,
  types 200 characters at 20 per second and clicks 10 points through uinput while the overlay
  is live.
  - Run 1: 200 of 200 characters in order, 0 focus losses, 9 of 10 clicks within 1 px. The
    tenth arrived displaced and one extra press arrived: the physical mouse was being used.
    That is a fail by the script's rule, and its log was overwritten by run 2.
  - Run 2: the catcher lost focus 4 times because the machine was in use. **Some of the test
    characters were typed into another window of the user's.** The user has been told.
  - After that I added guards: a key is sent only while the catcher is active, a button only
    when the catcher reports the pointer on the aimed point, otherwise the run stops with exit
    status 3. I have not rerun it; it needs about 30 s with nobody at the keyboard and mouse.

## 7. G.6

Three clean live runs, no captures (a desktop screenshot stalls presentation for about 50 ms,
so runs with screenshots are not used here):

| Surface | Frames in 2542 ticks | Longest frame gap, three runs |
|---|---|---|
| Widget, `DP-1` 120 Hz | 2542, 2543, 2543 | 13.1, 10.1, 10.4 ms |
| Overlay, `DP-1` 120 Hz | 2542, 2543, 2543 | 13.1, 10.1, 10.1 ms |
| Side, `DP-2` 60 Hz | 144, 144, 144 | 17.5, 17.6, 17.5 ms |
| Side, `HDMI-A-1` 60 Hz | 143, 142, 142 | 17.7, 17.2, 18.0 ms |

- `QSG_RENDER_TIMING=1` on the first run: sync and render are 0 ms (Qt logs whole
  milliseconds) on every frame of all four surfaces; the rest of each frame is the wait for
  the display.
- No frame was lost on the hero surfaces: one per tick. Each run has one late presentation of
  10–13 ms, at a different tick each time (1715, 1499, 70 and 1583), followed by a short one.
- GUI thread: 0 stalls over 8.33 ms, scene cost per tick mean 0.91 ms, longest 1.73 ms.
  `tools/check-stalls.sh -n 3`: 3 of 3.
- **GPU time is not measured**, as in WO-016: I have no GPU timer. The evidence is indirect
  (every tick presented).
- The stall, frame and audio runs were made before the sampler rename of §0. The rename does
  not change the rendered output (§0), and I did not repeat the live runs after it because the
  user needed the desktop.

## 8. Dormant after C17

Log in every run: `overlay dormant at tick 0` after C17, 0 frames presented while dormant on
the overlay and both sides. Live shot 3.3 s after C17: the overlay area shows the user's
windows with nothing left of the effect, and both side outputs are back to their idle content
(added light 0.0 in every sampled column). I could not diff `DP-1` pixel for pixel against the
idle shot because the windows on it changed during the run.

## 9. Direct scanout

Read with `drm_info` (no root), sampling the active plane of each output for 2 s:

| State | `DP-1` | `HDMI-A-1` | `DP-2` |
|---|---|---|---|
| No widget | 3840×2160 AB48 | 1920×1080 AR30 | **1080×1920 AB24** |
| Widget idle, overlay and sides mapped but dormant | same | same | **1920×1080 AR30** |
| Sequence live | same | same | 1920×1080 AR30 |
| After exit | same | same | 1080×1920 AB24 |
| Widget idle with `--map-on-demand` | same | same | 1080×1920 AB24 |

- **Finding.** Without the widget, `DP-2` shows a portrait 1080×1920 buffer; with the dormant
  side surface mapped, KWin shows its own composited 1920×1080 buffer instead. So the mapped
  but fully transparent side surface costs `DP-2` its direct scanout for as long as the widget
  runs. `--map-on-demand` keeps it, at the price of mapping the surfaces at C00 and C09, which
  v1.9 D-5 ruled out because of the stall. Lead decision.
- I infer "direct scanout" from the buffer's size and format; `drm_info` does not say whose
  buffer it is.
- `DP-1` and `HDMI-A-1` were composited in every state, so this run says nothing about them. I
  did not test a full-screen opaque client on `DP-1` (a game or a video); by the same
  mechanism the dormant overlay would be expected to block its direct scanout too.
- The app uses no screen capture of its own.

## Evidence

Logs in `~/.cache/plesetsk-topol-m/wo019/logs/`: `align.log`, `measures.json`, `g3_spill.log`,
`bands_halo.json`, `liveshots.json`, `side_flash_rate.log`, `focus_smoke.log`, `g8.log` (run
2), `timing.log`, `g6_timing.log`, `timing_run2.log`, `timing_run3.log`, `check_stalls.log`,
`scanout.log`.
