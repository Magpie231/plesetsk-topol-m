# Phase 4 preparation

Run from the repository root. The tested environment used Python 3.12. The audio audit also uses FFmpeg and ffprobe. Extract the Phase 1 reference frames as described in [refs/README.md](../refs/README.md) before baking the LUT. Only the real-frame unit test skips when its inputs are absent. The LUT baker requires them.

```sh
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install -r scripts/requirements-phase04.txt
python3 scripts/test_phase04_bakers.py -v
out=/tmp/phase04_dryrun
python3 scripts/bake_bluenoise.py --out-dir "$out"
python3 scripts/bake_curl.py --out-dir "$out"
python3 scripts/bake_lut.py --out-dir "$out"
python3 scripts/verify_assets.py --out-dir "$out"
```

Run the bakers sequentially in a dedicated directory. Each merges its own records into the shared manifest. The validator checks all files there, including sidecar digests. Its output is `VERIFY.md` and, for each sprite, `contact/<id>.png`. Without options it reads `assets/processed/MANIFEST.json` and writes to `qa/phase04/`. Use `--manifest` to select the input explicitly.

## Interpreting the measurements

- Blue noise uses four seeded rank permutations with periodic Gaussian density updates. The fourth channel is data. The SVG and JSON show radially averaged FFT power for each channel. The low-to-high power ratio compares radii 1–31 to 85–127 cycles per tile, with a maximum accepted ratio of 0.1.
- Curl flow uses centred differences on a periodic scalar potential. Decode XY as `2*RG-1` with positive Y downward. The separate erosion height uses R. The verifier checks every boundary step per channel and axis. Set `tileable` to true and specify `grid` as a two-element array of rows and columns for a tiled flipbook.
- Thermal colour uses the locked polygons and the Phase 1 eight-bit rounding convention, then applies gamma 2.4 to accepted RGB48 values. The brightest unclipped mid-plume pixel anchors the join. The next two knots use the two mid-plume means in decreasing luminance order. The final knot uses mean smoke colour. Relative hot-side luminance follows `Y_join * (T/T_join)^4`. The cubic on the measured side starts at the same log luminance with slope `4 T'/T`. Chromaticity interpolates toward a Planck spectrum integrated with CIE 1931 colour matching functions. The kelvin labels are rendering choices. Multiply the normalized PNG by `peak_linear` to recover the linear values archived in the half-float EXR.
- The contact sheet shows black and grey on top, white and orange below. Compositing uses linear premultiplied colour. The halo test compares display-encoded luminance against the nearest opaque interior and the backdrop. A sprite with partial alpha and no opaque interior fails because that comparison has no reference. Packed four-channel data maps must declare `data_channels` as 4, `blend` as `n/a` and `alpha` as `none`.

## Input audits

Run these when the corresponding manifest and binaries are present. Keep their reports separate from the processed-asset audit.

```sh
python3 scripts/verify_assets.py --audit-phase2 --manifest assets/audio/MANIFEST.json \
  --trial-sum qa/phase02/trial_sum.wav --out-dir /tmp/phase04_audio_audit
python3 scripts/verify_assets.py --audit-phase3 --manifest assets/raw_plates/MANIFEST.json \
  --out-dir /tmp/phase04_plate_audit
```

The audio audit checks the six files, transient indices and supplied mix against the manifest. It measures the final 50 ms of each stem and uses a DC tolerance of 0.001 full scale. Check mix placement, audible clicks and motion studies separately.

For isolated plates, the optional `subject_mask` names a single-channel binary PNG listed in the entry's `sidecars` digest map. With no mask, the verifier estimates the subject from the largest connected region that differs from the matte by more than one 8-bit code. It checks exact background values beyond the four-pixel margin. Companion alignment compares filled outlines in both directions with a one-pixel radius. Review attached shadows, disconnected details, the full sky boundary and the visual content independently. The file checks cannot establish scene lighting or GPU readback.

## WO-011 · Full offline dry run

Use the Python environment above with Blender 5.2.3 LTS and the raw plates from `71eadfa`. The system Python used by Blender needs NumPy and PyYAML. On the production host an isolated installation of `cattrs` also keeps the optional extension loader quiet. Supply the registered M01 file and the four Phase 1 LUT frames. Their locations can be overridden with `--study` and `--frames`.

```sh
set -eu
export OPENBLAS_NUM_THREADS=1
export BLENDER_DEPS="$(mktemp -d)"
uv pip install --python /usr/bin/python3 --target "$BLENDER_DEPS" cattrs==26.2.1
out=/tmp/phase04_dryrun
python3 scripts/process_plates.py --all --out-dir "$out"
python3 scripts/verify_assets.py --complete --out-dir "$out"
python3 scripts/test_phase04_bakers.py -v
python3 scripts/test_phase04_pipeline.py -v
```

`--all` runs the plate processor, blue noise, curl, thermal LUT, six-way bake and complete verification in order. Each output directory needs a single writer. The verifier writes `VERIFY.md` and the full-resolution sheets under `contact/` there. The Phase 4 prep branch contains scripts only. Keep the bake and all verification outputs outside the repository while Phase 3 is under review.

For a second independent render and byte comparison, use a new directory.

```sh
repeat=$(mktemp -d)
python3 scripts/process_plates.py --all --out-dir "$repeat"
python3 scripts/test_phase04_pipeline.py --compare "$out" "$repeat" -v
```

The comparison includes all 137 products, the manifest and the referenced sidecars. When using external frames for the existing baker tests, set `PHASE04_FRAMES` to the extracted frame directory. The verifier accepts `--raw-dir` if the source manifest is outside the default checkout.

### Working with cached passes

Without `--all`, the processor writes only the PBR stacks and the panel emissive map. It invokes Blender once and removes the temporary EXRs on exit. To iterate with the same geometry, export to a dedicated scratch directory and reuse it with `--aov-dir`. Refresh this cache after changes to the raw scene, composition, camera or exporter.

```sh
passes=$(mktemp -d)
PYTHONPATH="$BLENDER_DEPS" /usr/bin/blender --python-use-system-env \
  --background --factory-startup --python-exit-code 1 \
  -P scripts/export_plate_aovs.py -- --out-dir "$passes"
python3 scripts/process_plates.py --aov-dir "$passes" --out-dir "$out"
python3 scripts/bake_sixway.py --out-dir "$out"
```

The last command requires the curl maps in the same directory. Use `--study` for a different M01 path. The baker checks the clip against the Phase 2 digest.

### Texture contract

- All 16 colour plates decode sRGB once. Eight pairs use the measured white-minus-black difference. For the other cutouts, exact black defines the exterior and Cycles sample coverage resolves mixed edges. The tint pass keeps the measured acrylic transmission while balancing dye luminance between layers. The edge limiter preserves measured opacity and constrains straight colour before push-pull dilation. A separate verifier checks the quantized result against the original G.2 thresholds.
- The separable Lanczos-3 filter limits ringing to the local extrema. At native scale it is the identity. RGB and alpha remain separate until the final linear premultiplication. The P06 pair stays in portrait orientation. The sky uses a neutral, nonreceiving stack. K00 is excluded.
- Cycles exports separate 32-bit EXR parts for combined AO and coverage, position, normals and material index. At partially covered boundaries where the centre ray misses, the nearest valid position and categorical ID supply the missing sample. Decode height in metres as `metres_min + R * (metres_max - metres_min)` for normalized R. The apron is zero. The inventory portrait uses a local bottom origin for placement.
- Decode normal RGB as `2 * RGB - 1` with axes right, up and toward the viewer. Material IDs use nearest filtering. ID 1 is the hand-traced water mask including R07, clipped to concrete. ID 2 is concrete outside the film. The manifest records the roughness limits, metalness and F0 for each material. AO affects ambient light only.
- The panel uses `NotoSans-CondensedMediumItalic.ttf` as a GOST-style engineering substitute. The structure number is the art-directed stencil `04` made by cutting bridges in `NotoSans-ExtraCondensedBold.ttf`. Both are SIL OFL 1.1 from the host’s Noto package. The manifest records filenames and digests. Use `--fonts` to point to another installation of those files. The R16 panel emission map supplies the legend mask.
- The 24 smoke cells run left to right in four rows of six. Each cell is 256 × 256 with 32 depth samples. M01 provides time-varying area, centre, extent and a relative heat proxy. Curl and erosion drive a moving periodic density field. Six integrated transmission values illuminate the visible scattering layers. RLT stores right, left and top. BBF stores bottom, back and front. Density stores alpha. Emissive stores thermal-LUT age, with 0 hot and 1 cold. Use the source frame positions in `sixway.json` for playback, confine bilinear taps to the current cell and clamp the time coordinate. Spatial wrap is tested independently for every cell.

### Verification scope

`--complete` requires the whole product set. Individual baker audits remain available without this switch. The CPU G.4 test uses 1,024 world-normal and eye-vector probes per plate, reconstructs the tangent basis independently, and compares diffuse response at 5° azimuth intervals and elevations of 15°, 45° and 75°. A second pass measures direct light leakage from a unit rear light over the eroded receiver against an AO-weighted ambient baseline. The 10% limit applies to the mean luminance rise. Runtime bounce, rim shading and G.5 GPU upload/readback still require the renderer.
