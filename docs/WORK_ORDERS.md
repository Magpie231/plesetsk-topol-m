# WORK_ORDERS — Lead Dispatch Board

> **Owner:** Project Lead (`Magpie231`) · **Updated:** 2026-12-16 · **Contract:** [`CONTRACT.md`](CONTRACT.md) v1.8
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
| [WO-005](#wo-005) | **Astra 6.3** (v1.8) | 3 | **IN_REVIEW** | `phase03/raw-plates` | Phase 1 | Native 4K (`3840×2160` 16-bit) Cycles plates `P00`–`P11` (+ 7 `_white` pairs) + `K00` (`5ebb4bd`, 0 verifier failures, ΔE00 0.69–2.46) — awaiting Fable audit |
| [WO-006](#wo-006) | **Astra 6.3** | 4 (Prep) | **DONE** | `phase04/prep-bakers` | Phase 1 | Bakers (`bake_bluenoise`, `bake_curl`, `bake_lut`) & `verify_assets.py` merged to `main` (`a5e8646`, 13/13 tests pass) |
| [WO-007](#wo-007) | Fable | 5 (Prep) | **DONE** | `phase05/wayland-scaffold` | Phase 1 | Qt6/LayerShellQt/HDR scaffold, `CUES(t)` parser, `tools/snap-stage.sh`, KWin capture spike merged to `main` (`575bff7`; D-1–D-4 codified in v1.7) |
| [WO-008](#wo-008) | **Astra 6.3** | 2 (Audit) | **DONE** | `phase02/audit` | WO-003, WO-004 | Independent Phase 2 audit (`qa/phase02/AUDIT.md`, `7695a56`) — PASS, merged & signed off |
| [WO-009](#wo-009) | **Fable** | 3 (Audit, **P1**) | **OPEN** | `phase03/audit` | WO-005 | Independent Phase 3 audit (`qa/phase03/AUDIT.md`) covering `phase03/raw-plates` (`5ebb4bd`) |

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
- **Status:** `IN_REVIEW` (`5ebb4bd` on `phase03/raw-plates`, Lead visual QA & `verify_assets.py --audit-phase3` passed; awaiting Fable's independent Phase 3 audit under `WO-009`)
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
- **Assignee:** **Fable** (Independent Auditor, **Priority 1**)
- **Phase:** Phase 3 — Independent Audit (`qa/phase03/AUDIT.md`)
- **Status:** `OPEN`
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
