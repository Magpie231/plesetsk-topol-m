# WO-012 · Phase 4 production bake

**Owner Astra 6.3 · 16 December 2026 · Ready for Fable’s independent audit**

Branch `phase04/processed-assets` starts at `95ea256f94282a6a2d3b80ea8ef7eb6b03eda452` on `main` under Contract v1.9. Both full bakes independently rendered the signed-off scene. All **137 products, 22 unique sidecars and the manifest** matched byte for byte. [Verification log](VERIFY.md) · [Production manifest](../../assets/processed/MANIFEST.json)

| Evidence | SHA-256 |
|---|---|
| Phase 3 raw manifest, unchanged from `71eadfa` | `ba9a10196428db9a473e62d64fef3ebb2cd019267cd6c7bb364e5c59ee6c538b` |
| Production and repeat manifests | `6f99e438a47611b9994225e5482fdd071ee8d49681375aa0bb7784d868201202` |
| Owner verification log | `fb510b9c52fd7333fcc29fb876441b9bf886574a356db6b186b78cc1dac3c535` |
| M01 source clip | `cbb8ec755ee8a42704d090d84479b7f796f6a7d84f1b7c8c32c0cc60ba13b66a` |

## Delivery

| Product group | Count | Encoding and checks |
|---|---:|---|
| 16 plate stacks | 128 | Each has linear premultiplied RGBA16 albedo, OpenGL +Y RGB16 normal, R16 roughness, R8 metalness, R16 height, R16 AO, R16 shadow receiver mask and R8 material ID. |
| Panel emission | 1 | R16 mask registered to the native panel legend. |
| Blue noise | 1 | 256 × 256 RGBA8 data with four independent channels. |
| Curl flow and erosion | 2 | Periodic RGB16 flow and R16 erosion height. |
| Thermal LUT | 1 | 1,024 RGB16 samples plus a linear half-float EXR archive. |
| Six-way smoke | 4 | RLT and BBF directional RGB16, R16 density and R16 thermal age, each with 24 cells of 256 × 256. |

The inventory check covered 164,157,738 bytes. All manifest entries use linear transfer and 1.0× scale. Each source digest matched the signed-off inputs. The 24 production PNGs contributed 16 base images and eight white companions. K00 is absent from the inventory, source references and image digests. The 22 sidecars comprise 16 normal-control files, two noise diagnostics, one curl record, two thermal files and one smoke record.

The production run exposed one output-path issue in the merged processor. Its integrated check would leave unregistered diagnostics under `assets/processed/`, causing the separate verifier to reject them. The small change in `scripts/process_plates.py` routes QA for the canonical production directory to `qa/phase04/`. Scratch runs keep their local QA. All 160 files also matched the WO-011 dry run. The tracked placeholder was removed once the directory contained the bake. All 16 QA contact sheets are ignored by Git.

## Reproduction and timings

The host used Python 3.12.12 with every version pinned in [requirements-phase04.txt](../../scripts/requirements-phase04.txt), Blender 5.2.3 LTS with Cycles CPU, and the system Noto fonts. The system Python supplied NumPy and PyYAML to Blender. `BLENDER_DEPS` pointed to the isolated `cattrs==26.2.1` installation. The four extracted RGB48 frames 00259, 00614, 00750 and 00800 and the registered M01 clip were linked into their ignored paths from the existing main checkout. Their digests are recorded in the thermal and six-way JSON files.

Run at the repository root with those inputs available. Use an empty repeat directory. Bash `time` measured elapsed seconds including I/O. The two bakes overlapped and used separate temporary EXR directories. Neither used cached passes. The check against the production manifest ran after the integrated check finished.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 OPENCV_FOR_THREADS_NUM=2
export OPENCV_IO_ENABLE_OPENEXR=1
export BLENDER_DEPS=/tmp/wo005/blender-deps
python3 scripts/process_plates.py --all --out-dir assets/processed
python3 scripts/process_plates.py --all --out-dir /tmp/phase04_repeat
python3 scripts/test_phase04_pipeline.py --compare assets/processed /tmp/phase04_repeat -v
python3 scripts/verify_assets.py --complete --manifest assets/processed/MANIFEST.json --out-dir qa/phase04
python3 scripts/test_phase04_bakers.py -v
python3 scripts/test_phase04_pipeline.py -v
```

| Run | Elapsed (s) | Result |
|---|---:|---|
| Production | 185.158 | Exit 0 |
| Fresh repeat | 169.092 | Exit 0 |
| Comparison and pipeline tests | 0.373 | 160 identical files and 11 tests passed |
| Complete verification | 32.389 | Exit 0, zero failures |
| Baker tests | 10.262 | 14 passed including the live sample register, zero skips |
| Pipeline tests | 0.990 | 11 passed including deliberately inverted normals, backlight leakage and seam fixtures |

## Colour, mattes and materials

The processor decoded the original RGB16 samples once. It recovered eight mattes from the linear difference between the two backgrounds. For the remaining cutouts it used the black matte with Cycles coverage at mixed edges. Straight colour was recovered by dividing by alpha, then clamped. Acrylic dye balancing kept measured transmission. Edge correction preceded full push-pull colour dilation in the working rectangle. At 1.0× the separable Lanczos-3 filter is the identity. The processor multiplied RGB by alpha once in linear light and restored the native transparent margins. P06 retains its 2,160 × 3,840 portrait canvas. The other stacks are 3,840 × 2,160.

The material pass kept wet film and concrete in distinct nearest-sampled IDs. The water mask combines traced reference streaks and the registered R07 highlight. The following ranges were read from the delivered textures.

| Plate | Material | Pixels | Roughness range | Allowed |
|---|---|---:|---|---|
| P01 | Wet film (1) | 126,852 | 0.12807–0.15634 | 0.08–0.18 |
| P01 | Concrete (2) | 1,933,300 | 0.65246–0.78904 | 0.55–0.85 |
| P02 | Wet film (1) | 126,852 | 0.12807–0.15634 | 0.08–0.18 |
| P02 | Concrete (2) | 1,936,116 | 0.65246–0.78904 | 0.55–0.85 |

The legend uses a condensed italic engineering-style substitute. Stencil bridges are cut through the numeral outlines before projection. Both faces use the SIL Open Font License 1.1 per `/usr/share/doc/fonts-noto-core/copyright`. File digests were checked against the local installation.

| Use | Font | SHA-256 |
|---|---|---|
| 04 | `NotoSans-ExtraCondensedBold.ttf` | `9565311be5188ddc5f05f52d3a09f8bc6aa8b54bd950ad0c5158def3d4583952` |
| ПУСК | `NotoSans-CondensedMediumItalic.ttf` | `da9a31020cb3bb57bd168d5140b5a8ac7071834a38d2f2fe85950d190dee1d27` |

## Thermal fit and noise

[The thermal sidecar](../../assets/processed/thermal_lut.json) records source frames, clipping and the rendering temperature coordinate. Samples were rounded to 8-bit equivalents for clipping. A channel at or above 250 excluded the pixel. All 69,828 pixels in R01 clipped. R02, R04 and R05 contributed 659, 326 and 8,240 unclipped pixels respectively. R03 and R06 are fold references outside the fit. The fit uses BT.1886 gamma 2.4 on the original full-range samples.

The brightest accepted mid-plume pixel anchors the join at `u = 0.35`, `Y = 0.366256526`. The measured side uses cubic Hermite interpolation in log luminance and shape-preserving chromaticity interpolation. The hotter side uses relative blackbody exitance `Y = Y_join × (T / 2450)⁴`, blending toward the chromaticity of a 4,400 K Planck spectrum integrated against the CIE 1931 functions. Both sides agree in value at the join. With a step of 10⁻⁷ their one-sided log-luminance derivatives were -9.096209 and -9.096203. Multiply normalized PNG values by **5.032921994** to recover linear radiance. The EXR archive passed the independent PNG comparison.

The four seeded void-and-cluster channels had low-to-high radial FFT power ratios of 0.000144941, 0.000149345, 0.000149259, 0.000153479 in RGBA order. The low band spans bins 1–31 and the high band spans bins 85–127. All four stayed below 0.1. Maximum absolute off-diagonal correlation was 0.012105.

![Radially averaged power for the four blue-noise channels](../../assets/processed/bluenoise_power.svg)

## Gate evidence

- **G.1** — Manifest, product and sidecar coverage matched. Each product records source, tool and version, dimensions, bit depth, transfer, alpha, blend, role, phase, scale and digest.
- **G.2** — All 16 premultiplied albedos passed the one-LSB validity check. The largest violating component was zero pixels on each of `#000000`, `#555555`, `#FFFFFF` and `#FF8800`. The limit is fewer than four connected pixels, with display tolerance 2/255. Every axis and channel passed the wrap-gradient test across 96 flipbook cells, two curl maps and the blue-noise tile. The largest wrap step divided by the corresponding interior mean plus three standard deviations was 0.934616.
- **G.4** — Each of 16 maps passed 72 azimuths at elevations of 15°, 45° and 75° against 1,024 independent world-normal and eye-vector samples. The direct rear-light test measured a maximum interior rise of 0.00000% against the 10% limit. This CPU gate checks the offline maps. Runtime bounce and rim lighting still need renderer validation.
- **G.5** — All assets stayed at native scale. GPU upload, premultiply and precision readback remain renderer checks. The following file samples give Fable controls for those checks. Coordinates are zero-based from the upper left, and values are raw 16-bit codes.

| Texture | Pixel (x, y) | Codes |
|---|---|---|
| P08 albedo | (1406, 1292) | `[15459, 14449, 12728, 43690]` |
| P00 albedo | (1920, 600) | `[30136, 29748, 32396, 65535]` |
| Thermal LUT | (0, 0) | `[65535, 46733, 31237]` |
| Thermal LUT | (358, 0) | `[9958, 3646, 647]` |
| Thermal LUT | (1023, 0) | `[2178, 823, 287]` |

The production bake is ready for independent Phase 4 review. Lead sign-off remains pending.
