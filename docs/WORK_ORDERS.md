# WORK_ORDERS — Lead Dispatch Board

> **Owner:** Project Lead (`Magpie231`) · **Updated:** 2026-12-16 · **Contract:** [`CONTRACT.md`](CONTRACT.md) v1.12
> **Authority:** This file is the canonical work-order queue on `main`. Only the Lead edits this file and flips statuses (`OPEN` → `IN_REVIEW` → `DONE`).

## How Agents Scan for Work Orders

When prompted to *"scan gh for outstanding work orders"*:

1. Run `git fetch origin` and read `origin/main:docs/WORK_ORDERS.md` (or `git checkout main && git pull --ff-only`).
2. Check the **Dispatch Table** below for rows assigned to your role with status **`OPEN`**.
3. Follow the exact **Branch**, **Allowed Paths** (`CONTRACT.md` §5.2), **Deliverables**, and **Verification** rules inside your work-order section.
4. Do **not** edit `docs/WORK_ORDERS.md` or any path outside your `CONTRACT.md` §5.2 ownership. Push your branch to `origin` and report the branch name, commit hash, and verification results to the Lead.

---

## Dispatch Table

| ID | Assignee | Phase | Status | Branch | Depends on | Summary |
|---|---|---|---|---|---|---|
| [WO-001](#wo-001) | Astra 6.3 / Lead | 1 | **DONE** | `phase01/reference-lock` | — | Reference dissection, locked `CUES(t)`, S01 anchors/camera, `R01`–`R09` (`00723a8`) |
| [WO-002](#wo-002) | Fable | 1 (Audit) | **DONE** | `phase01/reference-lock` | WO-001 | Independent Phase 1 audit (`qa/phase01/AUDIT.md`, `fa84642`) |
| [WO-003](#wo-003) | Lead (`Magpie231`) | 2A | **DONE** | `phase02/audio-stems` | Phase 1 | Mastered 48 kHz PipeWire foley stems (`a01`–`a06`, `1494024`, −2.10 dBTP, Phase 2 signed off) |
| [WO-004](#wo-004) | Gemini (Neon) | 2B | **DONE** | `phase02/motion-studies` | Phase 1 | Isolated smoke (`M01`) & sabot (`M02`) 1080p60 studies (`b07bdf7`, Phase 2 signed off) |
| [WO-005](#wo-005) | **Astra 6.3** (v1.8) | 3 | **DONE** | `phase03/raw-plates` | Phase 1 | Cycle-1 native 4K Cycles plates (`5ebb4bd`); audited by Fable (`bf67de6`), polish moved to `WO-005B` |
| [WO-005B](#wo-005b) | **Astra 6.3** | 3 (Polish) | **DONE** | `phase03/raw-plates` | WO-009 | All `F-1`–`F-9` addressed (`71eadfa`: 25 plates + 8 `0 px` pairs, 24/24 byte-identical rerenders), merged & Phase 3 signed off in v1.9 |
| [WO-006](#wo-006) | **Astra 6.3** | 4 (Prep) | **DONE** | `phase04/prep-bakers` | Phase 1 | Bakers (`bake_bluenoise`, `bake_curl`, `bake_lut`) & `verify_assets.py` merged to `main` (`a5e8646`, 13/13 tests pass) |
| [WO-007](#wo-007) | Fable | 5 (Prep) | **DONE** | `phase05/wayland-scaffold` | Phase 1 | Qt6/LayerShellQt/HDR scaffold, `CUES(t)` parser, `tools/snap-stage.sh`, KWin capture spike merged to `main` (`575bff7`; D-1–D-4 codified in v1.7) |
| [WO-008](#wo-008) | **Astra 6.3** | 2 (Audit) | **DONE** | `phase02/audit` | WO-003, WO-004 | Independent Phase 2 audit (`qa/phase02/AUDIT.md`, `7695a56`) — PASS, merged & signed off |
| [WO-009](#wo-009) | **Fable** | 3 (Audit) | **DONE** | `phase03/audit` | WO-005 | Independent Phase 3 Cycle-1 audit (`qa/phase03/AUDIT.md`, `bf67de6`) — measurable PASS + findings `F-1`–`F-9` |
| [WO-009B](#wo-009b) | **Fable** | 3 (Delta Audit) | **DONE** | `phase03/audit` | WO-005B | Delta re-audit of `71eadfa` (`8496440`) — PASS, merged & Phase 3 signed off in v1.9 |
| [WO-010](#wo-010) | **Fable** | 9 (Prep) | **DONE** | `phase09/audio-and-capture` | Phase 2 | PipeWire audio engine (`a01`–`a06`, `L_audio` sync, micro-impulse), `D-4` defaults, `tools/qa-capture.sh` merged to `main` (`5270e87`; `D-1`–`D-6` ratified in v1.9) |
| [WO-011](#wo-011) | **Astra 6.3** | 4 (Prep) | **DONE** | `phase04/processor-and-sixway` | WO-005B | `process_plates.py`, `export_plate_aovs.py`, `bake_sixway.py`, `verify_pbr.py` G.4 light-sweep merged to `main` (`3696ef9`, 25/25 unit tests pass) |
| [WO-012](#wo-012) | **Astra 6.3** | 4 (Final) | **DONE** | `phase04/processed-assets` | Phase 3 | Full deterministic Phase 4 bake (`13e1888`: 160/160 byte-identical, 0 G.2/G.4 failures), audited (`56379a2`), merged & Phase 4 signed off in v1.11 |
| [WO-013](#wo-013) | **Fable** | 5–8 (Prep) | **DONE** | `phase05/scene-and-shaders` | v1.9, WO-011 | Merged to `main` (`ebcdc21`: 0 `D-5` stalls, 13 `.qsb` shaders, 4/4 `ctest`, G.5 readback & ΔE00 `0.014` idle match pass; `D-1`–`D-6` ratified in v1.10) |
| [WO-014](#wo-014) | **Fable** | 4 (Audit) | **DONE** | `phase04/audit` | WO-012 | Independent Phase 4 audit (`56379a2`, `qa/phase04/AUDIT.md`) — PASS, merged & Phase 4 signed off in v1.11 |
| [WO-015](#wo-015) | **Astra 6.3** | 2A Delta Audit + 5–10 QA Prep | **DONE** | `phase02/audio-delta-audit` | `8229893` | Phase 2A remaster audio delta sign-off + `scripts/audit_runtime_gates.py` (14/14 tests) merged to `main` (`3ee30c6`) |
| [WO-016](#wo-016) | **Fable** | 5–7 (Sign-off) | **IN_REVIEW** | `phase05-07/scene-calibration` | Phase 4 | Phase 5 ready for Astra audit (`4e40213`, `WO-018`); Lead visual QA found 4 Phase 6–7 fixes (`P04` hinge shift, G.4 treeline, smoke/fireball realism, vignette rim) rolled into `WO-019` |
| [WO-017](#wo-017) | **Astra 6.3** | 10 (Audit Prep) | **DONE** | `phase10/audit-prep` | Phase 4, WO-015 | `scripts/phase10_compare.py` + `phase10_checks.py` + locked audio test fix merged to `main` (`787c938`: 10/10 + 14/14 tests pass) |
| [WO-018](#wo-018) | **Astra 6.3** | 5 (Audit) | **DONE** | `phase05/audit` | WO-016 | Phase 5 audit merged (`16fb51a`): 8/10 pass, root-caused GLSL 150 `noise`→`_noise` rename (`blueNoiseTex` fix added to `WO-019`); idle GPU retry queued once Fable finishes `WO-019` |
| [WO-019](#wo-019) | **Fable** | 6–9 (Polish, Breakout, Audio & Installer) | **IN_REVIEW** | `phase06-09/polish-and-breakout` | WO-016, WO-017, WO-018 | Pushed (`f891f09`): `blueNoiseTex` fix, left-hinge `P04`, 5/5 G.4, dense smoke/fireball, Phases 8–9 reports & `tools/install.sh` — awaiting Astra audit (`WO-020`) |
| [WO-020](#wo-020) | **Astra 6.3** | 5–9 (Unified Audit, **P1**) | **OPEN** | `phase05-09/audit` | WO-019 | Independent quiet-GPU audit of `origin/phase06-09/polish-and-breakout` (`f891f09`): Phase 5 delta (`blueNoiseTex` + idle GPU) & Phases 6–9 (`qa/phase05–09/AUDIT.md`) |

---

## WO-001
- **Assignee:** Astra 6.3 (editorial/colour) & Lead (kinematics/camera/lock, per CONTRACT v1.4)
- **Status:** `DONE` (`480dc24`, merged to `main` @ `00723a8`)
- **Summary:** Phase 1 reference dissection, shot table `S01`–`S08`, locked `C00`–`C17` (`2,542` ticks), `S01` anchors `A01`–`A09`, `px_per_m = 162.9`, camera solve, lid curve (`142.3°` stop), 5 sabot tracks, and `R01`–`R09` sample register.

---

## WO-002
- **Assignee:** Fable (Auditor)
- **Status:** `DONE` (`fa84642`, merged to `main` @ `00723a8`)
- **Branch:** `phase01/reference-lock`
- **Deliverable:** `qa/phase01/AUDIT.md` — independent audit of `480dc24` verifying hashes, `ffprobe`, `verify_phase01.py`, `test_phase01.py`, `phase01_look.py`, deterministic sheet re-renders, spot-checks of shots/overlap/anchors/lid/sabots/polygons, G.1, and G.9. Passed with rulings F-1–F-6 resolved in CONTRACT v1.5.

---

## WO-003
- **Assignee:** Project Lead (`Magpie231`)
- **Phase:** Phase 2A — Mastered PipeWire Foley Stems
- **Status:** `DONE` (`1494024` merged to `main`, audited by Astra 6.3 `7695a56`, Phase 2 signed off in v1.7)
- **Base / Branch:** `main` (`00723a8`) → `phase02/audio-stems`
- **Allowed Paths:** `assets/audio/`, `qa/phase02/REPORT.md`
- **Governing Specs:** `CONTRACT.md` §8, §9.2; `TIMELINE_CUES.md` §4; `QA_GATES.md` Phase 2

### Deliverables
1. Six mastered stems in `assets/audio/` at **48 kHz, 24-bit or 32-bit float WAV/FLAC**:
   - `a01_guard_clack` (Click 1 red safety guard flip mechanical clack)
   - `a02_detent_thud` (Click 2 heavy Russian toggle detent thud, `C00` tick `0`)
   - `a03_hatch_hydraulics` (hydraulic pump + heavy steel blast-lid swing, `C02` tick `24` dur `940` and `C16` tick `2362` dur `180`)
   - `a04_mortar_thump` (cold-launch mortar gas generator thump, `C06` tick `1022`)
   - `a05_motor_roar` (first-stage solid-fuel ignition crack + sustained roar, `C09` tick `1186`)
   - `a06_sub_bass` (peak-ignition sub-bass pressure wave, `C10` tick `1301`)
2. `assets/audio/MANIFEST.json` recording for every stem: `id`, `file`, `sha256`, sample rate (`48000`), bit depth, duration, integrated loudness (LUFS) & true peak (dBTP) via `ffmpeg ebur128`, transient sample index for `a01`, `a02`, `a04`, and tail decay check (`< -60 dBFS` before EOF, zero DC offset, zero clicks).
3. Trial sum rendered at locked Phase 1 cue offsets (`C00`, `C02`, `C06`, `C09`, `C10`, `C16`) proving summed true peak **≤ −1.0 dBTP**, recorded in `qa/phase02/REPORT.md`.

### Handoff
Commit and push `phase02/audio-stems` for Astra 6.3's Phase 2 audit (paired with `WO-004`).

---

## WO-004
- **Assignee:** Gemini (Neon)
- **Phase:** Phase 2B — Isolated Smoke & Sabot Motion Studies
- **Status:** `DONE` (`b07bdf7` merged to `main`, audited by Astra 6.3 `7695a56`, Phase 2 signed off in v1.7)
- **Base / Branch:** `main` (`00723a8`) → `phase02/motion-studies`
- **Allowed Paths:** `assets/motion_studies/MANIFEST.json`, `qa/phase02/REPORT.md` (append Neon section; **never commit video binaries** — `.gitignore` excludes them)
- **Governing Specs:** `CONTRACT.md` §3.1, §3.5, §5.2, §9.2; `QA_GATES.md` Phase 2

### Deliverables
1. **Study M01 — Volumetric pyro smoke folds (`inner-fold vs. outer-billow`):**
   - Isolated subject only (zero text, zero UI, zero re-cut of `aLLJIVimP7M`).
   - Studies `aLLJIVimP7M` `00:24.560` (`S03 f0614`), `00:30.000` (`S04 f0750`), and `00:32.000` (`S04 f0800`): incandescent sodium-orange inner smoke folds (`L07` median `[188,81,23]`) rolling behind cold dense ochre-grey outer billows (`L08` median `[145,91,54]`), turbulent curl advection, zero flat billboard motion.
2. **Study M02 — Ballistic curved black sabot strip tumbling & arcs:**
   - Isolated subject only on clean overcast grey sky (zero text, zero UI).
   - Studies `aLLJIVimP7M` `S03 f0600`–`f0624` (`00:24.000`–`00:24.960`): 5 curved black sabot/seal strips separating cleanly along outward ballistic arcs with aerodynamic drag, end-over-end tumble spin, and warm fiery rim light from below.
3. Tracked `assets/motion_studies/MANIFEST.json` listing each clip's `id`, local filename, `sha256`, width/height, `fps`, `duration_s`, reference timestamps studied, model/version, and prompt.

### Auto-fail checks
- Never commit video binaries to git.
- Never submit a re-cut or crop of `aLLJIVimP7M`.
- Zero text or UI overlays in any clip.

### Handoff
Push `phase02/motion-studies` with `MANIFEST.json` and local sha256 verification for Astra 6.3's Phase 2 audit.

---

## WO-005
- **Assignee:** **Astra 6.3** *(delegated under CONTRACT v1.6; **unblocked under CONTRACT v1.8 via Blender 5.2.3 LTS headless Cycles**)*
- **Auditor:** **Fable** *(per CONTRACT v1.6 Owner ≠ Auditor rule)*
- **Phase:** Phase 3 — Native 4K Shadowless `#000000` Matte Plates & Master Key Art
- **Status:** `DONE` (`5ebb4bd` Cycle-1 audited by Fable `bf67de6`; Lead accepted Option 1 polish under **`WO-005B`** before final Phase 3 sign-off)
- **Base / Branch:** `main` (`33341fa`+) → `phase03/raw-plates` *(rebase onto latest `main` before committing)*
- **Allowed Paths:** `assets/raw_plates/`, `scripts/` *(reproducible Blender `bpy` generator script, e.g. `scripts/render_raw_plates_blender.py`)*, `qa/phase03/REPORT.md`
- **Governing Specs:** `CONTRACT.md` §4.3, §4.4, §4.5, §5.3 (v1.5), §5.4 (Ban #1, #2, #5, #6), §9.1–§9.2, §11 (v1.8); `QA_GATES.md` Phase 3

### Authorized Backend & Production Mandate (CONTRACT v1.8)
- Use **`/usr/bin/blender` (Blender 5.2.3 LTS headless Cycles via Python `bpy`)** on host `black` — verified working (`blender --background --python-expr ...`), deterministic, and capable of **native `3840 × 2160` (`upscale_factor = 1.0`)** 16-bit/8-bit PNG rendering.
- **Exact S01 Camera & Anchor Lock:** Configure the Cycles camera directly from `docs/CONTRACT.md` §5.3 (`vfov = 52.9°`, `horizon_y = 0.5625`, `height_m = 3.37`, range `13.33 m`, `px_per_m = 162.9`), respecting the v1.5 F-2 concentricity split (collar/lid at `A01`/`A03` `x = 0.4500/0.4484`, hinge at `A02`, hull/sabot/ignition at `x = 0.4555`, twin green domes at `A08`, left/right lattice masts at `A04`, autumn birch/pine treeline matching `A09`).
- **Zero Baked Lighting in `P00`–`P11` (Ban #2):** Render `P00`–`P11` as pure flat diffuse albedo (Cycles `Diffuse Color` pass or shadeless diffuse-only material output) with **zero shadows, zero contact shadows, zero specular hot spots, zero lens flares, zero fire/smoke, zero vignette**.
- **Exact `#000000` Mattes & `0.0 px` `_white` Companions:** Render isolated subjects (`P03`–`P11`) and the sky cutout in `P01`/`P02` against pure `RGB (0,0,0)` outside a 4 px margin. Render `P07_sabot_1..5_white`, `P09_guard_closed_white`, and `P10_guard_open_white` from the identical Cycles camera/mesh with world background swapped `#000000` → `#FFFFFF` (guaranteed `0.0 px` alignment).
- **1:1 Photorealism Bar (NO sterile/plastic CG):**
  - Build rich weathered materials: multi-scale concrete expansion joints, aggregate micro-grain, oil/rust staining around anchor plates, distinct wet-puddle dark zones vs. weathered dry concrete (`L04` `[118,113,108]`, `L05` `[122,117,110]`); dense instanced autumn birch (gold foliage, white bark) & northern pine/spruce trees matching `A09` & `L03` (`[82,70,28]`); weathered olive-green painted armored steel with weld seams, radial lid ribs, bolt heads, chipped paint wear; matte-black composite rocket hull & 5 curved sabot strips with shock-pad lugs; brushed stainless-steel Russian toggle housing with directional micro-brush grain, chamfered bevels, slotted screws, blank recessed legend plate (**zero text**, Ban #5), and glossy translucent ruby-red acrylic safety guard.
  - `K00_master_key_art` MUST be a full lit Cycles volumetric render of the S01 scene at peak ignition (`C10`): collar fireball (`R01`), self-shadowed sodium-orange inner smoke folds (`R03`/`L07`) & cold ochre-grey outer billows (`R05`/`L08`), 5 flying sabot silhouettes, crisp elongated amber specular streaks on wet concrete puddles (`L06` `[221,152,107]`, ~`2.39×` local apron lift), and 1-bounce warm relighting on the open lid underside, vent domes, masts, and treeline.
- **Phase 4 Synergy (optional prep):** Structuring the `bpy` scene so Phase 4 can also export Cycles ground-truth AOVs (`_normal` OpenGL +Y, `_rough`, `_metal`, `_height`, `_ao`, `_matid`) will accelerate Phase 4 once Phase 3 signs off (do **not** write into `assets/processed/` during Phase 3).
- **Never** copy or upscale reference frames from `refs/` (Ban #6), and **never** include text/glyphs in any plate (Ban #5).

### Self-Verification Required Before Push
1. Run `scripts/verify_assets.py --audit-phase3 --manifest assets/raw_plates/MANIFEST.json --out-dir /tmp/phase03_self_audit` — **must exit 0 (0 failures)**.
2. Run `scripts/phase01_look.py --frame 0 --capture <P00+P01 idle composite> --transfer srgb` — verify `L01`–`L05` colour grading (`ΔE00 ≤ 6`) and record results in `qa/phase03/REPORT.md`.
3. Record exact `tool` (`Blender 5.2.3 LTS headless Cycles`), script path, seed, dimensions, bit depth, `sha256`, and `upscale_factor: 1.0` in `assets/raw_plates/MANIFEST.json`.

### Hard Rules (Auto-fail if violated)
- **Long edge ≥ 2048 px** for every plate (prefer native 4K 16:9 where supported so Phase 4 upscale factor ≤ 2.0).
- **Pure `#000000` matte background** on every isolated plate (`RGB (0,0,0)` outside a 4 px margin of the subject): zero shadow, zero contact shadow, zero reflection, zero specular hot spot, zero lens flare, zero glow, zero vignette.
- **Zero baked fire/smoke/lighting** in `P00`–`P11` (flat overcast diffuse only, Ban #2). **Only `K00`** shows peak ignition, fire, smoke, and reflections.
- **Zero text or glyph-like marks anywhere** (Ban #5 — no Cyrillic, no Latin, no stencil numbers; Astra composites vector `ПУСК` and stencils in Phase 4).
- **Pixel-aligned `_white` (`#FFFFFF`) companions** required for near-black/translucent subjects: `P07_sabot_1..5_white`, `P09_guard_closed_white`, `P10_guard_open_white` (same subject pass with background-only swap, alignment ≤ 1 px).
- **Camera & framing lock (`P01`/`P02`/`K00`):** match `S01` (`horizon_y = 0.5625` ±0.5%, `vfov = 52.9°`, `A01` pad center `[0.45, 0.8167]`, `A02` left hinge `[0.2797, 0.7778]`→`[0.3078, 0.8639]`, `A03` collar ellipse, `A08` twin green vent domes, `A09` autumn birch/pine canopy, `A04` red-and-white lattice lightning masts). Match `L01`–`L05` overcast Plesetsk colours.

### Deliverable Checklist (`assets/raw_plates/`)
- `P00_sky` — Full-frame overcast northern sky, smooth subtle cool gradient (`L01` `[197,196,203]` → `L02` `[175,173,180]`), zero sun/flares.
- `P01_pad_dormant` — Full-frame wet overcast concrete launch pad apron, autumn birch/pine treeline (`A09`), twin green mushroom vent domes (`A08`), lattice lightning masts (`A04`), **closed** olive-green radial circular blast hatch on collar (`A03`), sky region pure `#000000` (QA match target for idle composite).
- `P02_pad_open` — Pixel-aligned twin of `P01_pad_dormant` with **hatch open and NO lid**, dark recessed olive-green steel collar & inner shaft interior visible, sky region `#000000` (live base plate).
- `P03_lid_closed` — Isolated circular olive-green armored blast hatch, top face, closed perspective matching `A03`, flat diffuse, `#000000` matte.
- `P04_lid_open125` — Isolated circular blast hatch at its measured open pose (`142.3°`, underside and hydraulic rib structure visible), flat diffuse, `#000000` matte.
- `P05_lid_edge` — Isolated armored blast hatch edge-on thickness strip (~90° transition pose), flat diffuse, `#000000` matte.
- `P06_hull` — Isolated full-length matte-black composite vertical rocket fuselage with subtle upper-stage taper (matching `1.86 m` diameter / `22.7 m` length proportions, blank surface with zero markings/text), `#000000` matte.
- `P07_sabot_1` .. `P07_sabot_5` **+ `P07_sabot_1_white` .. `P07_sabot_5_white`** — **5** distinct curved black composite fairing/seal strips matching Phase 1 locked count `5`, flat diffuse, pixel-aligned `#000000` and `#FFFFFF` pairs.
- `P08_toggle_housing` — Brushed-steel Russian industrial toggle switch housing, switch OFF, no guard, blank nameplate (zero text), `#000000` matte.
- `P09_guard_closed` **+ `P09_guard_closed_white`** — Glossy translucent red acrylic flip safety guard, closed pose, pixel-aligned `#000000` and `#FFFFFF` pair.
- `P10_guard_open` **+ `P10_guard_open_white`** — Glossy translucent red acrylic flip safety guard, flipped-open pose, pixel-aligned `#000000` and `#FFFFFF` pair.
- `P11_switch_thrown` — Isolated metal toggle switch lever in the thrown/armed position (blank, zero text), `#000000` matte.
- `K00_master_key_art` — Full-frame 1:1 peak-ignition VFX look target matching `S01` framing, wet-puddle amber specular streaks (`L06`), collar fireball (`R01`), incandescent inner smoke folds (`R03`/`L07`), cold ochre-grey outer billows (`R05`/`L08`), and 5 flying curved strip silhouettes. Marked `role: look_target_only` (never loaded at runtime).
- `assets/raw_plates/MANIFEST.json` with `sha256`, dimensions, bit depth, `transfer`, `alpha`, `blend`, model/version, and exact prompt for every file.

### Handoff
Commit and push `phase03/raw-plates` with `qa/phase03/REPORT.md` for **Fable's** independent Phase 3 audit.

---

## WO-006
- **Assignee:** Astra 6.3
- **Phase:** Phase 4 Preparation (Zero-Plate-Dependency Bakers, Thermal LUT & Verification Suite)
- **Status:** `DONE` (`a5e8646` merged to `main`, 13/13 unit tests pass)
- **Base / Branch:** `main` (`00723a8`) → `phase04/prep-bakers`
- **Allowed Paths:** `scripts/` (do **NOT** commit into `assets/processed/` or request Phase 4 sign-off until Phases 2 & 3 sign off, per CONTRACT §9.3)
- **Governing Specs:** `CONTRACT.md` §1.3, §3.1, §3.2, §4.1–§4.5, §5.2, §9.2; `TIMELINE_CUES.md` §5; `QA_GATES.md` G.2, G.4, G.5, Phase 2, Phase 3, Phase 4

### Objective
While Phase 2 and Phase 3 assets are in production, build and unit-test the Phase 4 bakers that have **zero dependency on Banana plates**, plus the automated gate validators you will need to audit Phases 2 & 3 and run Phase 4:

1. **`scripts/bake_bluenoise.py`** (CONTRACT §1.3, QA Phase 4):
   - Generates deterministic 256×256 4-channel linear void-and-cluster blue noise (`bluenoise_256.png`) + radially averaged power spectrum check proving low-frequency suppression.
2. **`scripts/bake_curl.py`** (CONTRACT §3.1, G.2):
   - Generates deterministic multi-octave toroidal (seamlessly tiling) curl-noise + heightmap erosion textures and verifies the G.2 wrap-boundary gradient seam metric (`<= interior mean + 3σ`).
3. **`scripts/bake_lut.py`** (CONTRACT §3.2, QA Phase 4):
   - Reads the **locked** Phase 1 `samples` (`R01`–`R06`) directly from `docs/TIMELINE_CUES.md` §5 (never hardcoded copies, §0.2.4).
   - Samples `refs/frames/` with BT.1886 EOTF (`γ = 2.4`), strictly excludes clipped pixels (`>= 250/255`, so `R01` is excluded from hue/chroma fitting), fits the unclipped `lut_mid` (`R02`, `R04`) → `lut_smoke` (`R05`) bands, and extends luminance above 1.0 via relative blackbody radiance joined C⁰ in value and C¹ in log-luminance.
   - Outputs 1024-sample 16-bit linear PNG + `thermal_lut.json` sidecar (`peak_linear > 1.0`, `kelvin <-> u` table, source frame list) + OpenEXR half-float archive master (to a configurable `--out-dir` so tests run in `/tmp` without touching `assets/processed/` yet).
4. **`scripts/verify_assets.py`** (CONTRACT §4.2, G.2, G.4, G.5):
   - Full manifest schema/sha256/dimensions/bit-depth/transfer/alpha/blend validator.
   - Automated 4-background (`#000000`, `#555555`, `#FFFFFF`, `#FF8800`) contact sheet generator + halo metric (`0 < α < 1` dilated by 2 px, δ = `2/255`, fail on any connected component ≥ 4 px).
   - Tiling seam metric (`wrap gradient <= interior mean + 3σ`) and premultiplication validity (`RGB <= α + 1 LSB` except `opaque+additive`).
   - Also include `--audit-phase2` / `--audit-phase3` modes (checking 48 kHz / `ebur128` / ≤ −1.0 dBTP / tail < −60 dBFS for Phase 2, and long edge ≥ 2048 px / pure `#000000` margin / ≤ 1 px `_white` companion alignment for Phase 3) so you can audit Phases 2 & 3 instantaneously once they land.
5. Unit tests (`scripts/test_phase04_bakers.py`) verifying determinism, LUT C⁰/C¹ continuity and `peak_linear > 1.0`, blue-noise power spectrum, curl tiling seam metric, and halo detector positive/negative controls.

### Verification & Handoff
- Run your unit tests and dry-run all four scripts into `/tmp/phase04_dryrun` (confirm `git status` shows zero files under `assets/` or `docs/`).
- Push `phase04/prep-bakers` to `origin` and report commit hash + test results to Lead.

---

## WO-007
- **Assignee:** Fable
- **Phase:** Phase 5 Preparation (Wayland/Qt6/HDR Scaffold, `CUES(t)` Runtime & Phase 10 Capture Spike)
- **Status:** `DONE` (`575bff7` merged to `main`; Lead rulings D-1–D-4 codified in CONTRACT v1.7)
- **Base / Branch:** `main` (`00723a8`) → `phase05/wayland-scaffold`
- **Allowed Paths:** `src/`, `tools/`, `qa/phase05/PREP_SPIKE.md` (prep notes only; do **NOT** touch `docs/`, `scripts/`, or `assets/`, and do **NOT** request Phase 5 sign-off until Phase 4 signs off)
- **Governing Specs:** `CONTRACT.md` §0.3, §1.1–§1.3, §3.3, §3.6, §5.1, §5.2, §5.4 (Ban #1, #3, #6, #7), §6 (Phase 10 capture blocker), §7.1–§7.4; `TIMELINE_CUES.md` §4

### Objective
While Phases 2–4 assets are in production, build and verify the zero-asset runtime foundation on host `black` (KDE Plasma 6.7.4 Wayland, Qt 6.11.2, `LayerShellQt` 6.7.4, RX 7900 XT, DP-1 3840×2160@120 HDR):

1. **Build & Wayland Layer-Shell Scaffold (`src/`):**
   - Standalone Qt6/QML CMake project compiling GLSL 440 shaders via `/usr/lib/qt6/bin/qsb` (precompiled `.qsb`, zero first-launch hitch).
   - Three `LayerShellQt` surface types matching `CONTRACT.md` §7.1:
     - **Widget** (`bottom`, DP-1, full 3840×2160, `exclusive_zone = -1`, input region = `A05_hover_trigger` rect only, keyboard `none`).
     - **Breakout overlay** (`overlay`, DP-1, full 3840×2160, `exclusive_zone = -1`, empty click-through input region, keyboard `none`).
     - **Side flash** (`overlay`, runtime-discovered side outputs `HDMI-A-1` & `DP-2`, inner edge computed dynamically from global output geometry, empty input region, keyboard `none`).
   - Confirm and log the negotiated HDR swapchain/colour format on DP-1 via Qt RHI / `wp_color_manager_v1` (CONTRACT §1.2).
   - Include the deterministic **offline `frame(t)` render mode** (CONTRACT §3.6) outputting 3840×2160 PNG/EXR for `tools/snap-stage.sh`.
   - Include a premultiplied-RGBA custom texture loader (`QImage::Format_RGBA64_Premultiplied` / zero re-premultiply per CONTRACT §4.1).
2. **Canonical `CUES(t)` & Anchor Loader + Linear HDR Shader Shells (`src/`):**
   - Parse `docs/CONTRACT.md` (`yaml anchors`) and `docs/TIMELINE_CUES.md` (`yaml cues`) directly (no hand-edited copies, §0.2.4) and evaluate smoothstep envelopes deterministically on 120 Hz integer ticks (`0`–`2542`).
   - Implement reusable `.qsb` shader building blocks: AgX filmic tone mapper (HDR + SDR paths), 256² R2-offset spatiotemporal triangular-PDF blue-noise dithering, and 13-tap downsample / tent upsample energy-conserving 3-layer bloom (`Σ luminance` conserved within ±2%).
   - Respect Ban List #1/#3/#6/#7 strictly (zero procedural architecture, zero `refs/` or video-decoder references, zero focus stealing).
3. **Native 4K Verification Tool (`tools/snap-stage.sh`):**
   - Automatically asserts DP-1 mode `3840x2160@120`, output scale `1`, surface buffer `3840×2160`, and offline `frame(t)` render `3840×2160` (exiting non-zero on any mismatch, CONTRACT §5.1).
4. **Phase 10 KWin Capture Backend Spike (`qa/phase05/PREP_SPIKE.md`):**
   - Evaluate KWin-compatible 3840×2160 @ 120 fps video+audio capture candidates on host `black` (CONTRACT §6 open blocker: `xdg-desktop-portal ScreenCast → PipeWire` with GStreamer `pipewiresrc` / OBS vs Spectacle/KPipeWire).
   - Record concrete test results (achieved resolution, fps, dropped-frame rate, audio sync capability, automation viability for `tools/qa-capture.sh`) and recommend one backend for the Lead's Phase 10 contract amendment.

### Verification & Handoff
- Verify clean build, `CUES(t)` unit tests, HDR negotiation log, G.8 focus/click-through smoke test, G.9 Ban List grep clean (`0` hits), and `tools/snap-stage.sh` native 4K assertions.
- Push `phase05/wayland-scaffold` to `origin` and report commit hash + spike recommendation to Lead.

---

## WO-008
- **Assignee:** **Astra 6.3** (Auditor)
- **Phase:** Phase 2 — Independent Audit (`qa/phase02/AUDIT.md`)
- **Status:** `DONE` (`7695a56` merged to `main`; findings #1–#3 resolved and Phase 2 signed off in v1.7)
- **Base / Branch:** `main` → `phase02/audit`
- **Allowed Paths:** `qa/phase02/AUDIT.md` (append-only; do **NOT** modify `assets/audio/`, `assets/motion_studies/`, `docs/`, or `qa/phase02/REPORT.md`)
- **Audited Commits:**
  - Phase 2A (`WO-003`): `phase02/audio-stems` @ `cb1831e`
  - Phase 2B (`WO-004`): `phase02/motion-studies` @ `dfb6902`
- **Governing Specs:** `CONTRACT.md` §5.2, §8, §9.2; `QA_GATES.md` Phase 2, G.1

### Independent Audit Tasks
1. Inspect `origin/phase02/audio-stems` (`cb1831e`):
   - Verify all 6 stems (`a01`–`a06`) are 48 kHz, 24-bit stereo WAV (`pcm_s24le`) and match `assets/audio/MANIFEST.json` SHA-256 digests.
   - Independently re-run `ffmpeg ebur128=peak=true` on all 6 stems and verify the Phase 1 cue-aligned trial sum (`qa/phase02/trial_sum.wav` or freshly reconstructed from locked `TIMELINE_CUES.md` ticks) peaks at `≤ −1.0 dBTP`.
   - Independently verify transient sample markers (`a01`, `a02`, `a04`), zero DC offset, zero start/end clicks, and tail decay `< −60 dBFS` before EOF on every stem.
2. Inspect `origin/phase02/motion-studies` (`dfb6902`) and local gitignored binaries in `assets/motion_studies/`:
   - Verify `M01_smoke_folds.mp4` (`1920×1080 @ 60 fps`, `4.0 s`) and `M02_sabot_tumbling.mp4` (`1920×1080 @ 60 fps`, `2.5 s`) match `assets/motion_studies/MANIFEST.json` SHA-256 digests and `ffprobe` metadata.
   - Visually inspect sample frames of `M01` and `M02` to confirm isolated subjects (zero text, zero UI, not a re-cut of `aLLJIVimP7M`), inner-fold vs. outer-billow smoke contrast (`M01`), and 5 tumbling sabot strips on arcs (`M02`).
   - Confirm zero video binaries are committed in `origin/phase02/motion-studies` (`git ls-files assets/motion_studies`).
3. Verify G.1 ownership compliance across both branches.
4. Write `qa/phase02/AUDIT.md` with independent command outputs, explicit Pass/Fail verdicts for every Phase 2 gate item, and your Auditor sign-off citing `cb1831e` and `dfb6902`. Commit and push `phase02/audit` to `origin`.

---

## WO-009
- **Assignee:** **Fable** (Independent Auditor)
- **Phase:** Phase 3 — Independent Audit (`qa/phase03/AUDIT.md`)
- **Status:** `DONE` (`bf67de6` on `phase03/audit` — all measurable gates PASS, 23/23 P-plates re-rendered byte-identical; findings `F-1`–`F-9` dispatched to Astra under `WO-005B`, after which Fable will run a quick delta re-audit)
- **Base / Branch:** `main` → `phase03/audit`
- **Allowed Paths:** `qa/phase03/AUDIT.md` (append-only; do **NOT** modify `assets/raw_plates/`, `scripts/`, `docs/`, or `qa/phase03/REPORT.md`)
- **Audited Commit:** `origin/phase03/raw-plates` @ `5ebb4bd` (base `a0045cb`, CONTRACT v1.8)
- **Governing Specs:** `CONTRACT.md` §4.3, §4.4, §4.5, §5.2, §5.3 (v1.5), §5.4 (Ban #1, #2, #5, #6), §9.1–§9.2, §11 (v1.8); `QA_GATES.md` Phase 3, G.1, G.9

### Independent Audit Tasks
1. Inspect `origin/phase03/raw-plates` (`5ebb4bd`):
   - Verify all 24 plates (`P00`–`P11`, 5 sabot strips `P07_1..5` + `_white`, `P09`/`P10` + `_white`, and `K00`) are present, native `3840×2160` 16-bit RGB PNG (`upscale_factor = 1.0`), and match `assets/raw_plates/MANIFEST.json` SHA-256 digests and provenance fields.
   - Independently run `scripts/verify_assets.py --audit-phase3 --manifest assets/raw_plates/MANIFEST.json --out-dir /tmp/fable_phase03_audit` (must exit 0, 0 failures).
   - Independently run `scripts/phase03_proof.py` and `scripts/phase01_look.py --frame 0 --capture <idle.png> --transfer srgb` + `--frame 240 --capture assets/raw_plates/K00_master_key_art.png --transfer srgb` and verify ΔE00 ≤ 6.
2. Independent spot-checks & visual review:
   - Confirm pure `#000000` matte outside 4 px margin on all isolated plates & `P01`/`P02` sky cutouts, and `≤ 1 px` (reported `0 px`) silhouette alignment on all 7 `_white` companion pairs.
   - Confirm `P01` vs `P02` pixel identity outside the `P03` lid cutout and verify `S01` camera/horizon (`horizon_y = 0.5625` ±0.5%) and anchor alignment (`A01`–`A09`).
   - Confirm **zero baked shadows, specular, lens flares, fire or smoke** in all P-plates (Ban #2), **zero text or glyph-like marks** anywhere (Ban #5), and **no reference video frames** sampled/mapped onto plates (Ban #6; inspect `scripts/render_raw_plates_blender.py`).
   - Verify `K00` matches peak-ignition look targets (`R01`, `R03`/`L07`, `R05`/`L08`, `L06` wet-puddle streaks, 5 sabots) and is tagged `look_target_only`.
   - Confirm G.1 strict ownership compliance across `a0045cb..5ebb4bd` (only `assets/raw_plates/`, `scripts/`, `qa/phase03/REPORT.md` touched) and G.9 cleanliness.
3. Write `qa/phase03/AUDIT.md` with independent command outputs, spot-check findings (including honest visual fidelity notes for Phase 4–5), explicit Pass/Fail verdicts for every Phase 3 gate item, and your Auditor sign-off citing commit `5ebb4bd`. Commit and push `phase03/audit` to `origin`.

---

## WO-005B
- **Assignee:** **Astra 6.3**
- **Auditor:** **Fable**
- **Phase:** Phase 3 Polish — Remediation of Fable Audit Findings (`F-1`–`F-9`)
- **Status:** `DONE` (`71eadfa` audited by Fable `8496440`, merged to `main`, Phase 3 signed off in v1.9)
- **Base / Branch:** `phase03/raw-plates` (`5ebb4bd`) — continue committing on `phase03/raw-plates`
- **Allowed Paths:** `assets/raw_plates/`, `scripts/`, `qa/phase03/REPORT.md`
- **Reference Audit:** `origin/phase03/audit:qa/phase03/AUDIT.md` (`bf67de6`)

### Lead Rulings & Required Fixes (on `5ebb4bd`)
Your Cycle-1 plates passed every measurable gate and re-rendered byte-identically in 35 s. Before Lead signs off Phase 3, apply one focused polish pass resolving Fable's audit findings:

1. **`F-1` — Photorealism upgrade (`P01`, `P02`, `P03`–`P05`, `P08`):**
   - **Concrete apron (`P01`/`P02`):** Replace the uniform square slab grid with **irregular poured concrete sections** matching `S01 f0000` (wide irregular apron joints, hairline tar/expansion cracks, multi-scale damp mottling, fine mineral aggregate grain, subtle oil/rust staining around anchor plates, and irregular puddle patches matching `L04`/`L05`).
   - **Treeline (`A09`) & grass verge:** Replace flat-shaded triangular tree cones with **denser, organic, irregular birch & spruce foliage silhouettes** (fine ragged leaf clusters / pine boughs, richer natural colour variation across muted ochre, olive, gold, pale birch bark, and dark conifer shadow pockets matching `S01 f0000` & `L03`) plus an irregular natural dry-autumn grass/weed/soil verge along the concrete edge (no uniform geometric grass spikes).
   - **Hardware micro-detail (`P03`–`P05`, `A08`, `P08`):** Add realistic surface weathering, micro-bevels, weld/bolt wear, and fine directional steel grain (strictly flat diffuse albedo, zero baked shadows/specular, zero text).
2. **`F-2` — `P05_lid_edge` true ~90° edge-on transition pose:**
   - Re-render `P05_lid_edge` as the actual thin **~90° edge-on armored lid thickness strip** seen from the S01 camera along `A02` (edge rim thickness, seal flange, and hinge knuckle — not an oblique 501-px-wide underside view).
3. **`F-3` & `F-4` — Stage-scale `P06_hull` + pixel-aligned `P06_hull_white` companion:**
   - Render `P06_hull` at **true native stage scale (`~303 px` first-stage diameter matching `162.9 px/m × 1.86 m`, full length `~3,698 px` on a portrait native canvas such as `2160 × 3840`, `upscale_factor = 1.0`)**.
   - Deliver pixel-aligned **`P06_hull_white.png`** (same camera/mesh/seed, world background `#000000` → `#FFFFFF`, `0 px` silhouette difference) so Phase 4 can extract clean two-background alpha on the near-black hull. Update `scripts/verify_assets.py` / `scripts/audit_inputs.py` so `P06_hull` + `P06_hull_white` is verified alongside the other 7 pairs (8 pairs total).
4. **`F-5` — `P00_sky` lower horizon gradient:**
   - Hold the lower half of `P00_sky` smoothly around `L02` (`[175, 173, 180]`) across the treeline horizon (`y = 0.45–0.60`), rather than darkening down to `(118, 116, 121)` at the bottom edge.
5. **`F-8` — Foreground left lightning mast (`A04`):**
   - Place the left lattice mast in front of the treeline (matching `S01 f0000`) so its base at `A04` left is visible in front of the trees, not occluded behind foliage.
6. **`F-9` — Detailed `P02_pad_open` silo shaft interior:**
   - Model visible **recessed olive-green cylindrical concrete/steel collar walls, stepped inner canister rim, latch brackets, and concentric flange detail** inside `P02`'s open silo opening (matching `S01 f0180`) instead of flat near-black, so Phase 7 relighting has real interior geometry.
7. **`F-6` — `K00_master_key_art` (optional / time-boxed):**
   - `K00` is `look_target_only` and already passed `L06`/`R07` ΔE00. If you can also refine `K00` cleanly (denser dark-ochre upper smoke cap and open lid extending off the left edge at `142.3°` like `S01`) in reasonable time, include it; otherwise retain `5ebb4bd`'s `K00` and document that explicitly in `qa/phase03/REPORT.md`.

### Verification & Handoff
- Re-run `scripts/verify_assets.py --audit-phase3` (**0 failures**, 25 plates + 8 companion pairs), `scripts/phase03_proof.py`, `scripts/phase01_look.py --frame 0 --capture <idle.png> --transfer srgb` (`L01`–`L05` ΔE00 ≤ 6), `scripts/test_phase04_bakers.py -v`, and confirm byte-identical P-plate rerenders.
- Append a `WO-005B` remediation summary to `qa/phase03/REPORT.md`, commit, and push `phase03/raw-plates` to `origin`.

---

## WO-010
- **Assignee:** **Fable**
- **Phase:** Phase 9A Prep — PipeWire Audio Engine, `D-4` Cue Defaults & `tools/qa-capture.sh` Hardening
- **Status:** `DONE` (`5270e87` merged to `main` @ `1543420` — 34/34 Ninja build, 3/3 `ctest`, 12/12 `check-cues.py`, 23/23 `check-audio.py`, 5/5 `qa-capture.sh` 10 s 4K/48 kHz stereo decodable captures; findings `D-1`–`D-6` in `qa/phase09/PREP_AUDIO_CAPTURE.md` queued for Contract v1.9)
- **Base / Branch:** `main` (`b23c3a0`+) → `phase09/audio-and-capture`
- **Allowed Paths:** `src/`, `tools/`, `qa/phase09/PREP_AUDIO_CAPTURE.md` (do **NOT** touch `docs/`, `scripts/`, or `assets/`; prep notes only, no Phase 9 sign-off requested yet)
- **Governing Specs:** `CONTRACT.md` §3.6, §5.2, §5.4 (Ban #6, #7), §6 (v1.7 D-1), §8; `TIMELINE_CUES.md` §4 (v1.7 D-4); `assets/audio/MANIFEST.json` (signed off in Phase 2)

### Objective
Phase 2 mastered 48 kHz 24-bit stereo WAV stems (`assets/audio/a01`–`a06` + `MANIFEST.json`) are signed off and merged on `main`. While Astra executes `WO-005B`, implement and verify three zero-plate-dependency runtime/tooling components:

1. **Contract v1.7 `D-4` Pre-Cue Envelope Defaults (`src/app/cues.cpp`, `tools/check-cues.py`):**
   - Implement the ratified `D-4` pre-cue defaults (`C01.opacity = 1.0` prior to `C01`, `C08.occlusion = 1.0` during `C06`→`C08`) so `test_cues` and `tools/check-cues.py` cover all 12 envelopes cleanly.
2. **PipeWire Audio Engine & Deterministic Micro-Impulse (`src/`):**
   - Load `assets/audio/a01`–`a06` (24-bit 48 kHz stereo WAVs) and parse `assets/audio/MANIFEST.json` (`transient_sample` for `a01`, `a02`, `a04`, `a05`) with zero video-decoder linkage (Ban #6).
   - Stream audio via native PipeWire (`libpipewire` / `pw_stream`) at 48 kHz without altering host `clock.min-quantum`.
   - Query live sink latency `L_audio` at launch, log it, and schedule visual `t = 0 = click₂ + max(0, L_audio − L_video)` so transient onsets land on `C00`, `C02`, `C06`, `C09`, `C10`, and `C16` (plus Click 1 `a01_guard_clack` and `C16` `-2 dB` gated smooth fade).
   - **Resilience:** if no PipeWire sink exists or the sink drops/suspends mid-sequence, the visual monotonic clock MUST continue uninterrupted and silently (zero crash, zero stall).
   - **Deterministic 150 ms micro-impulse:** precompute offline/at-startup from `a04_mortar_thump` and `a06_sub_bass` envelopes, content-only displacement capped strictly `≤ 4 px` at 4K (unit-tested for determinism and cap).
3. **Phase 10 KWin Capture Tool (`tools/qa-capture.sh`, Contract v1.7 `D-1`):**
   - Harden the Portal ScreenCast → PipeWire → GStreamer (`pipewiresrc`) pipeline from `tools/capture-spike.py` into `tools/qa-capture.sh`:
     - Fix the broken VA-API H.265 reference-frame issue (e.g. clean `vah265enc` IDR/GOP settings or fast-disk lossless/raw capture + offline encode) so 100% of captured frames decode cleanly with zero missing-reference errors.
     - Capture PipeWire sink monitor audio with explicit `audio/x-raw,rate=48000,channels=2` caps (no 44.1 kHz mono fallback).
     - Verify container reports `3840×2160`, 48 kHz stereo audio, and log frame-interval stats + SHA-256.

### Verification & Handoff
- Clean Ninja build (0 warnings/errors), `ctest` passing (`test_cues` + new audio/micro-impulse unit tests), `tools/check-cues.py` passing, PipeWire sink-drop resilience test, `tools/qa-capture.sh` 10 s decodable capture check, and G.9 Ban List grep clean (`0` hits).
- Record test results in `qa/phase09/PREP_AUDIO_CAPTURE.md`, commit, and push `phase09/audio-and-capture` to `origin`.

---

## WO-009B
- **Assignee:** **Fable** (Independent Auditor)
- **Phase:** Phase 3 — Delta Re-Audit (`qa/phase03/AUDIT.md`)
- **Status:** `DONE` (`8496440` merged to `main`; Phase 3 signed off in v1.9)
- **Base / Branch:** `phase03/audit` (`bf67de6`) — append delta section to `qa/phase03/AUDIT.md`
- **Allowed Paths:** `qa/phase03/AUDIT.md` (append-only)
- **Audited Commit:** `origin/phase03/raw-plates` @ `71eadfa`
- **Governing Specs:** `CONTRACT.md` §4.3–§4.5, §5.2, §5.3, §5.4, §9.1–§9.2, §11 (v1.8); `QA_GATES.md` Phase 3, G.1, G.9

### Delta Audit Tasks
1. Independently re-run `scripts/verify_assets.py --audit-phase3` (25 plates + 8 companion pairs including `P06_hull` + `P06_hull_white`), `scripts/phase03_proof.py`, `scripts/phase01_look.py --frame 0` (`L01`–`L05` ≤ 6), and spot-check byte-identical rerendering on updated plates (`P00`, `P05`, `P06` pair).
2. Verify closure of Cycle-1 findings `F-1` through `F-9` (concrete/foliage upgrade, edge-on `P05` `105×1317 px`, native portrait `P06` `303 px` width + `0 px` `_white` pair, `P00` horizon `L02`, foreground left mast `A04`, recessed `P02` silo interior, retained pinned `K00`).
3. Append a concise delta verdict & updated Auditor sign-off citing commit `71eadfa` to `qa/phase03/AUDIT.md`, commit, and push `phase03/audit`.

---

## WO-011
- **Assignee:** **Astra 6.3**
- **Phase:** Phase 4B Prep — Plate Processor, Cycles PBR AOV Exporter, 6-Way Smoke Flipbooks & Vector Typography
- **Status:** `DONE` (`3696ef9` merged to `main`; 14/14 baker tests + 11/11 pipeline tests pass; unblocked into `WO-012`)
- **Base / Branch:** `phase03/raw-plates` (`71eadfa`, rebased/merged cleanly with `main` scripts) → `phase04/processor-and-sixway`
- **Allowed Paths:** `scripts/` (do **NOT** commit files into `assets/processed/` or request Phase 4 sign-off until Lead merges & signs off Phase 3, per CONTRACT §9.3)
- **Governing Specs:** `CONTRACT.md` §1.1, §2.1, §3.1, §4.1–§4.5, §5.2, §9.1–§9.2; `QA_GATES.md` G.2, G.4, G.5, Phase 4

### Objective
Build, unit-test, and dry-run (into `/tmp/phase04_dryrun`) the remaining Phase 4 pipeline scripts so that as soon as Phase 3 signs off, Phase 4 (`assets/processed/`) can be baked cleanly in one deterministic run:

1. **`scripts/process_plates.py`** (CONTRACT §2.1, §4.1, §4.3, §4.5):
   - Runs deterministically from raw plates (`assets/raw_plates/`) + Blender 5.2.3 LTS PBR AOV exports into a configurable `--out-dir`:
     - **Alpha extraction & premultiplication (§4.1):** two-background difference matting for all 8 `_white` pairs (`P06`, `P07_1..5`, `P09`, `P10`) and `#000000` matte extraction for remaining isolated plates; color decontamination (`straight = observed / α`, clamped); full push-pull edge-color dilation into `α ≈ 0`; linear-light Lanczos-3 resampling (all native 4K `upscale_factor = 1.0`); linear-light premultiplication **exactly once**, saved as 16-bit linear premultiplied PNGs (`RGBA16`).
     - **Full PBR map stack (§2.1) for every hero plate and sprite:** `_albedo`, `_normal` (**OpenGL +Y convention**, green = up in image space), `_rough` (physically calibrated per §2.1 table: wet puddle **0.08–0.18**, damp/dry concrete **0.55–0.85**, olive lid **0.60–0.70**, hull **0.35–0.50**, brushed steel **0.22–0.35**, bare bolts **0.25–0.45**, red acrylic **0.08–0.15**), `_metal` (`0` or `1`, AA edges only), `_height` (metres relative to apron plane calibrated to S01 camera), `_ao`, `_shadowcatch`, and `_matid` (explicit R8 material ID with **separate IDs for wet puddle vs. dry concrete**, never blended!).
     - **Zero-slop vector typography (§4.3):** composite **`ПУСК`** backlit legend (albedo + `_emissive` map) onto `P08_toggle_housing` and authentic stencil markings onto silo/lid at native 4K using open-licensed GOST-2.304-81-style engineering/stencil fonts installed on `black` (record exact font filename & licence in `MANIFEST.json`).
2. **`scripts/bake_sixway.py`** (CONTRACT §3.1):
   - Generates seamless toroidal 6-way directional smoke lightmap flipbook atlases (`sixway_RLT` = Right/Left/Top, `sixway_BBF` = Bottom/Back/Front, plus `_emissive` temperature `u` and `_density` alpha) referencing Neon's `M01_smoke_folds.mp4` motion study dynamics, passing G.2 wrap-boundary seam checks.
3. **G.4 Directional Light-Sweep Verifier (`scripts/verify_assets.py` extension):**
   - Add automated G.4 light-sweep verification (360° azimuth × 3 elevations) confirming OpenGL +Y normal response (no inverted relief) and back-lit interior luminance rise ≤ 10% across all PBR assets.
4. **Dry-Run & Tests (`scripts/test_phase04_pipeline.py`):**
   - Dry-run `process_plates.py`, `bake_bluenoise.py`, `bake_curl.py`, `bake_lut.py`, `bake_sixway.py`, and `verify_assets.py` into `/tmp/phase04_dryrun` against `71eadfa`'s raw plates; verify **0 halo failures (G.2)** across all 4 backgrounds (`#000000`, `#555555`, `#FFFFFF`, `#FF8800`), **0 seam failures**, **G.4 pass**, and byte-identical determinism.

### Handoff
Confirm `git status` shows **zero files under `assets/processed/`** on this prep branch, commit `scripts/` only, and push `phase04/processor-and-sixway` to `origin`.

---

## WO-012
- **Assignee:** **Astra 6.3**
- **Auditor:** **Fable** (`WO-014`)
- **Phase:** Phase 4 — Final Production Bake (`assets/processed/`, `qa/phase04/VERIFY.md`, `qa/phase04/REPORT.md`)
- **Status:** `DONE` (`13e1888` audited by Fable `56379a2`, merged to `main`, Phase 4 signed off in v1.11)
- **Base / Branch:** `main` (Contract v1.9, Phase 3 signed off) → `phase04/processed-assets`
- **Allowed Paths:** `assets/processed/`, `qa/phase04/REPORT.md`, `qa/phase04/VERIFY.md` (and `scripts/` only if a minimal bugfix is discovered during the production bake)
- **Governing Specs:** `CONTRACT.md` §1.3, §2.1, §3.1, §3.2, §4.1–§4.5, §5.2, §9.1–§9.2 (v1.9); `QA_GATES.md` G.1, G.2, G.4, G.5, Phase 4

### Objective
Phases 1, 2, and 3 are now **signed off and merged on `main`**, and your `WO-011` pipeline (`3696ef9`) is merged on `main`. Execute the official deterministic Phase 4 production bake and deliver all final runtime assets for Fable's Phase 4 audit:

1. **Full Deterministic Production Bake (`assets/processed/`):**
   - Run `scripts/process_plates.py --all --out-dir assets/processed` cleanly against `main`'s signed-off raw plates (`assets/raw_plates/`, `71eadfa`), Phase 1 `refs/frames/` LUT frames, and Phase 2 `assets/motion_studies/M01_smoke_folds.mp4`.
   - Confirm every required product (full PBR stacks `_albedo`, `_normal` OpenGL +Y, `_rough`, `_metal`, `_height`, `_ao`, `_shadowcatch`, `_matid`; panel `_emissive` `ПУСК` + stencil markings; `bluenoise_256.png` + power spectrum SVG/JSON; toroidal `curl` + height erosion; `thermal_lut` 16-bit PNG + JSON sidecar + EXR archive master with `peak_linear > 1.0`; 6-way smoke flipbooks `sixway_RLT`/`BBF`/`density`/`emissive` + `sixway.json`) is present and registered in `assets/processed/MANIFEST.json` with full §9.2 provenance, `upscale_factor: 1.0`, and SIL OFL 1.1 font filenames & SHA-256 digests.
   - Verify `K00_master_key_art` is strictly excluded from `assets/processed/`.
2. **Independent Determinism & Complete Gate Verification:**
   - Run a second fresh bake into a scratch directory (`/tmp/phase04_repeat`) and run `scripts/test_phase04_pipeline.py --compare assets/processed /tmp/phase04_repeat -v` proving **byte-identical reproducibility** across all 137 products, manifest, and sidecars.
   - Run `scripts/verify_assets.py --complete --manifest assets/processed/MANIFEST.json --out-dir qa/phase04` (**must exit 0**: 0 halo components ≥ 4 px across `#000000`, `#555555`, `#FFFFFF`, `#FF8800`; 0 tiling seam failures; premultiplication validity PASS; G.4 directional light-sweep & back-lit interior rise ≤ 10% PASS for every PBR normal map).
   - Run `scripts/test_phase04_bakers.py -v` (with `refs/frames` linked so `test_real_register_when_available` runs, not skipped) and `scripts/test_phase04_pipeline.py -v`.
3. **Phase 4 Owner Report (`qa/phase04/REPORT.md` & `qa/phase04/VERIFY.md`):**
   - Commit `assets/processed/`, `qa/phase04/VERIFY.md`, and `qa/phase04/REPORT.md` (recording exact commands, timings, product counts, LUT join/peak metrics, blue-noise low-to-high FFT ratio, font licences, G.2/G.4 results, and byte-identical repeat-bake proof; ensure `qa/phase04/contact/` PNGs remain **gitignored**).
   - Push `phase04/processed-assets` to `origin` and report commit hash + summary to Lead.

---

## WO-013
- **Assignee:** **Fable**
- **Phase:** Phase 5–8 Runtime Engine & Shader Prep (Contract v1.9 `D-4`/`D-5` + Processed Texture Contract)
- **Status:** `DONE` (`ebcdc21` merged to `main` — 13 `.qsb` shaders, 4/4 `ctest`, 12/12 `check-cues.py`, 23/23 `check-audio.py`, 3/3 zero-stall `D-5` runs max 3.1 ms, G.5 GPU readback & ΔE00 `0.014` idle match pass; findings `D-1`–`D-6` ratified in Contract v1.10)
- **Base / Branch:** `main` (Contract v1.9) → `phase05/scene-and-shaders`
- **Allowed Paths:** `src/`, `tools/`, `qa/phase05/PREP_SHADERS.md` (do **NOT** touch `docs/`, `scripts/`, or `assets/`; prep notes only — Phase 5 sign-off will follow Phase 4 sign-off per CONTRACT §9.3)
- **Governing Specs:** `CONTRACT.md` §1.1–§1.3, §2.1–§2.3, §3.1–§3.6, §4.1, §5.1–§5.4, §7.1–§7.4, §8 (v1.9); `TIMELINE_CUES.md` §4 (v1.9); `scripts/phase04.md` (Texture Contract); `QA_GATES.md` Phases 5–8, G.3–G.9

### Objective
While Astra runs the final Phase 4 production bake (`WO-012`), `scripts/phase04.md` and `scripts/plate_materials.py` on `main` lock the exact `assets/processed/` texture contract, and Contract v1.9 ratifies your `WO-010` `D-1`–`D-6` rulings. Build and test the live scene/shader engine so that as soon as Phase 4 signs off, Phases 5–7 drop straight onto `assets/processed/`:

1. **Contract v1.9 `D-4` & `D-5` Integration (`src/`):**
   - Parse `C16.params` (`audio_gain_db: -2.0`, `audio_fade_ms: 50`) directly from `docs/TIMELINE_CUES.md` instead of hardcoded constants in `src/app/audio.cpp`.
   - **Zero-stall pre-created transient surfaces (`D-5`):** pre-create and warm the DP-1 breakout `overlay` and side-flash (`HDMI-A-1`, `DP-2`) `LayerShellQt` surfaces at startup in a dormant transparent (`α = 0`), empty-input, non-drawing state so activating them at `C00` and `C09` causes **zero GUI-thread stalls > 8.33 ms** (eliminating the 30–167 ms map stall measured in `WO-010`), while preserving `< 2 %` idle GPU load and G.8 zero-focus/click-through guarantees.
2. **Phase 4 Manifest Asset Loader & Phase 5 Dormant Scene (`src/`):**
   - Load `assets/processed/MANIFEST.json` cleanly via `RawTexture` (`QImage::Format_RGBA64_Premultiplied`, zero re-premultiply, linear FP16 scene chain, single sRGB/linear decode discipline; nearest filtering on R8 `_matid`; calibrated `_height` linear decode `metres_min + R * (metres_max - metres_min)`; `thermal_lut` normalized PNG × `peak_linear`).
   - Implement the dormant Plesetsk composition (`P00_sky` + `P02_pad_open` + closed `P03_lid_closed` on the `A01`/`A03` collar), soft-feathered **blue-noise-dithered borderless vignette** (`G.3`), and judder-free **idle micro-life** (subtle overcast sky drift, gentle birch/spruce canopy sway, subtle wet-puddle ambient shimmer).
   - Add a GPU readback self-check helper covering G.5(a)/(b)/(c) (premultiplied edge texel ±1 LSB, 3 `thermal_lut` entries ≤ 1e-3, 16-bit upload precision) and idle-match helper comparing `P02 + P03` against `P01_pad_dormant` (mean ΔE2000 ≤ 2, p99 ≤ 5).
3. **Phase 6 Trigger State Machine, Projective Lid & Ballistic Sabots (`src/`):**
   - Implement `A05` hover 200 ms fade-in (`P08` + `P09`), Click 1 projective-hinge guard flip (`P09`→`P10` with velocity motion blur, `a01_guard_clack`, backlit `ПУСК` `_emissive`, 2.0 s hover-exit auto-close), Click 2 detent commit (`C00`, `P11`), and click-ignore while launching.
   - Implement projective 3D-hinge blast-lid swing (`P03` → `P05` edge-on → `P04` open, tracking Phase 1's locked `142.3°` stop / `143.5°` overshoot and `C16` close with smooth cross-blend ≤ 5% luminance delta, zero 2D in-plane rotation).
   - Implement mortar ejection (`14.06 m/s` on launch axis `x = 0.4555`, `C08` collar occlusion) and deterministic 5-strip ballistic sabot kinematics (`P07_sabot_1..5`, gravity × `162.9 px/m`, quadratic drag, tumble spin, 180° shutter velocity motion blur).
4. **Phase 7 Linear HDR PBR, 6-Way Smoke, Relighting, Shockwave & Sub-Pixel Micro-Impulse (`.qsb` shaders):**
   - Precompile GLSL 440 `.qsb` shaders for:
     - **GGX + Schlick PBR + 1-bounce relighting:** `matid == 1` wet puddles produce crisp elongated amber specular streaks (`> 1.0` linear) from fireball & rising plume; `matid == 2` dry concrete produces broad diffuse only; 1-bounce warm bounce illuminates apron, open lid underside, vent domes, masts, and treeline (zero Blinn-Phong, Ban #3).
     - **Collar fireball + 6-way self-shadowed smoke (`sixway_RLT`/`BBF`/`density`/`emissive` + `curl`):** every fire/smoke colour exclusively sampled from `thermal_lut` (zero hardcoded fire RGB, Ban #3), inner sodium-orange folds + cold ochre-grey outer billows, capped volumetric fog (≥ 85% mast/treeline contrast).
     - **Optical & physical post:** C06/C09 refractive shockwave (≤ 6 px, widget scene buffer only), C11–C15 convective heat haze (≤ 2 px, widget scene buffer only), and sub-pixel shader offset for the 150 ms micro-impulse (`WO-010` §3.5).
     - **Breakout layer split & side-monitor flash:** prepare overlay-only draw list (hull, sabots, fireball, smoke, bloom, radial HDR amber spill) vs. widget-only base + relighting (zero double draw).

### Verification & Handoff
- Clean Ninja build (0 warnings/errors), all `ctest` unit tests passing, `tools/check-cues.py` passing, `tools/check-audio.py` passing (now reading `C16.params` from `TIMELINE_CUES.md`), `D-5` test proving **0 GUI-thread stalls > 8.33 ms at `C00` and `C09`**, and G.9 Ban List grep clean (`0` hits).
- Optional smoke test: you may locally run Astra's `scripts/process_plates.py --all --out-dir /tmp/fable_p4_preview` to verify live loading against real Phase 4 textures, keeping `assets/` untouched in git.
- Record verification outputs in `qa/phase05/PREP_SHADERS.md`, commit (`src/`, `tools/`, `qa/phase05/PREP_SHADERS.md` only), and push `phase05/scene-and-shaders` to `origin`.

---

## WO-014
- **Assignee:** **Fable** (Independent Auditor)
- **Phase:** Phase 4 — Independent Audit (`qa/phase04/AUDIT.md`)
- **Status:** `DONE` (`56379a2` merged to `main`; Phase 4 signed off in v1.11)
- **Base / Branch:** `main` (Contract v1.10) → `phase04/audit`
- **Allowed Paths:** `qa/phase04/AUDIT.md` (append-only; do **NOT** modify `assets/processed/`, `scripts/`, `docs/`, or `qa/phase04/REPORT.md`)
- **Audited Commit:** `origin/phase04/processed-assets` @ `13e1888` (base `95ea256`, Contract v1.9)
- **Governing Specs:** `CONTRACT.md` §1.3, §2.1, §3.1, §3.2, §4.1–§4.5, §5.2, §9.1–§9.2; `QA_GATES.md` Phase 4, G.1, G.2, G.4, G.5, G.9

### Independent Audit Tasks
1. Inspect `origin/phase04/processed-assets` (`13e1888`):
   - Confirm G.1 strict ownership (`95ea256..13e1888` touches only `assets/processed/`, `qa/phase04/`, and `scripts/process_plates.py`), zero unmanifested files in `assets/processed/`, zero gitignored `qa/phase04/contact/` PNGs committed, and zero `K00_master_key_art` leakage.
   - Independently run `scripts/verify_assets.py --complete --manifest assets/processed/MANIFEST.json --out-dir /tmp/fable_p4_audit` — confirm exit 0, 0 halo components ≥ 4 px across all 4 backgrounds (`#000000`, `#555555`, `#FFFFFF`, `#FF8800`), 0 tiling seam failures, premultiplication validity PASS, and G.4 directional light-sweep PASS across all 16 PBR stacks.
   - Independently re-run `scripts/test_phase04_bakers.py -v` (with `refs/frames` linked, 0 skips) and `scripts/test_phase04_pipeline.py -v`.
   - Independently reproduce the bake into a scratch directory (`/tmp/fable_p4_repro`) via `scripts/process_plates.py --all --out-dir /tmp/fable_p4_repro` and run `scripts/test_phase04_pipeline.py --compare assets/processed /tmp/fable_p4_repro -v` to confirm byte-identical reproducibility across all 137 products, 22 sidecars, and manifest.
2. Independent spot-checks & runtime smoke check:
   - Verify wet film (`matid == 1`, roughness `0.08–0.18`) vs. dry concrete (`matid == 2`, roughness `0.55–0.85`) separation and no mixed IDs; verify `P06` portrait orientation (`2160×3840`), `upscale_factor == 1.0`, `thermal_lut` clipped-pixel exclusion (`R01` 100% clipped excluded) & `peak_linear > 1.0`, `bluenoise_256` low-to-high FFT power ratio `< 0.1`, and SIL OFL 1.1 Noto font hashes + crisp native-4K `ПУСК` & `04` stencil visual inspection.
   - Run your `main` runtime binary (`--assets <checkout>/assets/processed --self-check` and `--idle-match`) against the committed Phase 4 products to confirm G.5 GPU readback and idle match (`ΔE2000 ≤ 2`) pass directly on `13e1888`, and verify rig-constant parity (`WO-013` D-3) against `scripts/render_raw_plates_blender.py`.
3. Write `qa/phase04/AUDIT.md` with independent command outputs, explicit Pass/Fail verdicts for every Phase 4 gate item, any findings, and your Auditor sign-off citing `13e1888`. Commit and push `phase04/audit` to `origin`.

---

## WO-015
- **Assignee:** **Astra 6.3** (Independent Auditor + QA Tooling)
- **Phase:** Phase 2A Reference-Sampled Audio Delta Audit + Phase 5–10 Automated Audit Suite
- **Status:** `DONE` (`3ee30c6` merged to `main`; locked `C02` `trial_sum.wav` refreshed in v1.11; 14/14 `test_audit_runtime_gates.py` pass)
- **Base / Branch:** `main` (`8229893`+, Contract v1.10) → `phase02/audio-delta-audit`
- **Allowed Paths:** `qa/phase02/AUDIT.md` (append-only), `scripts/` (do **NOT** touch `assets/`, `docs/`, `src/`, or `tools/`)
- **Audited Commit:** `origin/main` @ `8229893` (Lead's v1.9 reference-sampled remaster of `a03`–`a06` from `refs/aLLJIVimP7M.mkv`)
- **Governing Specs:** `CONTRACT.md` §1.3, §3.3, §5.2, §6, §8, §9.2 (v1.10); `QA_GATES.md` Phase 2, G.1, G.3, G.7, G.10, Phase 10

### Part 1 — Independent Phase 2A Audio Remaster Delta Audit (`qa/phase02/AUDIT.md`)
1. Independently audit `assets/audio/` on `origin/main` (`8229893`), where launch stems `a03`–`a06` were remastered directly from `refs/aLLJIVimP7M.mkv` (48 kHz stereo) while keeping `a01`/`a02` UI switch foley:
   - Re-run `scripts/verify_assets.py --audit-phase2 --manifest assets/audio/MANIFEST.json --trial-sum <freshly reconstructed cue-aligned mix>` (reconstructing the trial mix independently from `assets/audio/a01`–`a06`, `MANIFEST.json`, and `TIMELINE_CUES.md` including `C16.params` `audio_gain_db: -2.0`, `audio_fade_ms: 50`).
   - Verify 48 kHz 24-bit stereo `pcm_s24le`, SHA-256 digests, `ffmpeg ebur128` LUFS & dBTP (summed trial mix `≤ −1.0 dBTP`), zero DC offset, last-50-ms tail `< −60 dBFS`, and exact `transient_sample` onsets (`a01`/`a02`/`a04`/`a05` = `480`).
   - Verify Ban #6 compliance (offline mastered WAVs only; zero `refs/` or decoder references in `src/`).
   - Append a concise Phase 2A Remaster Delta Verdict & updated Auditor sign-off citing `8229893` to `qa/phase02/AUDIT.md`.

### Part 2 — Reusable Phase 5–10 Automated Audit Suite (`scripts/audit_runtime_gates.py` + `scripts/test_audit_runtime_gates.py`)
While Fable audits Phase 4 (`WO-014`) and prepares Phases 5–10 sign-offs, build and unit-test the automated audit harness you will run as Auditor for Phases 5–10:
1. **G.3 Banding Checker (`--check-g3`):** Given an 8-bit/10-bit output capture PNG and named gradient masks (vignette, sky, smoke dissipation, spill falloff), compute the 9×9 constant-code-value block ratio (excluding code 0 and max), assert `< 0.5 %`, and write `+3 EV` boosted inspection crops to `--out-dir`.
2. **G.7 HDR / Bloom / Fog Checker (`--check-g7`):**
   - Given a linear FP16/EXR pre-tonemap frame + post-bloom frame, assert HDR core & wet-puddle peaks `> 1.0` linear and total linear luminance ratio `Σ after / Σ before ∈ [0.98, 1.02]`.
   - Given fog-off vs. fog-on mast/treeline crops, assert edge-contrast retention `≥ 85 %`.
3. **G.10 & Phase 10 Capture Analyzer (`--check-phase10`):**
   - Parse `tools/qa-capture.sh`'s `.frames.csv` sidecar (per Contract v1.9 D-6) and fail on any frame interval `> 1.5 × 8.33 ms` (`12.5 ms`), cross-checking against an optional `QSG_RENDER_TIMING` log.
   - Measure cue onset alignment (`±1 tick` = `±8.33 ms` for audio cues `C00`, `C02`, `C06`, `C09`, `C10`, `C16`) and integrate `scripts/phase01_look.py` ΔE2000 colour checks (`≤ 6`) on SDR capture frames against `refs/frames/`.
4. **Unit Tests (`scripts/test_audit_runtime_gates.py`):** Positive and negative synthetic fixtures for G.3 (clean blue-noise dithered gradient vs. 8-bit banded gradient), G.7 (energy-conserving vs. additive bloom; crisp vs. washed-out fog), and Phase 10 `.frames.csv` (clean 120 Hz vs. injected dropped frame).

### Verification & Handoff
- Run `scripts/test_audit_runtime_gates.py -v` and `scripts/verify_assets.py --audit-phase2`.
- Confirm only `qa/phase02/AUDIT.md` and `scripts/` are modified, commit, and push `phase02/audio-delta-audit` to `origin`.

---

## WO-016
- **Assignee:** **Fable**
- **Auditor:** **Astra 6.3** (Phase 5 audit under `WO-018`; Phases 6–7 audit after `WO-019`)
- **Phase:** Phases 5, 6 & 7 — Final Calibration, Visual Look Lock & Owner Sign-Off Reports
- **Status:** `IN_REVIEW` (`4e40213` on `phase05-07/scene-calibration` — Phase 5 clean and dispatched to Astra `WO-018`; Lead visual inspection of `side_by_side_refs.png` & `sabots_vs_S03.png` identified 4 concrete Phase 6–7 fixes rolled into `WO-019`)
- **Base / Branch:** `main` (Contract v1.11, Phases 1–4 signed off) → `phase05-07/scene-calibration`
- **Allowed Paths:** `src/`, `tools/`, `qa/phase05/REPORT.md`, `qa/phase06/REPORT.md`, `qa/phase07/REPORT.md` (do **NOT** touch `docs/`, `scripts/`, or `assets/`; keep PNG/EXR captures gitignored under `qa/phaseNN/` and reference them by path + sha256 in `REPORT.md`)
- **Governing Specs:** `CONTRACT.md` §1–§5, §7.1–§7.2, §8 (v1.11); `TIMELINE_CUES.md` §4–§5; `QA_GATES.md` Phases 5–7, G.1, G.3–G.9; `scripts/runtime_gates.md`

### Objective
Phases 1–4 are now **signed off and merged on `main`** (`assets/processed/` + remastered Plesetsk audio `assets/audio/` + Astra's `scripts/audit_runtime_gates.py`). Bring Phases 5, 6, and 7 to full Owner sign-off quality against the signed `assets/processed/` and `aLLJIVimP7M` reference frames:

1. **Audio Unit-Test Sync (`src/tests/test_audio.cpp`):**
   - Update the 5 stale stem-length/marker/peak expectations flagged by Astra in `WO-015` (`qa/phase02/AUDIT.md`) to match `main`'s remastered Plesetsk stems (`a03`–`a06`, `−2.905 dBFS` sample peak), confirming `ctest` 4/4 and `tools/check-audio.py` 23/23 pass cleanly.
2. **Phase 5 Final Verification (`qa/phase05/REPORT.md`):**
   - Run directly against `main`'s `assets/processed/` (no scratch preview needed):
     - `tools/snap-stage.sh` native 4K asserts + dormant 3840×2160 still (`qa/phase05/` gitignored, sha256 in `REPORT.md`).
     - G.5 GPU readback (`--self-check`) & idle match (`--idle-match`, mean ΔE2000 ≤ 2, p99 ≤ 5).
     - G.3 banding check via `scripts/audit_runtime_gates.py --check-g3` on both **vignette** and **sky** masks (`< 0.5 %` constant 9×9 blocks, +3 EV inspection crops reviewed).
     - Quiet-host G.6 idle GPU increase (`< 2 %`, 10 Hz × 60 s `/sys/class/drm/card*/device/gpu_busy_percent`, no parallel heavy GPU load).
     - Live desktop click-through outside `A05` (right-click menu & desktop icons unaffected) + HDR swapchain log (`wp_color_manager_v1` / `SRgbLinear`).
3. **Phase 6 Polish & Verification (`qa/phase06/REPORT.md`):**
   - **v1.10 `D-1` lid closing pop fix:** widen/smooth the `P04 → P05 → P03` cross-blend during `C16` closing so the second-difference swap discontinuity is **`≤ 5 %` on BOTH opening and closing**.
   - **`WO-013` §6 / `O-3` toggle lever polish:** mask or hide `P08`'s OFF lever recess once `P11_switch_thrown` is active so only one lever is visible when thrown.
   - Verify live pointer hover/Click-1/2.0 s-auto-close/Click-2/ignore-during-launch behavior, offline cue-trace log (`C00`–`C08` within `tol_ticks`), sabot visibility/scale & ballistic arc fidelity against `aLLJIVimP7M` `S03`, bit-identical determinism on two offline renders, and injected frame-drop jump recovery.
4. **Phase 7 1:1 Reference Visual Calibration & Verification (`qa/phase07/REPORT.md`):**
   - **v1.10 `D-4` ambient sky scattering on cooled outer smoke:** add overcast Plesetsk ambient sky irradiance (`P00_sky` / `L01`–`L02`) scattering through `sixway_RLT`/`BBF` on cooled outer smoke billows so outer smoke reads **cold dense ochre-grey (`L08`)**, contrasting dramatically against **incandescent sodium-orange inner folds (`L07`)**, while keeping 100% of fire/emitter colours strictly from `thermal_lut` (zero hardcoded fire RGB, Ban #3).
   - **Calibrate live scene against `aLLJIVimP7M` (`S01 f0240/f0264`, `S03 f0614` `00:24.560`, `S04 f0750/f0800` `00:30`/`00:32`):** tune emitter light gain, wet-puddle specular streaks (`matid == 1` elongated amber streaks `> 1.0` linear vs. `matid == 2` broad diffuse concrete), 1-bounce relighting (apron → open lid underside, vent domes, masts, treeline), smoke scale/opacity/turbulence, fog contrast (`≥ 85 %` mast/treeline edge contrast), L3 veil strictly within `C10`, C06/C09 shockwave (`≤ 6 px`), and C11–C15 heat haze (`≤ 2 px`, widget buffer only).
   - Verify every Phase 7 gate item using `scripts/audit_runtime_gates.py`:
     - **G.7:** linear FP16 pre-tonemap EXR/readback at `C10` proving ignition core `> 1.0`, wet-puddle peak `> 1.0`, bloom energy ratio `∈ [0.98, 1.02]`, and fog edge-contrast retention `≥ 85 %`.
     - **G.4 runtime back-lit check:** camera-facing interior luminance rise `≤ 10 %` when emitter is behind receiver.
     - **G.3** on smoke-dissipation mask (`< 0.5 %`) and **G.6** peak per-surface CPU+GPU frame time `≤ 8.33 ms` (`QSG_RENDER_TIMING=1 QSG_RHI_PROFILE=1`).
     - Run `scripts/phase01_look.py` on SDR-path offline renders (`frame 0` idle + `frame 240/264` ignition) and include side-by-side calibration findings vs `00:24.560` and `00:32` in `qa/phase07/REPORT.md`.

### Verification & Handoff
- Clean Ninja build (0 warnings/errors), 4/4 `ctest`, 12/12 `check-cues.py`, 23/23 `check-audio.py`, 3/3 `check-stalls.sh` (0 stalls > 8.33 ms), G.9 Ban List grep (`0` hits), and complete `qa/phase05/REPORT.md`, `qa/phase06/REPORT.md`, `qa/phase07/REPORT.md`.
- Commit (`src/`, `tools/`, `qa/phase05–07/REPORT.md` only) and push `phase05-07/scene-calibration` to `origin`.

---

## WO-017
- **Assignee:** **Astra 6.3** (Auditor Prep)
- **Phase:** Phase 10 — Side-by-Side Reference Comparator & Full Repo Audit Prep
- **Status:** `DONE` (`787c938` merged to `main` — 10/10 `test_phase10_compare.py` + 14/14 `test_audit_runtime_gates.py` pass)
- **Base / Branch:** `main` (Contract v1.11) → `phase10/audit-prep`
- **Allowed Paths:** `scripts/` (do **NOT** touch `assets/`, `docs/`, `src/`, `tools/`, or `qa/`)
- **Governing Specs:** `CONTRACT.md` §5.1–§5.4, §6, §10 (v1.11); `TIMELINE_CUES.md` §3–§5; `QA_GATES.md` G.1–G.10, Phase 10

### Objective
While Fable executes Phases 5–7 live calibration (`WO-016`), build and unit-test **`scripts/phase10_compare.py`** (plus `scripts/test_phase10_compare.py`) so that both Fable's calibration and your upcoming Phases 5–10 audits can run frame-matched 1:1 photoreal comparisons against `aLLJIVimP7M` in one deterministic command:

1. **Frame-Matched Side-by-Side Comparison Sheet Generator (`scripts/phase10_compare.py`):**
   - Accepts either a captured MKV + `.frames.csv` sidecar (from `tools/qa-capture.sh`, per v1.9 D-6) **or** a directory of offline `frame(t)` PNGs keyed by tick (`tick_0000.png`, etc.), plus `--c00-offset-s` (or automatic C00/C09 detection).
   - Extracts & aligns key milestone frames against `refs/frames/` (`aLLJIVimP7M`):
     - `C00` idle (`S01 f0000`), `C04` mid-lid (`S01 f0100`), `C05` open stop (`S01 f0185`), `C06` mortar (`S01 f0206`), `C07` sabots (`S01 f0232` & `S03 f0600`), `C09` ignition (`S01 f0240`), `C10` peak (`S01 f0264` & `S03 f0614` `00:24.560`), `C11` plume (`S04 f0750` `00:30` & `S04 f0800` `00:32`).
   - Writes crisp labeled side-by-side comparison PNGs (reference left, live capture right, ΔE2000 & tick badge in header) into `--out-dir` (gitignored scratch/QA path).
2. **Automated Phase 10 Gate Aggregator (`--full-report`):**
   - Runs `scripts/phase01_look.py` across the SDR capture milestones (`L01`–`L08` & `R01`–`R09`, asserting `ΔE2000 ≤ 6`).
   - Verifies measured cue durations against `TIMELINE_CUES.md` (`tol_ticks` and `±1` reference frame = `±40 ms` against `aLLJIVimP7M`).
   - Runs an automated **G.9 Ban List repo scan** across `src/`, `tools/`, and `assets/processed/` (reference paths, decoder libs, `K00`, Blinn-Phong / literal fire RGB shader heuristics) and checks `scripts/audit_runtime_gates.py` compatibility with Fable's offline EXR/PNG dumps.
   - Emits a clean Markdown audit table ready to embed in `qa/phase10/AUDIT.md`.
3. **Unit Tests (`scripts/test_phase10_compare.py`) & `WO-015` test alignment:**
   - Positive & negative fixtures testing milestone frame matching, cue-duration ±40 ms pass/fail, G.9 Ban List positive/negative detection, and side-by-side contact sheet generation.
   - Update `test_independent_trial` in `scripts/test_audit_runtime_gates.py` (line 288) so the manifest `local_sha256` matches the **locked** `C02` reconstruction (`submitted=False`, `564b1e98…`), now that Lead refreshed `qa/phase02/trial_sum.wav` and `assets/audio/MANIFEST.json` per your `WO-015` audit.

### Verification & Handoff
- Run `scripts/test_phase10_compare.py -v` and `scripts/test_audit_runtime_gates.py -v` (all passing, 0 skips where inputs exist).
- Confirm only `scripts/` is modified, commit, and push `phase10/audit-prep` to `origin`.

---

## WO-018
- **Assignee:** **Astra 6.3** (Independent Auditor)
- **Phase:** Phase 5 — Independent Audit (`qa/phase05/AUDIT.md`) + Multi-Sampler Shader Check
- **Status:** `DONE` (`16fb51a` merged to `main` — 8/10 items pass, all other multi-sampler shaders clean, root-caused GLSL 150 `noise`→`_noise` rename via `apitrace`; idle GPU retry deferred to quiet host after `WO-019` pushes)
- **Base / Branch:** `main` (Contract v1.11) → `phase05/audit`
- **Allowed Paths:** `qa/phase05/AUDIT.md` (append-only; do **NOT** modify `src/`, `tools/`, `assets/`, `docs/`, or `qa/phase05/REPORT.md`)
- **Audited Commit:** `origin/phase05-07/scene-calibration` @ `4e40213` (base `5d5e960`, Contract v1.11)
- **Governing Specs:** `CONTRACT.md` §1.1–§1.3, §4.1, §5.1–§5.4, §7.1–§7.3 (v1.11); `QA_GATES.md` Phase 5, G.1, G.3, G.5, G.6, G.8, G.9

### Independent Audit Tasks
1. Inspect `origin/phase05-07/scene-calibration` (`4e40213`):
   - Verify G.1 strict ownership across `5d5e960..4e40213` (only `src/`, `tools/`, and `qa/phase05–07/REPORT.md` touched) and clean G.9 repo scan via `scripts/phase10_compare.py` / `git grep` (`0` hits for `refs/`, `assets/motion_studies/`, `K00`, or video decoders).
   - Independently build `src/` (using the PipeWire header setup documented in `src/README.md`) and run `ctest` (4/4), `tools/check-cues.py` (12/12), `tools/check-audio.py` (23/23), `tools/snap-stage.sh` (native 3840×2160, HDR scRGB FP16, deterministic `stage_t0000.png` hash match), `--self-check` (G.5 premultiplied edge, LUT entries, 16-bit upload precision), and `--idle-match` (mean ΔE2000 ≤ 2, p99 ≤ 5).
   - Independently run `scripts/audit_runtime_gates.py --check-g3` on `stage_t0000.png` for both `vignette` and `sky` masks (`< 0.5 %` constant 9×9 blocks) and review the `+3 EV` crops.
   - Independently measure **G.6 idle GPU increase (`< 2 %`)** on a quiet host (`gpu_busy_percent` at 10 Hz × 60 s, idle vs stopped) and run `tools/focus-smoke.sh` (confirming `bottom` layer, DP-1, `A05`-only input region, `keyboard: none`).
2. **Follow-up on Fable's `qa/phase05/REPORT.md` §2 binding warning:**
   - Inspect `src/shaders/smoke.frag`, `src/shaders/pad.frag`, `src/shaders/sprite.frag`, and their QML bindings (`BaseScene.qml`, `FxScene.qml`, `PlateSprite.qml`) to verify whether any other multi-sampler shader shares the binding-order quirk Fable found in `output.frag`, and note any findings clearly for `WO-019`.
3. Write `qa/phase05/AUDIT.md` with independent command outputs, explicit Pass/Fail verdicts for every Phase 5 gate item (noting live pointer right-click verification as a Lead manual check on desktop), and your Auditor sign-off citing `4e40213`. Commit and push `phase05/audit` to `origin`.

---

## WO-019
- **Assignee:** **Fable**
- **Auditor:** **Astra 6.3** (`WO-020`)
- **Phase:** Phases 6–7 Lead Visual/Gate Fixes + Phases 8–9 Breakout, Audio Lock & `tools/install.sh`
- **Status:** `IN_REVIEW` (`f891f09` on `phase06-09/polish-and-breakout` — `blueNoiseTex` fix, left-hinge `P04` 2.82%/3.03%, 5/5 G.4 back-lit, dense soot/fireball, Phases 8–9 reports & `tools/install.sh` rollback verified; awaiting Astra solo-GPU audit under `WO-020`)
- **Base / Branch:** `phase05-07/scene-calibration` (`4e40213`, merge latest `main` to pull in `scripts/phase10_compare.py`) → `phase06-09/polish-and-breakout`
- **Allowed Paths:** `src/`, `tools/`, `qa/phase06/REPORT.md`, `qa/phase07/REPORT.md`, `qa/phase08/REPORT.md`, `qa/phase09/REPORT.md` (do **NOT** touch `docs/`, `scripts/`, or `assets/`)
- **Governing Specs:** `CONTRACT.md` §1–§8, §10 (v1.11); `TIMELINE_CUES.md` §4–§5; `QA_GATES.md` Phases 6–9, G.1–G.10

### Part 1 — Lead Visual QA & Gate Rulings on `WO-016` (`4e40213`)
Lead inspected `qa/phase05/stage_t0000.png` (Phase 5 looks great and is in Astra's audit under `WO-018`), `qa/phase06/lever_armed_vs_thrown.png` (clean!), `qa/phase06/sabots_vs_S03.png`, and `qa/phase07/side_by_side_refs.png`. Fix these **four concrete items** before Phases 6–7 audit:

1. **Phase 6 — Fix Open Lid (`P04`) `centre_inventory()` Sensor Shift (`src/app/scene.cpp`):**
   - Look at `sabots_vs_S03.png` and `side_by_side_refs.png`: the open lid (`P04_lid_open125`) currently renders **shifted to the right and floating above the collar** instead of bolted to the **LEFT hinge `A02` (`[0.2797, 0.7778]`→`[0.3078, 0.8639]`) swinging open to the LEFT** (extending off the left edge of the frame as in `aLLJIVimP7M` `S01`).
   - Root cause: `scripts/render_raw_plates_blender.py` (`hero_disc("P04")` line 750) calls `centre_inventory()`, which applies a camera sensor translation (`cam.data.shift_x`, `shift_y`) to center the open lid inside `P04_lid_open125.png`. Undo that sensor shift in `Lid::pose()` (matching `P04`'s hinge lug to `A02` left) so the lid swings cleanly from `A03` closed → `P05` edge-on → `P04` open off the left side, and re-verify `--lid-blend` (`≤ 5 %` both opening and `C16` closing).
2. **Phase 7 — Fix G.4 Treeline Back-Lit Failure (`+98.84 %` → `≤ 10 %` PASS):**
   - In `pad.frag`, for upright far foliage (`matid == 8`), bound/override the reconstructed world depth along the view ray to the treeline's true plane distance behind the apron (derived from the `A09` / apron back edge, ~`32 m`), eliminating the ill-conditioned `37–84 m` height-plane blowup near camera height `3.37 m`. Re-run `--backlit 1301` confirming **5/5 receivers pass `≤ 10 %`**.
3. **Phase 7 — Upgrade Smoke, Fireball, Puddle Dominance & Vignette Rim to 1:1 `aLLJIVimP7M` Look:**
   - **Smoke (`smoke.frag` + `scenebridge.cpp`):** Look at `side_by_side_refs.png`: the reference plume (`S01 f0240`, `S03 f0614`, `S04 f0800`) is a **thick, opaque, dark charcoal-ochre billowing soot cloud** (occluding the treeline/lid behind it!) whose **underbelly and inner folds blaze saturated sodium-orange (`L07`)** from the collar fireball below, with a **broad boiling ground cloud** and a **towering mushrooming stem/cap**. Increase smoke optical density/extinction and billow scale while keeping slice count bounded (e.g. ~14–18 well-placed overlapping puffs with tight quads & empty-pixel early-out) so peak frame time stays `≤ 8.33 ms`. Darken upper/outer shadowed soot albedo so top billows read as heavy dark ochre-grey (`L08`), not wispy translucent brown.
   - **Fireball (`fireball.frag`):** Replace the soft desaturated white disc with a **sculpted, curl-turbulent incandescent yellow-orange-white fireball** (`thermal_lut` core + structured mid-plume orange folds `L07`), avoiding a flat white featureless blob.
   - **Wet-puddle streak dominance (`pad.frag`):** Tune `matid == 1` (wet film) GGX specular response vs `matid == 2` (dry concrete) diffuse gain so crisp elongated amber puddle streaks clearly outshine nearby dry concrete while keeping `L06`/`R07` ΔE00 `≤ 6` (and check if the `output.frag` / vignette perimeter had a faint bright rounded-rect border in `side_by_side_refs.png` — eliminate any border halo/outline completely!).
   - Run `scripts/phase10_compare.py` on your calibrated offline stills and attach the updated side-by-side comparison hash + ΔE2000 summary in `qa/phase07/REPORT.md` (also update `qa/phase06/REPORT.md` with the fixed left-opening lid stills & `--lid-blend`).

### Part 2 — Phase 8 Breakout, Phase 9 Audio Lock, `WO-018` Dither Fix & `tools/install.sh`
0. **`WO-018` Durable OpenGL Dither Fix (`src/shaders/output.frag`, `src/qml/Pipeline.qml`):**
   - Astra's `apitrace` in `qa/phase05/AUDIT.md` proved why `output.frag` failed earlier: `noise` is a reserved GLSL 150 identifier (`noise1..4`), so `qsb`/SPIRV-Cross renamed it to `_noise` and Qt's lookup returned `-1` (leaving unit 4 implicitly bound to unit 0!). Rename the sampler and matching QML property from `noise` → `blueNoiseTex` (keeping binding 4), rebuild, and re-verify G.3 banding (`0` constant blocks).
4. **Phase 8 Breakout & Side-Monitor Flash (`qa/phase08/REPORT.md`):**
   - Verify 0 px widget/overlay alignment with an offset test pattern, per-surface debug captures proving zero double draw (`BaseScene` vs `FxScene`), zero-halo breakout over `#000000`, `#FFFFFF`, and `#FF8800` test windows and Plasma panels, radial amber HDR spill G.3 banding (`< 0.5 %` via `audit_runtime_gates.py --check-g3`), side-monitor inner-edge flash (`HDMI-A-1` right, `DP-2` left, active `C09`→`C12`, dithered, `≤ 3` flashes/s, `±1` refresh), G.8 focus & click-through (`tools/focus-smoke.sh` + clean automated typing/click test where feasible on Wayland), G.6 all-4-surfaces peak `≤ 8.33 ms`, post-`C17` dormant restoration, and KWin direct-scanout observation (`v1.10 D-5`).
5. **Phase 9 Audio Lock & Micro-Impulse (`qa/phase09/REPORT.md`):**
   - Verify live PipeWire playback of the remastered Plesetsk stems (`8229893`, `tools/check-audio.py` 23/23), `L_audio` query & §8 v1.9 start compensation logged, sink-monitor summed mix true peak `≤ −1.0 dBTP`, sink-drop resilience, sub-pixel 150 ms deterministic micro-impulse (`≤ 4 px`), unchanged host `clock.min-quantum`, and **G.10 A/V sync (`±1 tick` = `±8.33 ms`)** via `tools/qa-capture.sh` + `scripts/audit_runtime_gates.py --check-phase10` (plus document whether a physical DAC→AIR 192|4 loopback cable is patched on host `black` or requires Lead to patch for the acoustic loopback sub-check).
6. **Installer (`tools/install.sh` + `--rollback`):**
   - Implement and test `tools/install.sh` (installs binary, shaders, assets, and systemd user unit / autostart cleanly to user prefix without requiring `sudo`) and `tools/install.sh --rollback` (restores prior state cleanly), recording both test outputs in `qa/phase09/REPORT.md`.

### Verification & Handoff
- Clean Ninja build (0 warnings), 4/4 `ctest`, 12/12 `check-cues.py`, 23/23 `check-audio.py`, 3/3 `check-stalls.sh` (0 stalls > 8.33 ms), G.9 Ban List grep (`0` hits), and updated `qa/phase06/REPORT.md`, `qa/phase07/REPORT.md`, `qa/phase08/REPORT.md`, `qa/phase09/REPORT.md`.
- Commit (`src/`, `tools/`, `qa/phase06–09/REPORT.md` only) and push `phase06-09/polish-and-breakout` to `origin`.

---

## WO-020
- **Assignee:** **Astra 6.3** (Independent Auditor, **Priority 1** — Fable held on standby so host GPU stays quiet)
- **Phase:** Phases 5–9 — Unified Independent Audit (`qa/phase05/AUDIT.md` delta + `qa/phase06–09/AUDIT.md`)
- **Status:** `OPEN`
- **Base / Branch:** `main` (Contract v1.12) → `phase05-09/audit`
- **Allowed Paths:** `qa/phase05/AUDIT.md` (append delta), `qa/phase06/AUDIT.md`, `qa/phase07/AUDIT.md`, `qa/phase08/AUDIT.md`, `qa/phase09/AUDIT.md` (append-only; do **NOT** modify `src/`, `tools/`, `assets/`, `docs/`, `scripts/`, or `REPORT.md`)
- **Audited Commit:** `origin/phase06-09/polish-and-breakout` @ `f891f09` (Contract v1.12)
- **Governing Specs:** `CONTRACT.md` §1–§8, §10 (v1.12); `TIMELINE_CUES.md` §4–§5; `QA_GATES.md` Phases 5–9, G.1–G.10

### Independent Audit Tasks (Non-Disruptive: Zero DAC Audio, Zero uinput Typing)
Build `origin/phase06-09/polish-and-breakout` (`f891f09`) cleanly in a detached worktree (using the unpacked PipeWire header setup from `WO-018`) and audit Phases 5 through 9 while Fable is idle so `black`'s GPU is uncontended:

1. **G.1 Ownership & G.9 Ban List:**
   - Verify `3e04e25..f891f09` touches only `src/`, `tools/`, and `qa/phase05–09/REPORT.md`.
   - Run `phase10_checks.scan` and `git grep` over `src/` (`0` hits) and verify clean Ninja build (0 warnings), `ctest` (4/4), and `tools/check-cues.py` (12/12).
2. **Phase 5 Delta (`qa/phase05/AUDIT.md`, append delta):**
   - Re-run `apitrace` on offline OpenGL (`--offline --tick 0`) to confirm `blueNoiseTex` returns a valid uniform location, explicitly binds unit 4 with `GL_NEAREST`/`GL_REPEAT`, and passes G.3 banding (`0` constant blocks on `sky` & `vignette`).
   - Re-run the **G.6 idle GPU increase (`< 2 %`)** check (`gpu_busy_percent` at 10 Hz × 60 s, idle vs stopped) now that no other agent is rendering, and record the clean baseline/delta + Auditor sign-off citing `f891f09` (noting manual desktop right-click check remains a Lead check).
3. **Phase 6 Audit (`qa/phase06/AUDIT.md`):**
   - Independently run `--lid-blend 427:1022` & `--lid-blend 2362:2542` (confirm `≤ 5 %` both opening and closing), visually verify left-hinge `P04` alignment against `S01` (`A02` left) and single thrown lever (`P08`/`P11`), run `--cue-trace` (`C00`–`C08` within `tol_ticks`), verify bit-identical determinism on two `--offline --tick 1200` PNG+EXR renders, and verify `--inject-stall 600:50` recovery.
4. **Phase 7 Audit (`qa/phase07/AUDIT.md`):**
   - Independently run `--backlit 1301` (confirm **5/5 receivers pass `≤ 10 %`**, including treeline `matid == 8` and open lid), render `C10` pre/post-bloom & fog-on/off EXRs and run `scripts/audit_runtime_gates.py --check-g7` (confirm core `> 1.0`, puddle `> 1.0`, bloom energy `∈ [0.98, 1.02]`, fog contrast `≥ 85 %`), run `audit_runtime_gates.py --check-g3` on tick `1850` smoke dissipation (`< 0.5 %`), verify `smokeLightAz` directional sweep (`0/90/180/270`), verify `phase01_look.py` (`f0000` + `f0240`) and `scripts/phase10_compare.py` on offline milestones, and record honest 1:1 visual notes for Lead before Phase 10.
5. **Phase 8 Audit (`qa/phase08/AUDIT.md`):**
   - Verify no double draw (`c10_fx_only` + `c10_base_only` vs full frame), spill G.3 banding (`0` constant blocks via `audit_runtime_gates.py --check-g3`), offline overlay RGBA halo check over `#000000`/`#FFFFFF`/`#FF8800`, side-flash inner-edge geometry & dither check, `tools/focus-smoke.sh` (0 activations, 0 focus enters, `A05`-only input), `tools/check-stalls.sh -n 3` (0 stalls > 8.33 ms, 0 dormant frames post-`C17`), and note that full uinput `tools/check-g8.py` + `C12` 24-tick smooth fade (v1.12) will execute during the dedicated Phase 10 hands-off desktop window.
6. **Phase 9 Audit (`qa/phase09/AUDIT.md`):**
   - Independently run `tools/check-audio.py` (23/23 on remastered Plesetsk stems, null sink only — **do not play audible DAC audio**), verify sink-monitor mix true peak `≤ −1.0 dBTP`, verify `--audio-probe` (`L_audio`), verify `clock.min-quantum` unchanged (`1024`), verify `test_audio` micro-impulse (`150 ms`, `≤ 4 px`, deterministic), and independently run `tools/install.sh` + `--status` + `systemd-analyze --user verify` + `--rollback` in a clean scratch prefix (confirming byte-identical render from installed binary and clean restoration). Note G.10 capture/loopback remains queued for the user-approved Phase 10 audible capture window.

### Handoff
Commit `qa/phase05–09/AUDIT.md` on `phase05-09/audit`, push to `origin`, and report verdict summary to Lead.
