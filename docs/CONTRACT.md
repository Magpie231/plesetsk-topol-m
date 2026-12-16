# CONTRACT — Plesetsk Topol-M Production Bible

> **Status:** Contract v1.12, Phases 1–4 signed off; Phases 5–9 in unified audit (`WO-020`, `f891f09`) · 2026-12-16
> **Authority:** This file is the single source of truth for the project. Where any other file
> (README, code comment, agent prompt, chat message) disagrees with it, this file wins.
> **Keywords:** MUST / MUST NOT / SHOULD are used as in RFC 2119. Every MUST is enforced by a
> gate in [`QA_GATES.md`](QA_GATES.md); a MUST with no gate is a contract bug.

---

## 0. Governance

### 0.1 Project summary

A 1:1 photorealistic KDE Plasma 6 desktop widget of an **RT-2PM2 Topol-M** silo launch at
**Plesetsk Cosmodrome**. At rest it is a quiet, soft-feathered vignette of a wet, overcast
concrete silo pad melting into the wallpaper on the hero display. A two-click Russian
safety-guard toggle fires a deterministic launch sequence: hydraulic blast-lid swing, cold-launch
(mortar) ejection, flying sabot strips, collar-level solid-fuel ignition, and a dense smoke
column. The launch breaks out of the widget over open windows and panels without taking focus,
and spills light onto the desktop and the side monitors.

| Reference | URL | Role |
|---|---|---|
| **Primary** (visual + timing) | <https://www.youtube.com/watch?v=aLLJIVimP7M> | Russian MoD multi-angle Plesetsk Topol-M launch footage. All timing, colour and motion is measured from it. |
| Secondary | <https://en.wikipedia.org/wiki/File:Sarmat-launch.webm> | Supplementary cold-launch, smoke and debris motion. Never overrides the primary. |

Reference facts verified 2026-12-15 (see [`refs/README.md`](../refs/README.md)): the primary is
a 66 s re-upload ("Russia test Topol-M ICBM", uploaded 2019-10-10). Its best stream is
**1280×720 at 25 fps**, so one reference frame lasts **40 ms**, or 4.8 widget frames at 120 Hz.
The secondary is a 181.9 MB WebM on Wikimedia Commons.

Key look notes from the primary: wet overcast concrete apron; autumn birch/pine treeline;
red-and-white lattice lightning masts; twin mushroom vent domes; olive-green hydraulic blast lid
swinging ~125°; cold-launch ejection; collar-level solid-fuel fireball; flying curved black
sabot strips; dense ochre-grey smoke column.

### 0.2 Amendments

1. `docs/` and `refs/README.md` are owned by the **project lead (GitHub `Magpie231`)**. Any
   agent may propose a change, but only the lead merges it.
2. Every amendment bumps the contract version in the status line above and adds a line to
   §11 (Changelog), giving the reason.
3. Values marked **"Locked in Phase N"** are deliberately left open until the evidence from that
   phase exists. Locking one is an amendment. Before its phase, nothing may silently assume a
   value for it.
4. Fenced blocks tagged `yaml anchors` (§5.3) and `yaml cues`
   ([`TIMELINE_CUES.md`](TIMELINE_CUES.md)) can be read by machine and are **canonical**. Tools
   MUST parse them from `docs/` and MUST NOT keep hand-edited copies elsewhere.

### 0.3 Platform baseline (measured on host `black`, 2026-12-15)

| Item | Value |
|---|---|
| OS | Debian `forky/sid` |
| Desktop | KDE Plasma **6.7.4**, Wayland (KWin). Minimum supported: Plasma 6.7 |
| Toolkit | Qt **6.11.2**: Qt Quick/QML, shaders compiled with `/usr/lib/qt6/bin/qsb` (GLSL 440 source → `.qsb`) |
| Layer shell | `zwlr_layer_shell_v1` v5 advertised by KWin; `layer-shell-qt` 6.7.4 installed |
| Other Wayland protocols present | `wp_fractional_scale_manager_v1`, `wp_viewporter`, `wp_color_manager_v1` v2, `frog_color_management_factory_v1` |
| Audio | PipeWire, graph at 48 kHz; DAC M-Audio AIR 192\|4 (ALSA card 2) |
| GPU / CPU | AMD RX 7900 XT / AMD Ryzen 7 9800X3D |
| **DP-1** (hero) | 43" 3840×2160 @ 120 Hz, **HDR enabled, WCG enabled, scale 1**, global position (1920, 0) |
| **HDMI-A-1** (side) | 1920×1080 **landscape**, scale 1, position (0, 0), on the **left** of DP-1, HDR incapable |
| **DP-2** (side) | 1080×1920 **portrait**, scale 1, position (5760, 0), on the **right** of DP-1, HDR incapable |

> **Layout note:** the project brief described DP-2 as landscape and HDMI-A-1 as portrait. On
> the host it is the other way round, as the table shows. The table records the measured truth.
> Code MUST read output geometry at runtime and MUST NOT hardcode which side or orientation
> either monitor has (§7.4).

---

## 1. Color Science, Linear Workflow & HDR Output

### 1.1 Scene-referred linear pipeline
- All lighting, reflections, volumetric scattering, smoke, and bloom MUST run in **linear-light,
  scene-referred `RGBA16F` (FP16)** buffers. This includes every intermediate render target,
  `layer` and `ShaderEffectSource` in the lit/emissive chain.
- **sRGB → linear decode happens exactly once per texel**. It happens either offline (an asset
  stored with `transfer: linear`) or at sample time (an asset stored with `transfer: srgb`).
  Each asset's manifest entry declares which (§9.2), and the shader path MUST match it. A
  double decode or a missing decode is a gate failure.
- Non-colour data (normal, roughness, metalness, height, occlusion, material-ID, flow, curl,
  blue noise, LUT coordinates) is **always linear** and is never sRGB-decoded.
- **Zero sRGB-space blending or lighting.** The only conversion to display encoding is the
  final output transform (§1.2), which comes after tone mapping and dithering.
- Premultiplication is done in **linear light** (§4.1).

### 1.2 Filmic tone mapping & HDR headroom
- One project-wide tone mapper is applied in the final composite. **Default: AgX (base).** ACES
  Filmic is permitted only by amendment, after a side-by-side against reference frames
  `00:24`, `00:30`, `00:32` in Phase 5 shows it matches better. Mixing tone mappers between
  surfaces is banned: the widget, the overlay and the side-flash surfaces share one transform.
- **HDR headroom is mandatory before tone mapping:** the solid-fuel ignition core and the
  specular streaks on wet puddles MUST exceed 1.0 linear, and the Phase 7 gate reads the actual
  values back.
- **DP-1 output:** DP-1 runs HDR. The final transform targets the HDR swapchain/colour
  description that Qt RHI negotiates with KWin (`wp_color_manager_v1`), so values above SDR
  white reach the panel. On Mesa/KWin Wayland (`QSG_RHI_HDR=scrgb`), the window MUST also set
  `QSurfaceFormat::setColorSpace(QColorSpace::SRgbLinear)` so QtWayland attaches the extended-
  linear-sRGB `wp_image_description_v1` to the surface (verified on the wire by `tools/check-hdr.sh`;
  resolved per v1.7 from Fable's WO-007 spike D-2). The format actually negotiated MUST be logged
  at startup. If HDR output cannot be negotiated, the same scene-linear pipeline is tone-mapped to
  SDR, and the fallback is **logged and reported as a Phase 5 finding. It is never a silent default.**
- Side monitors are SDR-only (§0.3) and receive the SDR transform of the same tone mapper.

### 1.3 Zero banding mandate
- The final composite pass on every surface MUST apply **256×256 spatiotemporal blue-noise
  dithering** before quantisation to the output bit depth:
  - Texture: `assets/processed/bluenoise_256.png`, made with void-and-cluster by
    `scripts/bake_bluenoise.py`, 4 independent channels, linear, no mipmaps, nearest filtering,
    repeat wrap.
  - Temporal: the per-frame offset follows the R2 low-discrepancy sequence on the 120 Hz tick
    counter (deterministic, §3.6).
  - Amplitude: triangular-PDF remap, ±1 LSB of the *output* bit depth.
- It applies across **every** smooth gradient, and these four are named explicitly: the
  soft-feathered borderless widget vignette, the overcast sky, smoke dissipation, and the
  falloff of the radial desktop light spill.
- Measured by the constant-block test in `QA_GATES.md` §G.3.

---

## 2. Physically-Based 2.5D Materials, Lighting & Reflections

### 2.1 Full PBR map stack (`assets/processed/`)
Every hero architectural plate and every sprite ships with the complete stack below. Map
suffixes are fixed (§9.1).

| Map | Suffix | Encoding | Rules |
|---|---|---|---|
| Albedo | `_albedo` | RGBA16 linear, premultiplied | Flat overcast diffuse only. **Zero** baked specular highlights, **zero** cast shadows, **zero** lens flares. |
| Tangent-space normal | `_normal` | RG(B)16 linear | **OpenGL +Y convention** (green = up in image space). Shaders convert explicitly to scene space, because texture `v` grows downward. Verified with the directional light sweep (G.4). |
| Roughness | `_rough` | R16 linear | Perceptual roughness, physically calibrated per material (table below). |
| Metalness | `_metal` | R8/R16 linear | 0 or 1, with transitions only on anti-aliased edges. |
| Height / depth | `_height` | R16 linear | Calibrated to the Phase 1 camera solve (§5.3), in metres relative to the apron plane. |
| Occlusion / shadow-catcher | `_ao`, `_shadowcatch` | R16 linear | AO is the ambient term only. The shadow-catcher marks surfaces that receive dynamic cast shadows. |
| Material ID | `_matid` | R8 index | Indexes the roughness/F0 table below, so every texel's material is explicit. |

**Calibrated roughness (perceptual, linear map value):**

| Material | Roughness | F0 | Metal |
|---|---|---|---|
| Wet concrete puddle (standing water film) | **0.08–0.18** | 0.02 | 0 |
| Damp → dry weathered concrete | **0.55–0.85** | 0.04 | 0 |
| Matte olive blast-lid paint | **0.60–0.70** | 0.04 | 0 |
| Topol-M composite / painted hull | **0.35–0.50** | 0.04 | 0 |
| Brushed steel toggle housing | **0.22–0.35** | base colour (metallic) | 1 |
| Bare steel bolts / hinge pins | 0.25–0.45 | base colour (metallic) | 1 |
| Glossy translucent red acrylic safety guard | **0.08–0.15** | 0.04 | 0 |

Wet and dry concrete are **separate material IDs**, never one ID with a blended roughness.
Puddle extents are painted from the reference, not generated procedurally.

### 2.2 Microfacet specular & Fresnel
- Specular BRDF: **GGX (Trowbridge-Reitz) NDF + height-correlated Smith-GGX visibility +
  Schlick Fresnel**, with F0 = 0.02 for the water film, 0.04 for dielectrics, and the base
  colour for metals. Diffuse is Lambert × (1 − F) × (1 − metalness).
- **Blinn-Phong and flat additive sheen are banned** (Ban List #3).
- The view vector is computed per pixel from the Phase 1 camera solve together with the
  `_height` map. A constant `V = (0,0,1)` is banned for ground-plane materials, because grazing
  view angles are what stretch the wet-puddle reflections into streaks.
- The fireball is a **sphere light** (radius from the cue parameters) evaluated with the
  representative-point method, normalised for energy.
- **Wet concrete puddles MUST catch crisp, elongated specular streaks** from the collar fireball
  and from the ascending plume:
  - Fireball: analytic GGX sphere-light specular, as above.
  - Plume: a planar reflection of the emissive/smoke layers only, mirrored about the apron
    plane at local depth, blurred anisotropically along the view direction by roughness, and
    masked by the puddle material ID.
- Neighbouring dry concrete receives broad diffuse bounce and dim, wide specular, and visibly
  never mirrors anything.

### 2.3 Dynamic 1-bounce indirect relighting
- Driven live by the moving emitter state `(pos, radius, linear_intensity, kelvin)` from
  `CUES(t)`. During the plume phase it is extended by ≤ 8 sphere lights sampled along the
  plume axis.
- Receivers: the concrete apron, the **underside of the swung blast lid**, the twin mushroom
  vent domes, the red-and-white lattice lightning masts, and the autumn treeline.
- Direct term: GGX + Lambert per §2.2. **One indirect bounce:** the lit apron, downsampled to
  quarter resolution, acts as a secondary area emitter for the lid underside, the domes and the
  masts.
- Occlusion: a height-field ray-march toward each light against `_height` (≤ 32 steps at
  quarter resolution, temporally stable). Geometry MUST cast believable directional
  silhouettes and MUST NOT glow uniformly when lit from behind: the light reaches a receiver's
  camera-facing side only through rim (N·L > 0) and bounce terms (gate G.4).
- Emitter colour is the thermal LUT (§3.2) sampled at the emitter's `kelvin`, using the LUT's
  kelvin↔u sidecar. Lighting MUST NOT use any separately hardcoded colour.

---

## 3. AAA Volumetric Pyro, Smoke, Optics & Kinematics

### 3.1 Volumetric smoke with self-shadowing
- **Smoke columns MUST NEVER look like flat grey billboards.**
- Density: **multi-octave toroidal (seamlessly tiling) curl-noise** with UV flow advection,
  and density erosion modulated by a heightmap. Assets come from `scripts/bake_curl.py`
  (`curl_*` maps, which must tile with no seams; G.2).
- Lighting, using one of two approved models (the choice is locked in Phase 7):
  1. **6-way directional lightmaps**: two flipbook atlases, `sixway_RLT` (right/left/top) and
     `sixway_BBF` (bottom/back/front), plus `_emissive` (temperature u) and `_density` alpha,
     made by `scripts/bake_sixway.py`; **or**
  2. **Dual-lobe Beer-Lambert absorption + Henyey-Greenstein phase scattering**: a forward lobe
     (g ≈ +0.6) mixed with a back lobe (g ≈ −0.2), self-shadowed by marching density toward
     the emitter.
- Required look: the fireball core lights the **inner smoke folds incandescent orange**, while
  the outer billows stay **cold, dense ochre-grey**. Reference frames: `aLLJIVimP7M` **`00:24.560`**
  and **`00:32`**.
- **Ambient sky scattering on cooled outer smoke (v1.10, resolving `WO-013` D-4):** every fire,
  incandescent fold, and emitter illumination colour MUST come exclusively from `thermal_lut`
  (zero hardcoded fire RGB, Ban #3). However, cooled outer billows ALSO scatter the scene's
  overcast Plesetsk ambient sky light (`P00_sky` / `L01`–`L02` zenith/horizon irradiance through
  the 6-way top/side lightmap channels) with neutral-ochre smoke albedo so outer clouds read as
  dense **ochre-grey** (`L08`) rather than dark red-brown once direct fire light attenuates.

### 3.2 Reference-sampled 1D HDR thermal LUT
- One 1D LUT, `assets/processed/thermal_lut`, produced by `scripts/bake_lut.py`:
  - Domain u ∈ [0, 1], meaning thermal age: 0 = blackbody core, 1 = cooled smoke. There are
    1024 samples.
  - Bands: **blackbody core (> 3000 K, white-amber)** → **mid-plume sodium-orange**
    (`00:24.560` / `00:30`) → **cooling ochre-brown smoke** (`00:32`).
  - Storage: a **16-bit linear PNG** plus a sidecar `thermal_lut.json` holding `peak_linear`
    (stored value × `peak_linear` = linear radiance), the kelvin↔u mapping, and the source
    frame list. The OpenEXR half-float master is kept for archive.
- **Sampling rules:**
  - Colours are sampled **from `aLLJIVimP7M` frames only**. Frames are decoded as BT.709
    limited range → full range, and linearised with the BT.1886 EOTF (γ 2.4).
  - Any sample with a channel ≥ 250/255 in the decoded 8-bit frame is **clipped**. Clipped
    samples are excluded from hue/chroma fitting.
  - Above the highest unclipped sample, luminance is extended with relative blackbody radiance
    and joined continuously (C⁰ in value, C¹ in log-luminance) to the sampled data. This is the
    only legitimate way to get above 1.0 from SDR reference video, and the method MUST be
    documented in the Phase 4 report.
  - Sample regions (shot, frame index, polygon) are recorded in `TIMELINE_CUES.md` §5.
- **Hardcoded RGB fire ramps are banned** (Ban List #3). Every fire, smoke-emission and
  emitter colour in `src/` comes through this LUT.

### 3.3 3-layer analytical HDR bloom & atmospheric optics
- Energy-conserving, multi-tier bloom computed from the linear HDR scene with a
  downsample/upsample mip pyramid. The 13-tap downsample and tent upsample are taken in the
  spirit of the CoD: AW 2014 bloom.

  | Layer | Purpose | Kernel scale (fraction of frame height) | Active |
  |---|---|---|---|
  | L1 core | Tight incandescent core | ≈ 0.2 % | Whenever emitters are lit |
  | L2 scatter | Wide atmospheric scatter in the overcast air | ≈ 3 % | Whenever emitters are lit |
  | L3 veil | Subtle veiling glare | ≈ 15 % | **Peak ignition only** (cue envelope around C10) |

  Kernel scales are starting values, calibrated against the reference in Phase 7.
- **Energy conservation:** composite = mix(scene, Σ wᵢ·Lᵢ, k), with Σ wᵢ = 1 and k driven by
  the cues, capped at 0.15. Total linear luminance before and after bloom MUST agree within
  ±2 % (gate G.7). Bloom never adds energy.
- **Capped volumetric fog:** fog/haze between camera and background MUST keep ≥ 85 % of the
  edge contrast of the masts and treeline measured with fog off. Background architecture stays
  razor-sharp behind the mist.
- A flat 1 px circle with no bloom, standing in for any light source, is banned (Ban List #3).

### 3.4 Refractive shockwave & heat haze
- **Shockwave:** a subtle radial screen-space UV refraction ring centred on `A07` at the
  mortar-ejection cue (C06) and on `A07` again at main ignition (C09). Displacement ≤ 6 px at
  4K, life ≤ 0.5 s, expansion rate from the cues.
- **Heat haze:** rising convective shimmer over the scorched open collar after launch, from
  C11 until the C15 fade. Displacement ≤ 2 px, advected upward by flow noise.
- **Wayland limit:** a client cannot read other clients' pixels, so refraction can only bend
  **this project's own scene buffer** (the widget surface). Over foreign windows the overlay
  uses only luminance/alpha modulation. Capturing the screen through the ScreenCast portal or
  any other route to fake refraction is banned: it costs latency, raises a permission prompt
  and touches privacy.

### 3.5 Ballistic sabot kinematics
- **5** curved black sabot/seal strips (locked in Phase 1 and confirmed in Phase 3: `P07_sabot_1..5`).
- Each strip follows a physically plausible ballistic arc. Inputs:
  - spawn: a point on `A06_sabot_spawn_ring` at C07;
  - initial velocity: the missile's ejection velocity (measured in Phase 1) plus a radial
    outward component;
  - gravity: 9.81 m/s² × `px_per_m` (§5.3);
  - drag: quadratic, with a tumbling flat-plate coefficient;
  - spin: angular velocity with slow decay.
- **Velocity-aligned directional motion blur** with a 180° shutter equivalent (1/240 s exposure
  at 120 Hz). Blur length = |v| × 1/240 s, in pixels.
- **Live rim lighting from the fireball behind them:** GGX rim on the strip edges whose normal
  faces the emitter, with intensity from the §2.3 emitter state.
- **Hull ascent & `C12` semantics (v1.10, resolving `WO-013` D-6):** `C12` (`tick 1464`, chained
  from distant wide shot `S06 f1400`) defines the **side-monitor flash shutoff and upper-plume
  ascent boundary**, not a low-velocity cap on the close-up `DP-1` (`S01`) hull sprite. Keep
  physically faithful hull kinematics (`14.06 m/s` ejection at `C06`, collar clearance at `C08`,
  first-stage boost ~`15 m/s²` at `C09` exiting the close-up `DP-1` top edge around `tick ~1247`).

### 3.6 Determinism
- The whole sequence is a pure function **frame(t)**. Here t is time since C00 on the
  monotonic clock, quantised to 120 Hz ticks.
- All randomness uses the fixed seeds in `TIMELINE_CUES.md`, so the same t always gives the
  same image.
- Simulation uses a fixed 1/120 s timestep, or a closed form, independent of render rate. A
  late frame jumps to the correct t; it never slows the sequence down.
- `src/` MUST provide an offline mode that renders frame(t) to a file at native resolution.
  This mode is used by `tools/snap-stage.sh` and the Phase 7/10 comparisons.

---

## 4. Asset Purity, Typography & Edge Integrity

### 4.1 Alpha-dilated premultiplied RGBA
Every isolated plate and sprite in `assets/processed/` goes through this order:
1. **Matte extraction** from Banana's `#000000` plate. Near-black or translucent subjects use
   two-background difference matting instead (§4.4).
2. **Decontamination:** straight colour = observed / α, clamped.
3. **Edge-colour dilation** of straight colour into the α ≈ 0 region (push-pull, to full
   coverage), so filtering and mip generation never pull in black.
4. Resampling (§4.5) and conversion to linear light.
5. **Premultiplication, in linear light, exactly once.**

The result MUST give **zero dark or white matte halos** under single-shader opaque + additive
blending. In that scheme premultiplied α = 0 with RGB > 0 means additive emission; such pixels
are legal only in sprites whose manifest declares `blend: opaque+additive`.

**Loading trap:** PNG defines straight alpha, so a plain QML `Image` re-premultiplies on
upload. That darkens every edge and destroys additive pixels. Premultiplied assets MUST be
loaded through a path that reinterprets the data as premultiplied (for example
`QImage::Format_RGBA64_Premultiplied` through a custom image provider or texture) with **no**
conversion. A GPU readback check of a known edge texel is part of gate G.5.

### 4.2 Automated 4-background halo verification
`scripts/verify_assets.py` MUST:
1. Validate every manifest entry (§9.2): sha256, dimensions, bit depth, `transfer`, `alpha`,
   `blend`, and source plate.
2. For every sprite, render contact sheets over **`#000000`, `#555555`, `#FFFFFF`, `#FF8800`**
   into `qa/phase04/contact/` (PNG, gitignored).
3. **Halo metric:** take the edge band (0 < α < 1, dilated by 2 px). In it, the composited
   luminance MUST stay inside [min(fg, bg) − δ, max(fg, bg) + δ], where fg is the nearest
   interior (α = 1) colour and δ = 2/255 in display encoding. Any violating connected component
   of 4 or more pixels fails the build.
4. **Tiling seam metric:** for every tileable map (curl, flipbook cells, blue noise), the
   gradient magnitude across the wrap boundary MUST be ≤ mean + 3σ of the interior gradient
   magnitude.
5. Premultiplication validity: RGB ≤ α (+1 LSB) everywhere except in `opaque+additive` sprites.
6. Exit non-zero on any failure, and write `qa/phase04/VERIFY.md` (tracked) summarising the
   results.

### 4.3 Zero-slop typography
- **Banana MUST NOT generate any text**: no Cyrillic, no Latin, no stencil numbers, no glyph-like
  marks. Surfaces that carry markings are delivered blank. A plate containing generated
  glyph-like artefacts is rejected at the Phase 3 gate.
- All markings are composited at native 4K by **Astra 6.3** from vector or high-DPI typography.
  This covers the **`ПУСК`** legend on the switch (backlit, so it ships with an emissive map)
  and the stencil numbers on the silo and lid. Allowed typefaces: a GOST 2.304-81-style
  engineering face for panel legends and a stencil face for structure markings. Each font's
  file name and licence are recorded in the manifest. Only open-licensed fonts may be used.

### 4.4 Matte backgrounds (Banana)
- Every isolated raw plate is delivered on pure **`#000000`** with **no shadow, no contact
  shadow, no reflection, no glow, no vignette.**
- **Exception, required for correct alpha:** subjects that are near-black or translucent cannot
  be keyed from black. These are the near-black hull (`P06_hull`, added per Phase 3 `WO-005B` /
  v1.9), the 5 curved black sabot strips (`P07_sabot_1..5`), and the red acrylic guard in both
  poses (`P09`, `P10`). For each of them, Phase 3 delivers a pixel-aligned companion of the same
  subject on `#FFFFFF`, rendered from the identical camera/mesh with background-only change. Astra
  extracts α by two-background difference matting. If the pair misaligns by more than 1 px, the
  plate is rejected.

### 4.5 Upscaling
- Banana plates are delivered at the highest native resolution Banana produces, with a long
  edge **≥ 2048 px**. Astra upscales to the 4K canvas with **Lanczos-3 in linear light**.
  Alpha is resampled separately and clamped to [0, 1], and ringing is clamped to the local
  min/max.
- The upscale factor is recorded per asset. A factor above 2.0 fails the Phase 4 sharpness gate
  (G.5) unless the lead approves it by amendment.

---

## 5. Performance, Native Resolution, Ownership, Anchors & Ban List

### 5.1 Native 4K / 120 Hz budget
- **Native render target:** the widget canvas is exactly **3840×2160 physical pixels** on
  DP-1 at scale 1 (§7.1). `tools/snap-stage.sh` MUST automatically assert:
  - the output mode is `3840x2160@120`, and the output scale is 1;
  - the surface buffer is 3840×2160;
  - the offline frame(t) render is 3840×2160.

  Any mismatch exits non-zero. **Zero silent 1080p upscaling.**
- **Peak ignition** (C09–C11, with all surfaces mapped): per-surface frame time **≤ 8.33 ms**,
  covering both CPU render-thread and GPU time, on the RX 7900 XT. There must be zero missed
  vblanks on DP-1. Measured with `QSG_RENDER_TIMING=1` together with `QSG_RHI_PROFILE=1` (GPU
  timestamps), and cross-checked by the dropped-frame count of the Phase 10 capture.
- **Idle, dormant state:** the increase in GPU load must be **< 2 %**. It is measured as the
  mean of `/sys/class/drm/card*/device/gpu_busy_percent` sampled at 10 Hz for 60 s with the
  widget idle, minus the same measurement with the widget stopped. Idle micro-life MAY render
  below 120 Hz if its motion stays judder-free.
- **No first-launch hitch (updated in v1.9, resolving `WO-010` D-5):** all shaders are precompiled
  `.qsb`. Pipelines and the overlay/side-flash `LayerShellQt` surfaces are pre-created and warmed
  at startup so that activating them at `C00` and `C09` causes zero GUI-thread map stalls
  (previously 30–167 ms when mapped on the fly). While dormant outside their active windows
  (`C00`→`C17` overlay, `C09`→`C12` side flash), pre-created transient surfaces MUST remain
  fully transparent (`α = 0`), click-through (empty input region), non-interactive (`keyboard:
  none`), and paused (zero redraws, preserving the `< 2 %` idle GPU budget). The first launch
  after login MUST meet the same `≤ 8.33 ms` frame-time gate as the tenth.
- After the sequence ends (C17) the overlay and side-flash surfaces immediately return to their
  dormant transparent/paused (or unmapped) state and the widget returns to the idle budget.

### 5.2 Strict directory ownership

| Path | Owner | Others |
|---|---|---|
| `assets/raw_plates/` | **Astra 6.3** (delegated from Gemini Banana per v1.6): shadowless `#000000` matte plates and Master Key Art | read-only |
| `assets/motion_studies/` | **Gemini (Neon)**: isolated smoke/sabot motion reference clips. Binaries are gitignored; `MANIFEST.json` is tracked | read-only |
| `assets/processed/` | **Astra 6.3**: 4K alpha-dilated premultiplied RGBA, PBR maps, curl and 6-way maps, thermal LUT, blue noise, typography composites | read-only |
| `scripts/` | **Astra 6.3**: `process_plates.py`, `verify_assets.py`, `bake_lut.py`, `bake_sixway.py`, `bake_curl.py`, `bake_bluenoise.py` (Phase 1 scripts `scripts/*phase01*.py` co-owned with **Lead** per v1.4) | read-only |
| `src/` | **Fable**: Qt6 QML, qsb GLSL shaders, layer-shell breakout, PipeWire audio | read-only |
| `tools/` | **Fable**: `snap-stage.sh`, `qa-capture.sh`, `install.sh` (`--rollback`) | read-only |
| `assets/audio/` | **Project lead (`Magpie231`)**, until delegated by amendment: Phase 2 foley stems | read-only |
| `docs/`, `refs/README.md`, `README.md`, `.gitignore` | **Project lead (`Magpie231`)** | propose via PR |
| `qa/phaseNN/` | The phase owner writes `REPORT.md`; the auditor appends `AUDIT.md`; the lead signs off | append-only |

**No agent edits outside its owned directories.** A commit that touches a path outside its
author's ownership is reverted, whatever it contains. Cross-boundary needs are raised as an
issue or PR comment addressed to the owner.

### 5.3 Coordinate & anchor schema
- **Scene space S:** normalised (x, y) ∈ [0, 1]² over the 3840×2160 widget canvas. The origin
  is the top-left, +x points right, +y points down. One unit of y equals 2160 px, so 1 unit of
  x equals 3840 px. Ellipse radii are given in pixels, to avoid aspect-ratio ambiguity.
- **Output space O:** DP-1 physical pixels. Because the canvas is the full DP-1 output
  (§7.1), `O = S × (3840, 2160)`. The overlay uses the identical mapping, so the 1:1 lock holds
  by construction.
- **Global space G:** compositor-global coordinates, used only to place the side-monitor flash
  surfaces (§7.4). DP-1's origin in G is read at runtime.
- **Physical scale:** `px_per_m` comes from the Topol-M hull (public figures: length ≈ 22.7 m,
  diameter ≈ 1.86 m; Phase 1 records which figure was used) measured on the Phase 3 hull plate
  and cross-checked against the reference.
- **Camera solve (Phase 1):** horizon line, principal point, vertical field of view and camera
  height. These feed the §2.2 view vectors, §2.1 `_height` calibration and §3.5 ballistics.

```yaml anchors
version: 1
locked: true
canvas: {output: DP-1, width_px: 3840, height_px: 2160, space: S}
scale:
  px_per_m: 162.9     # Locked in Phase 1: S01 first-stage hull width 101.0 px (720p) = 303.0 px (4K) / 1.86 m
  hull_length_m: 22.7
  hull_diameter_m: 1.86
camera:
  horizon_y: 0.5625   # Locked in Phase 1: S01 y=405 px (apron edge VP y=410.1 px & flat treeline base)
  principal_point: [0.5, 0.5]
  vfov_deg: 52.9      # Locked in Phase 1: f_720=723.6 px from collar foreshortening ry/rx=51/208 (beta=14.19 deg)
  height_m: 3.37      # Locked in Phase 1: range D=13.33 m to silo center, h=D*tan(14.19 deg)
anchors:
  # Measured directly on S01 frames 0, 180 and 225-235 in scene space S (3x display map to 3840x2160).
  A01_silo_center:      {type: point, xy: [0.45, 0.8167]}
  A02_lid_hinge_axis:   {type: segment, a: [0.2797, 0.7778], b: [0.3078, 0.8639]}
  A03_collar_rim:       {type: ellipse, center: [0.4484, 0.8167], rx_px: 624, ry_px: 153, rot_deg: -1.0}
  A04_mast_bases:       {type: points, xy: [[0.0063, 0.6583], [0.9828, 0.6833]]}
  A05_hover_trigger:    {type: rect, xywh: [0.875, 0.85, 0.1, 0.1]}
  A06_sabot_spawn_ring: {type: ellipse, center: [0.4555, 0.825], rx_px: 204, ry_px: 51, rot_deg: -1.0}
  A07_ignition_origin:  {type: point, xy: [0.4555, 0.7833]}
  A08_vent_domes:       {type: points, xy: [[0.2914, 0.7708], [0.5359, 0.75]]}
  A09_treeline:         # S01 frame 0, upper canopy envelope
    type: polyline
    xy:
      - [0, 0.524]
      - [0.086, 0.519]
      - [0.111, 0.431]
      - [0.132, 0.508]
      - [0.162, 0.420]
      - [0.184, 0.428]
      - [0.188, 0.51]
      - [0.262, 0.496]
      - [0.30, 0.522]
      - [0.354, 0.528]
      - [0.372, 0.478]
      - [0.39, 0.524]
      - [0.67, 0.526]
      - [0.72, 0.536]
      - [0.74, 0.518]
      - [0.81, 0.544]
      - [0.867, 0.544]
      - [0.883, 0.462]
      - [0.895, 0.531]
      - [0.934, 0.471]
      - [0.97, 0.49]
      - [0.991, 0.444]
      - [1, 0.476]
```

`A01`–`A06` are the anchors required by the brief. `A07`–`A09` are needed by §2.3, §3.4 and the
fog cap, and are locked at the same time.

**Phase 1 Lead compositing rulings (v1.5, resolving Fable audit F-2, F-4, F-5):**
- **Concentricity split (F-2):** The blast lid (`P03`–`P05`) and collar (`P02`) align to
  `A01_silo_center` / `A03_collar_rim` (`x = 0.4500/0.4484`) and `A02_lid_hinge_axis`. The Topol-M
  hull (`P06`), sabot spawn ring (`A06_sabot_spawn_ring`) and ignition origin (`A07_ignition_origin`)
  align to the measured launch axis `x = 0.4555` (21 px right of `A01` at 4K, matching recessed
  canister parallax in `S01 f0225–f0235`).
- **Right mast (`A04`, F-4):** Left mast `[0.0063, 0.6583]` is measured in `S01`; right mast
  `[0.9828, 0.6833]` is an authored symmetric edge placement for the 4K composition (`S01`'s right
  mast lies just outside frame).
- **Camera tolerance (F-5):** Phase 5–7 shaders treat `vfov_deg` as `52.9° ± 5°` and `horizon_y`
  as `0.5625 ± 0.01` (no lens distortion modelled).

### 5.4 Hard Ban List (zero shortcuts)
1. **Never draw 3D architecture, concrete pads, trees, or missile hulls procedurally in raw
   GLSL.** Procedural code is allowed only for noise sampling, flow advection, and the analytic
   light, bloom, refraction and ballistic maths.
2. **Never bake shadows, specular shine, lens flares, fire, or smoke into static base plates**
   (`assets/raw_plates/`). The Master Key Art (`K00`) is the only raw-plate file allowed to show
   fire or smoke. It is a look target and MUST NOT be loaded at runtime.
3. **Never use flat 1px un-bloomed 2D circles, Blinn-Phong lighting, hardcoded RGB fire ramps,
   or generic cartoon particle puffs.**
4. **Never ship un-dilated alpha cutouts or un-dithered 8-bit gradients.**
5. **Never let image generation render Cyrillic or stencil text**, nor any other text.
6. **Never render raw compressed reference video inside the widget** as a shortcut for the live
   4K/120 Hz shader pipeline. `src/` MUST NOT reference `refs/` or `assets/motion_studies/`,
   nor link any video decoder.
7. **Never steal Wayland keyboard or mouse focus during the breakout overlay.**

Each ban has an automated or inspected check in `QA_GATES.md` §G.

---

## 6. 10-Phase Roadmap & QA Gates

Full Pass/Fail checklists, evidence paths and sign-off blocks are in
[`QA_GATES.md`](QA_GATES.md). A phase is done only when its gate is signed off.

| # | Phase | Owner | Auditor | Depends on |
|---|---|---|---|---|
| 1 | Frame-by-frame dissection of `aLLJIVimP7M`; locked `TIMELINE_CUES.md`; normalised anchors and camera solve | Astra 6.3 (editorial/colour) & Lead (kinematics/camera/lock, per v1.4) | Fable | — |
| 2 | Mastered PipeWire foley stems (guard clack, detent thud, hatch hydraulics, mortar thump, solid-motor roar + sub-bass) and Neon smoke/sabot motion studies | Lead (stems); Gemini (Neon) (studies) | Astra 6.3 | 1 |
| 3 | 4K-target shadowless `#000000` matte plates (dormant pad, open silo/lid, Topol-M hull, 5 curved sabot strips, flip-guard toggle states) and 1:1 peak-ignition Master Key Art | Astra 6.3 (delegated per v1.6) | Fable | 1 |
| 4 | 4K Lanczos upscale, alpha-dilated premultiplied RGBA, full PBR stack (with wet/dry concrete roughness), toroidal curl-noise and 6-way smoke/light maps, 1D HDR thermal LUT from `aLLJIVimP7M`, vector `ПУСК` typography, `verify_assets.py` 4-background pass | Astra 6.3 | Fable | 2 (studies), 3 |
| 5 | Dormant 2.5D Plesetsk silo scene, soft-feathered blue-noise-dithered borderless vignette, idle micro-life, `snap-stage.sh` native 4K still QA | Fable | Astra 6.3 | 4 |
| 6 | Flip-up red safety-guard state machine, hydraulic blast-lid swing (~125°), mortar ejection curve, velocity-blurred ballistic sabot strips | Fable | Astra 6.3 | 5 |
| 7 | Collar-level fireball, 6-way self-shadowed ochre-grey smoke, 3-layer HDR bloom, GGX wet-puddle streaks + 1-bounce relighting, refractive shockwave and heat haze | Fable | Astra 6.3 | 6 |
| 8 | Two-surface Wayland breakout overlay (DP-1), radial HDR desktop light spill, synchronised side-monitor (DP-2, HDMI-A-1) inner-edge ignition flash | Fable | Astra 6.3 | 7 |
| 9 | Frame-accurate PipeWire audio lock to `CUES(t)` and a subtle 150 ms acoustic-driven micro-impulse | Fable | Astra 6.3 | 2, 8 |
| 10 | Final native 4K/120 Hz video+audio capture, audited against `aLLJIVimP7M`: zero haloing, zero banding, zero frame drops, 1:1 photoreal sign-off | Fable (capture), Astra 6.3 (audit) | Lead | 1–9 |

> **Phase 10 capture backend (decided in v1.7; timing sidecar ratified in v1.9, resolving `WO-010` D-6):**
> `wf-recorder` 0.6.0 cannot capture on KWin (no `wlr-screencopy-unstable-v1`), Spectacle CLI is
> not automatable, and `ffmpeg kmsgrab` requires `CAP_SYS_ADMIN`. The approved Phase 10 capture
> backend is **`xdg-desktop-portal ScreenCast → PipeWire → GStreamer (pipewiresrc)`** (`tools/qa-capture.sh`,
> proven at native 3840×2160 with hardware H.265 + 48 kHz stereo FLAC and zero decoder errors).
> Because `h265parse` occasionally drops/shifts a few container PTS timestamps, Phase 10 frame-interval
> and A/V timing analysis MUST read the companion `.frames.csv` sidecar written alongside each
> capture by `tools/qa-capture.sh`. Two Phase 10 verification rules remain in force: (1) late
> frame intervals must be cross-checked against `QSG_RENDER_TIMING` once the live scene renders,
> and (2) KWin's cast stream is 8-bit SDR `AR24`, so Phase 10 ΔE2000 colour audits compare the
> SDR cast against BT.1886 reference frames while HDR headroom (> 1.0 linear) is verified directly
> via G.7 linear FP16 GPU readback.

---

## 7. UX & Wayland Architecture

### 7.1 Surfaces

| Surface | Layer | Output | Anchors / size | Input region | Keyboard | Lifetime |
|---|---|---|---|---|---|---|
| **Widget** (persistent) | `bottom` | DP-1 | all four edges, 3840×2160, `exclusive_zone = -1` | **`A05_hover_trigger` rect only** | `none` | always mapped |
| **Breakout overlay** (transient) | `overlay` | DP-1 | all four edges, 3840×2160, `exclusive_zone = -1` | **empty** (click-through) | `none` | active C00 → C17 (pre-created dormant/α=0 per v1.9 D-5) |
| **Side flash L/R** (transient) | `overlay` | each side output | full output | **empty** | `none` | active C09 → C12 (pre-created dormant/α=0 per v1.9 D-5) |

- The application is a standalone Qt6 process that creates its layer surfaces through
  **LayerShellQt**. It is not a plasmoid.
- **The widget is full-output and transparent outside the vignette.** The wallpaper shows
  through wherever the vignette falls to α = 0. Desktop clicks pass through everywhere except
  the trigger hotspot.
- Because the trigger sits on a `bottom`-layer surface, it can only be reached where the
  desktop is uncovered. This is intended: it is a desktop widget. Changing it requires an
  amendment.
- **Breakout layer split:** during the launch, every element that must pass over windows is
  drawn **only** on the overlay: the hull, sabot strips, fireball, smoke, bloom and light
  spill. The widget surface draws only the base scene and its relighting. No element is drawn
  on both surfaces.
- **Overlay output encoding:** the overlay outputs premultiplied, tone-mapped, display-encoded
  pixels. Phase 8 verifies that there is no halo where the overlay meets test windows filled
  with `#000000`, `#FFFFFF` and `#FF8800`.

### 7.2 Idle state & trigger
- Idle: a soft-feathered borderless vignette (blue-noise dithered, §1.3) that melts into the
  wallpaper on DP-1, with idle micro-life (Phase 5).
- **Hover** over `A05`: a 4K photoreal brushed-steel Russian toggle housing fades in over
  200 ms, with a **flip-up red safety guard**.
- **Click 1:** a mechanical clack. The guard flips open using a projective hinge transform with
  velocity motion blur (2D in-plane rotation is banned) and reveals the backlit **`ПУСК`**
  switch.
- **Click 2:** a heavy detent thud. The trigger fades out and the launch sequence fires at C00.
- Guard open + hover exit: the guard closes with a clack after 2.0 s, so no stale armed state
  is left behind.
- Clicks during a running sequence are ignored. After C17 the widget re-arms to idle.

### 7.3 Focus (Ban List #7)
- No surface ever requests keyboard interactivity.
- The overlay and side surfaces have empty input regions, so they never receive pointer focus.
- The window that has focus before C00 keeps it through C17.
- Typing and clicking into windows under the overlay work with zero lost events (gate G.8).

### 7.4 Side monitors
- At runtime, read each output's global geometry, then work out the **inner edge**: the edge
  that faces DP-1. On the current host that is the right edge of HDMI-A-1 and the left edge of
  DP-2.
- Draw an ambient amber gradient from that edge. It is driven by the same `CUES(t)` emitter
  intensity and tone mapper, with blue-noise dithering. Fade the gradient smoothly to zero over
  the final 24 ticks (`0.20 s`, ticks `1440`→`1464`) into `C12` so side-monitor shutoff never
  hard-cuts in a single frame (v1.12, resolving `WO-019` Phase 8 §5).
- Sync tolerance: ±1 refresh period of each side output.
- **Photosensitivity limit:** no surface may produce more than 3 general flashes in any 1 s
  window (WCAG 2.3.1).

---

## 8. Audio

- Stems live in `assets/audio/` as 48 kHz WAV (24-bit or 32-bit float) or FLAC:
  `a01_guard_clack`, `a02_detent_thud`, `a03_hatch_hydraulics`, `a04_mortar_thump`,
  `a05_motor_roar`, `a06_sub_bass`.
- Mastering: each stem's integrated loudness and true peak are measured with `ffmpeg ebur128`
  and recorded in `assets/audio/MANIFEST.json`. The summed launch mix MUST peak at
  **≤ −1.0 dBTP**.
- **Clock:** the monotonic visual clock (§3.6) is master. Audio is scheduled against it. Over
  a sequence shorter than 60 s, crystal drift is sub-millisecond and no resampling is needed.
- **Latency compensation (updated in v1.9, resolving `WO-010` D-1, D-2, D-3):** PipeWire on host
  `black` reports `L_audio = 32.0 ms` for the M-Audio AIR 192|4 sink at the host default
  1024-frame graph quantum (`21.3 ms` @ 48 kHz), rather than the full ~150 ms ALSA buffer figure.
  - The app MUST query the live sink latency (`L_audio`) at launch and schedule visual `t = 0` as:
    `t0 = click₂ + max(0, L_audio − L_video) + lead_in + graph_cycle + 2 ms`,
    where `lead_in` is the `C00` detent stem pre-roll (`10.0 ms`, 480 frames), `graph_cycle` is
    one PipeWire quantum (`quantum / 48 kHz`, `21.3 ms` at 1024), and `2 ms` is handoff margin
    (giving `48.6 ms` on host `black` with default `L_video = 16.7 ms` via `--video-latency-ms`).
  - Phase 9 MUST calibrate true end-to-end sound-to-light delay (physical loopback + simultaneous
    A/V capture, gate G.10) to validate `L_audio` and `L_video`.
  - `C16` (`a03_hatch_hydraulics` close gate) gain (`-2.0 dB`) and edge fade (`50 ms`) are
    governed by `C16.params` in `TIMELINE_CUES.md` (v1.9 D-4).
  - `clock.min-quantum` MUST NOT be lowered to chase latency: the DAC has a history of USB
    drops and needs the headroom.
- **Resilience:** if no sink is available, or the DAC drops off the bus mid-sequence, the
  launch continues silently and in sync. Audio never blocks or stalls the visual clock.
- **Micro-impulse (Phase 9):** a 150 ms content-only displacement of the widget and overlay
  layers, driven by the mortar-thump and sub-bass envelopes. The envelopes are precomputed
  offline, so the impulse is deterministic. The amplitude cap is locked in Phase 9 and never
  exceeds 4 px at 4K. Real windows are never moved.

---

## 9. Asset Naming, Manifests & Hand-off

### 9.1 Naming
`<ID>_<slug>[_<map>].<ext>`, all lower-case snake case after the ID.

| ID | Raw plate (Banana) | Notes |
|---|---|---|
| `P00` | `P00_sky` | Overcast sky, full frame |
| `P01` | `P01_pad_dormant` | Full-frame pad with the lid **closed**. Sky region `#000000`. QA match target for the idle composite. |
| `P02` | `P02_pad_open` | Full-frame pad with the silo **open and no lid**, collar and interior visible. This is the live base plate. |
| `P03` | `P03_lid_closed` | Isolated blast lid, top face, closed pose |
| `P04` | `P04_lid_open125` | Isolated blast lid at the ~125° open pose, underside visible |
| `P05` | `P05_lid_edge` | Isolated lid thickness strip for the edge-on (~90°) transition |
| `P06` | `P06_hull` (+ `_white`) | Isolated Topol-M hull, full stage-scale length (`2160×3840` portrait) |
| `P07` | `P07_sabot_{1..5}` (+ `_white` companions) | 5 individual curved black sabot strips (count locked in Phase 3) |
| `P08` | `P08_toggle_housing` | Brushed-steel housing, switch off, no guard |
| `P09` | `P09_guard_closed` (+ `_white`) | Red acrylic guard, closed pose |
| `P10` | `P10_guard_open` (+ `_white`) | Red acrylic guard, open pose |
| `P11` | `P11_switch_thrown` | Switch lever in the thrown position |
| `K00` | `K00_master_key_art` | 1:1 peak-ignition look target. **Never loaded at runtime.** |

Processed maps add the §2.1 suffix, e.g. `P02_pad_open_rough.png`.

### 9.2 Manifests
Each asset directory carries a tracked `MANIFEST.json`. Every entry has: `id`, `file`,
`sha256`, `width`, `height`, `bit_depth`, `transfer` (`srgb` | `linear`), `alpha` (`none` |
`straight` | `premultiplied`), `blend` (`opaque` | `opaque+additive` | `n/a`), `role`, `source`
(the upstream ID or reference timestamp), `tool` and version, `phase`, and `upscale_factor`
where it applies.

Raw-plate entries also record the generation model/version and prompt. Motion-study entries
point to gitignored binaries by sha256. A file with no manifest entry does not exist as far as
the pipeline is concerned.

### 9.3 Hand-off
Each phase owner hands off by committing its deliverables and `qa/phaseNN/REPORT.md` to `main`.
The auditor appends `AUDIT.md`, and the lead records the sign-off in the `QA_GATES.md` block for
that phase. The next phase starts only after sign-off.

---

## 10. Done Means (project level)

The project is done when **all** of the following hold:
1. All ten phase gates in `QA_GATES.md` are signed off: owner, auditor and lead.
2. Every value marked "Locked in Phase N" holds a value, and the changelog records each lock.
3. The Phase 10 capture shows, against `aLLJIVimP7M`, zero haloing, zero banding, zero dropped
   frames on DP-1, A/V within ±1 frame (±8.33 ms), and the lead's 1:1 photoreal sign-off.
4. `tools/install.sh` installs and `tools/install.sh --rollback` restores the previous state,
   both proven on the host.
5. No Ban List violation remains in `main`.

---

## 11. Changelog

| Version | Date | Change |
|---|---|---|
| 1.0 | 2026-12-15 | Bootstrap. Contract, cue schema and QA gates established. Host baseline measured. Two items recorded against the brief: the side-monitor layout (§0.3) and the `wf-recorder` blocker (§6). |
| 1.1 | 2026-12-15 | Give the widget a visible, derived lid-close animation at C16 after the effects clear. Move idle, overlay unmap and the focus boundary to C17. Phase 1 evidence remains unlocked. |
| 1.2 | 2026-12-15 | Propose a screen-space preview so artists can review composition, timing and colour before the evidence lock. Preserve the separate measured gate. |
| 1.3 | 2026-12-16 | Lead approved the v1.1 C16 close and C17 idle boundary. Use S03 frame 614 (00:24.560) for R02 and R03 in place of frame 600 (00:24.000). The developed mid-plume and inner fold are visible at 614. The measured Phase 1 lock remains open. |
| 1.4 | 2026-12-16 | Phase 1 reference lock completed by Lead (transferring kinematics/camera/lock and `scripts/*phase01*.py` alignment from Astra 6.3). Locked `anchors`, `cues` (`C00`–`C17`, chained across S01 & S06, cross-checked against S03/S05 within ±1 ref frame) and `samples` (`R01`–`R09` including `lid` and `sabot`) at `version: 1`, `locked: true`. Locked S01 camera solve (`px_per_m: 162.9`, `horizon_y: 0.5625`, `vfov_deg: 52.9`, `height_m: 3.37`), measured lid stop angle `142.3°` (peak `143.5°`), ejection velocity `14.06 m/s`, and observed sabot count `5`. Aligned `QA_GATES.md` `C16`→`C17`. Submitted to Fable for independent Phase 1 audit. |
| 1.5 | 2026-12-16 | Phase 1 signed off (Owner `480dc24`, Auditor Fable `fa84642`, Lead merge to `main`). Lead rulings on Fable audit findings: (F-1) accept `C10` distant-view photometric plateau in `S06` (`+26/+27` vs `+23/+24/+25` in `S01`/`S03`/`S05`) while mechanical onsets `C06`–`C09` agree within ±1 ref frame across all four views; (F-2) lock compositing split between collar/lid (`A01`/`A03`, `x=0.4500/0.4484`) and launch axis (`A06`/`A07`, `x=0.4555`); (F-3) note `C14` smoke-to-zero decay endpoint at `S06 f1562` is authored; (F-4/F-5/F-6) record `A04` right mast as authored, `vfov_deg ±5°` / `horizon_y ±0.01` tolerances, `S06` `C07`/`C08` = `1334`/`1338`, and align `QA_GATES.md` lock wording. Unblocks Phases 2 and 3 in parallel. |
| 1.6 | 2026-12-16 | Reassign Phase 3 (`assets/raw_plates/`, `WO-005`) from Gemini (Banana) to **Astra 6.3** due to Banana usage limit; reassign Phase 3 independent Auditor to **Fable** to preserve Owner ≠ Auditor separation. All Phase 3 quality gates (≥ 2048 px, pure `#000000` mattes, aligned `_white` pairs for `P07_{1..5}`, `P09`, `P10`, zero text Ban #5, zero baked lighting/fire in P-plates Ban #2) remain unchanged. |
| 1.7 | 2026-12-16 | Phase 2 signed off (Owner stems `1494024`, Owner studies `b07bdf7`, Auditor Astra 6.3 `7695a56`, Lead merge to `main`, resolving WO-008 findings #1–#3). Merged Fable's `WO-007` Wayland/Qt6/HDR scaffold (`575bff7`) and codified Lead rulings on spike items D-1–D-4: (D-1) adopt `xdg-desktop-portal ScreenCast → PipeWire → GStreamer` as Phase 10 capture backend with SDR-cast colour audit + G.7 FP16 HDR readback; (D-2) require `QSurfaceFormat::setColorSpace(SRgbLinear)` + `tools/check-hdr.sh` wire check in §1.2; (D-3) clarify G.5(c) ≥16-bit effective precision at texture/RGBA32F upload stage; (D-4) state pre-cue defaults (`1.0`) for `C01.opacity` and `C08.occlusion` in `TIMELINE_CUES.md`. |
| 1.8 | 2026-12-16 | Authorize **Blender 5.2.3 LTS headless Cycles (`bpy`)** on host `black` as Astra 6.3's native 4K (`3840×2160`, `upscale_factor = 1.0`) Phase 3 plate backend (`WO-005`), resolving the `1672×941` `image_gen` blocker without weakening §4.5 `≥ 2048 px` or G.5 `≤ 2.0×`. Offline 3D Cycles rendering into static raw plates is fully compliant with Ban #1 (which governs runtime GLSL) and Ban #2/#5/#6; all plates remain subject to Fable's Phase 3 audit, `scripts/phase01_look.py` ΔE00 ≤ 6 colour grading, and Lead 1:1 photoreal review. |
| 1.9 | 2026-12-16 | **Phase 3 signed off** (Owner Astra 6.3 `71eadfa`, Auditor Fable `8496440`, Lead merge to `main`): locked sabot count at `5`, added portrait stage-scale `P06_hull_white` (8th companion pair, `0 px` misalignment), retained pinned `K00` (`5ebb4bd`) as `look_target_only`, closed `F-2`–`F-5`, `F-8`, `F-9`, mitigated `F-7`, and accepted `WO-005B` visual baseline to advance Phase 4. Merged `WO-010` (`5270e87`) and `WO-011` (`3696ef9`) and codified Lead rulings on `WO-010` findings `D-1`–`D-6`: (D-1) add `lead_in + graph_cycle + 2 ms` to §8 visual start formula; (D-2/D-3) record live AIR 192\|4 `L_audio = 32.0 ms` and `L_video = 16.7 ms` starting value for Phase 9 G.10 calibration; (D-4) move `C16` `-2.0 dB` gain and `50 ms` fade into `TIMELINE_CUES.md` §4; (D-5) pre-create and warm transient overlay/side surfaces at startup (dormant `α = 0`, empty input, zero idle redraws) to eliminate 30–167 ms GUI-thread map stalls at `C00`/`C09`; (D-6) require Phase 10 timing analysis to read `tools/qa-capture.sh`'s `.frames.csv` sidecar. Unblocks Phase 4 final production bake (`WO-012`) and Phase 5–7 engine/shader prep (`WO-013`). |
| 1.10 | 2026-12-16 | Remastered Phase 2A launch audio stems `a03`–`a06` directly from the raw 48 kHz stereo track of `refs/aLLJIVimP7M.mkv` (`8229893`, `−13.7 LUFS` / `−2.90 dBTP`, Ban #6 compliant offline WAVs; delta audit dispatched in `WO-015`). Merged Fable's `WO-013` Phase 5–8 runtime scene, interactions, and 13 `.qsb` shaders (`ebcdc21`, 0 `D-5` GUI stalls, G.5 readback & ΔE00 `0.014` idle match pass) and codified Lead rulings on `WO-013` findings `D-1`–`D-6`: (D-1) Phase 6 lid cross-blend `≤ 5 %` measures the plate-swap discontinuity (2nd difference), widen/smooth `C16` closing blend so both directions pass; (D-2) measure G.6 idle GPU `< 2 %` on a quiet host; (D-3) verify rig-constant parity in Phase 4 audit (`WO-014`); (D-4) permit overcast ambient sky scattering (`P00_sky` / `L01`–`L02`) through 6-way lightmaps on cooled outer smoke billows so outer smoke reads cold ochre-grey (`L08`) while all fire/emitter illumination remains strictly `thermal_lut`-only; (D-5) retain v1.9 pre-created dormant overlay and measure KWin direct-scanout impact in Phase 8; (D-6) preserve physical `DP-1` close-up hull kinematics (~`1247` top exit) and treat `C12` (`1464`, `S06`) as side-flash shutoff / wide-ascent clearance. Dispatched `WO-014` (Phase 4 audit) and `WO-015` (Phase 2A audio delta audit + Phase 5–10 automated QA suite). |
| 1.11 | 2026-12-16 | **Phase 4 signed off** (Owner Astra 6.3 `13e1888`, Auditor Fable `56379a2`, Lead merge to `main`): 137 runtime products + 22 sidecars + manifest (`160/160` byte-identical across 3 independent bakes, `0` halo pixels across all 4 backgrounds, `0` seam failures, `16/16` G.4 light-sweep pass, G.5 GPU readback `0.001 LSB16` & ΔE00 `0.014` idle match pass, SIL OFL 1.1 Noto `ПУСК`/`04` vector type, zero `K00`). Merged Astra's `WO-015` (`3ee30c6`: Phase 2A remaster audio delta sign-off + `scripts/audit_runtime_gates.py` 14/14 tests pass) and refreshed `qa/phase02/trial_sum.wav` & `MANIFEST.json` to locked `C02` keys (`−13.6 LUFS`, `−2.9 dBTP`, `564b1e98…`). Unblocks Phases 5–7 live calibration & sign-off (`WO-016`) and Phase 10 side-by-side reference comparator (`WO-017`). |
| 1.12 | 2026-12-16 | Merged Astra's `WO-018` Phase 5 audit (`16fb51a`) and reviewed Fable's `WO-019` Phases 6–9 delivery (`f891f09`, including `noise`→`blueNoiseTex` durable OpenGL dither fix, left-hinge `P04`, 5/5 G.4 back-lit pass, opaque billowing soot/fireball upgrade, Phase 8 breakout/side-flash checks, Phase 9 audio lock, and `tools/install.sh --rollback`). Codified Lead rulings on `WO-019` Phase 8 findings: (1) fade side-monitor flash smoothly over the final 24 ticks (`1440`→`1464`) into `C12` to eliminate the 1-frame cut; (2) keep v1.9 `D-5` pre-created dormant surfaces as the default for zero-stall 120 Hz launches while retaining `--map-on-demand` as an opt-in CLI mode for direct-scanout priority on side/fullscreen outputs. Dispatched `WO-020` (Astra 6.3 unified solo-GPU Phases 5–9 audit). |
