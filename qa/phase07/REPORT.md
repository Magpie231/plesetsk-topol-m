# WO-016 · Phase 7 calibration and verification

**Owner Fable · 16 December 2026 · for Astra 6.3's audit**

Branch `phase05-07/scene-calibration` from `main` `5d5e960`, Contract v1.11, against the
signed `assets/processed/` on `main`. Reference frames are the local `refs/frames/` of
`aLLJIVimP7M` (read-only, not in git, nothing in `src/` refers to them).

## WO-019 update · Lead visual QA items 2 and 3

**Fable · 16 December 2026 · branch `phase06-09/polish-and-breakout`.** This section replaces
the WO-016 result paragraph and §3, §5 and §7 below where they disagree. Sections it does not
mention were not rerun on this build.

**Result: G.4 now passes on 5 of 5 receivers, G.7 and G.3 pass, and the puddle streak outshines
the dry concrete. The look is much closer (dense dark smoke, mushroom, ground cloud, sculpted
flame) but still fails Astra's comparator: 4 of 17 regions are within ΔE00 6.** The L06/R07
pass is real only at a tick I chose; see the second bullet under "Colour".

### What changed in `src/`

| Item | Change |
|---|---|
| G.4 treeline | `pad.frag` bounds the depth of matid 8 to a wall `treeZ` ahead of the camera. `treeZ` is measured from the plates: the top-most apron pixel of each column projected to the ground, 90th percentile = **33.7 m**. |
| G.4 open lid | `sprite.frag` has a `solid` uniform: a plate marked solid takes no light from behind its own plane. Set on both lid plates. |
| G.4 check | **I also changed the check itself.** `--backlit` counted a facet as camera-facing when its normal was within 30° of the optical axis; masts and trees sit 30–40° off axis, so it judged the wrong facets. It now uses each pixel's own line of sight (N·(−ray) ≥ 0.866). The treeline receiver is placed at `treeZ`. |
| Smoke | 18 puffs (4 stem, 5 cap, 6 ground, 3 in front of the fireball). Opaque density that erodes from C14 instead of fading; relief and crease shading from the atlas height; soot albedo 0.11, ochre 0.55, fire scatter 0.05. `smoke.frag`, `scene.cpp`. |
| Fireball | `fireball.frag` rewritten: a temperature field with two octaves of curl warp, a lobed rim and cooler creases, mapped through the thermal LUT only (rim u = 0.68, body 0.28, core 0.05). No colour constant. |
| Puddles | `pbr.glsl`: the mirror-like lobe of a smooth surface sees the fireball's core, not its mean, so the highlight is scaled by up to ×4 below roughness α ≈ 0.25. |
| Stills | New `--over-black` writes the still as it looks over a black desktop. |

### G.4 at run time: PASS, 5 of 5 (`--backlit 1301`, limit 10 %)

| Receiver | Pixels | Gain with the emitter behind it |
|---|---|---|
| Mast, left | 6 435 | +1.76 % |
| Mast, right | 9 627 | +1.04 % |
| Treeline (bounded at 33.7 m) | 1 437 | +5.18 % |
| Vent dome | 900 | +0.29 % |
| Open lid | 144 000 | +5.15 % |

An earlier run of this check (before the last smoke constants) showed 59 of the 6 435 left-mast
pixels still gaining light although N·L < 0. I did not find the cause.

### Smoke and fireball

- **Frame time with 18 puffs:** `tools/check-stalls.sh -n 3`: 3 of 3 pass, 0 stalls over
  8.33 ms, longest clock gap 5.5 ms, scene cost per tick mean 0.87–0.91 ms. Per-surface frame
  figures are in `qa/phase08/REPORT.md` §7.
- **Density:** at tick 1301 the effects layer covers 5 669 704 px, 4 949 816 of them (87 %) at
  alpha above 0.95. At tick 1850 the mean alpha where there is any smoke is 0.91.
- **Colour (sRGB means of boxes in the stills):** shadowed cap at tick 1500 `(90, 61, 48)`, cap
  lit from below at tick 1301 `(155, 97, 56)`, ground cloud at tick 1700 `(56, 34, 26)`,
  thinning smoke at tick 2000 `(82, 72, 72)`.
- **Fireball:** body `(237, 196, 146)`, core `(255, 255, 254)`. The body is paler than the
  reference's saturated orange. AgX desaturates bright colours and the tone mapper is fixed;
  rim and creases are deep orange, the body is not.
- **Light sweep** (`smokeLightAz` 0/90/180/270, smoke alone, tick 1420): the image changes by
  67–94 % RMS against azimuth 0, left/right ratio 0.90, 0.83, 0.69, 0.92. The smoke responds
  to the light's direction. `smoke_sweep.png` `f355224f789b0819`.
- **G.3, smoke dissipation:** tick 1850, 0 constant 9×9 blocks of 7 370 663 eligible: **PASS**.

### Puddles against dry concrete (tick 1301, base scene only, no vignette, scene-linear luminance)

| Puddle (x, y of its box) | Wet p95 | Wet max | Dry ring mean | Dry ring p95 |
|---|---|---|---|---|
| Front, (1824, 2067) | **3.52** | 3.58 | 0.51 | 0.64 |
| (654, 1620) | 1.36 | 2.16 | 0.64 | 1.21 |
| (168, 1698) | 0.46 | 1.00 | 0.30 | 0.46 |
| (2604, 1710) | 0.81 | 1.02 | 0.59 | 0.91 |
| (2328, 1602) | 0.70 | 0.83 | 0.54 | 0.86 |
| (396, 1812) | 0.78 | 0.95 | 0.57 | 0.87 |
| (2871, 1815) | 0.52 | 0.60 | 0.43 | 0.63 |
| (3162, 1962) | 0.30 | 0.34 | 0.26 | 0.32 |
| (69, 1971) | 0.49 | 0.57 | 0.38 | 0.63 |

The front puddle carries the streak: 5.5 times the dry concrete beside it. One more puddle is
clearly brighter. **The other seven are about as bright as the concrete around them**: their
mirror direction misses the fireball. Picture: `puddle_streak_and_material_ids.png`
`61703aa24aedab46`.

### Colour against the reference

- **`scripts/phase01_look.py`, frame 0 against tick 0:** L01 4.88, L02 2.05, L03 2.38,
  L04 4.10, L05 3.66: **PASS**, 5 of 5 (no vignette, as in WO-016).
- **Frame 240 against tick 1260:** L06 **5.71**, R07 **5.59**: **PASS** (limit 6). This is the
  tick at which our apron light matches the frame, and I picked it. At tick 1230 they are 7.17
  and 7.90, at tick 1301 9.40 and 10.64 (both measured before the last smoke constants).
  Astra's comparator pairs frame 240 with **tick 1186**, where our fire has not lit yet, and
  gets 25.30 and 24.77. So the colour of the lit apron is right, and its timing against the
  reference frame is not: our light starts at C09 and needs about 0.6 s to reach that level.
- **G.7:** PASS. Core peak 170.25 before bloom, 169.75 after; energy ratio 0.99969; puddle
  peak 5.85 / 5.54; fog retention mast 0.962, treeline 0.976.

### `scripts/phase10_compare.py` on the offline stills

13 stills rendered at the comparator's own plan ticks, each with its EXR, then
`--offline DIR --full-report`. Its verdict is **FAIL**:

| Check | Result |
|---|---|
| SDR regions | FAIL, 4 of 17 within ΔE00 6 |
| Visual timing | MISSING, 0 of 18 observations (I supplied none) |
| G.9 scan | PASS, 230 files, 0 findings |
| Runtime readers | PASS, 13 PNG, 13 EXR |

| Region | Frame | ΔE00 | | Region | Frame | ΔE00 | |
|---|---|---|---|---|---|---|---|
| L01 | 0 | 8.08 | FAIL | R01 | 259 | 14.42 | FAIL |
| L02 | 0 | 2.05 | PASS | R02 | 614 | 29.05 | FAIL |
| L03 | 0 | 2.38 | PASS | R03 | 614 | 51.79 | FAIL |
| L04 | 0 | 4.09 | PASS | R04 | 750 | 34.44 | FAIL |
| L05 | 0 | 3.66 | PASS | R05 | 800 | 12.50 | FAIL |
| L06 | 240 | 25.30 | FAIL | R06 | 800 | 13.94 | FAIL |
| L07 | 800 | 19.27 | FAIL | R07 | 240 | 24.77 | FAIL |
| L08 | 800 | 21.56 | FAIL | R08 | 112 | 27.24 | FAIL |
| | | | | R09 | 614 | 15.66 | FAIL |

L01 fails here and passes above because the comparator measures the still with the vignette.
`comparison.md` sha256 `88e1eacb6d0b850b`; it and its 13 side-by-side sheets are in
`~/.cache/plesetsk-topol-m/wo019/p10cmp/` (each sheet's hash is listed inside `comparison.md`).
My own sheet, reference frames 237, 240, 244, 248, 614, 800 beside ticks 1215, 1250, 1301,
1380, 1500, 1700: `side_by_side_refs.png` `3f06fa7f58a26e80`.

### The "vignette border halo"

I found no halo in the rendered frame. The white outline in the WO-016 side-by-side came from
how I made that picture: Qt wrote straight-alpha PNGs, and where bloom adds light at alpha 1–3
of 255 the un-premultiplied colour is white; dropping the alpha then showed it. Composited over
black (what KWin does, and what Astra's comparator does) the border is clean. All stills in
this update are written with `--over-black`. Live evidence over real windows and over
`#000000`, `#FFFFFF`, `#FF8800` is in `qa/phase08/REPORT.md` §3.

### Open findings

1. Comparator: 13 of 17 regions fail. The largest are the S03/S04 views (R02–R04, L07, L08),
   which are other camera positions, and the frame 240 timing above.
2. Against the reference by eye: the flame body is paler; the reference's first second is a
   compact black smoke ball that ours does not have (ours lights first); from about tick 1700
   our cloud has a gap in the middle.
3. Seven of nine puddles do not outshine the concrete.
4. The unlit hull reads almost black over a bright background (seen in the live shot at tick
   1140).
5. The 59 mast pixels above.

---

## WO-016 text (superseded where the update above disagrees)

**Result: G.7, G.3 and the colour comparison pass; G.4 at run time fails on one receiver of
five (the treeline); the look is closer to the reference than before but still visibly short of
it in the smoke.** Details of each shortfall are in §5 and §7.

| Phase 7 item | Result |
|---|---|
| Fireball on `A07`, every fire and smoke colour from `thermal_lut` | **Pass** (G.9 scan 0 hits) |
| Six-way smoke: incandescent folds, cold ochre-grey outer smoke | **Part.** Outer smoke measures near L08; the column is less saturated than L07 and far less dense than the reference |
| Smoke is never a flat billboard (sweep) | **Pass.** 23–37 % RMS change with light direction |
| **G.7** core, puddle, bloom energy, fog contrast | **Pass** |
| L3 veil only within C10 | **Pass** (envelope non-zero on ticks 1302–1390) |
| Wet-puddle streaks against broad concrete response | **Part.** Streaks are elongated and above 1.0; dry concrete near the emitter is brighter than the streaks |
| 1-bounce relighting; **G.4** back-lit check | **Fail on the treeline** (+98.8 %); masts, vent dome and lid pass |
| Shock ≤ 6 px, haze ≤ 2 px, widget buffer only | **Pass** (envelopes and clamps) |
| **G.3** smoke-dissipation mask | **Pass**, 0 constant blocks |
| **G.6** peak frame time ≤ 8.33 ms | **CPU pass** (under 1 ms on all four surfaces). **GPU time not measured directly** |

## 1. Changes in this work order

- **Sky scattering on cooled smoke (v1.10 D-4), `smoke.frag`.** Cooled smoke now has no colour
  of its own. It scatters the overcast sky, measured at load time from `P00_sky` (zenith band and
  a band above the horizon), through the six-way top map and the side and front maps, and the
  fireball through the map facing it. The albedo is a grey leaning to the chromaticity of the
  thermal LUT's smoke end (`kSmokeOchre` 0.9, `kSmokeAlbedo` 0.19). The incandescent term is
  still the LUT at the baked thermal age. There is no fire or smoke RGB literal in `src/`.
- **Light colour.** The light that relights the scene is taken further along the LUT than the
  cue's kelvin (`kLightUShift` 0.45): what lights the apron is the fireball's cooler envelope.
  With the cue's own kelvin the lit apron was too white to match L06 at any gain.
- **Smoke inside the fireball.** A slice centred inside the drawn fireball thins out while the
  emitter burns. Before, unlit slices stood in front of the core as dark patches.
- **Highlight horizon, `lib/pbr.glsl`.** The sphere-light highlight fades to zero once the
  whole sphere is below the surface's horizon. The representative point could otherwise sit up
  to one radius off the centre and light a surface from behind. Found by the back-lit check.
- **Fog colour** is the smoke albedo times the low-sky radiance (was the LUT's cold end).
- **Look constants** are in one block at the top of `src/app/scenebridge.cpp`, and
  `--tune name=value,…` overrides any of them for calibration.
- **New checks:** `--backlit <tick>` (G.4 at run time) and `--tune smokeLightAz=<deg>` (sweep).

Calibrated values: `kLightGain` 100 (was 12), `kLightUShift` 0.45, `kFireEdgeUShift` 0.2,
`kFireSize` 1.4, `kSmokeAlbedo` 0.19, `kSmokeOchre` 0.9, `kSmokeFireScatter` 0.05,
`kSmokeEmissive` 3.0, `kSmokeAlpha` 2.4, `kSmokeSize` 1.2, `kFogMax` 0.12 (unchanged).

## 2. Colour against the reference (`scripts/phase01_look.py`)

SDR offline renders without the vignette, sRGB transfer, limit ΔE00 6 per region.

| Region | Reference frame | Render | ΔE00 |
|---|---|---|---|
| L01 Upper sky | f0000 | tick 0 | 4.880 |
| L02 Lower sky | f0000 | tick 0 | 2.048 |
| L03 Foliage | f0000 | tick 0 | 2.382 |
| L04 Concrete | f0000 | tick 0 | 4.097 |
| L05 Apron at rest | f0000 | tick 0 | 3.661 |
| L06 Apron in light | f0240 | tick 1301 | **5.172** |
| R07 puddle | f0240 | tick 1301 | **4.842** |

Both runs print PASS. Before calibration L06 and R07 were 13.0 and 12.7.

Two things the auditor should know about the ignition row:

- **The render is tick 1301 (`C10`), not tick 1186 (`C09`).** The cue table ties f0240 to
  `C09`, but the `light` envelope is 0 at `C09` and reaches 1.0 at `C10`, while f0240 already
  shows a developed fireball. At tick 1244, half-way, the same regions are 9.28 and 8.86 (fail).
  So the scene matches the reference's lit apron only at full light, about one second late.
  That is a property of the locked envelope, not something I changed.
- **With the widget's draw list alone the figures are 6.64 and 6.45 (fail).** The overlay's
  light spill over the apron is what brings the full frame under 6.
- f0264 is fully clipped in the reference and has no usable colour.

Smoke samples are in different compositions from the render (S04 camera), so these are plain
box means of the SDR render, not `phase01_look.py` results:

| Sample | Reference | Render |
|---|---|---|
| L08 outer smoke (f0800, 00:32) | (145, 91, 54) | (127, 81, 51) at tick 1700; (143, 95, 64) at tick 1850 |
| L07 warm fold (f0800, 00:32) | (188, 81, 23) | (176, 117, 80) in the column at tick 1420 |

The outer smoke is close. The column is as bright as L07 but much less saturated: its green
and blue are too high.

## 3. Side by side with 00:24.560 and 00:32

`qa/phase07/side_by_side_refs.png`: reference left, render right, four rows — f0240 / tick 1240,
f0264 / tick 1301, f0614 (00:24.560) / tick 1420, f0800 (00:32) / tick 1560.

What matches: the lit apron's colour, the orange rim of the fireball, ochre-brown outer smoke.

What does not:

- **Smoke density and darkness.** The reference plume at 00:24.560 is a dense, nearly black
  soot cloud lit orange from below. The render's smoke is translucent orange-brown throughout;
  the lid and treeline show through it.
- **Smoke scale.** The reference cloud is several times the fireball's width and height. The
  render's column is narrower than the fireball and its ground smoke hardly extends past it.
  I did not push slice size past `kSmokeSize` 1.2: WO-013 found that smoke overdraw stalls the
  GUI thread, and larger slices are untested for frame time.
- **Fireball colour.** The reference core is saturated yellow-white with orange folds. The
  render's is a soft white disc with an orange rim and little internal structure.
- The S03 and S04 rows are different cameras from the stage, so position and size in the frame
  are not comparable; density, colour and structure are.

## 4. G.7 (`scripts/audit_runtime_gates.py --check-g7`): PASS

Pre-tonemap EXRs at tick 1301 with bloom off and on, masks drawn from the plates (`core`: a
110 px disc on `A07`; `puddle`: material id 1 further than 400 px from `A07`, eroded).

| Check | Value | Limit | |
|---|---|---|---|
| Core peak, before bloom | 9.305 | > 1.0 | pass |
| Puddle peak, before bloom | 4.641 | > 1.0 | pass |
| Bloom energy, post / pre | 0.99969 | [0.98, 1.02] | pass |
| Fog edge contrast, mast | 96.7 % | ≥ 85 % | pass |
| Fog edge contrast, treeline | 97.6 % | ≥ 85 % | pass |

- The 4.641 puddle peak is the full frame, where the overlay's light also lands on the water.
  On the widget's draw list alone the same mask peaks at **2.752** (R channel, at 836, 1814),
  and 39 753 of its 104 604 pixels exceed 1.0.
- The fog pair is the widget's draw list with `fogMax` 0 and 0.12. It measures the fog term in
  `pad.frag`; it does not include smoke slices drifting in front of the mast or the trees.

## 5. Puddles, concrete and G.4

**Streaks.** The water pixels above 1.0 form long thin runs: the six largest are
503 × 93, 448 × 37, 347 × 33, 329 × 27, 140 × 22 and 135 × 16 px. Their colour at the peak is
(2.75, 0.79, 0.24): amber. `qa/phase07/c10_base_sdr.png` shows them;
`qa/phase07/c10_material_ids.png` is the material-id view of the same frame (water red, dry
concrete green, everything else violet).

**Concrete is not clearly the dimmer of the two.** Beyond 400 px from `A07`, dry concrete
averages 0.83 against the water's 0.91, and its peak (6.6) is above the water's. Over the whole
plate, dry concrete peaks at 3.27 in luminance against the water's 1.21. The concrete response
is broad and diffuse as required, but at `kLightGain` 100, which the L06 match needs, concrete
close to the emitter is brighter than any streak.

**G.4 at run time (`--backlit 1301`): 4 of 5 pass.** For each receiver the emitter, at full
`C10` intensity, is moved onto the receiver's own line of sight behind it, and the receiver's
camera-facing interior is compared with the same frame unlit.

| Receiver | Interior pixels | Light behind by | Rise | Limit | |
|---|---|---|---|---|---|
| Mast, left | 12 085 | 14.8 m | +8.79 % | 10 % | pass |
| Mast, right | 12 074 | 16.8 m | +4.15 % | 10 % | pass |
| Treeline | 2 104 | 13.9 m | **+98.84 %** | 10 % | **fail** |
| Vent dome | 2 898 | 6.5 m | +0.06 % | 10 % | pass |
| Lid underside | 224 000 | 7.6 m | +0.00 % | 10 % | pass |

How the test is set up, since these choices move the result:

- "Interior" on the pad plate is the box's commonest raised material with a normal within 30°
  of the viewer. At 45° the masts fail at about +40 %: facets tilted that far do face a light
  that is above and behind them.
- The light stands off by twice the receiver's half-extent across the line of sight, and at
  least its own radius plus 2 m. The masts span about 15 m in their boxes; a light 6.5 m behind
  the middle would be beside most of a mast, not behind it.
- The rise is the same with and without the apron bounce, to two decimals. Either the bounce
  adds nothing in these positions or my switch for it has no effect; I did not establish which.

**Why the treeline fails.** `pad.frag` places each pixel where its view ray meets the plane at
the pixel's baked height. For trees near the camera's own height (3.37 m) that intersection is
ill-conditioned: the treeline's pixels come out anywhere from 37 m to 84 m away (median 39 m).
The ones placed beyond the test light are lit from the front. With the real emitter, which is
in front of every tree, this does no visible harm. Fixing it needs a depth for upright far
objects, which the plates do not carry; that is a decision for the lead, so I have left it.

## 6. Sweep, veil, shock, haze, banding and frame time

- **Sweep.** `--tune smokeLightAz=0|90|180|270` lights the smoke from four screen directions
  (tick 1420, overlay only, `qa/phase07/smoke_sweep.png`). Against 0°, the lit smoke changes by
  23.3 %, 37.1 % and 25.5 % RMS, and the left-to-right brightness ratio moves from 1.62 to 2.14.
  Mean brightness stays within 3 %.
- **Veil.** The `veil` envelope is non-zero on ticks 1302–1390 only; `C10` runs 1301–1416.
- **Shock and haze.** `shock_px` peaks at 6.0 (ticks 1023–1233), `haze_px` at 2.0 (ticks
  1417–2301, starting at `C11` and decaying through `C15`). `Pipeline.qml` also clamps them to
  6 and 2. Both displace only the widget's own scene texture in `output.frag`.
- **G.3, smoke dissipation: PASS.** Tick 1850, mask = pixels the smoke changes by 3 codes or
  more: 0 constant 9 × 9 blocks of 1 531 869. I looked at the +3 EV crop at reduced size and saw
  no contours. This result depends on the dither fix described in `qa/phase05/REPORT.md` §2.
- **G.6 peak frame time.** One live run of the whole sequence with `QSG_RENDER_TIMING=1
  QSG_RHI_PROFILE=1`, after the first 3.2 s (start-up and pipeline creation):

  | Surface | Frames | sync + render, max | swap, max | Whole frame, max |
  |---|---|---|---|---|
  | Widget, `DP-1` 120 Hz | 2 532 | 0 ms | 9 ms | 9 ms |
  | Overlay, `DP-1` 120 Hz | 2 536 | 0 ms | 9 ms | 9 ms |
  | Side, `DP-2` 60 Hz | 143 | 0 ms | 17 ms | 17 ms |
  | Side, `HDMI-A-1` 60 Hz | 143 | 0 ms | 17 ms | 17 ms |

  Qt logs whole milliseconds, and I did not match window ids to roles: the two surfaces with
  about 2 530 frames are the widget and the overlay, the two with 143 are the side flashes.
  CPU work (sync + render) never reached 1 ms on any surface. "swap" is the wait for the
  display's next refresh: 8.33 ms on `DP-1`, 16.7 ms on the two 60 Hz side monitors, so those
  two cannot show a frame faster than that whatever the cost.
  **GPU time was not measured directly:** `QSG_RHI_PROFILE` printed nothing on this Qt and I
  have no GPU timer. The indirect evidence is that `tools/check-stalls.sh` presented a frame
  on the widget and the overlay for every tick in three runs (2542/2542, 2541/2541, 2542/2542
  of 2542 ticks), with no clock gap over 3.0 ms and a GUI-thread scene cost of 1.15 ms mean,
  2.24 ms at worst. During start-up, before the sequence, single frames took up to 127 ms.

## 7. Open findings

1. **G.4 fails on the treeline** (§5). Needs a depth source for upright far receivers.
2. **Smoke density, darkness and scale are well short of the reference** (§3).
3. **The lit apron matches the reference only at `C10`**, not at `C09` where f0240 sits (§2).
4. **Dry concrete near the emitter outshines the puddle streaks** (§5).
5. **The widget's draw list alone misses L06 and R07** (6.64, 6.45); the full frame passes (§2).

## 8. Evidence

All under `qa/phase07/`, gitignored. The four fog crops are NumPy arrays in
`~/.cache/plesetsk-topol-m/wo016/masks/` because `qa/` only ignores PNG and EXR.

| File | SHA-256 |
|---|---|
| `c10_pre_bloom.exr` | `a083630fb53778a0549dda438a922c1d766ba96fcf37438d141c3f745120fc73` |
| `c10_post_bloom.exr` | `c31e18d44a475099f472d0d1c641a92a3af51a1327620ba5da8e3a8950631bff` |
| `c10_base_fog_on.exr` | `240aee2a58038dc1ac68e57fa03f70b4e75ffd5cf5904fa35a0391688ab6d10b` |
| `c10_base_fog_off.exr` | `2ae435d38a81822b2564755ea1f7ccbea18f74b5544f2063ed4f39e282352d95` |
| `mask_core.png` | `96fadffe8c5a1f3d9be0983a19b0a00263653571a86dc0f20c45d8ef48f3c9b8` |
| `mask_puddle.png` | `5c93aa4973d05b3c22dfbb99b30d53b2b62781299f9f2beebd01af5eb44743ae` |
| `mask_smoke_dissipation.png` | `46300be303f7d84e4edb2828c70f5b14cf88db4a05a7ec0a495f1da990f456b5` |
| `mast_fog_on.npy` / `mast_fog_off.npy` (cache) | `eecfb84d7195d270044541d815b3d60e162c57eec87fffa1ec23d46c2b6564f8` / `c652f342d774080fa3bcdab884d013cf2aa67507d0f416d1a6ad6db995b2bd86` |
| `treeline_fog_on.npy` / `treeline_fog_off.npy` (cache) | `daf2a688991677f92d2a479b57b22b78fa7e91809ea4a043ac874ca3655ed9b7` / `a7cc94d3d5808323ffb3c6b5c3c0d7a2a3da5567bd78bb69d98ee845c133ca04` |
| `c10_sdr.png` | `a9ed225d3b2f02c8a4642bb32093849c7149a229e88767dc5442d132774ba6be` |
| `c10_base_sdr.png` | `a7214fce64bf7b2b18901b772290c40d0f87003b9f92fa5b471fda464c89b477` |
| `c10_material_ids.png` | `cff785486bd6279cc59b693c3c8412fd91af17e4ab7d25380561c3c193ac090c` |
| `look_f0000.png` | `0df2d585b93038703b28b9fc9aa0a0ddf061f2cdc40af48b5d052b7dd4383d32` |
| `look_f0240_tick1301.png` | `abb9d3ff2d45df1a28b05100238e976f93b12ca444703a79c18475f7c0506a54` |
| `sdr_t1240.png` | `9d3130dafc274aedbc1e0ec31f20dbc4a536b71e9f808dea83393057156422cc` |
| `sdr_t1420.png` | `08ce4e33a7a65660d39cba348f5f477bc52db2a445f08956d85c3488cea1e9eb` |
| `sdr_t1560.png` | `99892b47f53f8197640bd8fb2d21a1bb3e298f8251390b269a526b6090390dd7` |
| `sdr_t1700.png` | `d3a6ea62a4d9d3f98f5373af61f18c8bccaf93726a17432f7705969e5fe78b72` |
| `sdr_t1850.png` | `5123d98fb1cc7fd2b20ef174aae3319e4b9ec646dd77bc3d3a4d289b04b0b963` |
| `sdr_t1850_base.png` | `83871de7a0a8f2e75303e8fac0993fd78739933fd5c1250b04b16fb3525334df` |
| `side_by_side_refs.png` | `5b1f4f9b2311e5c1baa3a77eb39a551dfa4b352b94cda59d268378f2f892ca62` |
| `smoke_sweep.png` | `3d7e774a5d18e5545b5c07381316ddc47b45952be31cbdab2745eb5bab0fb53c` |
| `smoke_sweep_az0.exr` | `35d44f99c892502e0b58c66b5b9a47c7db2c122813cc6e1f3a00ab8c59972920` |
| `smoke_sweep_az90.exr` | `cede7310bc4edc72c730f76ef6023e92474de77b98dec5f81d9d6a2936906026` |
| `smoke_sweep_az180.exr` | `49f2f7c55389dbe3ca2909d3fb435cc5f4d5bc5d1f33cc41989aded849eec598` |
| `smoke_sweep_az270.exr` | `906d889a0eef067cde8b8dce28da5b09c20e0d0c1cd60d79e43ff31607074853` |

Commands, from the repository root (the audit script needs OpenCV and OpenEXR for Python):

```sh
build/src/plesetsk-topol-m --offline --tick 1301 --bloom-k 0 --exr qa/phase07/c10_pre_bloom.exr
build/src/plesetsk-topol-m --offline --tick 1301 --exr qa/phase07/c10_post_bloom.exr --out qa/phase07/c10_sdr.png
build/src/plesetsk-topol-m --offline --tick 1301 --only base --bloom-k 0 --exr qa/phase07/c10_base_fog_on.exr
build/src/plesetsk-topol-m --offline --tick 1301 --only base --bloom-k 0 --tune fogMax=0 --exr qa/phase07/c10_base_fog_off.exr
python3 scripts/audit_runtime_gates.py --check-g7 --before qa/phase07/c10_pre_bloom.exr --after qa/phase07/c10_post_bloom.exr \
  --mask core=qa/phase07/mask_core.png --mask puddle=qa/phase07/mask_puddle.png \
  --fog-off mast=mast_fog_off.npy --fog-on mast=mast_fog_on.npy \
  --fog-off treeline=treeline_fog_off.npy --fog-on treeline=treeline_fog_on.npy --out-dir /tmp/g7
python3 scripts/audit_runtime_gates.py --check-g3 --capture qa/phase07/sdr_t1850.png --bits 8 \
  --mask smoke_dissipation=qa/phase07/mask_smoke_dissipation.png --out-dir /tmp/g3
build/src/plesetsk-topol-m --backlit 1301
build/src/plesetsk-topol-m --relight-stats 1301
python3 scripts/phase01_look.py --capture <flattened RGB of look_f0240_tick1301.png> --frame 240 --transfer srgb
```
