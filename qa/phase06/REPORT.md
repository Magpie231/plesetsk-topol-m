# WO-016 · Phase 6 polish and verification

**Owner Fable · 16 December 2026 · for Astra 6.3's audit**

Branch `phase05-07/scene-calibration` from `main` `5d5e960`, Contract v1.11, against the
signed `assets/processed/` on `main` (default asset directory, no `--assets`).

**Result: 4 of the 6 Phase 6 items are verified, 2 are verified only in part.** The parts I
could not verify are the live pointer behaviour of the trigger (no Wayland input-injection tool
on this host) and the sabot match to S03, which I can only show side by side.

## WO-019 update · lid hinge (Lead visual QA item 1)

**Fable · 16 December 2026 · branch `phase06-09/polish-and-breakout`.** This section replaces
what the rest of this report says about where the open lid sits. Everything else below is the
WO-016 text, unchanged and still on the WO-016 build.

**Result: the lid now hinges at the left hinge `A02` and swings left, and both cross-blends
pass.**

- **Cause.** `P04_lid_open` was drawn through its own content box centred on the sensor, so the
  open plate sat shifted right of the hinge. `Lid::setOpenPlateBox()` now takes the plate's
  content box from the manifest and `Lid::pose()` moves the open plate back by that shift
  (`src/app/scene.cpp`, `scenebridge.cpp`). No asset was changed.
- **`--lid-blend 427:1022`** (opening, lid plates only): largest pop 2.82 % at tick 445, limit
  5 %: **PASS**.
- **`--lid-blend 2362:2542`** (closing): largest pop 3.03 % at tick 2494, limit 5 %: **PASS**.
- **`test_scene`** passes; `--idle-match` is unchanged at mean ΔE2000 0.014 (limit 2).
- **Stills** (3840×2160, as seen over a black desktop; PNGs are git-ignored, so sha256 prefixes):

  | File in `qa/phase06/` | Tick | sha256 |
  |---|---|---|
  | `lid_t0445.png` | 445 (cross-blend) | `800390542af28aa2` |
  | `lid_t0600.png` | 600 | `4a5d2c1f026aaaa7` |
  | `lid_t0760.png` | 760 | `4b9873e1137bb567` |
  | `lid_t1000.png` | 1000 (open) | `7185841dbd6ff9e5` |
  | `lid_t2475.png` | 2475 (closing) | `bce42ec3461042cc` |
  | `lid_left_hinge_vs_S01.png` | reference frames 113, 120, 150, 206 beside the four opening stills | `3455c20dceae28f9` |

  I looked at the sheet: in all four pairs the lid stands on the left of the silo mouth and
  leans left, as in the reference. I did not measure the lid's angle against the reference.
- **Not rechecked on this build:** the trigger, the sabots and frame-drop recovery (§2, §4, §5).
  The offline cue trace was rerun and still passes (C06 −1 tick, C07 and C08 +0).

---

| Phase 6 item | Result |
|---|---|
| Trigger per CONTRACT §7.2 | **Part.** State machine passes in the unit test; live hover and clicks not exercised |
| Lid swing and edge-on swap, pop ≤ 5 % both ways | **Pass.** Opening 2.82 %, `C16` closing 3.12 % |
| Mortar ejection, C06 shock ≤ 6 px | **Pass** (unit test and envelope) |
| Sabot strips | **Part.** Count, ballistics and determinism pass in the unit test; fidelity to S03 is a visual comparison only |
| Determinism and frame-drop recovery | **Pass** |
| C00–C08 within `tol_ticks` in an offline cue trace | **Pass**, with `C03` not observable |

## 1. Changes in this work order

- **Lid plate swap (v1.10 D-1).** `Lid::kEdgeBlendDeg` is 20° (was 12°). Measured with
  `--lid-blend`, which renders the lid plates alone every tick and reports the largest second
  difference of the luminance sum:

  | Range | Pop (second difference) | Limit | Plain tick-to-tick change |
  |---|---|---|---|
  | Opening, ticks 427–1022 | **2.82 %** at tick 445 | 5 % | 9.29 % at tick 512 |
  | `C16` closing, ticks 2362–2542 | **3.12 %** at tick 2475 | 5 % | 11.68 % at tick 2472 |

  With 12° the closing figure was 7.51 % (fail). 28° gave 3.18 % / 2.17 %; I kept 20° because
  it is the narrower blend that passes both. The plain change includes the lid's real change
  of projected area and is not the gated figure.
- **One lever when thrown (WO-013 §6, O-3).** `P08` shows the lever in its off position and
  `P11` draws it thrown, so both were visible. At load time the loader now builds a second
  housing plate, `housing_clear`, in which the half of the bezel the off lever lies over is the
  mirror image of the other half (albedo, normal with x negated, roughness, AO, height, metal,
  material id). The mirror axis is found from the material ids above the pivot. Once the switch
  is thrown the scene draws `housing_clear` under `P11`. No file in `assets/` changes.
  Stills: `qa/phase06/trigger_armed.png`, `qa/phase06/trigger_thrown.png`, and the two crops
  together in `qa/phase06/lever_armed_vs_thrown.png`. Reviewed by eye: one lever in each.
- **New checks in the binary:** `--cue-trace` and `--inject-stall <tick>:<ms>` (below).

## 2. Trigger (CONTRACT §7.2)

- `test_scene` drives `TriggerMachine` through the whole sequence and passes: hidden clicks
  ignored, 200 ms fade-in, Click 1 opens the guard and a second click while it is still moving
  is ignored, auto-close 2.0 s after hover exit, Click 2 commits and throws the switch, clicks
  during the launch are ignored, reset at the end.
- `tools/focus-smoke.sh` on the clean build: 0 window activations, 0 `wl_keyboard.enter`,
  0 `wl_pointer.enter`, keyboard interactivity 0 on all 4 layer surfaces, and exactly one
  non-empty input region, the widget's, equal to `A05` (3360, 1836, 384, 216).
- **Not verified: live pointer hover, Click 1, the 2.0 s auto-close, Click 2 and
  ignore-during-launch with a real pointer.** This host has no Wayland input-injection tool
  (`xdotool` is X11 only), and I did not take over the pointer of a desktop in use. The guard's
  projective hinge and motion blur were last looked at in WO-013 stills; nothing in that path
  changed here apart from the lever plate.

## 3. Offline cue trace

`--cue-trace` steps the scene models one tick at a time and reads, from the state itself, the
tick at which each cue first shows. It does not read the cue's own tick.

| Cue | Cue tick | tol | Observed | Error | What was observed |
|---|---|---|---|---|---|
| C00 commit | 0 | 1 | 0 | 0 | sequence clock origin |
| C01 trigger_fade_out | 0 | 3 | 0 | 0 | trigger opacity leaves 1 |
| C02 hydraulics_start | 24 | 1 | 24 | 0 | hydraulics gain leaves 0 |
| C03 lid_unlatch | 48 | 3 | — | — | nothing to observe |
| C04 lid_swing_begin | 427 | 3 | 427 | 0 | lid angle leaves the closed pose |
| C05 lid_open_stop | 921 | 3 | 921 | 0 | lid angle reaches its peak |
| C06 mortar_ejection | 1022 | 1 | 1021 | −1 | hull appears and moves |
| C07 sabot_separation | 1147 | 3 | 1147 | 0 | first sabot strip visible |
| C08 hull_clears_collar | 1166 | 3 | 1166 | 0 | collar occlusion leaves 1 |

`C03` is a hold in the cue table (`pre_swing_hold_ticks`) and the lid model does not move before
`C04`, so the scene has no state that marks it. C00 is the clock origin by construction, which
makes its row a statement of the convention, not a measurement.

## 4. Mortar ejection and sabots

- `test_scene` passes: hull velocity and acceleration from the Phase 1 figures, 5 strips with
  the locked stagger, gravity × `px_per_m`, quadratic drag, spin decay, and identical paths from
  two independently built `Sabots` objects.
- `shock_px` peaks at 6.0 and is non-zero on ticks 1023–1233 (C06 and C09 rings together); the
  pipeline also clamps it to 6 px.
- **Fidelity to `aLLJIVimP7M` S03 is a visual comparison only.** S03 is a different camera
  from the stage composition, so the locked `tracks_s03_px` cannot be compared in pixels with
  the render. `qa/phase06/sabots_vs_S03.png` puts S03 f0608 and f0614 beside ticks 1200 and 1233.
  What I see: the strips are thin dark arcs of similar apparent size to the reference and fan
  outwards and upwards as they do there. In the render they are fewer in view at tick 1233 and
  sit lower and closer to the lid than in f0614.

## 5. Determinism and frame-drop recovery

- Two offline renders of tick 1200 are byte-identical, PNG and EXR
  (`qa/phase06/det_a.*`, `det_b.*`).
- `--inject-stall 600:50` blocks the GUI thread once for 50 ms at tick 600 in a live run and
  logs where the next poll lands: *"next poll 0.46 ms after the stall ended is at tick 606, the
  clock asks for tick 606: PASS"*. Six ticks were skipped and the state is the clock's.
  The scene state is a pure function of the tick, so the frame drawn after the stall is the
  one an unbroken run draws at tick 606. I did not capture that frame to compare it.

## 6. Evidence

All under `qa/phase06/`, gitignored.

| File | SHA-256 |
|---|---|
| `trigger_armed.png` | `c10efeb3642d638bb33d312ae7eb520aa7fec39122d8593742d9ee8a3f8fd16c` |
| `trigger_thrown.png` | `9adb8a213baec23332037b2a1e676d292a6425cfe3acd7182756a02a7b66b063` |
| `lever_armed_vs_thrown.png` | `7f38093d569aedde9195150e6f7dd7e823d8adc3f2b722a2acca8ae947b0e915` |
| `det_a.png`, `det_b.png` | `ae55cff82ebcff51c1ec69c3c01da662350d2fb72b4e1899e0064429838e9acc` |
| `det_a.exr`, `det_b.exr` | `d580125a5a890050da54c1e7c846a72cf1d65909d914006a85abddd19db6c32b` |
| `sabots_t1233.png` | `cdc2cd84751c95b5c9c463bd299495e8782530f976b216ba1d1eb12761236d1f` |
| `sabots_vs_S03.png` | `637f99e934f5ef7c4e981a11280da8194cb031b352c019553eebdae374589901` |

Commands, from the repository root:

```sh
build/src/plesetsk-topol-m --lid-blend 427:1022
build/src/plesetsk-topol-m --lid-blend 2362:2542
build/src/plesetsk-topol-m --cue-trace
build/src/plesetsk-topol-m --offline --tick 0 --trigger 116 --thrown --out qa/phase06/trigger_thrown.png
build/src/plesetsk-topol-m --no-audio --fire-after 3000 --quit-after-sequence --inject-stall 600:50
tools/focus-smoke.sh
```
