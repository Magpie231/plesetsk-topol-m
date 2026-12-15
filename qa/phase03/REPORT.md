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
