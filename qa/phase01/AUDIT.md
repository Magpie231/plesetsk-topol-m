# Phase 1 · Independent audit

**Auditor:** Fable · **Date:** 2026-12-16 · **Audited commit:** `480dc24edf7b563922a88cbf11d755d0bc01606e` (CONTRACT v1.4)
**Range reviewed:** `0cf431a..480dc24` on `phase01/reference-lock`

## Verdict

**Phase 1 gate: PASS, with six findings for the lead.** No auto-fail condition is triggered.
Every automated check re-ran clean and both sheets re-rendered byte-identical. The
measurements I re-took from `refs/frames/` reproduce the locked values, with the exceptions
listed under Findings. None of them changes a cue tick by more than its tolerance. Two of
them (F-1, F-2) need a ruling from the lead before sign-off, because they touch the wording of
a gate item and the position of two anchors.

The audit changed no file other than this one. `git status` was clean after the re-renders.

## Findings

| ID | Severity | Finding | Suggested action |
|---|---|---|---|
| **F-1** | Needs ruling | **`C10` does not agree within ±1 frame in `S06`.** Peak mean luminance falls at ignition +23 (`S01`), +24 (`S03`), +25 (`S05`) and **+26/+27 (`S06`)**. `S01` and `S06` differ by 3 frames. The report discloses this and claims ±1 for `S01`/`S03`/`S05` only. The gate text says "overlapping shots agree within ±1 frame" with no exception. | I pass the item because `C10` is a brightness peak, which depends on the view, and its tick comes from `S01`, where three of four shots agree. The lead should either accept that reading or record the exception by amendment. |
| **F-2** | Needs ruling | **`A01` and the `A03` centre sit 7–11 px (720p) left of the launch axis.** The hull axis measures x = 583.0 px (`f0233`–`f0235`) and the lid hub on `f0000` is at x ≈ 587 px. `A01` is at x = 576 and the `A03` centre at x = 574. `A06` and `A07` use 583. That is 21–33 px on the 4K canvas, about 0.13–0.20 m. The collar ellipse itself fits the visible rim. | Decide which centre Phase 5/6 composites against. If the hull and lid must be concentric with the collar, move `A01`/`A03` or `A06`/`A07` by amendment. |
| **F-3** | Advisory | **`C14.dissipation_end_frame: 1562` is the last frame of `S06`, not a dissipation.** At `f1562` the frame is still filled with opaque smoke. The `smoke` envelope reaching 0 at tick 2242 is therefore an authored ending, although `C14` is marked `derived: false`. | Keep the tick. Record in the next amendment that the end of `C14` is authored, or mark the duration as derived. |
| **F-4** | Advisory | **`A04` right mast base is not measured.** The report states it is a "symmetric anchor" because the mast is outside `S01`. | Flag it as authored in the anchor comment, or measure it from `S04`/`S06` once a cross-shot mapping exists. |
| **F-5** | Advisory | **The camera solve is reproducible but `vfov_deg` is soft.** `height_m` is robust: it reduces to Δy / px_per_m and does not depend on the rim fit. `vfov_deg` depends on `ry`: the locked 51 px gives 52.9°, and the rim's top edge as I measured it (y = 542.5, `ry` ≈ 45.5) gives 47.6°. My apron vanishing point is y = 412.6 px (report 410.1, locked 405). The report's "treeline base at y = 405" is not what the frame shows: the tree base is near y ≈ 470. No lens distortion is modelled. | Treat `vfov_deg` as ±5° and `horizon_y` as ±0.01 when Phase 5 uses them. |
| **F-6** | Minor | **Small frame and tick slips, all inside tolerance.** (a) `C05.tick` is 921; the report's own formula gives 922. The locked value follows `C04` + 494. (b) `S06` cross-check frames for `C07`/`C08` read `1334`/`1338` on my inspection, not `1335`/`1339`. With mine, `S06` matches `S01 + 1102` exactly, so the report's "`S06`: +3" is its own off-by-one. (c) `S05` nose emergence is clear at `f0970` and faint at `f0969`. (d) I measure the lid peak at 142.9° on `f0187`, against the locked 143.5° on `f0185`. (e) `QA_GATES.md` still says "both `locked: true` flags" for three blocks. | Correct at the next amendment. None blocks sign-off. |

## Gate items

| # | Phase 1 gate item | Result | Basis |
|---|---|---|---|
| 1 | Reference fetched; fps, frame count and sha256 recorded | **Pass** | Hashes and `ffprobe` facts match the report exactly (below). |
| 2 | Shot table covers every frame, cuts at frame accuracy | **Pass** | My own frame-difference pass and a visual check of each boundary pair confirm all seven cuts. A 1 fps overview shows no missed cut. |
| 3 | Every cue `C00`–`C17` has `tick`, `ref` or a written derivation, `tol_ticks`, `params`; ticks non-decreasing | **Pass** | Verifier passes. I recomputed every measured tick from its frame (F-6a is the only difference, 1 tick). See F-3. |
| 4 | Each duration inside one continuous shot; overlapping shots agree within ±1 frame | **Pass, exception F-1** | `C03`–`C10` lie in `S01`; `C11`–`C14` lie in `S06` and chain from `S06`'s own ignition frame. No duration is subtracted across a cut. `C06`–`C09` agree within ±1 frame in all four shots. |
| 5 | Lid angle curve measured per frame; stop angle reported | **Pass** | My edge fit gives 142.3° at `f0194`, the locked value. |
| 6 | Sabot count and per-strip tracks recorded | **Pass** | Five strips confirmed. The locked track points land on the strips in the frames I overlaid. |
| 7 | `samples` filled, incl. `00:24.560`, `00:30`, `00:32`, with polygons and clipped % | **Pass** | All nine polygons recounted with different code: same 0 % / 100 % results. |
| 8 | Anchors `A01`–`A09`, `px_per_m`, camera solve filled; `px_per_m` derivation shown | **Pass, findings F-2, F-4, F-5** | Hull width 101.0 px reproduced, so `px_per_m = 162.9` stands. Camera arithmetic reproduced. |
| 9 | Anchor overlay contact sheet in `qa/phase01/` | **Pass** | Both sheets present, hashes match, re-render byte-identical. |
| 10 | `locked: true` flags set; changelog entry written | **Pass** | All three blocks at `version: 1`, `locked: true`. CONTRACT §11 has the v1.4 entry. |
| — | Auto-fail: duration across a cut without `derived: true` | **Not triggered** | See item 4. |
| — | Auto-fail: anchors in a space other than S | **Not triggered** | All anchor coordinates are in [0, 1]²; ellipse radii are canvas pixels as the schema requires. |
| — | Auto-fail: LUT samples from clipped pixels without a flag | **Not triggered** | `R01` is flagged 100 % clipped and excluded from the fit. `lut_mid` and `lut_smoke` polygons hold no clipped pixel. |
| G.1 | Ownership and manifests | **Pass** | Details below. |
| G.9 | Ban List scan | **Pass** | `src/` holds only `.gitkeep`. 0 hits. |

## 1. Automated re-runs

Host `black`: FFmpeg 9.1, Python 3.14.11, Pillow 13.0.0, NumPy 2.4.6. Run from the repository root at `480dc24`.

```text
$ sha256sum refs/aLLJIVimP7M.mkv refs/Sarmat-launch.webm qa/phase01/phase01_anchors_samples.png qa/phase01/phase01_look.png
44b71eaa8bf40210ad5386105b488af42129e54297c04b322e9a6ad265dc89b4  refs/aLLJIVimP7M.mkv
baa9584a4ac5ddfd22c40d3421f86b3e8b1203047bb5b5672119d6a4b1fba82a  refs/Sarmat-launch.webm
b0a593c472811ae66d873324aa5b7f95f9d16fae494a2933f89289e1ba671a08  qa/phase01/phase01_anchors_samples.png
3f7cefcaed0c03a96d74d0058be5bb59024cd1a278173007e59dc153735fc540  qa/phase01/phase01_look.png

$ ffprobe -v error -select_streams v:0 -count_frames -show_entries stream=... refs/aLLJIVimP7M.mkv
codec_name=h264  profile=High  width=1280  height=720  color_range=tv  color_space=bt709
color_transfer=bt709  r_frame_rate=25/1  nb_read_frames=1653
$ ffprobe ... refs/Sarmat-launch.webm
codec_name=vp9  width=1920  height=1080  color_range=tv  color_space=bt709
color_transfer=bt709  r_frame_rate=50/1  nb_read_frames=5759

PTS intervals (frames, first, last, intervals != 0.040 s):  1653 0.000000 66.080000 0
refs/frames: 1653 files; 00000.png is 1280 x 720, 16-bit RGB
```

```text
$ python3 scripts/verify_phase01.py                                   exit 0
PASS 1653 RGB48 frames, 8 contiguous ranges at 25 fps
PASS locks
PASS anchor geometry
PASS camera
PASS cue structure
  R01 lut_core: 69828/69828 clipped
  R02 lut_mid: 0/659 clipped
  R03 fold: 0/822 clipped
  R04 lut_mid: 0/326 clipped
  R05 lut_smoke: 0/8240 clipped
  R06 fold: 0/7562 clipped
  R07 puddle: 0/1635 clipped
  R08 lid: 0/10046 clipped
  R09 sabot: 0/1078 clipped
PASS polygons
PASS colour coverage
PASS sample coverage
PASS evidence hashes
PASS Phase 1 automated checks (manual review and sign-off separate)

$ python3 scripts/test_phase01.py -v                                  exit 0
Ran 15 tests in 0.068s
OK

$ python3 scripts/phase01_look.py --preview                           exit 0
Preview: 18 cues, 9 anchors, 10 envelopes, 2542 ticks
PASS 14 grading regions (no capture supplied)

$ python3 scripts/phase01_look.py --frame N --capture refs/frames/N.png --transfer bt1886
frame 0    L01 L02 L03 L04 L05   ΔE00 0.000 each   PASS 5 grading regions   exit 0
frame 240  L06 R07               ΔE00 0.000 each   PASS 2 grading regions   exit 0
frame 614  R02 R03               ΔE00 0.000 each   PASS 2 grading regions   exit 0
frame 750  R04                   ΔE00 0.000        PASS 1 grading regions   exit 0
frame 800  L07 L08 R05 R06       ΔE00 0.000 each   PASS 4 grading regions   exit 0

$ python3 scripts/render_phase01.py                                   exit 0
b0a593c472811ae66d873324aa5b7f95f9d16fae494a2933f89289e1ba671a08  qa/phase01/phase01_anchors_samples.png
$ python3 scripts/render_phase01_look.py                              exit 0
3f7cefcaed0c03a96d74d0058be5bb59024cd1a278173007e59dc153735fc540  qa/phase01/phase01_look.png
```

I copied both sheets aside before re-rendering. The copies and the re-rendered files hash
identically, and both match `REPORT.md`.

The verifier checks structure, ranges, caps and clipping. It does not check that a measured
value is right. Section 2 covers that.

## 2. Independent spot-checks

All measurements below are my own, taken from `refs/frames/` with separate throwaway code,
not with `scripts/`.

### 2.1 Shot boundaries

Mean absolute RGB difference between consecutive frames at 128×72, largest first:

```text
into f1652  178.5      into f0544   71.7      into f0856   51.5
into f0309  145.5      into f1563   69.6      into f1193   27.3
into f0707   72.2
```

Other peaks (`f0240`, `f0257`, `f0290`–`f0304`, `f0656`–`f0657`) are ignition and whiteout
inside a shot. I viewed each boundary pair (`308/309`, `543/544`, `706/707`, `855/856`,
`1192/1193`, `1562/1563`, `1651/1652`): each is a change of camera. `f1652` is pure black
(maximum code 0). `S01`–`S08` stand as locked.

### 2.2 Multi-shot overlap

First frame on which I see each event:

| Event | `S01` | `S03` | `S05` | `S06` | Offsets from `S01` |
|---|---:|---:|---:|---:|---|
| `C06` nose visible | 206 (hint at 205) | 575 | 970 (hint at 969) | hidden by trees | `S03`/`S06` occluded, as the report says |
| `C07` first pyro burst | 232 | 596 | 994 | **1334** | +364, +762, +1102 |
| `C08` black mortar exhaust | 236 | 600 | 998 | **1338** | +364, +762, +1102 |
| `C09` first flash | 240 | 604 | 1002 | 1342 | +364, +762, +1102 |
| `C10` peak mean luminance | 263 | 628 | 1027 | 1368–1369 | +365, +764, +1105/+1106 |

`C07`, `C08` and `C09` agree **exactly** across all four shots on my reading. The `C06`→`C07`
interval is 26 frames in `S01` and 24–25 in `S05`. `C10` is F-1. Mean luminance by offset from
ignition, 320×180:

```text
        +22    +23    +24    +25    +26    +27    +28
S01   237.0  239.1  237.2  232.4  226.2  219.2  212.0
S03   181.9  191.2  194.9  192.5  184.0  176.1  170.9
S05   191.4  205.0  214.9  220.3  209.4  195.9  196.5
S06   150.3  156.5  162.6  164.8  165.8  165.8  164.7
```

`S06` is a broad plateau from a more distant camera, which is why its peak lands later.

No subtraction across cuts: `C03`–`C10` reference `S01` frames 3–264 and `C11`–`C14` reference
`S06` frames 1390–1445, offset from `S06 f1342`. Recomputing each tick from
`48 + round((f − 3) × 4.8)` for `S01` and `1186 + round((f − 1342) × 4.8)` for `S06` matches
every locked tick except `C05` (locked 921, formula 922).

### 2.3 Scale, anchors and camera (`S01`)

- **Hull width.** Strongest luminance edges per row, rows 480–540, frames 233–235: left edge
  532.5, right edge 633.5, median width **101.0 px**, centre 583.0. `101.0 × 3 / 1.86 =
  162.9 px/m`. Higher up the hull narrows to 86 px; 86 / 101 = 0.85, against 1.61 / 1.86 = 0.87
  for the second stage, so the measured band is the first stage.
- **Collar rim (`A03`).** Drawn on `f0180`, the locked ellipse follows the outer rim on the
  right and the near side. The far rim's top edge is at y = 542.5, about 5 px below the
  ellipse top (537). See F-5.
- **Centres.** F-2.
- **`A02`, `A05`–`A09`.** The hinge segment lies on the hinge assembly at the left of the collar. `A08` sits on both
  vent domes. `A09` follows the canopy top on `f0000`. `A05` is on open concrete at lower
  right. `A04` left is near the foot of the left mast, to within about 25 px; `A04` right is F-4.
- **Camera.** With `rx = 208`, `ry = 51`, Δy = 183: β = 14.19°, f = 723.6 px, vfov = 52.90°,
  D = 13.33 m, height = 3.37 m, collar diameter 7.66 m. The arithmetic is right. My apron-edge
  line fits (rms 0.8 and 0.6 px) intersect at (256.5, 412.6).
- **Ejection.** `30.54 px/frame × 25 × 3 = 2290.5 px/s` at 4K, `/ 162.9 = 14.06 m/s`. The
  arithmetic is right. I did not re-track the nose.

### 2.4 Lid

Line fit to the lid's upper edge (olive mask, columns 30–300), angle from the closed position:

```text
f0150 138.6°   f0180 142.0°   f0185 142.7°   f0190 142.4°   f0200 142.0°
f0170 141.1°   f0183 142.4°   f0187 142.9°   f0194 142.3°
```

Stop angle **142.3°** at `f0194`: identical to the lock. Peak 142.9° at `f0187` against the
locked 143.5° at `f0185`; overshoot 0.6° against 1.2°. Unlatch is visible between `f0002` and
`f0004`, the swing starts between `f0082` and `f0084`, and the lid is vertical at
`f0110`–`f0112`.

### 2.5 Sabots

I overlaid `tracks_s03_px` on `S03` frames 600, 604, 608, 612, 614, 616, 620 and 624. Each
listed point lies on a strip. `f0614` shows five strips: three to the right of the plume and
two to the left. More fragments appear by `f0624`, as the report notes. Count **5** stands,
inside the 4–6 budget. `R09` encloses strip 1 on `f0614`.

### 2.6 Sample polygons and caps

Recount with Pillow decoding and a pixel-centre point-in-polygon test, which is a different
rasteriser from the verifier's, so the covered counts differ by a few percent:

```text
R01 lut_core  f259  interior 69554  clipped 69554  100.00%
R02 lut_mid   f614  interior   626  clipped     0    0.00%   max code 211
R03 fold      f614  interior   794  clipped     0    0.00%   max code 202
R04 lut_mid   f750  interior   304  clipped     0    0.00%   max code 224
R05 lut_smoke f800  interior  8132  clipped     0    0.00%   max code 154
R06 fold      f800  interior  7454  clipped     0    0.00%   max code 125
R07 puddle    f240  interior  1618  clipped     0    0.00%   max code 236
R08 lid       f112  interior  9826  clipped     0    0.00%   max code 123
R09 sabot     f614  interior  1032  clipped     0    0.00%   max code 216
```

On the sheet each polygon sits on the feature it names. Display caps, read from the locked
block: `shock_px` peaks at 5.0 (`C06`) and 6.0 (`C09`); `haze_px` at 2.0 (`C11`, `C15`);
`bloom_k` at 0.15 (`C09`, `C10`). All are at or under 6, 2 and 0.15.

## 3. G.1 and G.9

**G.1.** Paths touched in `0cf431a..480dc24`: `docs/CONTRACT.md`, `docs/QA_GATES.md`,
`docs/TIMELINE_CUES.md`, `qa/phase01/REPORT.md` and five `scripts/*phase01*.py` files. Nothing
under `src/`, `tools/` or `assets/`. `git ls-files src assets` lists only `.gitkeep` files, so
there is no asset to manifest. The `docs/` changes reach `main` only through the lead's merge
of PR #1, as §0.2 requires. The lead's edits to `scripts/*phase01*.py` in `480dc24` are covered
by the v1.4 co-ownership clause.

Two limits on this check. All four commits carry the author `Magpie231`, so git cannot show
which agent wrote which commit; I take the split in `REPORT.md` on trust. And the v1.4 clause
is introduced by the same commit that relies on it. The lead has the authority to amend (§0.2),
so I count it as compliant.

**G.9.**

```text
$ git ls-files src assets
assets/audio/.gitkeep  assets/motion_studies/.gitkeep  assets/processed/.gitkeep
assets/raw_plates/.gitkeep  src/.gitkeep
$ git grep -nEi 'refs/|assets/motion_studies/|K00|libav(codec|format)|Qt.*Multimedia|gstreamer|libvlc|libmpv' -- src
(no output, exit 1)
$ git check-ignore -v <both reference files, one frame, both sheets>     all five ignored
$ git diff --check 0cf431a..480dc24                                      exit 0
```

No shader and no plate exists yet, so there is nothing to review by eye.

## Sign-off

Auditor: **Fable**, 2026-12-16. Phase 1 audited at commit `480dc24`: **Pass**, subject to the
lead's ruling on F-1 and F-2. F-3 to F-6 are recorded for the next amendment and do not block.
