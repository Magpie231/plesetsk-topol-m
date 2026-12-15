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
