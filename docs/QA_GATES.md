# QA_GATES — Pass/Fail Sign-off, Phases 1–10

> **Status:** v1.11, Phases 1–4 signed off · 2026-12-16. Governing document: [`CONTRACT.md`](CONTRACT.md).
> Owners, auditors and dependencies are listed in CONTRACT §6.

## How a gate works

- **Pass** requires every box in the phase checked, with evidence. **One auto-fail condition
  fails the whole gate**, whatever else passed.
- **Evidence** lives in `qa/phaseNN/`:
  - `REPORT.md` (owner, tracked): every check, its result, the exact command, and the sha256 of
    any large capture.
  - `AUDIT.md` (auditor, tracked): independent re-run of the automated checks, plus findings.
  - PNG/MP4/EXR captures are **gitignored**. Each is referenced by path and sha256 in
    `REPORT.md`.
- A gate is re-opened automatically if a later commit changes anything it signed off. The
  regression is recorded in the next phase's report.
- **Sign-off order:** owner → auditor → lead. The sign-off block at the end of each phase is
  filled in this file by the lead, with the commit hash that was audited.

---

## G. Shared checks (referenced by phases and by CONTRACT)

| ID | Check | Method | Pass threshold |
|---|---|---|---|
| **G.1** | Ownership & manifests | Path ownership per commit for the phase's commit range (CONTRACT §5.2). Every asset file has a `MANIFEST.json` entry (§9.2). | 0 out-of-ownership paths. 0 unmanifested assets. |
| **G.2** | Halo & tiling seams | `scripts/verify_assets.py` (CONTRACT §4.2) over `#000000`, `#555555`, `#FFFFFF`, `#FF8800` | Exit 0. 0 halo components ≥ 4 px. Every wrap-boundary gradient ≤ interior mean + 3σ. |
| **G.3** | Banding | In each named gradient mask (vignette, sky, smoke dissipation, spill falloff) of an output-bit-depth capture: count 9×9 blocks whose pixels all share one code value, excluding blocks at code 0 or max. Also inspect crops boosted by +3 EV. | Constant-block ratio **< 0.5 %** per mask. No contour visible in the boosted crops. |
| **G.4** | Light sweep | Sweep a directional test light through 360° azimuth at 3 elevations over every PBR asset, then run the scene with the emitter placed behind each receiver. | Normal response matches OpenGL +Y (no inverted relief). Back-lit receivers brighten only through rim/bounce: their camera-facing interior mean luminance rises **≤ 10 %**. |
| **G.5** | Precision, premultiply & sharpness | GPU readback of: (a) a known edge texel of a premultiplied sprite, (b) 3 thermal-LUT entries, (c) one 16-bit gradient asset at texture/RGBA32F upload stage (v1.7 D-3; RGBA16F scene chain preserves 11-bit half-float precision, ≤ 32 LSB16). Upscale factors read from the manifest. | (a) equals the file value ±1 LSB, so no re-premultiply. (b) relative error ≤ 1e-3. (c) ≥ 16-bit effective precision at texture/RGBA32F upload (and ≤ 32 LSB16 in RGBA16F). Every upscale factor ≤ 2.0, or an amendment approves it. |
| **G.6** | Native resolution & frame time | `tools/snap-stage.sh` asserts; `QSG_RENDER_TIMING=1 QSG_RHI_PROFILE=1` logs; `gpu_busy_percent` at 10 Hz × 60 s. | Mode `3840x2160@120`, scale 1, 3840×2160 buffer and offline frame. Peak per-surface CPU and GPU frame time **≤ 8.33 ms**. Idle GPU increase **< 2 %**. |
| **G.7** | HDR headroom & bloom energy | Readback of the linear FP16 buffers before tone mapping at C10. | Ignition core > 1.0 and wet-puddle streak peak > 1.0 linear. Σ luminance after bloom / before bloom within **[0.98, 1.02]**. Fog keeps ≥ 85 % of mast/treeline edge contrast. |
| **G.8** | Focus & click-through | A text editor has focus. A script types a 200-character string at 20 cps and clicks 10 points under the overlay during C00 → C17. | 200/200 characters received, 10/10 clicks received, focus unchanged at C17. |
| **G.9** | Ban List scan | `src/` has no path reference to `refs/`, `assets/motion_studies/` or `K00`, and no video-decoder linkage. GLSL review for procedural architecture, Blinn-Phong, literal fire RGB, un-bloomed point lights. `raw_plates/` review for baked lighting/fire/text. | 0 hits. 0 review findings. |
| **G.10** | A/V sync | Onset of each audio cue vs its visual cue in a capture, corrected for the PipeWire-reported device latency. One acoustic check through a physical loopback (DAC out → AIR 192\|4 in). | Every audio cue within **±1 tick (±8.33 ms)** of its visual cue. Capture-derived and acoustic results agree within ±1 tick. |

---

## Phase 1: Reference dissection, `CUES(t)` and anchors

**Owner** Astra 6.3 (editorial/colour) & Lead (kinematics/camera/lock, per CONTRACT v1.4) · **Auditor** Fable · **Depends on** none

Pass:
- [x] The local reference is fetched per `refs/README.md`. Its fps (expected 25), frame count
      and sha256 are recorded.
- [x] The shot table covers every frame of `aLLJIVimP7M`, with each cut at frame accuracy.
- [x] Every cue C00–C17 has `tick`, `ref` (or `derived: true` with a written derivation),
      `tol_ticks` and `params` filled. Ticks are non-decreasing.
- [x] Each duration is measured inside one continuous shot. Overlapping shots agree within
      ±1 frame (Lead ruling v1.5 F-1: `C10` distant-view photometric plateau in `S06` accepted;
      `C06`–`C09` agree within ±1 frame across all four views).
- [x] The lid angle curve (C04 → C05) is measured per frame and its stop angle reported
      (measured 142.3°, peak 143.5°; nominal ~125°).
- [x] The sabot count and per-strip tracks (C07) are recorded (5 strips tracked in `S03`).
- [x] `samples` (TIMELINE_CUES §5) are filled, including `00:24.560` (approved per v1.3), `00:30`
      and `00:32`, with polygons and clipped-pixel %.
- [x] Anchors A01–A09, `px_per_m` and the camera solve are filled in CONTRACT §5.3. The
      `px_per_m` derivation is shown (Lead rulings v1.5 F-2, F-4, F-5 recorded).
- [x] An anchor overlay contact sheet (anchors drawn on reference stills) is in
      `qa/phase01/`.
- [x] All three `locked: true` flags are set and the changelog entry is written.

Auto-fail: any duration computed across a cut without `derived: true`; anchors given in a
space other than S; LUT samples taken from clipped pixels without flagging them.

| Role | Name | Date | Commit |
|---|---|---|---|
| Owner | Astra 6.3 (editorial/colour) & Lead (kinematics/lock, v1.4) | 2026-12-16 | `480dc24` |
| Auditor | Fable (`qa/phase01/AUDIT.md`) | 2026-12-16 | `fa84642` (audited `480dc24`) |
| Lead | Magpie231 (Lead, v1.5 rulings on F-1–F-6) | 2026-12-16 | `480dc24` |

---

## Phase 2: Foley stems and motion studies

**Owner** Lead (stems), Gemini (Neon) (studies) · **Auditor** Astra 6.3 · **Depends on** 1

Pass:
- [x] Stems `a01`–`a06` (CONTRACT §8) are present at 48 kHz, as 24-bit/32f WAV or FLAC.
- [x] Each stem has its integrated loudness and true peak recorded in
      `assets/audio/MANIFEST.json`. A trial sum placed at the Phase 1 cue offsets peaks at
      ≤ −1.0 dBTP (`−2.90 dBTP` / `−13.6 LUFS` after v1.9 reference-sampled remaster of `a03`–`a06`
      from `refs/aLLJIVimP7M.mkv`, locked `C02` keys, 480-sample C00 pre-roll, delta-audited by Astra `3ee30c6`).
- [x] Transients of `a01`, `a02` and `a04` are marked (sample index) for audio-onset alignment.
- [x] No clicks, DC offset or truncated tails: the tail decays to below −60 dBFS before the
      end of the file (all tails `< −74.2 dBFS`).
- [x] Neon studies cover (a) inner-fold vs outer-billow smoke and (b) sabot strip tumbling and
      arcs. `assets/motion_studies/MANIFEST.json` lists each clip with sha256 and the
      reference timestamps it studies.
- [x] The studies are isolated (subject only, no text, no UI), and each clip states its frame
      rate and duration.

Auto-fail: a stem at a sample rate other than 48 kHz; any study binary committed to git; a
study that is a re-cut of `aLLJIVimP7M` rather than an isolated study.

| Role | Name | Date | Commit |
|---|---|---|---|
| Owner (stems) | Magpie231 (Lead) | 2026-12-16 | `1494024` (audited `cb1831e`) |
| Owner (studies) | Gemini (Neon) | 2026-12-16 | `b07bdf7` (audited `dfb6902`) |
| Auditor | Astra 6.3 (`qa/phase02/AUDIT.md`) | 2026-12-16 | `7695a56` |
| Lead | Magpie231 (Lead, v1.7 merge) | 2026-12-16 | `1494024` / `b07bdf7` |

---

## Phase 3: Raw matte plates and Master Key Art

**Owner** Astra 6.3 (delegated per CONTRACT v1.6) · **Auditor** Fable · **Depends on** 1

Pass:
- [x] Plates P00–P11 and K00 (CONTRACT §9.1) are delivered with a manifest. The model/version
      (`Blender 5.2.3 LTS headless Cycles`, v1.8) and prompt/script provenance are recorded.
- [x] Every long edge is ≥ 2048 px (CONTRACT §4.5): all 25 plates native 4K (`3840×2160` landscape
      and `2160×3840` portrait for stage-scale `P06_hull`, `upscale_factor = 1.0`).
- [x] Isolated plates sit on pure `#000000`: the background is RGB (0,0,0) outside a 4 px
      margin of the subject (25/25 pass in `verify_assets.py --audit-phase3`).
- [x] `_white` companions are delivered for P06, P07 (all 5 strips), P09 and P10 (8 pairs),
      aligned with their `#000000` partners within ≤ 1 px (`0 px` silhouette difference on all 8).
- [x] 4–6 sabot strips are delivered, and the count matches the Phase 1 observation. The count
      is now **locked at 5** (`P07_sabot_1..5`).
- [x] Shadows, contact shadows, specular hot spots, lens flares, fire, smoke and glow are absent
      from all P-plates (Ban #2; unlit diffuse emission shaders only; 24/24 P-plates re-rendered
      byte-identically by Auditor).
- [x] **Zero text or glyph-like marks** anywhere, Cyrillic or otherwise (Ban #5).
- [x] The scale and perspective of P01/P02 match the Phase 1 camera solve: horizon within ±0.5 %
      of frame height (`0.5621` vs `0.5625`); `L01`–`L05` ΔE00 `0.83–3.25` (all ≤ 6).
- [x] K00 matches the reference peak-ignition look (`L06` ΔE00 `2.43`, `R07` `2.15`, retained from
      `5ebb4bd` under Lead fallback), and is labelled `role: look_target_only`.

Auto-fail: any text; any baked shadow or fire in a P-plate; a missing `_white` companion for a
near-black or translucent subject.

| Role | Name | Date | Commit |
|---|---|---|---|
| Owner | Astra 6.3 (`qa/phase03/REPORT.md`, `WO-005` + `WO-005B`) | 2026-12-16 | `71eadfa` |
| Auditor | Fable (`qa/phase03/AUDIT.md`, `WO-009` + `WO-009B`) | 2026-12-16 | `8496440` (audited `71eadfa`) |
| Lead | Magpie231 (Lead, v1.9 sign-off) | 2026-12-16 | `71eadfa` |

---

## Phase 4: Processing, PBR, smoke maps, thermal LUT and typography

**Owner** Astra 6.3 · **Auditor** Fable · **Depends on** 2 (studies), 3

Pass:
- [x] `scripts/process_plates.py` runs from a clean checkout and reproduces every processed
      file: **160/160 files byte-identical** across Owner repeat bake and Auditor independent repro
      (manifest `6f99e438…1202`).
- [x] Every plate and sprite is at native 4K (`upscale_factor = 1.0`, Lanczos-3 linear-light
      identity recorded on all 137 products; `P06` preserved at `2160×3840` portrait).
- [x] The full PBR stack (CONTRACT §2.1) exists for every hero plate and sprite, including
      `_matid` (16 stacks × 8 maps = 128 products + `P08` emissive mask).
- [x] Wet-puddle (`matid == 1`, `0.128–0.156` in `0.08–0.18`) and dry-concrete (`matid == 2`,
      `0.652–0.789` in `0.55–0.85`) roughness fall in their calibrated ranges and use separate
      material IDs.
- [x] Alpha pipeline per CONTRACT §4.1, two-background mattes per §4.4 (8 pairs), and the
      premultiplication validity check passes (0 LSB16 violations).
- [x] **G.2 passes**: `verify_assets.py --complete` exits 0 (`0` halo pixels across `#000000`,
      `#555555`, `#FFFFFF`, `#FF8800`), contact sheets generated, and `qa/phase04/VERIFY.md` committed.
- [x] Curl maps are toroidal (G.2 seam check, max ratio `0.935`). 6-way smoke flipbooks
      (`sixway_RLT`, `sixway_BBF`, `sixway_density`, `sixway_emissive`, 24 × 256²) delivered.
- [x] `thermal_lut` (16-bit PNG + JSON sidecar + EXR master) is built only from the Phase 1
      `samples` (`R01` 69,828 clipped pixels excluded), blackbody C⁰/C¹ join documented,
      `peak_linear = 5.03292` (> 1.0).
- [x] `bluenoise_256.png` is made by void-and-cluster with 4 channels; radially averaged FFT
      low/high ratio `0.00015` (< 0.1), plot `bluenoise_power.svg` in `qa/phase04/REPORT.md`.
- [x] The `ПУСК` legend and `04` stencil markings are composited from SIL OFL 1.1 Noto vector
      type at native 4K; font filenames, SHA-256 digests and licence recorded in `MANIFEST.json`.
- [x] **G.4 passes** (directional light sweep, 72 azimuths × 3 elevations, 0.00000% direct rear
      leakage) for all 16 PBR normal maps; G.5 GPU readback (`0.001 LSB16`) & idle match
      (`ΔE2000 0.014`) verified by Auditor on `13e1888`.

Auto-fail: any halo or seam failure; any hardcoded fire ramp; text sourced from Banana; a
processed sprite that is not premultiplied, or not flagged.

| Role | Name | Date | Commit |
|---|---|---|---|
| Owner | Astra 6.3 (`qa/phase04/REPORT.md`, `WO-012`) | 2026-12-16 | `13e1888` |
| Auditor | Fable (`qa/phase04/AUDIT.md`, `WO-014`) | 2026-12-16 | `56379a2` (audited `13e1888`) |
| Lead | Magpie231 (Lead, v1.11 sign-off) | 2026-12-16 | `13e1888` |

---

## Phase 5: Dormant scene, vignette and idle micro-life

**Owner** Fable · **Auditor** Astra 6.3 · **Depends on** 4

Pass:
- [ ] The widget surface matches CONTRACT §7.1: bottom layer, DP-1, full output, input region =
      `A05` only, keyboard `none`.
- [ ] **G.6 resolution asserts pass**. A `tools/snap-stage.sh` still at 3840×2160 is in
      `qa/phase05/`.
- [ ] The idle composite (P02 + P03 closed pose + relighting off) matches `P01_pad_dormant`:
      mean ΔE2000 ≤ 2 and 99th percentile ≤ 5 in the overlap region.
- [ ] Linear FP16 chain and a single sRGB decode per texel, verified by test texture
      round-trip.
- [ ] The negotiated HDR output format is logged. If it fell back to SDR, the fallback is
      recorded as a finding.
- [ ] The tone mapper is AgX, or ACES via amendment with the side-by-side attached.
- [ ] **G.3 passes** on the vignette and sky masks.
- [ ] **G.5 passes**: GPU readback of a premultiplied edge, LUT entries and 16-bit precision.
- [ ] Idle micro-life runs and is judder-free. **G.6 idle GPU increase < 2 %.**
- [ ] Clicking the desktop outside `A05` behaves as if the widget were absent: right-click menu
      and icons work.

Auto-fail: any upscaled or non-native render target; banding in the vignette; procedural
architecture; reference video loaded.

| Role | Name | Date | Commit |
|---|---|---|---|
| Owner | | | |
| Auditor | | | |
| Lead | | | |

---

## Phase 6: Trigger state machine, lid swing, ejection and sabots

**Owner** Fable · **Auditor** Astra 6.3 · **Depends on** 5

Pass:
- [ ] The trigger behaves per CONTRACT §7.2: 200 ms hover fade-in; Click 1 opens the guard with
      a projective hinge and motion blur; Click 2 commits C00; the guard auto-closes 2.0 s after
      hover exit; clicks during a launch are ignored.
- [ ] The lid swing follows the Phase 1 angle curve within ±2° per tick. It stops at `142.3°`
      (peak `143.5°`). The `P03 → P05 → P04` transition at edge-on shows no pop: the plate-swap
      discontinuity (second difference across the swap, v1.10 D-1) is ≤ 5 % on both opening and
      `C16` closing.
- [ ] Mortar ejection follows the Phase 1 velocity. The C06 shockwave ring is ≤ 6 px and lives
      ≤ 0.5 s.
- [ ] Sabot strips: the locked count; ballistic arcs with gravity × `px_per_m` and quadratic
      drag; spin; blur with a 180° shutter; rim lighting from the emitter.
- [ ] Determinism: two offline renders of the same tick are bit-identical, and a live run with
      injected frame drops lands on the correct state at the next frame.
- [ ] Cues C00–C08 meet their `tol_ticks` in an offline cue-trace log.

Auto-fail: 2D in-plane rotation of the lid or guard; non-deterministic sabot paths; any focus
change on click.

| Role | Name | Date | Commit |
|---|---|---|---|
| Owner | | | |
| Auditor | | | |
| Lead | | | |

---

## Phase 7: Fireball, smoke, bloom, wet-puddle specular, relighting, shockwave and haze

**Owner** Fable · **Auditor** Astra 6.3 · **Depends on** 6

Pass:
- [ ] The collar-level fireball is centred on `A07` at C09. Every fire and smoke colour comes
      from `thermal_lut` (G.9 scan: no literal fire RGB).
- [ ] Smoke uses the locked lighting model (6-way **or** dual-lobe Beer-Lambert + HG). Inner
      folds are incandescent orange and outer billows cold ochre-grey: side-by-side against
      reference samples `00:24` and `00:32` in the report.
- [ ] Smoke is never a flat billboard: a turntable/sweep of the emitter shows self-shadowing
      change.
- [ ] **G.7 passes**: HDR core and puddle peaks > 1.0 linear; bloom energy within
      [0.98, 1.02]; fog contrast ≥ 85 %.
- [ ] L3 veil is active only within the C10 envelope.
- [ ] Wet puddles show crisp elongated streaks from both the fireball and the plume. Dry
      concrete shows only broad diffuse response. Material-ID masks are visualised in the
      report.
- [ ] 1-bounce relighting reaches the apron, the lid underside, the vent domes, the masts and
      the treeline. **G.4 back-lit check passes.**
- [ ] Shockwave at C06/C09 ≤ 6 px. Heat haze ≤ 2 px, C11 → C15, applied only to the widget's
      own scene buffer.
- [ ] **G.3 passes** on the smoke-dissipation mask. **G.6 peak frame time ≤ 8.33 ms** on all
      surfaces.

Auto-fail: Blinn-Phong or additive sheen; hardcoded fire ramp; cartoon particle puffs; any
un-bloomed point light; banding in the smoke.

| Role | Name | Date | Commit |
|---|---|---|---|
| Owner | | | |
| Auditor | | | |
| Lead | | | |

---

## Phase 8: Wayland breakout, light spill and side-monitor flash

**Owner** Fable · **Auditor** Astra 6.3 · **Depends on** 7

Pass:
- [ ] The overlay matches CONTRACT §7.1: overlay layer, DP-1, full output, empty input region,
      keyboard `none`, active only C00 → C17 (pre-created dormant/α=0 at startup per v1.9 D-5 so
      C00/C09 activation causes zero GUI-thread stalls). Its mapping is pixel-identical to the
      widget's (an offset test pattern shows 0 px error).
- [ ] The layer split is respected: the hull, sabots, fireball, smoke, bloom and spill are
      drawn only on the overlay. A per-surface debug capture shows no double draw.
- [ ] The hull, strips and smoke pass over open windows **and** Plasma panels. There is no
      halo on the `#000000`, `#FFFFFF` and `#FF8800` test windows.
- [ ] The radial HDR light spill is centred on the emitter and amber-orange from the LUT.
      **G.3 passes** on the spill falloff.
- [ ] Side flash: each side output's inner edge is computed from runtime geometry (currently the
      right edge of HDMI-A-1 and the left edge of DP-2), active C09 → C12, synced within ±1
      refresh of that output, dithered, with ≤ 3 flashes in any 1 s window.
- [ ] **G.8 passes** (focus and click-through). **G.6 passes** with all four surfaces mapped.
- [ ] After C17 every transient surface returns immediately to dormant/α=0 (or unmapped) with
      zero active redraws and the idle budget is restored (G.6 idle).
- [ ] No ScreenCast or portal capture is used anywhere.

Auto-fail: any focus change or lost input event; hardcoded monitor side or orientation;
overlay left mapped after C17.

| Role | Name | Date | Commit |
|---|---|---|---|
| Owner | | | |
| Auditor | | | |
| Lead | | | |

---

## Phase 9: Audio lock and micro-impulse

**Owner** Fable · **Auditor** Astra 6.3 · **Depends on** 2, 8

Pass:
- [ ] Audio plays through PipeWire. Sink latency `L_audio` is queried at launch and logged, and
      t = 0 is compensated per CONTRACT §8.
- [ ] **G.10 passes** for every audio cue (C00, C02, C06, C09, C10).
- [ ] The summed launch mix peaks at ≤ −1.0 dBTP, measured on a capture of the sink monitor.
- [ ] The micro-impulse lasts 150 ms, is driven by the precomputed envelopes, moves content
      only, has its amplitude cap locked (≤ 4 px), and is deterministic.
- [ ] Resilience: with the sink removed mid-sequence (DAC unplugged, or the sink suspended),
      the visuals continue in sync and nothing crashes or stalls.
- [ ] `clock.min-quantum` is unchanged from the host default.

Auto-fail: A/V offset > ±1 tick on any audio cue; the visual clock blocks on audio.

| Role | Name | Date | Commit |
|---|---|---|---|
| Owner | | | |
| Auditor | | | |
| Lead | | | |

---

## Phase 10: Final native capture and reference audit

**Owner** Fable (capture), Astra 6.3 (audit) · **Final sign-off** Lead · **Depends on** 1–9

Precondition: the capture backend has been decided by amendment (**resolved in CONTRACT v1.7:**
`xdg-desktop-portal ScreenCast → PipeWire → GStreamer`, replacing `wf-recorder`).

Pass:
- [ ] `tools/qa-capture.sh` records DP-1 at native **3840×2160, 120 fps**, with audio, for a
      full C00 → C17 sequence, captured after a fresh login (first-launch hitch check). The
      container reports 3840×2160 and 120 fps, and the sha256 is recorded.
- [ ] **Zero dropped frames**: frame-timestamp analysis of the capture's `.frames.csv` sidecar
      (v1.9 D-6) shows no interval > 1.5 × 8.33 ms, cross-checked against the `QSG_RENDER_TIMING`
      log for the same run.
- [ ] **Zero haloing**: G.2 is re-run on the final assets, and capture crops at every hull,
      strip, guard and overlay edge are reviewed.
- [ ] **Zero banding**: G.3 passes on all four gradient masks in the capture.
- [ ] **Timing:** every cue in the capture is within its `tol_ticks` of `TIMELINE_CUES.md`.
      The side-by-side against `aLLJIVimP7M` agrees to ±1 reference frame (40 ms) on every
      measured duration.
- [ ] **Colour:** at the `samples` regions, mean ΔE2000 between capture (SDR path) and reference
      is ≤ 6.
- [ ] **A/V:** G.10 is re-run on the final capture.
- [ ] **Bans:** the G.9 scan comes back clean on the audited commit.
- [ ] `tools/install.sh` installs and `--rollback` restores the previous version, both
      demonstrated.
- [ ] Astra 6.3 audit report: a 1:1 photoreal comparison against `aLLJIVimP7M`, with
      frame-matched stills, in `qa/phase10/AUDIT.md`.

Auto-fail: any dropped frame; any halo; any banding; a non-native capture; any Ban List
violation.

| Role | Name | Date | Commit |
|---|---|---|---|
| Owner (capture) | | | |
| Auditor | | | |
| Lead (1:1 photoreal sign-off) | | | |
