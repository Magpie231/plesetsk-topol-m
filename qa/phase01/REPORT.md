# Phase 1 · Reference review

**Open · 2026-12-15 · Astra 6.3**
Branch `phase01/reference-lock`, based on `0cf431a4909458083f55e353eabd5b14add15afd`.
The v1.1 proposal covers the widget reset. The phase has no evidence lock, audit or lead sign-off.

## Gate results

| Check | Result | Evidence or open item |
|---|---|---|
| Local references and extraction | Pass | Both hashes and video stream facts below. The primary yielded 1,653 RGB48 PNGs. |
| Shot coverage | Pass | Seven camera views and one black frame. All 1,653 frames are assigned once. |
| Cue population | Open | C00 and C01 have proposed times. C16 has a relative animation and C17 has a boundary rule. Absolute timing is incomplete. |
| In-shot durations and overlapping views | Open | No physical event durations or multi-view agreement claimed. No timestamps were subtracted across cuts. |
| Angle and strip measurements | Open | No measured angle, overshoot, strip count, tracks or velocities supplied. |
| Sample register | Partial | Seven polygons verified. The exact 24 s targets and two component categories remain absent. |
| Scene space and camera | Partial | A05 and A09 only. No metric scale, camera calibration or other anchor coordinates supplied. |
| Overlay evidence | Partial | The sheet shows two proposed anchors and all seven registered polygons. |
| Locks and amendment | Open | Contract v1.1 proposes the UX change. All three YAML blocks remain at version 0 with `locked: false`. |
| G.1 | Pass for this change | Only the two proposed documents, scripts and this report. No asset additions or manifest changes. |
| G.9 | No findings | Only placeholders exist under `src/` and `assets/raw_plates/`. No shaders, decoder links or plates exist to review. |

## Local evidence

Run `sha256sum refs/aLLJIVimP7M.mkv refs/Sarmat-launch.webm qa/phase01/phase01_anchors_samples.png` at the repository root.

```text
44b71eaa8bf40210ad5386105b488af42129e54297c04b322e9a6ad265dc89b4  refs/aLLJIVimP7M.mkv
baa9584a4ac5ddfd22c40d3421f86b3e8b1203047bb5b5672119d6a4b1fba82a  refs/Sarmat-launch.webm
c94f7861cebccdb83561dea4cfa9d81714786ac7ddd2ff9e3381f16e3cbe1bb2  qa/phase01/phase01_anchors_samples.png
```

| Video stream 0 | width | height | r_frame_rate | nb_read_frames | color_space | color_range | color_transfer |
|---|---:|---:|---|---:|---|---|---|
| Primary MKV | 1280 | 720 | 25/1 | 1653 | bt709 | tv | bt709 |
| Secondary WebM | 1920 | 1080 | 50/1 | 5759 | bt709 | tv | bt709 |

The primary used formats `136+251` with video codec `avc1.64001F`. All 1,652 successive video PTS intervals were 0.040 s, from 0.000 through 66.080 s. Frame indices are zero-based. The secondary supplied no samples or timings.

### Fetch and inspect

The local run used yt-dlp 2026.12.12 and FFmpeg 9.1. A fresh remux may have a different hash. Preserve the original files when comparing against this record.

```sh
cd refs
yt-dlp -f 'bv*+ba/b' --merge-output-format mkv \
  -o 'aLLJIVimP7M.%(ext)s' 'https://www.youtube.com/watch?v=aLLJIVimP7M'
curl -fL -A 'plesetsk-topol-m-refs/1.0' -o Sarmat-launch.webm \
  'https://en.wikipedia.org/wiki/Special:FilePath/Sarmat-launch.webm'
sha256sum aLLJIVimP7M.mkv Sarmat-launch.webm
yt-dlp --print '%(format_id)s %(width)sx%(height)s@%(fps)s %(vcodec)s' \
  -f 'bv*+ba/b' 'https://www.youtube.com/watch?v=aLLJIVimP7M'
for media in aLLJIVimP7M.mkv Sarmat-launch.webm; do
  ffprobe -v error -select_streams v:0 -count_frames \
    -show_entries stream=width,height,r_frame_rate,nb_read_frames,color_space,color_range,color_transfer \
    -of default=nw=1 "$media"
done
ffprobe -v error -select_streams v:0 -show_entries frame=pts_time -of csv=p=0 aLLJIVimP7M.mkv \
  | awk -F, 'NF {if(n==0)start=$1; else if(sprintf("%.3f",$1-prev)!="0.040")diff++;prev=$1;n++} END {print n,start,prev,diff+0}'
mkdir -p frames
ffmpeg -i aLLJIVimP7M.mkv -fps_mode passthrough -start_number 0 \
  -vf 'scale=in_color_matrix=bt709:in_range=tv:out_range=pc,format=rgb48le' \
  frames/%05d.png
ffmpeg -i aLLJIVimP7M.mkv -vf "select='gt(scene,0.3)',showinfo" -f null - 2>&1 \
  | grep -oE '\bn: *[0-9]+|pts_time:[0-9.]+' | paste - -
cd ..
```

## Editorial boundaries

The canonical inclusive ranges are in TIMELINE_CUES §4. The first shot continues beyond 10 s. The 0.3 scene test found changes at 240, 257, 292, 293, 309, 544, 707, 856, 1563 and 1652. Visual comparison retained the same view through the first four brightness changes. The black tail at 1652 has its own entry so the preceding camera view ends at 1651.

A second pass used mean absolute RGB differences on 128×72 previews and a one-second overview. The large local change at 1193 revealed a cut missed by the threshold. Adjacent frames showed a change from an obscured elevated view to a ground-level wide view. Inspection ruled out cuts at 477 and 1019. The following reproduces the local peak search from the repository root.

```sh
python3 - <<'PY'
import subprocess, numpy as np
raw = subprocess.check_output("ffmpeg -v error -i refs/aLLJIVimP7M.mkv -vf scale=128:72 -fps_mode passthrough -pix_fmt rgb24 -f rawvideo -".split())
rgb = np.frombuffer(raw, np.uint8).reshape(-1, 72, 128, 3)
delta = np.abs(np.diff(rgb.astype('int16'), axis=0)).mean(axis=(1, 2, 3))
print([i+1 for i, x in enumerate(delta) if x > max(1, 4*np.median(delta[max(i-4, 0):i+5]))])
PY
```

## Colour review

Each polygon uses integer pixel centres and Pillow's filled polygon including its outline. FFmpeg reads each selected PNG as RGB48LE. Quantise each display-encoded channel with `(value16 + 128) // 257` before testing whether the maximum channel is at least 250. Count each affected pixel once. Percentages use six decimals. There is no linearisation before the clipping test.

| Region | Visual evidence | Clipped / covered | Clipped |
|---|---|---:|---:|
| R01 | White core, saturation check only | 69828 / 69828 | 100% |
| R02 | Orange mid-tone, same-shot option | 0 / 659 | 0% |
| R03 | Inner fold, same-shot option | 0 / 822 | 0% |
| R04 | Orange mid-tone at 30 s | 0 / 326 | 0% |
| R05 | Ochre outer cloud at 32 s | 0 / 8240 | 0% |
| R06 | Darker outer fold at 32 s | 0 / 7562 | 0% |
| R07 | Elongated highlight on right apron | 0 / 1635 | 0% |

Exclude all of R01 from hue and chroma fitting. The saturated region cannot establish an HDR peak. CONTRACT §3.2 requires blackbody extension above the unclipped data. R07 is a visual candidate. The image alone does not establish standing water.

At exactly 00:24.000 the image lacks the developed mid-plume and inner fold described in the brief. R02 and R03 come from 00:24.560 in the same view. They remain proposals and do not satisfy the exact-frame test. No secondary footage was substituted.

## Widget choices and review scope

- C00 defines the clock origin. C01 starts at the same tick and mirrors the specified 200 ms hover fade for a proposed duration of 0.2 × 120 = 24 ticks.
- C14 and C15 remain unscheduled. C16 is a designed visual reset after both fades finish. The proposed one-second duration gives 120 local ticks. Its smoothstep keys reverse the nominal endpoints from the brief. The duration and keys are artistic choices with no claim of observed motion. C17 is instantaneous at the end of C16.
- A05 reserves a proposed 384 × 216 px UI area at (3360, 1836) on the 3840 × 2160 canvas. Placement awaits the final housing artwork. A09 traces the upper tree canopy on frame zero. Divide image coordinates by (1280, 720) to obtain S, then multiply by (3840, 2160) for output pixels. This factor of three is a display resize only.
- The bootstrap has three lock flags across two documents. The validator checks all three. QA_GATES.md still names C16 in G.8 and Phases 1, 8 and 10. That lead-owned checklist is unchanged and needs alignment with C17 before sign-off.

## Verification from the repository root

Tested with Python 3.14.11, NumPy 2.4.6, Pillow 13.0.0, PyYAML 6.0.3 and DejaVu Sans. The renderer produced the same SHA-256 in two runs. The local images and media stay ignored.

```sh
python3 scripts/test_phase01.py -v
python3 scripts/render_phase01.py
python3 scripts/verify_phase01.py
git ls-files src assets
git grep -nEi 'refs/|assets/motion_studies/|K00|libav(codec|format)|Qt.*Multimedia|gstreamer|libvlc|libmpv' -- src
git check-ignore -v refs/aLLJIVimP7M.mkv refs/Sarmat-launch.webm refs/frames/00000.png qa/phase01/phase01_anchors_samples.png
git diff --check
git diff --name-only 0cf431a..HEAD
git status --short
```

Seven regression tests pass. The source search returned no matches (grep status 1). The Phase 1 validator exits 1. It passes frame inventory, range coverage, polygon measurements and evidence hashes. It rejects the open locks, incomplete anchors, missing camera and scale, incomplete cue ticks and missing sample categories. No owner sign-off is requested.
