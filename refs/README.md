# refs: reference footage

Reference media is **never committed**. `.gitignore` excludes `refs/*.mp4`, `*.webm`, `*.mkv`
and `refs/frames/`. Fetch it locally with the commands below. Reference video is used only for
measurement (timing, colour samples, motion), and is **never** shown in or loaded by the widget
(CONTRACT Ban List #6).

## Sources

| ID | URL | Verified 2026-12-15 | Role |
|---|---|---|---|
| `aLLJIVimP7M` | <https://www.youtube.com/watch?v=aLLJIVimP7M> | Title "Russia test Topol-M ICBM"; 66 s; best stream **1280×720 @ 25 fps**; uploaded 2019-10-10 by channel "Shell Crater" (a re-upload of Russian MoD multi-angle footage of the Plesetsk Topol-M launch) | **Primary**: all timing, colour and motion measurements |
| `sarmat` | <https://en.wikipedia.org/wiki/File:Sarmat-launch.webm> (file on Wikimedia Commons) | 302 → `upload.wikimedia.org/wikipedia/commons/1/1d/Sarmat-launch.webm`, `video/webm`, 181,875,743 bytes | Secondary: supplementary cold-launch, smoke and debris motion only. Never overrides the primary. |

Both are third-party works. They are kept locally for analysis and not redistributed. For the
Commons file's licence and attribution, see its file page before quoting any frame in a public
report.

## Fetch

Run from the repository root:

```sh
cd refs

# Primary: best video+audio, merged losslessly into MKV (expected 1280x720 @ 25 fps)
yt-dlp -f 'bv*+ba/b' --merge-output-format mkv \
  -o 'aLLJIVimP7M.%(ext)s' 'https://www.youtube.com/watch?v=aLLJIVimP7M'

# Secondary: Wikimedia Commons original
curl -fL -A 'plesetsk-topol-m-refs/1.0' -o Sarmat-launch.webm \
  'https://en.wikipedia.org/wiki/Special:FilePath/Sarmat-launch.webm'

# Record exactly what was analysed (paste into qa/phase01/REPORT.md)
sha256sum aLLJIVimP7M.mkv Sarmat-launch.webm
yt-dlp --print '%(format_id)s %(width)sx%(height)s@%(fps)s %(vcodec)s' \
  -f 'bv*+ba/b' 'https://www.youtube.com/watch?v=aLLJIVimP7M'
```

YouTube may re-encode or change the available streams over time. **The sha256 recorded in the
Phase 1 report defines "the reference".** If a later fetch hashes differently, re-verify the fps
and frame count before reusing any frame index.

## Inspect & extract (Phase 1)

```sh
# Container facts: fps, frame count, dimensions
ffprobe -v error -select_streams v:0 -count_frames \
  -show_entries stream=width,height,r_frame_rate,nb_read_frames,color_space,color_range,color_transfer \
  -of default=nw=1 aLLJIVimP7M.mkv

# Every frame as 16-bit RGB, BT.709 limited -> full range, 0-based index = TIMELINE_CUES frame index
mkdir -p frames
ffmpeg -i aLLJIVimP7M.mkv -fps_mode passthrough -start_number 0 \
  -vf 'scale=in_color_matrix=bt709:in_range=tv:out_range=pc,format=rgb48le' \
  frames/%05d.png

# Shot-cut candidates for the shot table (confirm each cut by eye).
# showinfo's n: counts selected frames only; source frame index = pts_time x 25.
ffmpeg -i aLLJIVimP7M.mkv -vf "select='gt(scene,0.3)',showinfo" -f null - 2>&1 \
  | grep -oE '\bn: *[0-9]+|pts_time:[0-9.]+' | paste - -
```

The extracted PNGs are still display-encoded. Linearisation (BT.1886 EOTF, γ 2.4) and the
clipped-pixel rule (any channel ≥ 250/255) belong to `scripts/bake_lut.py`, per CONTRACT §3.2.

## Timestamps called out by the brief

| `aLLJIVimP7M` time | Frame index @ 25 fps | Use |
|---|---|---|
| `00:24` | 600 | Inner-fold incandescence; sodium-orange mid-plume LUT band |
| `00:30` | 750 | Sodium-orange mid-plume LUT band |
| `00:32` | 800 | Cold ochre-grey outer billows; cooling-smoke LUT band |

Frame indices assume a constant 25 fps starting at frame 0 = 00:00.000. Phase 1 confirms them
against `ffprobe` and records the exact frames chosen in TIMELINE_CUES §5.
