# Phase 3 independent audit · WO-009

**Fable (Auditor) · 2026-12-16 · audited commit `5ebb4bd` on `phase03/raw-plates` · base `a0045cb` · Contract v1.8**

## Verdict

**Every measurable Phase 3 gate item passes, and I sign off as Auditor on `5ebb4bd`.**
The plates are correct as files, mattes, pairs and camera geometry, and all 23 P-plates
re-render byte-identically on this host.

**The plates are not photoreal.** They are clean, stylised CG. The gate does not test that,
but Contract v1.8 reserves a "Lead 1:1 photoreal review", and the Lead should make it before
Phase 4 spends effort on these plates. Three findings need a Lead ruling: F-1, F-2 and F-3.

## Gate items

| `QA_GATES.md` Phase 3 item | Verdict | Independent evidence |
|---|---|---|
| P00–P11 and K00 delivered with a manifest; tool, version and prompt recorded | **PASS** | 24 PNGs on disk, 24 manifest entries, none unmanifested or missing. All §9.2 fields present. Tool is Blender 5.2.3 LTS Cycles, as v1.8 authorises. |
| Every long edge ≥ 2048 px | **PASS** | All 24 are 3840×2160, 16-bit RGB (PNG colour type 2), read from the file headers. `upscale_factor` 1.0. |
| Isolated plates on pure `#000000` outside a 4 px margin | **PASS** | 13 isolated plates: one connected subject each, 0 non-zero pixels more than 4 px from it, border maximum 0. |
| `_white` companions for P07, P09, P10, aligned ≤ 1 px | **PASS** | 7 pairs: background masks identical (0 px differ). No pixel is darker on white than on black. |
| 4–6 sabot strips, count matches Phase 1 | **PASS** | 5 strips, visibly distinct, matching the locked count 5. |
| No shadows, speculars, flares, fire, smoke or glow in P-plates (Ban #2) | **PASS** | The script lights only K00 (`lit = key == "K00"`); every P-plate material is an unlit emission shader on a black world. Visual review found none. |
| Zero text or glyph-like marks (Ban #5) | **PASS** | Visual review of all 24 plates. The script creates no text or font objects. The P08 nameplate is blank. No OCR was run. |
| P01/P02 scale and perspective match the camera solve, horizon ±0.5 % | **PASS** | Vanishing point of 10 pad seam and apron lines: y = 1214.1 px = 0.5621 (locked 0.5625, tolerance ±10.8 px), residual 1.3 px. |
| K00 matches the peak-ignition look and is labelled look-target only | **PASS, with F-6** | `role: look_target_only`. ΔE00 2.43 (L06) and 2.15 (R07), limit 6. Five strips present. Shape and smoke density differ from the reference. |
| Auto-fails: text; baked shadow or fire in a P-plate; missing `_white` companion | **None found, see F-3** | The hull is near-black and has no companion. The governing lists do not ask for one. |
| G.1 ownership | **PASS** | `a0045cb..5ebb4bd` touches 25 files in `assets/raw_plates/`, 3 in `scripts/`, and `qa/phase03/REPORT.md`. Nothing else. |
| G.9 | **PASS** | 0 hits in `src/` for `refs/`, `assets/motion_studies/`, `K00`, or decoder libraries. `src/` does not mention `raw_plates`. |
| Ban #6 (no reference frames on plates) | **PASS** | The script loads three kinds of image only: the baked thermal LUT, its own K00 render bands, and its own K00 before denoising. It never opens `refs/`. |

## Commands run and results

Run in a detached checkout of `5ebb4bd`, with the Phase 1 frames linked in and the pinned
`scripts/requirements-phase04.txt` in an isolated Python environment.

| Command | Result |
|---|---|
| Own script: SHA-256, PNG header and manifest fields for all 24 files | 24 of 24 match. 0 bad. |
| `scripts/verify_assets.py --audit-phase3 --manifest assets/raw_plates/MANIFEST.json --out-dir /tmp/fable_phase03_audit` | Exit 0. 24 file checks and 7 companion checks pass, 0 failures. `VERIFY.md` SHA-256 `eae0e482…427eb0c2`, equal to the owner's. |
| `scripts/phase03_proof.py --out-dir /tmp/fable_phase03_audit` | Exit 0. 0 unequal silhouette pixels in 7 pairs. Scene difference (991, 1613, 1345, 332), 0 px outside the lid. `idle.png` SHA-256 `9524e5ae…4da00898`, equal to the owner's. |
| `scripts/phase01_look.py --frame 0 --capture idle.png --transfer srgb` | Exit 0. L01 0.867, L02 0.689, L03 2.457, L04 1.286, L05 1.608. All ≤ 6. |
| `scripts/phase01_look.py --frame 240 --capture K00_master_key_art.png --transfer srgb` | Exit 0. L06 2.433, R07 2.146. Both ≤ 6. |
| `scripts/bake_lut.py` | `thermal_lut.exr` SHA-256 `d8b2a89f…fef386cd`, equal to the manifest. |
| `blender … -P scripts/render_raw_plates_blender.py -- … P00 … P11` into a scratch directory (35 s) | **23 of 23 P-plate files byte-identical to the committed files.** |
| `git diff --check a0045cb 5ebb4bd` | Clean. |

Not re-run: the K00 render (volumes, eight bands, external denoiser) and
`scripts/test_phase04_bakers.py`.

## Independent spot-checks

All figures are from the 16-bit files at 3840×2160.

| Check | Result |
|---|---|
| P01 against P02 | 341,780 px differ, all inside the P03 lid silhouette. Sky cutouts identical (4,084,061 px). |
| P03 laid over P02, against P01 | 3,324 px differ, all on the lid outline (see F-7). |
| Sky cutout | Exact zero only. The lowest sky row is 1198. The 104,924 zero pixels outside the main sky region are gaps in the mast lattices and canopy, all above row 1218; none lie on the pad. |
| Treeline against `A09` | Canopy top is a median 9.6 px above the anchor polyline. The two masts rise far above it, as expected. |
| Silo opening in P02 | Centre (1713, 1760), which is 15 px left of `A01` and 9 px left of the `A03` centre. Lid top edge at row 1613 (`A03`: 1611); right edge at x = 2335 (`A03`: 2346). |
| `A08` domes | Both present, within about 30 px of the anchors by eye. A third cone and a pale dome match the reference. |
| P06 hull | 160 × 1894 px, ratio 11.84 (22.7 m / 1.86 m = 12.20). Upper stage tapers (114 px wide near the top). |
| P00 sky | No sun or flare; local variation is at most 1.3 eight-bit steps in any 8 px block. See F-5 for the gradient. |
| K00 band joins | Row step at the 7 joins is 0.88–1.02 × the local median. No visible seam. |

## Findings

**F-1 · The plates are stylised CG, not photoreal (Lead ruling).** Foliage is flat-shaded
triangles with hard silhouettes. The concrete is a uniform grid of square slabs, where the
reference shows irregular poured sections. Set pieces are clean primitives. Composition,
colour and layout match the reference frame well; surface realism does not. Any later
frame-to-reference comparison will be limited by this.

**F-2 · `P05_lid_edge` is not edge-on (Lead ruling).** WO-005 asks for the thickness strip at
the ~90° transition pose. The plate shows the ribbed underside in an oblique view, 501 × 1315 px.
A lid rotating through 90° about `A02` presents a thin sliver to this camera, which this plate
cannot supply.

**F-3 · `P06_hull` is near-black with no `_white` companion (Lead ruling).** Its median is
8-bit (33, 34, 32), the same tone as the sabot strips (36, 35, 31), which do have companions.
§4.4 and WO-005 list only the strips and guards, so I do not call the auto-fail. The same
argument applies though: antialiased hull edges cannot be told from background. A companion
costs one 14 s render.

**F-4 · The hull is delivered at about half stage scale.** It is 160 px wide; at 162.9 px/m it
must be 303 px, an upscale of 1.89×. That is under the G.5 limit of 2.0, but only just, and
`upscale_factor: 1.0` in the manifest does not describe it. Its full length at stage scale is
3,698 px, taller than the canvas.

**F-5 · P00 keeps darkening below the range the brief describes.** It runs from (198, 197, 204)
at the top to (159, 158, 166) at mid-height and (118, 116, 121) at the bottom. The brief gives
`L02` (175, 173, 180) as the lower value. The `L01`/`L02` regions pass, but the sky just above
the treeline is darker than in the reference, where the horizon is the brightest band.

**F-6 · K00 matches in colour, less in shape.** The reference at peak has a dense, near-black
mushroom cap and a low, wide fireball. K00 has translucent orange-brown smoke and a rounder
fireball. The reference lid is a slab leaving the frame at the left; K00 shows the whole disc
well inside the frame. 13.9 % of K00's pixels have at least one clipped channel.

**F-7 · Isolated plates carry no alpha, and their edges are blended to black.** Phase 4 must
derive coverage from the rim pixels. P03 also includes lid areas that foreground bolts hide in
P01 (1,099 px), so layer order matters when the lid is composited.

**F-8 · The left mast stands behind the treeline.** In the reference it is in the foreground,
in front of the trees. In P01/P02 foliage hides its base, so `A04` left (24, 1422) is covered.

**F-9 · P02's silo interior is flat near-black.** WO-005 asks for the inner shaft to be
visible. There is no wall detail to light in Phase 7.

## Sign-off

| Role | Name | Date | Commit |
|---|---|---|---|
| Auditor | Fable | 2026-12-16 | `5ebb4bd` |

Signed for the Phase 3 gate items as measured above. F-1, F-2 and F-3 are open for the Lead.
