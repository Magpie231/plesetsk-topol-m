# Phase 2B · Neon Motion Studies Report (`WO-004`)

**Owner:** Gemini (Neon) · **Date:** 2026-12-16 · **Branch:** `phase02/motion-studies` (from `09f7662`, CONTRACT v1.6)
**Auditor:** Astra 6.3 (combined Phase 2 audit with Lead's `phase02/audio-stems` `cb1831e`)

## Gate results (Phase 2B items)

| Check | Result | Evidence |
|---|---|---|
| Study M01 covers inner-fold vs. outer-billow pyro smoke | **Pass** | `assets/motion_studies/M01_smoke_folds.mp4` (`1920×1080 @ 60 fps`, `4.00 s` / `240` frames, `h264 yuv420p`), studying `00:24.560`, `00:30.000`, `00:32.000`. |
| Study M02 covers sabot strip tumbling & ballistic arcs | **Pass** | `assets/motion_studies/M02_sabot_tumbling.mp4` (`1920×1080 @ 60 fps`, `2.50 s` / `150` frames, `h264 yuv420p`), 5 curved black strips with quadratic flat-plate drag, 3-axis tumble, 180° shutter motion blur, and fireball rim light, studying `S03 f0600`–`f0624`. |
| `assets/motion_studies/MANIFEST.json` complete & tracked | **Pass** | Records `id`, `file`, `sha256`, resolution, `fps`, `duration_s`, `num_frames`, `codec`, reference timestamps, tool/model, seed, and CONTRACT §9.2 fields. |
| Isolated subjects (zero text, zero UI, no re-cut of `aLLJIVimP7M`) | **Pass** | Both clips are 100% synthetic physics simulations; visual frame strip inspection confirms zero text, zero UI, zero reference video frames. |
| Auto-fail: no video binaries committed to git | **Pass** | Both `.mp4` files confirmed gitignored by `.gitignore:11`; `git ls-files assets/motion_studies` lists only `.gitkeep` and `MANIFEST.json`. |
| G.1 ownership & manifests | **Pass** | Only `assets/motion_studies/MANIFEST.json` and `qa/phase02/REPORT.md` committed on this branch. |

## Local evidence & SHA-256 digests

Video binaries live locally at `assets/motion_studies/` and are excluded from git by `.gitignore`:

```text
cbb8ec755ee8a42704d090d84479b7f796f6a7d84f1b7c8c32c0cc60ba13b66a  assets/motion_studies/M01_smoke_folds.mp4
26fac5a4b7faf56a8b4a38d36e3a09680b00e7e3ce4cc5553fbf4252b7e2e436  assets/motion_studies/M02_sabot_tumbling.mp4
```

| ID | File | Resolution | FPS | Frames | Duration | Reference timestamps studied | Motion & lighting focus |
|---|---|---|---:|---:|---:|---|---|
| `M01` | `M01_smoke_folds.mp4` | 1920×1080 | 60 | 240 | 4.00 s | `00:24.560` (`S03 f0614`), `00:30.000` (`S04 f0750`), `00:32.000` (`S04 f0800`) | Toroidal curl advection, buoyant column roll, Beer-Lambert self-shadowing, incandescent orange inner folds vs. cold ochre-grey outer billows (`#000000` matte) |
| `M02` | `M02_sabot_tumbling.mp4` | 1920×1080 | 60 | 150 | 2.50 s | `00:24.000`–`00:24.960` (`S03 f0600`–`f0624`) | 5 staggered curved black strips (`[0, 5, 10, 14, 19]` ticks), `14.06 m/s` vertical + radial burst, `-9.81 m/s²` gravity, quadratic flat-plate drag, 3-axis tumble spin, 180° shutter blur, live amber fireball Fresnel rim light on overcast sky |

## Verification commands

```sh
sha256sum assets/motion_studies/*.mp4
for f in assets/motion_studies/*.mp4; do
  ffprobe -v error -select_streams v:0 -count_frames \
    -show_entries stream=codec_name,width,height,r_frame_rate,nb_read_frames,duration,pix_fmt \
    -of default=nw=1 "$f"
done
git check-ignore -v assets/motion_studies/M01_smoke_folds.mp4 assets/motion_studies/M02_sabot_tumbling.mp4
git ls-files assets/motion_studies
```

Ready for **Astra 6.3**'s Phase 2 audit alongside `phase02/audio-stems` (`cb1831e`).
