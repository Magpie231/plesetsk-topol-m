# Phase 5 to 8 preparation · scene, interactions and shaders (WO-013)

**Fable · 2026-12-16 · branch `phase05/scene-and-shaders`**
These are preparation notes. They are not a phase report and request no sign-off.
Host `black`: Plasma 6.7.4 (KWin, Wayland), Qt 6.11.2, Mesa RADV, RX 7900 XT, DP-1 3840×2160 @ 120 Hz.

`assets/processed/` is still empty on `main`, so everything below that needs assets was run
against a preview bake made with `scripts/process_plates.py --all --out-dir <scratch>` (exit 0,
"PASS Phase 4 file audit, 0 failures", 137 products; `assets/` untouched). The numbers must be
re-run on the signed Phase 4 products.

## 1. What needs a decision from the lead

| # | Item | Detail |
|---|---|---|
| D-1 | **Lid cross-blend figure (Phase 6, "≤ 5 % luminance delta")** | The plate swap itself measures 4.00 % on opening (pass) and 7.51 % on the C16 close (fail). The plain tick-to-tick change is 9.2 % and 15.2 %, but most of that is the lid's real change of projected area near the edge-on pose (§4.2). The gate does not say which of the two it means, and the close needs either a slower `angle_curve` through the edge-on pose or a wider blend. |
| D-2 | **Idle GPU budget (G.6, < 2 %)** | Not established. Other GPU work on this machine moved the baseline between 36 % and 49 % while I measured, more than the effect itself. Micro-life now redraws at 10 Hz (`--idle-hz`); the widget presents no frame at all with `--no-micro-life`. Needs a quiet machine. |
| D-3 | **Plate rig constants are not in the manifest** | The runtime needs the guard pivot and open angle, the P10 camera shift, the lid hinge and top heights, and the sabot plate scale (0.17). They are copied from `scripts/render_raw_plates_blender.py` into `src/app/scene.h` (`rig::`) and `scenebridge.cpp`. If a plate is re-rendered with other values the runtime will be wrong without any check failing. A `rig` block in `MANIFEST.json` would close this. |
| D-4 | **Smoke colour comes out brown** | The thermal LUT's cold end is `[0.167 0.063 0.022]` (× `peak_linear`), a dark red-brown. With all smoke colour taken from the LUT (CONTRACT §3.2) cooled smoke is brown, not grey (§5). If grey smoke is wanted, the LUT needs a smoke end or the contract needs to allow sky-lit scattering. |
| D-6 | **C12 does not fit the hull kinematics** | With 14.06 m/s at C06 and the tail clearing the collar when C08's occlusion ends (tick 1185), the hull is doing 19.4 m/s at C09 and has 10.6 m left to leave the canvas. It leaves at tick 1247. `C12` says 1464 ± 3, which would need an average of 4.6 m/s after ignition. I kept the first two constraints and a 15 m/s² boost and did not fit C12. Either C12 describes something other than the sprite leaving this canvas, or one of the three numbers needs changing. |
| D-5 | **Permanently mapped overlay and direct scanout** | The v1.9 D-5 design keeps a full-screen transparent overlay mapped. It costs no frames while dormant, but KWin may no longer hand a fullscreen game's buffer straight to the display on DP-1. Not measured. |

## 2. Verification

All commands run from the repository root. `A` is the preview bake directory.

| Check | Command | Result |
|---|---|---|
| Clean build | `rm -rf build/src && cmake -S src -B build/src -G Ninja && cmake --build build/src` | 0 compiler warnings, 0 errors, 50 steps. 13 shaders compiled to `.qsb`. |
| Unit and pipeline tests | `ctest --test-dir build/src` | 4/4 pass (`cues`, `audio`, `scene`, `pipeline`). |
| `CUES(t)` against Phase 1 | `tools/check-cues.py` | 12 of 12 envelopes agree to 0. |
| Audio, C16 from the cue params | `tools/check-audio.py` | 23 of 23 pass. C16 sits on tick 2362 with difference 0. The clock-gap criterion no longer exempts C00 and C09: the limit is 8.33 ms at every tick, and the longest gap in the run was 5.5 ms. |
| D-5 stalls | `tools/check-stalls.sh -n 3 -c -a A` | 3/3 runs: **0 GUI-thread stalls over 8.33 ms**, at C00, C09 or anywhere (§3). |
| G.5 readback | `plesetsk-topol-m --assets A --self-check` | Pass (§4.1). |
| Idle match | `plesetsk-topol-m --assets A --idle-match` | Pass: mean ΔE2000 0.014, 99th percentile 0.031 (§4.1). |
| Lid blend | `plesetsk-topol-m --assets A --lid-blend 427:1022` and `2362:2542` | Opening passes, closing fails (D-1). |
| Wet-puddle streak | `plesetsk-topol-m --assets A --relight-stats 1301` | Water film peak 1.153 linear (pass), dry concrete peak 2.728 (§5). |
| G.8 smoke | `tools/focus-smoke.sh` | **1 of 2 runs passed.** The first run counted 2 window activations during the sequence; the repeat counted 0. The script does not record which windows, and the desktop was in use by other sessions, so I cannot attribute them. In both runs: 0 `wl_keyboard.enter`, 0 `wl_pointer.enter`, keyboard interactivity 0 on all 4 surfaces, input region = `A05` only. Run without assets. |
| Native 4K asserts | `tools/snap-stage.sh -t 0` | Pass: widget buffer 3840×2160, device pixel ratio 1, HDR swap chain, offline frame 3840×2160. |
| Determinism | `--offline --tick 1301 --out` twice, with assets | Identical bytes. |
| G.9 Ban List | `grep -rnE 'refs/\|assets/motion_studies\|K00' src/`, `ldd`, GLSL review | 0 hits. No decoder library linked. No Blinn-Phong, no literal fire colour, no architecture drawn in GLSL. |

## 3. v1.9 D-4 and D-5

**D-4.** `planMix` and the Python reference in `tools/check-audio.py` read `audio_gain_db` and
`audio_fade_ms` from whichever cue carries them. Neither holds a C16 constant any more.

**D-5.** The overlay and both side-flash surfaces are created, mapped and drawn once at startup.
While dormant their output shader returns alpha 0, their input region is empty and no property
below them changes, so they present no frame. Going live is one property change. Nothing in the
overlay scene is ever hidden with `visible` or `opacity`: an unused plate has weight 0, so every
pipeline and texture exists from the first frame.

`tools/check-stalls.sh`, three silent full sequences with the preview assets, plus one run of
the old map-on-demand behaviour (`--map-on-demand`) for comparison:

| Run | Stalls > 8.33 ms | Longest clock gap | Frames while dormant | Widget / overlay frames (2542 ticks) |
|---|---|---|---|---|
| 1 | 0 | 3.1 ms | 0 | 2543 / 2543 |
| 2 | 0 | 3.0 ms | 0 | 2542 / 2543 |
| 3 | 0 | 3.0 ms | 0 | 2542 / 2543 |
| map on demand | 2 (25.0 ms at tick 0, 54.9 ms at tick 1186) | 54.9 ms | 0 | 2534 / 2534 |

Computing the scene state and re-evaluating the QML bindings costs 0.99 ms per tick on the GUI
thread on average, 1.9 ms at most.

One earlier run, taken while the machine's load average was 11, showed three gaps of 8.5 to
9.0 ms at ticks 289, 696 and 712 and dropped 174 widget frames. It did not recur in the four
full runs after it. I read it as machine load, but it is the only evidence I have of how the
sequence behaves under contention.

The first version of the smoke stalled the GUI thread for 9 to 18 ms from tick 1959 on: thirty
slices growing to 2,500 px added up to 110 megapixels of overdraw per frame. The slices now grow
to about 1,370 px (a third of the overdraw) and the shader stops before its lighting lookups where a slice is empty.

## 4. Phase 5: manifest loader and dormant scene

`src/app/assets.cpp` loads 120 of the manifest's files in 1.3 to 2.0 s on 12 threads and holds
497 MB of textures. It refuses any entry whose `transfer` is not `linear` and any albedo whose
`alpha` is not `premultiplied`. Albedo goes to the GPU as stored, as RGBA32F. `_height` is
decoded as `metres_min + v × (metres_max − metres_min)`. The texture holding `_matid` and
`_height` is sampled with nearest filtering. Sprites are cropped to their content box; the four
toggle plates and the sabots are reduced once with an area filter, since they are drawn far
below plate size. `--verify-assets` checks every file's sha256.

The dormant composition is `P00_sky` under `P02_pad_open`, with `P03_lid_closed` placed through
the hinge homography at 0°. The vignette is a smooth alpha feather (10 % left and right, 16 %
top, 7 % bottom) dithered by the existing blue-noise stage. Micro-life is three sub-pixel
effects driven by one clock that steps at 10 Hz: sky density drift (2.5 % peak to peak), canopy
sway on material 8 (at most 1.6 px at the tree tops) and a zero-mean ripple on the water film.

### 4.1 G.5 and the idle match

```
G.5(c) P03_lid_closed_albedo 1353x341 through RGBA32F: max error 0.0013 LSB16 over every texel (limit 0.5) PASS
G.5(a) edge texel (1769,1613) file=[3984 1637 1034 21845] gpu RGBA32F=[3984.00 1637.00 1034.00 21845.00] error 0.001 LSB16 (limit 1.0) PASS
G.5(c) P03_lid_closed_albedo 1353x341 through RGBA16F: max error 20.8330 LSB16 over every texel (limit 32.5) PASS
G.5(a) edge texel (1769,1613) file=[3984 1637 1034 21845] gpu RGBA16F=[3983.94 1636.98 1033.98 21839.67] error 5.333 LSB16 (limit 32.5) PASS
G.5(b) thermal LUT entry    0: file x peak=[5.03292 3.58898 2.39892] gpu=[5.03292 3.58898 2.39892] relative error 3.73e-08 (limit 1e-3) PASS
G.5(b) thermal LUT entry  341: file x peak=[0.88494 0.32524 0.05906] gpu=[0.88494 0.32524 0.05906] relative error 3.99e-08 (limit 1e-3) PASS
G.5(b) thermal LUT entry 1023: file x peak=[0.16726 0.06320 0.02204] gpu=[0.16726 0.06320 0.02204] relative error 5.29e-08 (limit 1e-3) PASS
G.5 upscale factors: 15 plates, largest 1.000 (P03_lid_closed_albedo), limit 2.0 PASS
idle match: P02 + P03 (closed), relighting off, against P01_pad_dormant over 4152153 pixels: mean dE2000 0.014 (limit 2), 99th percentile 0.031 (limit 5), worst 38.539 PASS
```

The file values in the self-check are read with a plain `QImage`, not through the loader. The
idle match compares scene-linear values, with micro-life and the vignette off. Its worst pixel
(38.5) is on the lid's outline, where the homography resamples a hard edge.

### 4.2 Lid blend

```
lid blend: ticks 427..1022: largest pop (second difference) 4.00 % at tick 473 (limit 5 %) PASS; largest plain tick-to-tick change 9.16 % at tick 471
lid blend: ticks 2362..2542: largest pop (second difference) 7.51 % at tick 2491 (limit 5 %) FAIL; largest plain tick-to-tick change 15.17 % at tick 2494
```

Both figures are the luminance sum of the lid plates alone, at half size. The lid is edge-on to
the camera at 34.1°. `P03` is used below that angle, `P04` above it, and `P05` is cross-blended
in within ±12°. Near edge-on the lid's projected area changes by about 10 % per degree, and the
cues move it about 1° per tick there on opening and faster on closing.

## 5. Phases 6 and 7: what exists

| Item | State |
|---|---|
| Hover fade-in 200 ms, Click 1 guard flip with clack, 2.0 s auto-close, Click 2 commit, clicks ignored while launching | Implemented in `TriggerMachine` and unit-tested. Wired to the `A05` pointer area. **Not tried by hand with a real pointer**; only the state machine tests and offline stills at six guard angles. |
| Guard and lid as projective hinges | Both are plane homographies from the Phase 1 camera, not 2D rotations. The guard card is hinged on the pin axis. |
| Lid 142.3° stop, 143.5° overshoot, C16 close | Angle from the cues' `angle_curve`. |
| Mortar ejection, C08 collar occlusion | 14.06 m/s on the axis, hull clipped below the collar's front rim while `occlusion` is set. Hull leaves the canvas at tick 1247, not at C12 (D-6). |
| Five sabots | Seeded, fixed-step gravity and quadratic drag, tumble, 180° shutter blur. They are small and dark in the stills; not judged against the reference. |
| PBR relighting | GGX, height-correlated Smith, Schlick, sphere lights by representative point. Highlights are bounded by source radiance × Fresnel. One bounce from the lit apron. Quarter-size height-field shadow march, 32 steps. |
| Fireball, six-way smoke, spill | Every fire and smoke colour is a `thermal_lut` lookup × `peak_linear`. |
| Fog | Amount capped at 0.15 in the shader, so at least 85 % of edge contrast survives. Not measured on the mast and treeline. |
| Shockwave ≤ 6 px, haze ≤ 2 px, micro-impulse | In the output shader. Shock and haze bend the widget buffer only; the impulse is a sub-pixel offset on both surfaces. The clamps are in `Pipeline.qml`. |
| Draw lists | `BaseScene.qml` on the widget, `FxScene.qml` on the overlay. No item is in both. |

At C10 (tick 1301), widget draw list only, before bloom: water film peak 1.153 linear with
colour `[1.867 1.003 0.542]`; dry concrete peak 2.728. The emitter is lit from 3/8 of its radius
above the apron, because the cue's sphere is centred on the ground.

**None of this is calibrated against the reference.** The light gain (12), the smoke growth,
the fog amount, the spill gain and the emissive gain of the `ПУСК` legend are starting values
in `scenebridge.cpp`, `scene.cpp` and the QML. I looked at offline stills at nine ticks and they
read as a launch, but I did not compare any of them with the reference frames, and I did not
watch a live run for motion quality.

## 6. Other findings

- `P08_toggle_housing` includes the lever in its off position, and `P11_switch_thrown` is drawn
  over it. Both levers are visible once the switch is thrown.
- In the offline `frame(t)` render both draw lists share one buffer, so shock and haze also bend
  the hull and smoke there. On the live surfaces they do not.
- The hull is drawn on the overlay and therefore always in front of the open lid.
- Each texture is also held in system memory for the life of the process (497 MB).
- `src/README.md` asks for `libpipewire-0.3-dev`. On this host I built against headers unpacked
  in a scratch directory.
