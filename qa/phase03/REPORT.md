# WO-005 · Phase 3 production report

**Blocked at P00 · 2026-12-16 · Astra 6.3**
Base `92bc551` on `main`. Branch `phase03/raw-plates`. No Phase 3 sign-off requested.

## Native resolution check

The built-in OpenAI image generation tool (`image_gen.imagegen`) produced two distinct RGB PNGs at 1672 × 941, 8 bits per channel. The tool exposes neither a native size parameter nor an exact backend model revision. Dimensions in the two prompts did not control the returned raster size. The long edge is 376 pixels short of the WO-005 and CONTRACT §4.5 minimum. Scaling either result to the 3840 px canvas would require 2.297× horizontally, above G.5's 2.0× limit.

| P00 attempt | Requested | Actual | SHA-256 of rejected raster |
|---|---|---|---|
| 1 | 3840 × 2160 | 1672 × 941 | `3286559cc452a0447308fdcb55ec343c4f29b842dce976255ffea8b8b8d0cfda` |
| 2 | 2048 × 1152 | 1672 × 941 | `800171bc4f0fe8137e6428193372b55436a21b5637cd8b59eda642644ab77210` |

Checked each original with `file` and `sha256sum`. Both are excluded from production. Per the WO-005 production stop rule, no substitute, upscaled raster, reference footage, or empty manifest was committed. P01–P11 and K00 remain outstanding. Resume at P00 with a native ≥2048 px backend that supplies model and version provenance.

## Exact prompts

### Attempt 1

Generate a native 3840x2160 pixel 16:9 landscape 4K high-resolution photorealistic VFX sky plate, minimum actual width 2048 pixels. Full-bleed northern autumn overcast sky only. A quiet continuous cool soft stratus ceiling with fine diffuse natural photographic detail, faint overlapping cloud texture and low contrast. A subtle gradient from pale cool grey (RGB 197,196,203) across the upper sky to slightly darker muted grey (175,173,180) through the lower half. Completely sunless and evenly diffuse, no blue gaps, no flares, no glows, no lighting effects, no streaks, no vignette. Fill the entire canvas with the sky, no horizon, land, birds, objects or text. No visible grain or banding. Native 4K 3840×2160 delivery.

### Attempt 2

Output size: 2048x1152 pixels. Native, high resolution 2K 16:9 full-frame sky photograph for a VFX matte painting. Overcast Nordic grey translucent layers of stratus, gentle diffuse subtle cloud texture and a slight cool neutral gradient, top grey #c5c4cb fading into #afadb4 at mid-height. Smooth and low contrast. Fill every pixel with sky. No ground, no horizon, no light source, no scenery, no sun or lens effects, no vignette, no text. Mandatory native size 2048×1152.

---

## Native Cycles production · Contract v1.8 · 2026-12-16

**The P00 resolution blocker above is resolved.** This entry supersedes the earlier stop notice. The two rejected images remain excluded. The new set is original Blender artwork from the v1.8 assignment at `a0045cb`. The rendering code reads the locked Markdown composition data and the baked colour lookup. It never maps video frames onto meshes.

### Scope and production method

- Generated 23 unlit plates including seven white companions, plus one separate look target. Every output is a 3840×2160, 16-bit RGB PNG in sRGB with no stored alpha. The scale factor is 1.0. The full per-file inventory, actual SHA-256, procedural art directions, seed, version and sampler settings are in `assets/raw_plates/MANIFEST.json`. No text-to-image model was used for this set.
- Blender 5.2.3 LTS, headless Cycles CPU, seed `610305`, Standard display transform, no dithering. P00 uses one sample per pixel and the other P plates use six. A camera-visible unlit material carries the albedo. The isolated assets use a black world. For each companion the world alone changes to white, with the same geometry, crop, camera and sampling seed.
- The stage camera reads the §5.3 YAML block. Vertical sensor fit uses the locked 52.9° field of view and 3.37 m camera height. The optical-axis tilt places the horizon at row 1215 of 2160 (0.5625). The stage scale is 162.9 px/m at the nominal reference plane. The two landscape views share the same seeded set. Separate inventory views use framing adjustments to keep a clear margin. The raised red cover uses a vertical sensor shift of 0.34. The artwork represents nonfunctional exterior shapes.
- Concrete uses several scales of mottling, seams, mineral inclusions and irregular wet areas. The autumn canopy uses instanced branching meshes, a mix of needle and leaf sprays, and a separate grass verge. The set pieces use worn enamel, brushed surfaces and unmarked, recessed panels.
- Only K00 uses lit materials, participating media, direct lighting and bounce. Its emission colours derive from the Phase 4 thermal EXR. Rebuilding the LUT gave the identical SHA-256 `d8b2a89f613fb1dfe21ead6e786f6dea83fd314dfd477e0426bf3767fef386cd`. K00 is `look_target_only` and must stay out of runtime loading.
- The first full-frame volume run crashed on this host. The successful workflow divides the original projection into eight native 3840×270 camera regions. Blender concatenates the rows in linear space with no enlargement. The assembled K00 receives one OpenImageDenoise 1.4.3 RT pass in linear RGB. Its Python binding runs out of process because loading it into this Blender build caused a native library conflict. P plates receive no denoising. The PNG writer drops time, file path and profiling chunks, preserving image data and colour tags.

### Reproduction

Run from the repository root with the Phase 1 reference frames extracted, `/usr/bin/blender` 5.2.3 LTS and the dependencies in `scripts/requirements-phase04.txt`. Blender's system Python also needs NumPy and PyYAML. The isolated cattrs installation below prevents a warning from this host's optional extension loader. Use a new band directory after any scene change. Only reuse a band directory to resume that same render.

```sh
set -eu
work=$(mktemp -d)
uv pip install --python /usr/bin/python3 --target "$work/blender-deps" cattrs==26.2.1
uv pip install --python "$(command -v python3)" --no-deps --target "$work/oidn" oidn==0.2.1
python3 scripts/bake_lut.py --out-dir "$work/lut"
render_plates() {
  PYTHONPATH="$work/blender-deps" /usr/bin/blender --python-use-system-env \
    --background --factory-startup --python-exit-code 1 \
    -P scripts/render_raw_plates_blender.py -- --lut-dir "$work/lut" "$@"
}
render_plates P00 P01 P02 P03 P04 P05 P06 P07 P08 P09 P10 P11
render_plates K00 --raw-key --bands "$work/bands" --out-dir "$work/production"
render_plates --finish-key "$work/production/K00_master_key_art.png" --oidn-dir "$work/oidn"
render_plates --manifest
python3 scripts/verify_assets.py --audit-phase3 --manifest assets/raw_plates/MANIFEST.json --out-dir /tmp/phase03_self_audit
python3 scripts/phase03_proof.py --out-dir /tmp/phase03_self_audit
python3 scripts/phase01_look.py --frame 0 --capture /tmp/phase03_self_audit/idle.png --transfer srgb
python3 scripts/test_phase04_bakers.py -v
```

### Idle and geometry checks

The idle proof replaces the exact black sky cutout of P01 with P00. It is a grading capture, with no overlay or runtime lighting. The transfer comparison decodes the reference with BT.1886 and the capture with sRGB.

| Region | ΔE00 | Limit | Result |
|---|---:|---:|---|
| L01 upper sky | 0.867 | 6 | PASS |
| L02 lower sky | 0.689 | 6 | PASS |
| L03 foliage | 2.457 | 6 | PASS |
| L04 concrete | 1.286 | 6 | PASS |
| L05 apron at rest | 1.608 | 6 | PASS |

- `/tmp/phase03_self_audit/idle.png` SHA-256 `9524e5ae9f8839f9b43e66bf90ec52e1622fd825040d23af700b4dd44da00898`.
- All seven black/white pairs have **0 unequal pixels** in the verifier's silhouette masks. The five distinct ribbon shapes match the locked count.
- P01 and P02 have identical sky cutouts. Every changed pixel lies inside P03. Their difference rectangle is x=991, y=1613, width=1345, height=332. This check caught a one-pixel trim discrepancy during development and passed after rerendering.
- Independent native rerenders of P00, P03 and both P07 variation 3 backgrounds produced zero changed RGB values. All 13 Phase 4 baker tests passed, including the real-register check.

### Final self-audit and handoff

**Ready for Fable's independent Phase 3 audit.** The file validator exited 0 with 24 image checks and seven companion checks passing. Both the proof script and the required frame-0 comparison exited 0. No Phase 4 assets or reference images are included in the submission.

| Evidence | SHA-256 |
|---|---|
| `assets/raw_plates/MANIFEST.json` | `eeae3bd6a8d4c5eb1bd821e6e19a06323ef65c5f8821546fae34575898546025` |
| `assets/raw_plates/K00_master_key_art.png` | `3182a7eebda4a41393c004def7069f3fcd89666ffd9ee3968995f9b08e448634` |
| `/tmp/phase03_self_audit/VERIFY.md` | `eae0e48276558cad7b221b980b35246ff1509699a9b770096e8c8ffa427eb0c2` |

K00 uses 20 samples per pixel and a global warm-spill grade after denoising. The L06 median is [219, 148, 106] in eight-bit sRGB equivalents. Mean linear luminance is 2.408× the same region at rest, compared with the reference target of approximately 2.39×. The supplementary command below exited 0 with ΔE00 of 2.433 for L06 and 2.146 for R07.

```sh
python3 scripts/phase01_look.py --frame 240 --capture assets/raw_plates/K00_master_key_art.png --transfer srgb
```

The final image shows a white core, warm folds, darker upper smoke, a lit foreground and five distinct silhouettes. No visible band boundary appeared in the assembled image. Across the seven joins the mean absolute row step was 0.84–1.021× the local median over 21 row steps. The P plates have no scene lighting, smoke, baked reflections, labels or stencils. The red acrylic uses transmission colour with two backgrounds. Its specular response belongs to later shading. The comparison checks local colour and registration. Fable and the Lead still need to judge visual fidelity, particularly the canopy, puddle highlights and smoke shape against the reference.

---

## WO-005B · Phase 3 polish · 2026-12-16

**Ready for Fable’s delta audit.** This update follows the review at `bf67de6` of the first delivery at `5ebb4bd`. The current manifest lists 24 production images and one grading reference. All are native 16-bit RGB. The results below supersede the first delivery’s counts and grading measurements. Visual sign-off remains with the Lead.

### Changes and evidence

| Finding | Change | Result |
|---|---|---|
| F-1 | Staggered the concrete joints and added broken seams, fine cracks, aggregate, damp patches and stains. Rebuilt the woodland with branching birch, irregular spruce boughs, clustered leaves and a mixed grass verge. Added worn edges and brushed grain to the painted surfaces and console. P11 shares the console finish. | P01 and P02 retain identical sky cutouts. L03–L05 pass. The plates remain unlit for later shading. |
| F-2 | Aligned the edge view with the camera ray. | P05 occupies 105 × 1,317 px at (1865, 462), down from 501 px wide. |
| F-3, F-4 | Rendered the P06 pair on a 2,160 × 3,840 portrait canvas at 1× with only the background changed. | The median body width is 303 px. The full mask spans 305 × 3,698 px including the outer edges. Both masks match exactly. The verifier rejects a missing companion, a landscape canvas and a one-pixel shift. |
| F-5 | Flattened the lower sky gradient. | Mean sRGB in 8-bit equivalents across rows 972–1295 is [175.94, 173.94, 180.94]. The last row averages [174.02, 172.02, 179.02]. |
| F-6 | Retained the original K00 from `5ebb4bd` under the Lead’s optional fallback. Native Cycles attempts with the revised cap and crop crashed during the first band. | The manifest pins the source commit. K00 remains a grading reference only. L06 and R07 still pass. |
| F-7 | Added optional coverage renders for P01 and P03 with identical camera sampling. | Foreground trim fully hides 574 pixels and partly hides 160 more. Preserve this occlusion when compositing. The QA masks stay outside the manifest. |
| F-8 | Moved the left lattice into the foreground. | The coverage pass confirms visibility at the A04 left base pixel (24, 1422). |
| F-9 | Added recessed olive wall panels, stepped rings and raised trim in P02. | The P01/P02 difference spans 1,348 × 335 px at (991, 1613). Zero changed pixels fall outside P03 or behind fully occluding trim. |

### Verification

All commands below exited 0. The file audit passed 25 image checks and eight companion checks with zero failures. The proof found zero unequal silhouette pixels across all eight pairs. All 14 baker tests passed. Two independent render sets matched byte for byte on all 24 P images. The second render process stopped after P07, so P08 through P11 were rendered again in a fresh process before comparison.

| ΔE00 | L01 | L02 | L03 | L04 | L05 | L06 | R07 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Measured | 0.867 | 1.633 | 3.253 | 0.831 | 1.847 | 2.433 | 2.146 |

All five idle regions are below the 6.0 limit. The retained key art has a mean linear L06 lift of 2.500× relative to the revised idle capture. The difference from the prior ratio comes from the updated apron.

```sh
python3 scripts/verify_assets.py --audit-phase3 --manifest assets/raw_plates/MANIFEST.json --out-dir /tmp/phase03_self_audit
python3 scripts/phase03_proof.py --out-dir /tmp/phase03_self_audit
python3 scripts/phase01_look.py --frame 0 --capture /tmp/phase03_self_audit/idle.png --transfer srgb
python3 scripts/phase01_look.py --frame 240 --capture assets/raw_plates/K00_master_key_art.png --transfer srgb
python3 scripts/test_phase04_bakers.py -v
```

For this revision, use the environment and `render_plates` function from the Reproduction section above. Replace the earlier render commands with the following scratch run. Keep K00 at its pinned revision. The coverage option produces two extra diagnostic images in a separate directory. The proof converts them to linear `isolated_coverage.png` and `visible_coverage.png` for edge review.

```sh
set -eu
render_plates P00 P01 P02 P03 P04 P05 P06 P07 P08 P09 P10 P11 \
  --out-dir "$work/repeat" --coverage-dir "$work/coverage"
git show 5ebb4bd:assets/raw_plates/K00_master_key_art.png > "$work/repeat/K00_master_key_art.png"
render_plates --manifest --out-dir "$work/repeat"
for file in assets/raw_plates/*.png assets/raw_plates/MANIFEST.json; do
  cmp "$file" "$work/repeat/$(basename "$file")"
done
python3 scripts/phase03_proof.py --coverage-dir "$work/coverage" --out-dir /tmp/phase03_self_audit
```

| Evidence | SHA-256 |
|---|---|
| `assets/raw_plates/MANIFEST.json` | `ba9a10196428db9a473e62d64fef3ebb2cd019267cd6c7bb364e5c59ee6c538b` |
| `assets/raw_plates/K00_master_key_art.png` | `3182a7eebda4a41393c004def7069f3fcd89666ffd9ee3968995f9b08e448634` |
| `/tmp/phase03_self_audit/idle.png` | `4253f3cee6c4f42cb0987eb872302613870e54a62e27e1c9666198562df6d460` |
| `/tmp/phase03_self_audit/VERIFY.md` | `6e9259cfeabd903c3db1c3f3a629a19375563f15c9a8ea5fd9045264a8535949` |
| `/tmp/phase03_self_audit/proof.json` with coverage | `d782a0d3b1834a1f47a65f16466017c1769b5505e777bbd096b99d82c23ca544` |
