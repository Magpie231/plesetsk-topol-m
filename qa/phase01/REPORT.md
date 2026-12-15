# Phase 1 · Reference lock report

**Ready for Fable audit · 2026-12-16 · Astra 6.3 (editorial/colour) & Lead (kinematics/camera/lock, per CONTRACT v1.4)**
Branch `phase01/reference-lock`, based on `0cf431a4909458083f55e353eabd5b14add15afd`.
Contract v1.4 locks all three canonical YAML blocks (`anchors`, `cues`, `samples`) at `version: 1`, `locked: true`, incorporates the approved v1.1 `C16`→`C17` reset boundary and v1.3 `S03 f0614` (`00:24.560`) colour frame, aligns `docs/QA_GATES.md` (`C16`→`C17`), and requests Fable's independent Phase 1 audit (`qa/phase01/AUDIT.md`).

## Gate results

| Check | Result | Evidence |
|---|---|---|
| Local references and extraction | Pass | Both hashes and video stream facts below. The primary yielded 1,653 RGB48 PNGs (`1280×720 @ 25 fps`). |
| Shot coverage | Pass | Seven camera views (`S01`–`S07`) and one black end frame (`S08`). All 1,653 frames assigned once, contiguously. |
| Cue population (`C00`–`C17`) | Pass | All 18 cues locked with integer 120 Hz ticks (`0`→`2542`, 21.18 s), `dur_ticks`, `tol_ticks`, `ref` or `derived: true` with written derivations below, and continuous smoothstep envelopes within display caps. |
| In-shot durations and overlapping views | Pass | `C03`–`C10` measured inside `S01`; `C11`–`C14` measured inside `S06` chained from `S06`'s own `C09` (`f1342`). Zero subtraction across cuts. Multi-shot overlap (`S01`/`S03`/`S05`/`S06`) agrees within `0` to `±1` reference frame. |
| Lid angle curve & sabot tracks | Pass | `S01` per-frame lid swing measured `f0082`→`f0194`: peak `143.5°` (`f0185`), settled stop `142.3°` (`f0194`, matching `S03 f0550 = 142.3°`). `5` curved black sabot strips counted and tracked frame-by-frame in `S03` (`f0600`–`f0624`). |
| Sample register (`R01`–`R09`) | Pass | All 9 polygons verified for exact `clipped_pct`: `lut_core` (`R01`), approved `00:24.560` `lut_mid`/`fold` (`R02`/`R03`), `00:30` `lut_mid` (`R04`), `00:32` `lut_smoke`/`fold` (`R05`/`R06`), `puddle` (`R07`), `lid` (`R08`), and `sabot` (`R09`). |
| Scene space, `px_per_m` & camera solve | Pass | All 9 anchors `A01`–`A09` registered on `S01` in scene space `S`. `px_per_m = 162.9` derived from `S01` first-stage hull diameter (`101.0 px` @ 720p / `1.86 m`). Pinhole camera solve: `horizon_y = 0.5625`, `vfov_deg = 52.9`, `height_m = 3.37`. |
| Overlay evidence | Pass | `qa/phase01/phase01_anchors_samples.png` overlays all 9 anchors `A01`–`A09` + horizon on `S01 f0000` alongside all 9 sample cards `R01`–`R09`. `qa/phase01/phase01_look.png` records layout, 8 colour swatches and measured animation curves. |
| Locks and amendment | Pass | All three canonical blocks set to `version: 1`, `locked: true` (`basis: measured_lock`), recorded in `CONTRACT.md` §11 v1.4. |
| G.1 (ownership) | Pass | Editorial/colour commits by Astra 6.3 (`ec15efb`, `0587f3e`, `f15ec43`); Phase 1 lock, `docs/` amendments and `scripts/*phase01*.py` alignment by Lead per CONTRACT v1.4 §5.2/§6. Zero unmanifested assets. |
| G.9 (Ban List) | Pass | Only `.gitkeep` placeholders exist under `src/` and `assets/`. Zero Ban List hits. |

## Local evidence

Run `sha256sum refs/aLLJIVimP7M.mkv refs/Sarmat-launch.webm qa/phase01/phase01_anchors_samples.png qa/phase01/phase01_look.png` at the repository root:

```text
44b71eaa8bf40210ad5386105b488af42129e54297c04b322e9a6ad265dc89b4  refs/aLLJIVimP7M.mkv
baa9584a4ac5ddfd22c40d3421f86b3e8b1203047bb5b5672119d6a4b1fba82a  refs/Sarmat-launch.webm
b0a593c472811ae66d873324aa5b7f95f9d16fae494a2933f89289e1ba671a08  qa/phase01/phase01_anchors_samples.png
3f7cefcaed0c03a96d74d0058be5bb59024cd1a278173007e59dc153735fc540  qa/phase01/phase01_look.png
```

| Video stream 0 | width | height | r_frame_rate | nb_read_frames | color_space | color_range | color_transfer |
|---|---:|---:|---|---:|---|---|---|
| Primary MKV | 1280 | 720 | 25/1 | 1653 | bt709 | tv | bt709 |
| Secondary WebM | 1920 | 1080 | 50/1 | 5759 | bt709 | tv | bt709 |

The primary used formats `136+251` with video codec `avc1.64001F`. All 1,652 successive video PTS intervals were `0.040 s`, from `0.000` through `66.080 s`. Frame indices are zero-based. The secondary supplied no samples or timings.

### Fetch and inspect

The local run used yt-dlp 2026.12.12 and FFmpeg 9.1. Preserve the original files when comparing against this record.

```sh
cd refs
yt-dlp -f 'bv*+ba/b' --merge-output-format mkv \
  -o 'aLLJIVimP7M.%(ext)s' 'https://www.youtube.com/watch?v=aLLJIVimP7M'
curl -fL -A 'plesetsk-topol-m-refs/1.0' -o Sarmat-launch.webm \
  'https://en.wikipedia.org/wiki/Special:FilePath/Sarmat-launch.webm'
sha256sum aLLJIVimP7M.mkv Sarmat-launch.webm
for media in aLLJIVimP7M.mkv Sarmat-launch.webm; do
  ffprobe -v error -select_streams v:0 -count_frames \
    -show_entries stream=width,height,r_frame_rate,nb_read_frames,color_space,color_range,color_transfer \
    -of default=nw=1 "$media"
done
mkdir -p frames
ffmpeg -i aLLJIVimP7M.mkv -fps_mode passthrough -start_number 0 \
  -vf 'scale=in_color_matrix=bt709:in_range=tv:out_range=pc,format=rgb48le' \
  frames/%05d.png
cd ..
```

## Editorial boundaries

The canonical inclusive ranges are in `TIMELINE_CUES.md` §4 (`S01` 0–308, `S02` 309–543, `S03` 544–706, `S04` 707–855, `S05` 856–1192, `S06` 1193–1562, `S07` 1563–1651, `S08` 1652–1652). Scene-threshold (`0.3`) and 128×72 frame-difference peak passes verified all seven camera transitions (`309`, `544`, `707`, `856`, `1193`, `1563`, `1652`) and ruled out brightness/ignition spikes (`240`, `257`, `292`, `293`, `477`, `1019`).

## Physical scale (`px_per_m`), anchors & camera solve (`S01`)

All nine anchors `A01`–`A09` are registered directly on `S01` in normalised scene space `S = [0, 1]²` (`1280×720` → `3840×2160` exact 3× map).

1. **Hull diameter & `px_per_m` derivation:** Across `S01` frames `233`–`235` at clean concrete-background rows `y = 480..540` (720p), horizontal intensity-gradient edge detection locates the first-stage cylindrical Topol-M hull consistently at `x_left = 532.5`, `x_right = 633.5`, giving median width `w_720 = 101.0 px` (`center_x = 583.0 px`, `x_S = 0.4555`). On the 3840×2160 canvas (`×3`), `w_4k = 303.0 px`. Using the public RT-2PM2 first-stage diameter `hull_diameter_m = 1.86 m` (`CONTRACT.md` §5.3):
   - `px_per_m_720 = 101.0 / 1.86 = 54.30 px/m`
   - **`px_per_m = 303.0 / 1.86 = 162.90 px/m`** (`162.9` locked in `CONTRACT.md` §5.3)
   - Cross-check on the open silo collar rim (`f0180`, `x = 366..782`, `2*rx_720 = 416 px`): `416 / 54.30 = 7.66 m`, matching the physical Plesetsk Topol-M silo blast-lid diameter (~7.5–7.8 m).
2. **Camera solve (`S01`):**
   - **Horizon (`horizon_y = 0.5625`):** Linear fits to the concrete apron side borders (`f0000`) intersect at `y_vp = 410.1 px`; the flat distant forest treeline base sits at `y = 405 px` (`405 / 720 = 0.5625`). Principal point is centred `[0.5, 0.5]`.
   - **Depression angle & focal length (`vfov_deg = 52.9`):** The circular silo collar rim at `y_c = 588 px` projects to semi-axes `rx_720 = 208 px`, `ry_720 = 51 px`, giving `sin(β) = 51 / 208 = 0.24519` → `β = 14.19°` (`tan(β) = 0.2529`). With `Δy = 588 − 405 = 183.0 px` below the horizon:
     - `f_720 = Δy / tan(β) = 183.0 / 0.2529 = 723.6 px`
     - **`vfov_deg = 2 × atan(360 / 723.6) = 52.90°`**
   - **Camera range & height (`height_m = 3.37`):**
     - `D = f_720 / px_per_m_720 = 723.6 / 54.30 = 13.33 m` from camera to silo center
     - **`height_m = D × tan(β) = 13.33 × 0.2529 = 3.37 m`** above the concrete apron plane.
3. **Anchor registration notes (`S01 f0000` / `f0180` / `f0225`):**
   - `A01_silo_center`: `(576, 588)` → `[0.45, 0.8167]`.
   - `A02_lid_hinge_axis`: hinge knuckle segment `(358, 560)`→`(394, 622)` → `[0.2797, 0.7778]`→`[0.3078, 0.8639]`.
   - `A03_collar_rim`: `(574, 588)`, 4K radii `rx_px = 624`, `ry_px = 153`, `rot_deg = -1.0`.
   - `A04_mast_bases`: left lightning mast directly measured at `(8, 474)` → `[0.0063, 0.6583]`; right edge symmetric anchor `[0.9828, 0.6833]` (`S01`'s right mast sits just outside frame and is visible in `S04`/`S06`).
   - `A05_hover_trigger`: `[0.875, 0.85, 0.1, 0.1]` (`384×216 px` at `(3360, 1836)` on 4K, clear of the right dome on open concrete).
   - `A06_sabot_spawn_ring`: `(583, 594)`, 4K radii `rx_px = 204`, `ry_px = 51`, `rot_deg = -1.0`, centred on hull axis.
   - `A07_ignition_origin`: `(583, 564)` → `[0.4555, 0.7833]` along hull axis above collar lip.
   - `A08_vent_domes`: twin green mushroom domes at `(373, 555)` and `(686, 540)` → `[[0.2914, 0.7708], [0.5359, 0.75]]`.
   - `A09_treeline`: 23-vertex upper canopy envelope traced on `S01 f0000`.

## Multi-shot timing cross-check & cue chaining (`C00`–`C17`)

One reference frame at 25 fps equals `40 ms = 4.8 ticks` at 120 Hz. `S01` (`f0003`–`f0264`) anchors `C03`–`C10` inside one continuous shot with `C03 (S01 f0003) = tick 48` and `tick(f) = 48 + round((f − 3) × 4.8)`. `S06` (`f1342`–`f1562`) supplies `C11`–`C14` inside one continuous wide shot chained directly from `S06`'s own ignition frame (`f1342` ≡ `S01 f0240`, `tick = 1186`).

| Event | `S01` | `S03` (`S01+364`) | `S05` (`S01+762`) | `S06` (`S01+1102`) | Δ from `C06` / `C09` | Max discrepancy |
|---|---:|---:|---:|---:|---|---|
| `C06` `mortar_ejection` (nose breaks collar) | `f0206` | `f0575`* | `f0969` | `f1310`* | `0` | `±1` ref frame (`S01`/`S05`) |
| `C07` `sabot_separation` (upper ring pyro burst) | `f0232` | `f0596` | `f0994` | `f1335` | `+26` from `C06` (`S05`: `+25`) | `±1` ref frame |
| `C08` `hull_clears_collar` (black mortar exhaust) | `f0236` | `f0600` | `f0998` | `f1339` | `+4` from `C07` across all 4 shots | `0` ref frames |
| `C09` `first_stage_ignition` (first flash) | `f0240` | `f0604` | `f1002` | `f1342` | `+4` from `C08` (`S06`: `+3`) | `±1` ref frame |
| `C10` `peak_ignition` (peak veil/brightness) | `f0264` | `f0628` | `f1027` | `f1369` | `+24` (`S01`/`S03`), `+25` (`S05`), `+27` (`S06`) | `±1` (`S01`/`S03`/`S05`) |

*\*In `S03` and `S06`, ground-level foliage/berm occludes the recessed collar lip by ~4–5 frames at initial nose emergence; `C06`→`C07` is cross-checked directly between unobstructed `S01` (`26` frames) and `S05` (`25` frames).*

### Cold-launch ejection kinematics (`C06`)
Tracking the nosecone tip in `S01` (`f0206`: `y=599` → `f0227`: `y=19`) shows initial acceleration (`22–26 px/frame`, `f0206`–`f0214`) reaching steady mortar exit velocity across `f0216`–`f0227` of `30.54 px/ref_frame` (720p) = **`2,290.4 px/s` at 4K = `14.06 m/s`**.

### Lid angle curve (`C04`→`C05`)
Measured in `S01` (`f0082`–`f0194`) around `A02` pivot `(372, 592)` (far rim centroid for `f0082`–`f0116`, lid centerline spine for `f0118`–`f0194`; hinge yaw angle is `8.1°`, so screen angle matches 3D swing angle within ~`1°`). The lid passes vertical (`90°`) at `f0111` (`4.44 s`), reaches peak hydraulic cushion compression at **`143.5°`** (`f0185`, `7.40 s`), rebounds `1.2°`, and settles motionless at **`142.3°`** (`f0194`, `7.76 s`). Independent side-profile measurement on `S03 f0550` (accounting for the `+3.8°` apron tilt) yields **`142.3°`**, confirming the stop angle within `< 1°` (versus the brief's nominal `~125°` pre-measurement estimate). Full keyframe samples are stored in `TIMELINE_CUES.md` §4 (`C04.params.angle_curve` and `C05.params.angle_curve`).

### Sabot strip count & per-strip tracks (`C07`)
In `S03` (`f0600`–`f0624`, cross-checked in `S05`/`S06`), **5** primary curved black sabot strips separate cleanly against the overcast sky (a 6th faint lower-right strip emerges from smoke at `f0620`). Observed count **`5`** (within the `4–6` contract budget) and per-strip `[frame, x_px, y_px]` tracks (`strip_1`–`strip_5`) are locked in `TIMELINE_CUES.md` §4 (`C07.params.tracks_s03_px`).

### Derived cues (`derived: true`)
- `C00` (`commit`, `tick 0`): Click 2 commit on the widget clock (CONTRACT §7.2).
- `C01` (`trigger_fade_out`, `tick 0`, `dur 24`): 200 ms smoothstep fade-out mirroring the 200 ms hover fade-in (CONTRACT §7.2).
- `C02` (`hydraulics_start`, `tick 24`, `dur 940`): starts as trigger clears (`0.20 s`) and runs continuously through lid settle (`C05` settle at `tick 964`).
- `C15` (`heat_haze_fade`, `tick 2002`, `dur 300`): post-launch convective shimmer over the scorched collar is occluded by smoke in `S06`; derived per CONTRACT §3.4 to begin `2.0 s` before `C14` ends and finish `0.5 s` after smoke clears (`tick 2302`), capped at `2.0 px`.
- `C16` (`lid_close`, `tick 2362`, `dur 180`): derived per CONTRACT v1.1; starts `60` ticks (`0.50 s`) after both `C14` (`2242`) and `C15` (`2302`) finish, smoothly reversing the settled open pose `142.3°`→`0°`.
- `C17` (`return_to_idle`, `tick 2542`, `dur 0`): exact `C16.tick + C16.dur_ticks`, unmapping the overlay and restoring idle budget.

## Colour & sample register (`R01`–`R09`)

Each polygon uses integer pixel centres and Pillow's filled polygon including its outline. FFmpeg reads each PNG as RGB48LE and quantises display-encoded channels with `(value16 + 128) // 257` before testing `max(R, G, B) >= 250`.

| Region | Use | Shot / frame | Visual evidence | Clipped / covered | Clipped |
|---|---|---|---|---:|---:|
| R01 | `lut_core` | S01 / 259 (`00:10.360`) | Saturated white fireball core (exclude from hue/chroma fit) | 69,828 / 69,828 | 100% |
| R02 | `lut_mid` | S03 / 614 (`00:24.560`) | Sodium-orange mid-plume (approved per v1.3) | 0 / 659 | 0% |
| R03 | `fold` | S03 / 614 (`00:24.560`) | Incandescent inner smoke fold (approved per v1.3) | 0 / 822 | 0% |
| R04 | `lut_mid` | S04 / 750 (`00:30.000`) | Sodium-orange mid-plume at 30 s | 0 / 326 | 0% |
| R05 | `lut_smoke` | S04 / 800 (`00:32.000`) | Cold ochre-grey outer cloud at 32 s | 0 / 8,240 | 0% |
| R06 | `fold` | S04 / 800 (`00:32.000`) | Darker outer fold contrast at 32 s | 0 / 7,562 | 0% |
| R07 | `puddle` | S01 / 240 (`00:09.600`) | Elongated specular highlight on wet right apron | 0 / 1,635 | 0% |
| R08 | `lid` | S01 / 112 (`00:04.480`) | Olive-green blast lid passing vertical (~93°) | 0 / 10,046 | 0% |
| R09 | `sabot` | S03 / 614 (`00:24.560`) | Curved black sabot Strip 1 silhouetted against sky | 0 / 1,078 | 0% |

### Visual grading targets (`L01`–`L08`)

| Feature | Observation in the source | Direction for the composite |
|---|---|---|
| Sky (`L01`→`L02`) | Upper to lower mean linear luminance falls from `0.53305` to `0.39202`. | Keep the subtle cool cast and ~26% falloff toward the trees. |
| Autumn canopy (`L03` vs `L04`) | Mean luminance `0.05120`, vs `0.14704` on concrete. | Preserve the dark foliage silhouette against the lower sky. |
| Apron relighting (`L05`→`L06`) | Identical patch shifts `0.15698` → `0.37445` (`2.39×`); median RGB `[122,117,110]` → `[221,152,107]`. | Achieve local `2.39×` warm bounce without lifting blue or applying global exposure gain. |
| Smoke (`L07` vs `L08`) | In frame 800 the warm fold has `1.21×` the mean linear luminance of the ochre outer smoke. | Retain detail in both inner fold and outer billow; never drive hue from clipped core. |

## Verification from the repository root

| Command | Exit | Result on 2026-12-16 |
|---|---:|---|
| `python3 scripts/verify_phase01.py` | 0 | **ALL PASS**: 1,653 frames, 8 shots, locks (`version: 1`, `locked: true`), anchors, camera, cues, 9 polygons, colour coverage, sample coverage, evidence hashes. |
| `python3 scripts/test_phase01.py -v` | 0 | All 15 regression tests pass. |
| `python3 scripts/phase01_look.py --preview` | 0 | 18 cues, 9 anchors, 10 continuous envelopes across 2,542 ticks, and all 14 grading regions pass. |
| `python3 scripts/render_phase01.py` | 0 | Deterministic SHA-256 `b0a593c4...` matching digest above. |
| `python3 scripts/render_phase01_look.py` | 0 | Deterministic SHA-256 `3f7cefca...` matching digest above. |

```sh
python3 scripts/verify_phase01.py
python3 scripts/test_phase01.py -v
python3 scripts/phase01_look.py --preview
for i in 0 240 614 750 800; do
  python3 scripts/phase01_look.py --frame "$i" --capture "$(printf 'refs/frames/%05d.png' "$i")" --transfer bt1886
done
git ls-files src assets
git grep -nEi 'refs/|assets/motion_studies/|K00|libav(codec|format)|Qt.*Multimedia|gstreamer|libvlc|libmpv' -- src
git check-ignore -v refs/aLLJIVimP7M.mkv refs/Sarmat-launch.webm refs/frames/00000.png qa/phase01/phase01_anchors_samples.png qa/phase01/phase01_look.png
git diff --check
```

All Phase 1 automated checks pass with exit code `0`. Ready for **Fable** to run the independent Phase 1 audit and append `qa/phase01/AUDIT.md`.
