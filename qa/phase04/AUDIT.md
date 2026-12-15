# Phase 4 · Independent audit (WO-014)

**Auditor Fable · 2026-12-16 · branch `phase04/audit`**
**Audited commit:** `origin/phase04/processed-assets` @ `13e1888672ad109f1b1dfe94e06045d6e7b3d588` (base `95ea256`, Contract v1.9)

## Verdict

**PASS.** Every Phase 4 gate item passes on `13e1888`, with no auto-fail condition found. I sign
off as Auditor. Five observations for the lead are in §7; none blocks the phase.

What I ran myself: the ownership and inventory checks, `verify_assets.py --complete`, both test
suites, a full reproduction bake and its byte comparison, my own measurements of the material
ranges, premultiplication, blue-noise spectrum, LUT sources and font hashes, and the runtime's
GPU readback and idle match on the committed files.

What I did not re-implement: the halo test, the seam test and the G.4 light sweep. For those I
ran the owner's verifier (merged in WO-006 and WO-011) and looked at its contact sheets. My
premultiplication and blue-noise checks are independent code.

## 1. How this was run

An audit checkout of `13e1888` at `~/src/plesetsk-topol-m-p4`. Python 3 with the pinned
`scripts/requirements-phase04.txt` packages in a scratch virtual environment, Blender 5.2.3.
`refs/frames` and the motion-study clips are not in git, so I linked them in from the lead's
checkout (read only). Scratch output went to `~/.cache/plesetsk-topol-m/fable_p4_audit` and
`fable_p4_repro` instead of the `/tmp` paths in the work order, because `/tmp` is RAM on this
host. Nothing under `assets/`, `scripts/`, `docs/` or `qa/phase04/REPORT.md` was modified.

I did not set the owner's `BLENDER_DEPS`. Blender therefore logged one start-up traceback from
its extensions add-on (`No module named 'cattrs'`), then rendered all 16 passes normally. The
result is byte-identical all the same, so the bake does not depend on that variable.

## 2. G.1 · ownership and inventory

| Check | Result |
|---|---|
| Paths touched by `95ea256..13e1888` (one commit) | `assets/processed/` 161 files, `qa/phase04/` 2 files (`REPORT.md`, `VERIFY.md`), `scripts/process_plates.py`. Nothing else. **Pass** |
| `scripts/process_plates.py` change | 4 lines: QA output for the production directory goes to `qa/phase04/` instead of `assets/processed/`. No processing change. |
| Files in `assets/processed/` against the manifest | 160 tracked = 137 products + 22 sidecars + `MANIFEST.json`. 0 unmanifested, 0 missing. **Pass** |
| sha256 of all 137 products and 22 sidecars against the manifest | 0 mismatches. **Pass** |
| `qa/phase04/contact/` PNGs committed | 0. **Pass** |
| `K00_master_key_art` | 0 manifest entries, 0 file names, 0 source references. **Pass** |
| Evidence hashes quoted in `REPORT.md` | Manifest `6f99e438…1202`, `VERIFY.md` `fb510b9c…c535`, raw manifest `ba9a1019…538b`: all three match. |

`git grep K00` matches nine PNG files and `REPORT.md`. The PNG hits are the three bytes "K00"
occurring by chance in compressed data: none of the PNGs has a text or EXIF chunk. `REPORT.md`
mentions K00 only to say it is absent.

## 3. Verifier, tests and reproduction

| Command | Result |
|---|---|
| `scripts/verify_assets.py --complete --manifest assets/processed/MANIFEST.json --out-dir <scratch>` | Exit 0. 154 PASS lines, 0 FAIL, "PASS Phase 4 file audit, 0 failures". **Pass** |
| Halo components on `#000000`, `#555555`, `#FFFFFF`, `#FF8800` | `[0, 0, 0, 0]` px for all 16 albedos (limit < 4). 16 contact sheets written, each 7680×4320 with the four backgrounds. I viewed the `P09` sheet: no fringe. **Pass** |
| Tiling seams | Pass for `bluenoise_256`, `curl_flow`, `curl_height` and all 24 cells of each of the four six-way atlases. **Pass** |
| G.4 light sweep | 16 of 16 stacks: 72 azimuths × 3 elevations, rear rise 0.00000 %. **Pass** |
| Regenerated `VERIFY.md` against the committed one | Byte-identical. |
| `scripts/test_phase04_bakers.py -v` (with `refs/frames` linked) | 14 tests, 14 ok, 0 skipped. **Pass** |
| `scripts/test_phase04_pipeline.py -v` | 11 tests, 11 ok. **Pass** |
| `scripts/process_plates.py --all --out-dir <scratch>` | Exit 0, "PASS Phase 4 file audit, 0 failures". **Pass** |
| `scripts/test_phase04_pipeline.py --compare assets/processed <scratch> -v` | "PASS 160 byte-identical files including manifest and sidecars". My own sha256 comparison of the 160 committed files against the bake agrees: 0 differ, 0 missing. Manifest sha256 `6f99e438…1202`. **Pass** |

A second reproduction exists by accident. During WO-013, before WO-012 was delivered, I baked
a preview from `main` into another directory. Its `MANIFEST.json` has the same sha256,
`6f99e438…1202`, as the committed one.

## 4. Spot checks

All figures below are my own measurements on the committed files.

| Item | Measured | Verdict |
|---|---|---|
| Wet film, `matid == 1`, on P01 and P02 | 126,852 px each, roughness 0.12807 to 0.15634 (allowed 0.08 to 0.18) | **Pass** |
| Dry concrete, `matid == 2` | P01 1,933,300 px, P02 1,936,116 px, roughness 0.65246 to 0.78904 (allowed 0.55 to 0.85) | **Pass** |
| Mixed IDs | 0 pixels outside material 1 have roughness ≤ 0.18. Every `_matid` file holds whole ids in 0 to 11; the pads use 0, 1, 2, 3, 6, 8, 9, 10. | **Pass** |
| `P06` orientation | All 8 `P06_hull` maps are 2160×3840. The other 121 plate maps are 3840×2160. Every file's size equals its manifest entry. | **Pass** |
| `upscale_factor` | 1.0 on all 137 entries. `transfer` is `linear` on all. | **Pass** |
| Premultiplication | Largest (colour − alpha) over all 16 albedos: 0 LSB16. | **Pass** |
| Thermal LUT sources | `R01`: 69,828 of 69,828 px clipped, `used_for_fit: false`. Fitted from `R02` (659 px), `R04` (326), `R05` (8,240), 0 clipped. `R03` and `R06` are fold references, not fitted. `clip_code` 250. | **Pass** |
| `peak_linear` | 5.0329 | **Pass** (> 1.0) |
| LUT products | 1024×1 RGB16 PNG, JSON sidecar, `thermal_lut.exr` master, all hashed in the manifest. `bake_lut.py` has no literal colour ramp: the hot end is a Planck spectrum integrated against the CIE functions. | **Pass** |
| `bluenoise_256` | 256×256, 4 channels, each a permutation-flat histogram (256 values, mean 127.5). Low (bins 1 to 31) to high (85 to 127) FFT power ratio 0.000233, 0.000233, 0.000220, 0.000234. Largest cross-channel correlation 0.0121. | **Pass** (< 0.1) |
| Fonts | `NotoSans-ExtraCondensedBold.ttf` (`9565311b…3952`, "04", 3 entries) and `NotoSans-CondensedMediumItalic.ttf` (`da9a3102…1d27`, "ПУСК", 2 entries), licence `OFL-1.1`. Both hashes equal the files in `/usr/share/fonts/truetype/noto/`. | **Pass** |
| `ПУСК` legend | Viewed at 1:1 on `P08` albedo and the emissive mask: clean vector edges, mask registered to the legend. | **Pass** |
| `04` stencil | Viewed at 1:1 on the `P03` lid and the `P02` collar wall: bridged stencil numerals, sharp. They are small (about 90 px wide on the lid). | **Pass** |
| Owner's control samples | `P08` (1406,1292) `[15459 14449 12728 43690]`, `P00` (1920,600) `[30136 29748 32396 65535]`, LUT 0 / 358 / 1023: all five read back as stated. | **Pass** |

My blue-noise ratios are about 1.5 times the owner's (0.000145 to 0.000153). The band edges
are the same; I average power over the 2D annulus where the owner averages a radial profile.
Both are three orders of magnitude under the limit.

## 5. Runtime smoke check

The runtime is `main` @ `b680ff4` (source identical to `ebcdc21`), run against the committed
`assets/processed/` of `13e1888` with `--verify-assets`, which re-hashes every loaded file.

```
assets: 120 files from …/assets/processed in 1.70 s, 497 MB of textures
G.5(c) P03_lid_closed_albedo 1353x341 through RGBA32F: max error 0.0013 LSB16 over every texel (limit 0.5) PASS
G.5(a) edge texel (1769,1613) file=[3984 1637 1034 21845] gpu RGBA32F=[3984.00 1637.00 1034.00 21845.00] error 0.001 LSB16 (limit 1.0) PASS
G.5(c) P03_lid_closed_albedo 1353x341 through RGBA16F: max error 20.8330 LSB16 over every texel (limit 32.5) PASS
G.5(a) edge texel (1769,1613) file=[3984 1637 1034 21845] gpu RGBA16F=[3983.94 1636.98 1033.98 21839.67] error 5.333 LSB16 (limit 32.5) PASS
G.5(b) thermal LUT entry    0: file x peak=[5.03292 3.58898 2.39892] gpu=[5.03292 3.58898 2.39892] relative error 3.73e-08 (limit 1e-3) PASS
G.5(b) thermal LUT entry  341: file x peak=[0.88494 0.32524 0.05906] gpu=[0.88494 0.32524 0.05906] relative error 3.99e-08 (limit 1e-3) PASS
G.5(b) thermal LUT entry 1023: file x peak=[0.16726 0.06320 0.02204] gpu=[0.16726 0.06320 0.02204] relative error 5.29e-08 (limit 1e-3) PASS
G.5 upscale factors: 15 plates, largest 1.000 (P03_lid_closed_albedo), limit 2.0 PASS
OK G.5 self-check
idle match: P02 + P03 (closed), relighting off, against P01_pad_dormant over 4152153 pixels: mean dE2000 0.014 (limit 2), 99th percentile 0.031 (limit 5), worst 38.539 PASS
```

G.5 and the idle match pass on `13e1888`. The self-check and the idle match are my own tools
from WO-013, so this part is not independent of me; it is independent of the owner.

**Rig-constant parity (WO-013 D-3).** `scripts/render_raw_plates_blender.py` is unchanged
between `95ea256` and `13e1888`.

| Constant | Plate script | Runtime (`src/app/scene.h`) | |
|---|---|---|---|
| Console position | `at((0.5, 0.52), 8.8)` (line 411) | `kConsoleCanvasX 0.5`, `kConsoleCanvasY 0.52`, `kConsoleDepthM 8.8` | match |
| Console tilt, yaw | `radians(67)`, `radians(-9)` | `kConsoleTiltDeg 67`, `kConsoleYawDeg −9` | match |
| Guard pivot | `(0, 1.9, 0.48)` (line 480) | `kGuardPivotY 1.9`, `kGuardPivotZ 0.48` | match |
| Guard open angle | `116` for `P10` | `kGuardOpenDeg 116` | match |
| `P10` camera shift | `shift_y = 0.34` (line 479) | `kGuardOpenShiftY 0.34` | match |
| Hood top plate | `box((0, -1.16, 1.897), …)` (line 486) | `kGuardTopZ 1.897` | match |
| Lid hinge height | `height=0.19` (line 682) | `Lid::kHingeHeightM 0.19` | match |
| Lid top face height | no single constant: follows from the cover group's scale and disc offsets | `Lid::kTopHeightM 0.33` | derived; confirmed only through the idle match |
| Sabot plate scale | none: each `P07` plate is framed on its own | `kSabotStageScale 0.17` | derived; not confirmed by any check |

## 6. Phase 4 gate items

| Gate item | Verdict | Evidence |
|---|---|---|
| `process_plates.py` reproduces every processed file from a clean checkout, byte-identical | **Pass** | §3 |
| Resampled to the 4K canvas with Lanczos-3 in linear light; upscale factors recorded | **Pass** | Every plate is rendered at canvas size, so nothing is resampled: `upscale_factor` 1.0 on all entries (§4). |
| Full PBR stack for every hero plate and sprite, including `_matid` | **Pass** | 16 stacks × 8 maps = 128 products, plus the `P08` emissive mask (§2). |
| Wet and dry roughness in range, separate material IDs | **Pass** | §4 |
| Alpha pipeline §4.1, two-background mattes §4.4, premultiplication validity | **Pass** | 0 LSB16 violation (§4); 0 halo on four backgrounds (§3). I did not re-derive the eight two-background mattes; the reproduction bake rebuilds them from the raw pairs and matches byte for byte. |
| G.2: `verify_assets.py` exits 0, four-background contact sheets, `VERIFY.md` committed | **Pass** | §3 |
| Curl maps toroidal; six-way flipbooks delivered | **Pass** | §3; `sixway_RLT`, `sixway_BBF`, `sixway_density`, `sixway_emissive`, grid 4 × 6, 24 cells of 256 px. |
| `thermal_lut` PNG + JSON + EXR, built only from Phase 1 samples, clipping and extension documented, `peak_linear` > 1.0 | **Pass** | §4 |
| `bluenoise_256.png` void-and-cluster, 4 channels, suppressed low frequencies, plot in the report | **Pass** | §4; `bluenoise_power.svg` is a hashed sidecar and is shown in `REPORT.md`. |
| `ПУСК` and stencils from vector type at native 4K; fonts and licences in the manifest | **Pass** | §4 |
| G.4 for every normal map | **Pass** | 16 of 16 (§3) |
| G.5 (upscale factors, renderer readback) | **Pass** | §5 |
| G.9 for this phase | **Pass** | No K00, no reference-video path, no literal fire ramp (§2, §4). |
| Auto-fail conditions | **None found** | No halo or seam failure, no hardcoded fire ramp, text from Noto fonts, every sprite premultiplied and flagged. |

## 7. Observations for the lead

None of these blocks sign-off.

- **O-1 · Cooled smoke is brown.** The LUT's cold end is `[0.167 0.063 0.022]` after
  `peak_linear`. That follows from the samples it is fitted to, so it is correct as built. With
  all smoke colour taken from the LUT, the runtime's smoke is brown (WO-013 D-4).
- **O-2 · Two runtime rig values have no counterpart in the plate script.** The lid top height
  (0.33 m) is at least exercised by the idle match. The sabot plate scale (0.17) is checked by
  nothing. A `rig` block in the manifest would remove both.
- **O-3 · `P08_toggle_housing` includes the lever in its off position**, and
  `P11_switch_thrown` is drawn over it, so both levers show once the switch is thrown. Seen in
  the runtime, not a verifier failure.
- **O-4 · Texture memory.** Every sprite map is a full 3840×2160 canvas. The runtime crops them
  on load; the 137 products are 164 MB on disk and 497 MB once loaded.
- **O-5 · The `04` stencils are small**: about 90 px wide on the lid. They are sharp, but they
  carry little of the "native 4K typography" weight that the `ПУСК` legend does.

## 8. Sign-off

| Role | Name | Date | Commit |
|---|---|---|---|
| Auditor | Fable | 2026-12-16 | `13e1888` |
