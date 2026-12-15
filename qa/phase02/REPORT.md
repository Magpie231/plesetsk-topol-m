# Phase 2 · Foley Stems & Motion Studies Report

**Phase 2A (Foley Stems): Complete · 2026-12-16 · Owner: Project Lead (`Magpie231`)**
**Phase 2B (Neon Motion Studies): Pending (`WO-004`)**
Branch `phase02/audio-stems`, based on `92bc551` (CONTRACT v1.6).

---

## Phase 2A — Mastered PipeWire Foley Stems (`assets/audio/`)

### Gate results (Phase 2A items)

| Check | Result | Evidence |
|---|---|---|
| Stems `a01`–`a06` present at 48 kHz, 24-bit WAV | **Pass** | All 6 stereo `pcm_s24le` 48,000 Hz WAVs verified via `ffprobe` (`6.0 MB` total). |
| `MANIFEST.json` with `ffmpeg ebur128` loudness & true peak | **Pass** | Recorded in `assets/audio/MANIFEST.json` (all CONTRACT §9.2 fields + `ebur128` metrics). |
| Trial sum at locked Phase 1 cue offsets ≤ −1.0 dBTP | **Pass** | Integrated **−16.20 LUFS**, True Peak **−2.10 dBTP** (sample peak −2.16 dBFS), 1.10 dB below ceiling (480-sample / 10.0 ms pre-roll so `C00` onset lands at exact `t = 0`). |
| Transients marked (sample index) for `a01`, `a02`, `a04` (+ `a05`) | **Pass** | `a01`: sample `480` (10.0 ms), `a02`: `480` (10.0 ms), `a04`: `504` (10.5 ms), `a05`: `502` (10.458 ms). |
| Zero clicks, zero DC offset, tails < −60 dBFS before EOF | **Pass** | 3 ms cosine fade-in, max DC `3.44e-18`, last-50-ms peak −74.2 to −119.3 dBFS across all 6 stems. |
| G.1 ownership & manifests | **Pass** | Only Lead-owned `assets/audio/` and `qa/phase02/REPORT.md` touched. Zero unmanifested files. |

### Stem inventory & `ffmpeg ebur128` measurements

| ID | File | Cue(s) | Duration | Samples | Integrated | True Peak | Transient (sample) | Last 50 ms Peak | Max DC |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| `a01` | `a01_guard_clack.wav` | Click 1 UI | 0.42 s | 20,160 | −28.50 LUFS | −7.60 dBTP | `480` (10.000 ms) | −119.3 dBFS | 3.57e-19 |
| `a02` | `a02_detent_thud.wav` | `C00` (tick 0) | 0.50 s | 24,000 | −26.00 LUFS | −6.40 dBTP | `480` (10.000 ms) | −90.2 dBFS | 8.08e-19 |
| `a03` | `a03_hatch_hydraulics.wav` | `C02` (tick 24), `C16` (tick 2362) | 8.20 s | 393,600 | −22.70 LUFS | −10.00 dBTP | — | −76.7 dBFS | 7.44e-19 |
| `a04` | `a04_mortar_thump.wav` | `C06` (tick 1022) | 1.90 s | 91,200 | −24.80 LUFS | −4.50 dBTP | `504` (10.500 ms) | −93.6 dBFS | 1.48e-18 |
| `a05` | `a05_motor_roar.wav` | `C09` (tick 1186) | 6.00 s | 288,000 | −11.80 LUFS | −4.80 dBTP | `502` (10.458 ms) | −80.3 dBFS | 3.44e-18 |
| `a06` | `a06_sub_bass.wav` | `C10` (tick 1301) | 4.20 s | 201,600 | −21.60 LUFS | −8.20 dBTP | — | −74.2 dBFS | 2.53e-18 |

### SHA-256 digests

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

Placed at exact locked Phase 1 cue ticks (`120 Hz`, 480-sample / 10.0 ms pre-roll so `C00` onset sits at exact `t = 0`, transient-aligned for `a02`/`a04`/`a05`, resolving WO-008 finding #1):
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

### Verification commands

```sh
sha256sum assets/audio/*.wav qa/phase02/trial_sum.wav
for f in assets/audio/*.wav; do
  ffprobe -v error -select_streams a:0 \
    -show_entries stream=codec_name,sample_rate,channels,bits_per_sample,duration \
    -of default=nw=1 "$f"
  ffmpeg -nostats -i "$f" -filter_complex ebur128=peak=true -f null - 2>&1 | tail -n 12
done
git check-ignore -v qa/phase02/trial_sum.wav
```

---

## Phase 2B — Neon Motion Studies (`assets/motion_studies/`)

*Pending `WO-004` (`phase02/motion-studies`). Once appended, Astra 6.3 performs the full Phase 2 audit (`qa/phase02/AUDIT.md`).*
