# Phase 10 comparison

Run from the repository root with the [Phase 4 dependencies](requirements-phase04.txt), FFmpeg, ffprobe, Little CMS 2 and DejaVu Sans. Use a fresh scratch directory per comparison. The default reference directory is `refs/frames/` with the Phase 1 zero-based RGB48 PNGs. Override it with `--refs PATH` in another worktree.

## Make the sheets

```sh
python3 scripts/phase10_compare.py --plan
python3 scripts/phase10_compare.py --offline /tmp/dumps --out-dir /tmp/comparison
```

`--plan` prints CSV with the exact tick filenames. The 11 WO-017 selections plus the R01 and R08 frames cover every registered sample. To render them with an existing build, set `APP` to its executable path and run the following from the repository root.

```sh
mkdir -p /tmp/dumps
python3 scripts/phase10_compare.py --plan > /tmp/plan.csv
tail -n +2 /tmp/plan.csv | while IFS=, read -r tick name rest
do
    "$APP" --offline --repo "$PWD" --assets "$PWD/assets/processed" \
        --tick "$tick" --out "/tmp/dumps/$name" --exr "/tmp/dumps/${name%.png}.exr" || exit 1
done
```

For the paired EXR check, give the EXR the same stem as the PNG, such as `tick_0000.exr`. For a recorded run, supply C00 in seconds from the first sidecar frame. The default offset is zero. The command below also runs the automated report.

```sh
python3 scripts/phase10_compare.py --capture run.mkv --c00-offset-s 1.275 \
    --observations observed.csv --full-report --out-dir /tmp/capture-comparison
```

The tool uses `run.mkv.frames.csv` or `--frames-csv PATH`. It verifies the decoded frame count, selects the closest original timestamp within one tick and breaks ties toward the earlier frame. Container timestamps never determine the selection. Each PNG places the reference on the left and the render on the right. The source index and sidecar time appear in the capture header.

## Read the result

- Each sheet pairs two 1280 × 720 views. The maximum regional ΔE00 badge uses the full-resolution output. A scene badge gives an informational comparison of mean colours at sheet resolution when no regions exist.
- S01 uses exact locked matches and the Phase 1 in-shot origin for intermediate frames. S03 uses the closest cross-check in that view. Labels identify the requested editorial selections. A selection can fall partway through an event.
- S04 has no locked timing tie. Its first selection defaults to C11. The second preserves the 50-frame separation within S04. Set `--s04-tick N` on both the plan and comparison to supply another alignment for f0750. No duration check uses this estimate. Alternate camera views need a composition review before accepting a regional match.
- Use SDR RGB or RGBA PNGs at 720p or 2160p. The tool converts 16-bit samples to 8-bit equivalents, composites straight alpha over black and displays both halves in sRGB. The offline vignette can change edge colours. The default candidate transfer is sRGB. Use `--transfer bt1886` for BT.1886 material.
- The report compares L01–L08 and R01–R09 with the Phase 1 mean-linear-colour ΔE2000 method. Each region must be ≤ 6. The two geometry polygons use unclipped pixels. The fully clipped R01 comparison covers displayed SDR only. It cannot measure HDR intensity or recover missing chromaticity.
- `--full-report` adds `comparison.md` with measurements, thresholds, hashes and G.9 findings. The tool reads same-stem EXRs when present using the runtime gate reader, checking finite linear RGB and matching dimensions. Run the [runtime checks](runtime_gates.md) separately for banding, HDR, fog, Qt pacing and A/V sync.
- The G.9 scan covers filenames and text under `src/`, `tools/` and `assets/processed/`. It flags reference paths, key art, video files, decoder dependencies and suspect shader expressions. The approved offline capture script invokes the FFmpeg CLI for validation. Binary payloads are excluded from text inspection. Human review still covers shader intent and raw plates.

## Supply independent timing observations

Use CSV with one row per cue, C00 through C17. For capture evidence use `cue,start_frame,end_frame` with zero-based indices into the original sidecar. For offline evidence use `cue,start_tick,end_tick` from an independent trace. The end is the first instant after the event. A zero-duration cue may have an empty end field. Keep simultaneous cues in separate rows. Deriving observations from the lock would conceal errors.

Onset errors use each cue’s `tol_ticks`. Measured duration targets recover the whole reference frame count from the quantised lock and require an interval inside one continuous shot. The inclusive limit is 40 ms in either direction. Authored durations use the timeline tolerance. Fractional times are compared before rounding for display.

Sheet generation alone exits zero on valid inputs. Full report mode also requires all observations, all regional comparisons, a clean automated scan and, for recordings, no sidecar interval above 12.5 ms. A missing observation produces a nonzero exit and a report marked MISSING. A malformed input stops the run. A successful comparison covers these checks only. Final acceptance still requires the [Phase 10 gates](../docs/QA_GATES.md).

Run `python3 scripts/test_phase10_compare.py -v` and `python3 scripts/test_audit_runtime_gates.py -v` to verify the tools.
