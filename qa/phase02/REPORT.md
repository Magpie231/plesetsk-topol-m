# Phase 2 · Foley Stems & Motion Studies Report

**Phase 2A (Foley Stems):** Complete · 2026-12-16 · Owner: Project Lead (`Magpie231`) (`phase02/audio-stems` @ `1494024`, audited at `cb1831e`)
**Phase 2B (Neon Motion Studies):** Complete · 2026-12-16 · Owner: Gemini (Neon) (`phase02/motion-studies` @ `b07bdf7`, audited at `dfb6902`)
**Independent Audit:** Astra 6.3 (`qa/phase02/AUDIT.md`, `7695a56`) — **PASS**

---

## Phase 2A — Mastered PipeWire Foley Stems (`assets/audio/`)

### Gate results (Phase 2A items)

| Check | Result | Evidence |
|---|---|---|
| Stems `a01`–`a06` present at 48 kHz, 24-bit WAV | **Pass** | All 6 stereo `pcm_s24le` 48,000 Hz WAVs verified via `ffprobe` (`6.0 MB` total). |
| `MANIFEST.json` with `ffmpeg ebur128` loudness & true peak | **Pass** | Recorded in `assets/audio/MANIFEST.json` (all CONTRACT §9.2 fields + `ebur128` metrics). |
| Trial sum at locked Phase 1 cue offsets ≤ −1.0 dBTP | **Pass** | Integrated **−16.20 LUFS**, True Peak **−2.10 dBTP** (sample peak −2.16 dBFS), 1.10 dB below ceiling (480-sample / 10.0 ms pre-roll so `C00` onset lands at exact `t = 0`). |
| Transients marked (sample index) for `a01`, `a02`, `a04` (+ `a05`) | **Pass** | `a01`: sample `480` (10.0 ms), `a02`: `480` (10.0 ms), `a04`: `504` (10.5 ms), `a05`: `502` (10.458 ms). |
| Zero clicks, zero DC offset, tails < −60 dBFS before EOF | **Pass** | 3 ms cosine fade-in, max DC `< 1e-9` decoded PCM, last-50-ms peak −74.24 to −119.39 dBFS across all 6 stems. |
| G.1 ownership & manifests | **Pass** | Only Lead-owned `assets/audio/` and `qa/phase02/REPORT.md` touched. Zero unmanifested files. |

### Stem inventory & `ffmpeg ebur128` measurements

| ID | File | Cue(s) | Duration | Samples | Integrated | True Peak | Transient (sample) | Last 50 ms Peak |
|---|---|---|---:|---:|---:|---:|---:|---:|
| `a01` | `a01_guard_clack.wav` | Click 1 UI | 0.42 s | 20,160 | −28.50 LUFS | −7.60 dBTP | `480` (10.000 ms) | −119.39 dBFS |
| `a02` | `a02_detent_thud.wav` | `C00` (tick 0) | 0.50 s | 24,000 | −26.00 LUFS | −6.40 dBTP | `480` (10.000 ms) | −90.24 dBFS |
| `a03` | `a03_hatch_hydraulics.wav` | `C02` (tick 24), `C16` (tick 2362) | 8.20 s | 393,600 | −22.70 LUFS | −10.00 dBTP | — | −76.68 dBFS |
| `a04` | `a04_mortar_thump.wav` | `C06` (tick 1022) | 1.90 s | 91,200 | −24.80 LUFS | −4.50 dBTP | `504` (10.500 ms) | −93.61 dBFS |
| `a05` | `a05_motor_roar.wav` | `C09` (tick 1186) | 6.00 s | 288,000 | −11.80 LUFS | −4.80 dBTP | `502` (10.458 ms) | −80.26 dBFS |
| `a06` | `a06_sub_bass.wav` | `C10` (tick 1301) | 4.20 s | 201,600 | −21.60 LUFS | −8.20 dBTP | — | −74.24 dBFS |

### SHA-256 digests (Phase 2A)

```text
0af278a9294c4d687494b33f05fe53772eaf753d239eee620c704b1348f9e991  assets/audio/a01_guard_clack.wav
e1d79e20e623c7d725b381ed847c5e7b2befde88b68629f93add3916ce3097d3  assets/audio/a02_detent_thud.wav
bf977ba9596bbf5c2f14d12dc4ef85ffd4d3ec81debd2f0019a8ccd760935424  assets/audio/a03_hatch_hydraulics.wav
7686e4cbf2036b46574ab6a294564aa50629669a42f916b2d47f649e0a2d621f  assets/audio/a04_mortar_thump.wav
60ab54c6c5ba6a3d3ba128455c92802a530999ba04bbdbd50c677c620fbecf2b  assets/audio/a05_motor_roar.wav
ef55561e797cd4fe2896a583a069021fbb48e578ca0c99c5e73dd2bd01030c3e  assets/audio/a06_sub_bass.wav
693382ece7f42bc401e5efb19e8fb1ff5c9ff570d5c647d031058f0bd86641dc  qa/phase02/trial_sum.wav  (gitignored local capture)
```

### Trial sum verification (`qa/phase02/trial_sum.wav`)

Placed at exact locked Phase 1 cue ticks (`120 Hz`, 480-sample / 10.0 ms pre-roll so `C00` onset lands at exact `t = 0`, transient-aligned for `a02`/`a04`/`a05`, resolving WO-008 finding #1):
- `C00` (`tick 0`, `0.000 s`): `a02_detent_thud.wav` (sample 0 → onset at sample 480)
- `C02` (`tick 24`, `0.200 s`, `dur 940` = `7.833 s`): `a03_hatch_hydraulics.wav`
- `C06` (`tick 1022`, `8.517 s`): `a04_mortar_thump.wav`
- `C09` (`tick 1186`, `9.883 s`): `a05_motor_roar.wav`
- `C10` (`tick 1301`, `10.842 s`): `a06_sub_bass.wav`
- `C16` (`tick 2362`, `19.683 s`, `dur 180` = `1.500 s`, `-2 dB` smooth gated): `a03_hatch_hydraulics.wav`

Result (`ffmpeg -nostats -i qa/phase02/trial_sum.wav -filter_complex ebur128=peak=true -f null -`):
- **Integrated loudness:** `−16.20 LUFS`
- **True Peak:** **`−2.10 dBTP`** (passes `≤ −1.0 dBTP`)
- **Sample Peak:** `−2.16 dBFS`

### Reference-Sampled Remaster Addendum (v1.9 · 2026-12-16)

Per Lead/user direction for 1:1 acoustic realism, launch stems `a03`–`a06` were remastered offline directly from the raw, music-free 48 kHz stereo audio track of `refs/aLLJIVimP7M.mkv` (`sha256: 44b71eaa8bf4...`), while keeping UI switch foley `a01` and `a02` unchanged:

| ID | Source segment (`aLLJIVimP7M.mkv`) | Duration | Samples | Integrated | True Peak | Transient | Last 50 ms | SHA-256 |
|---|---|---:|---:|---:|---:|---:|---:|---|
| `a03` | `S01` `00:00.000–00:08.200` (hydraulics, hinge creak, lid-stop thud) | 8.20 s | 393,600 | −20.4 LUFS | −8.5 dBTP | — | −144.0 dBFS | `24cb1baab9ae914f990fce3b1bb26555dd4cdb206abcd0e564f58cae27050603` |
| `a04` | `S01` `00:09.095–00:10.160` (close-range cold-launch mortar thump) | 1.60 s | 76,800 | −15.5 LUFS | −5.0 dBTP | `480` (10.0 ms) | −144.0 dBFS | `0b95d09166658aa2f6c1e66cc738d8c173c7b4a4eec431e233f4c6c8b51405f6` |
| `a05` | `S06` `00:54.610–01:02.410` (ignition crack, shock-cell roar, climb fade) | 7.80 s | 374,400 | −11.9 LUFS | −5.5 dBTP | `480` (10.0 ms) | −144.0 dBFS | `1fdbeb062a2869b8c0bdf2d0a975c8624dea7ac72ca3a000ad1025ca37284d49` |
| `a06` | `S06` `00:54.680–00:58.880` (18–95 Hz blast band + envelope-tracked sub-octave) | 4.20 s | 201,600 | −22.5 LUFS | −8.2 dBTP | — | −144.0 dBFS | `f67dfa61629abcd222076274f5f1ab3440d7a2dca81291a0b0607743a9b4c9e6` |

- **Rebuilt cue-aligned trial sum (`qa/phase02/trial_sum.wav`, sha256 `564b1e98b5982d2bf186a84f08fceaeb7b0050617d737bbd6d3db118ed67f244`, locked `C02` keys `[0, 18, 900, 940]` per WO-015 audit):** Integrated **−13.6 LUFS**, True Peak **−2.90 dBTP** (sample peak −2.90 dBFS, PASS `≤ −1.0 dBTP`), 480-sample `C00` pre-roll intact.
- **Automated audit (`scripts/verify_assets.py --audit-phase2 --manifest assets/audio/MANIFEST.json --trial-sum qa/phase02/trial_sum.wav`):** **PASS, 0 failures** (all 6 stems 48 kHz 24-bit stereo, DC `< 3e-10`, tails `≤ −90.24 dBFS`).
- **Ban #6 compliance:** Offline mastering only; runtime `src/` still loads plain 24-bit WAVs from `assets/audio/` with zero `refs/` or video-decoder linkage.

---

## Phase 2B — Neon Motion Studies (`assets/motion_studies/`)

### Gate results (Phase 2B items)

| Check | Result | Evidence |
|---|---|---|
| Study M01 covers inner-fold vs. outer-billow pyro smoke | **Pass** | `assets/motion_studies/M01_smoke_folds.mp4` (`1920×1080 @ 60 fps`, `4.00 s` / `240` frames, `h264 yuv420p`), studying `00:24.560`, `00:30.000`, `00:32.000`. |
| Study M02 covers sabot strip tumbling & ballistic arcs | **Pass** | `assets/motion_studies/M02_sabot_tumbling.mp4` (`1920×1080 @ 60 fps`, `2.50 s` / `150` frames, `h264 yuv420p`), 5 curved black strips with quadratic flat-plate drag, 3-axis tumble, 180° shutter motion blur, and fireball rim light, studying `S03 f0600`–`f0624`. |
| `assets/motion_studies/MANIFEST.json` complete & tracked | **Pass** | Records `id`, `file`, `sha256`, resolution, `fps`, `duration_s`, `num_frames`, `codec`, reference timestamps, tool/model, seed, explicit `prompt: null` scripted-simulation provenance (resolving WO-008 finding #2), and CONTRACT §9.2 fields. |
| Isolated subjects (zero text, zero UI, no re-cut of `aLLJIVimP7M`) | **Pass** | Both clips are 100% synthetic physics simulations; visual frame strip inspection confirms zero text, zero UI, zero reference video frames. |
| Auto-fail: no video binaries committed to git | **Pass** | Both `.mp4` files confirmed gitignored by `.gitignore:11`; `git ls-files assets/motion_studies` lists only `.gitkeep` and `MANIFEST.json`. |
| G.1 ownership & manifests | **Pass** | Only `assets/motion_studies/MANIFEST.json` and `qa/phase02/REPORT.md` committed on `phase02/motion-studies`. |

### Local evidence & SHA-256 digests (Phase 2B)

```text
cbb8ec755ee8a42704d090d84479b7f796f6a7d84f1b7c8c32c0cc60ba13b66a  assets/motion_studies/M01_smoke_folds.mp4
26fac5a4b7faf56a8b4a38d36e3a09680b00e7e3ce4cc5553fbf4252b7e2e436  assets/motion_studies/M02_sabot_tumbling.mp4
```

| ID | File | Resolution | FPS | Frames | Duration | Reference timestamps studied | Motion & lighting focus |
|---|---|---|---:|---:|---:|---|---|
| `M01` | `M01_smoke_folds.mp4` | 1920×1080 | 60 | 240 | 4.00 s | `00:24.560` (`S03 f0614`), `00:30.000` (`S04 f0750`), `00:32.000` (`S04 f0800`) | Toroidal curl advection, buoyant column roll, Beer-Lambert self-shadowing, incandescent orange inner folds vs. cold ochre-grey outer billows (`#000000` matte) |
| `M02` | `M02_sabot_tumbling.mp4` | 1920×1080 | 60 | 150 | 2.50 s | `00:24.000`–`00:24.960` (`S03 f0600`–`f0624`) | 5 staggered curved black strips (`[0, 5, 10, 14, 19]` ticks), `14.06 m/s` vertical + radial burst, `-9.81 m/s²` gravity, quadratic flat-plate drag, 3-axis tumble spin, 180° shutter blur, live amber fireball Fresnel rim light on overcast sky |
