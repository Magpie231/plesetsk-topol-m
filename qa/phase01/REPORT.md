# Phase 1 · Reference review

**Open · 2026-12-16 · Astra 6.3**
Branch `phase01/reference-lock`, based on `0cf431a4909458083f55e353eabd5b14add15afd`.
The lead approved the v1.1 widget reset and the frame substitution recorded in v1.3. The v1.2 preview remains supplementary. Phase 1 is not ready for Fable’s measured audit. The evidence lock and phase sign-off remain open.

## Gate results

| Check | Result | Evidence or open item |
|---|---|---|
| Local references and extraction | Pass | Both hashes and video stream facts below. The primary yielded 1,653 RGB48 PNGs. |
| Shot coverage | Pass | Seven camera views and one black frame. All 1,653 frames are assigned once. |
| Cue population | Preview passes | All 18 cues have authored times, durations and tolerances. No measured timing claim. |
| In-shot durations and overlapping views | Open | No physical event durations or multi-view agreement claimed. No timestamps were subtracted across cuts. |
| Angle and strip measurements | Open | No measured angle, overshoot, strip count, tracks or velocities supplied. |
| Sample register | Partial | Seven polygons and eight additional look regions verified. R02 and R03 use the approved S03 frame 614. The lid and sabot categories remain absent. |
| Scene space and camera | Partial | All nine layout anchors are proposed in screen space. The physical camera and scale remain unset. |
| Overlay evidence | Partial | The reference sheet shows A05, A09 and seven polygons. The design sheet shows all nine anchors on a separate grid. |
| Locks and amendment | Open | Contract v1.3 records the two lead rulings. All three YAML blocks remain at version 0 with `locked: false`. |
| G.1 | Pass for this change | Only the two proposed documents, scripts and this report. No asset additions or manifest changes. |
| G.9 | No findings | Only placeholders exist under `src/` and `assets/raw_plates/`. No shaders, decoder links or plates exist to review. |

## Local evidence

Run `sha256sum refs/aLLJIVimP7M.mkv refs/Sarmat-launch.webm qa/phase01/phase01_anchors_samples.png qa/phase01/phase01_look.png` at the repository root.

```text
44b71eaa8bf40210ad5386105b488af42129e54297c04b322e9a6ad265dc89b4  refs/aLLJIVimP7M.mkv
baa9584a4ac5ddfd22c40d3421f86b3e8b1203047bb5b5672119d6a4b1fba82a  refs/Sarmat-launch.webm
1b48dced15b2bc799b2dd3c4454f8d84f282b7855304ee89ed6af5758f4d8827  qa/phase01/phase01_anchors_samples.png
9309adf2184c753effbc20721e64cd1945459a1987f33cf51571e57c6506bc81  qa/phase01/phase01_look.png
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
| R02 | Orange mid-tone, approved S03 frame 614 | 0 / 659 | 0% |
| R03 | Inner fold, approved S03 frame 614 | 0 / 822 | 0% |
| R04 | Orange mid-tone at 30 s | 0 / 326 | 0% |
| R05 | Ochre outer cloud at 32 s | 0 / 8240 | 0% |
| R06 | Darker outer fold at 32 s | 0 / 7562 | 0% |
| R07 | Elongated highlight on right apron | 0 / 1635 | 0% |

Exclude all of R01 from hue and chroma fitting. The saturated region cannot establish an HDR peak. CONTRACT §3.2 requires blackbody extension above the unclipped data. R07 is a visual candidate. The image alone does not establish standing water.

The lead approved S03 frame 614 (00:24.560) for R02 and R03 on 2026-12-16. Frame 600 (00:24.000) lacks the developed mid-plume and inner fold. The validator checks both sample IDs, uses, shot, frame and timestamp. Both original polygons are unchanged. The substitution affects these two colour references only.

## Visual match targets

The reference supplies the colour, canopy outline and contrast targets. The preview supplies the timing and design grid. Review them separately. The seven camera views cannot all be registered to one fixed canvas. Compare captures only with equivalent framing and lighting.

| Feature | Observation in the source | Direction for the composite |
|---|---|---|
| Sky | Upper to lower mean linear luminance falls from 0.53305 to 0.39202. | Keep the subtle cool cast and roughly 26% falloff toward the trees. |
| Autumn canopy | Mean luminance 0.05120, compared with 0.14704 on concrete. | Preserve the dark foliage silhouette against the lower sky. |
| Apron | The same patch changes from 0.15698 to 0.37445 in linear luminance. The median blue channel falls from 110 to 107 while red rises from 122 to 221. | Aim for a local 2.39× change in the SDR comparison. Avoid lifting all channels uniformly or applying this as a global exposure gain. |
| Smoke | In frame 800 the orange fold has 1.21× the mean luminance of the ochre outer smoke. | Keep detail in both areas. The saturated centre cannot set their colour. |

The sheet shows medians in display RGB. For relative luminance the checker linearises each channel with the contract's 2.4 exponent and averages linear Rec.709 Y within each region. Clipped reference pixels are omitted. The displayed values are grading targets only. The production light colour still comes from the LUT.

### Authored preview

The timeline runs for 1,800 ticks at 120 Hz. It uses a deliberate opening, a compact lighting accent and a longer fade to idle. The timings describe an edit for a desktop animation. There are no source frame associations or physical performance estimates.

| Cues | Design decision |
|---|---|
| C00–C01 | Start the clock on commit. Mirror the 200 ms hover interaction for a 24-tick fade. |
| C02–C03 | Begin the sound envelope when the UI disappears. Allow 24 ticks before a short 12-tick accent. |
| C04–C05 | Use 2.5 seconds of eased motion to the brief's nominal open pose, then a half-second hold. No extra bounce. |
| C06–C08 | Overlap the shadow and occlusion fades. Stagger five decorative sprites over 14 ticks so their silhouettes separate. Five is an art choice within the asset budget. |
| C09–C10 | Ramp the light and bloom together for 24 ticks. The veil has a short separate envelope to preserve the darker folds. |
| C11–C13 | Move from a bright centre to a softer column. Let the foreground sprite leave during the one-second transition. Keep the amber bounce for two more seconds. |
| C14–C15 | Begin a six-second smoke fade while the last of the light is visible. Let the shimmer outlast the smoke by half a second. |
| C16–C17 | Leave half a second of clear view. Reverse the opening endpoints over one second, then return to idle on the final tick. |

The proposed horizon sits at 54% of frame height with a centred principal point. The preview placements do not establish the measured position of any scene element. A05 fits the lower-right apron without requiring a framing change. No optics, physical scale or real component tracks were inferred. All placements except the traced canopy are artistic choices.

- A05 reserves a proposed 384 × 216 px UI area at (3360, 1836) on the 3840 × 2160 canvas. Placement awaits the final housing artwork. A09 traces the upper tree canopy on frame zero. Divide image coordinates by (1280, 720) to obtain S, then multiply by (3840, 2160) for output pixels. This factor of three is a display resize only.
- The bootstrap has three lock flags across two documents. The validator checks all three. QA_GATES.md still names C16 in G.8 and Phases 1, 8 and 10. The lead will update the checklist and sign-off blocks at merge.

## Verification from the repository root

| Command | Exit | Result on 2026-12-16 |
|---|---:|---|
| `python3 scripts/verify_phase01.py` | 1 | The measured lock, camera and scale, and full sample coverage remain open. Colour coverage passes. |
| `python3 scripts/test_phase01.py -v` | 0 | All 15 tests pass, including timestamp, polygon mask, display limits and idle boundary checks. |
| `python3 scripts/phase01_look.py` | 0 | Eight swatches and six unclipped polygons pass. R01 is fully clipped and excluded. |
| `python3 scripts/phase01_look.py --preview` | 0 | The optional authored preview checks 18 cue records, nine layout anchors and ten animation envelopes. |

Tested with Python 3.14.11, NumPy 2.4.6, Pillow 13.0.0, PyYAML 6.0.3, DejaVu Sans and Little CMS 2 for colour comparison. The renderer produced the same SHA-256 in two runs. The local images and media stay ignored.

```sh
python3 scripts/test_phase01.py -v
python3 scripts/render_phase01.py
python3 scripts/render_phase01_look.py
python3 scripts/phase01_look.py
python3 scripts/phase01_look.py --preview
for i in 0 240 614 750 800; do
  python3 scripts/phase01_look.py --frame "$i" --capture "$(printf 'refs/frames/%05d.png' "$i")" --transfer bt1886
done
python3 scripts/verify_phase01.py
git ls-files src assets
git grep -nEi 'refs/|assets/motion_studies/|K00|libav(codec|format)|Qt.*Multimedia|gstreamer|libvlc|libmpv' -- src
git check-ignore -v refs/aLLJIVimP7M.mkv refs/Sarmat-launch.webm refs/frames/00000.png qa/phase01/phase01_anchors_samples.png
git diff --check
git diff --name-only 0cf431a..HEAD
git status --short
```

Both sheets reproduce locally. All 14 source-against-itself controls returned ΔE00 0.000. As a negative control, `python3 scripts/phase01_look.py --frame 0 --capture refs/frames/00240.png --transfer bt1886` correctly failed all five matched boxes. The source search returned no matches (grep status 1).

For a real comparison supply a flattened SDR RGB PNG at 1280×720 or 3840×2160 and the reference composition with `--frame`. Select the capture transfer explicitly with `--transfer srgb` or `--transfer bt1886`. Each region compares mean linear colours in D65 Lab using CIEDE2000. The grader flags differences above 6. It reads the colour swatches and polygon masks directly, independently of the timeline. The optional `--preview` switch also checks the authored animation. Matching the mean can still hide texture loss. The check does not certify the rendered scene, HDR peak, motion, or the Phase 10 gate. No widget render was available for this review.

The evidence validator exits 1. Frame inventory, shot coverage, anchor geometry, cue structure, polygon checks and hashes pass. The three outstanding checks are the evidence lock, physical scale and camera, and required sample coverage. No owner sign-off is requested.
