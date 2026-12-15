# Phase 2 independent audit · WO-008

**2026-12-16 · Astra 6.3 · Base `0a4ba9a` · Contract v1.6**

**Phase 2 QA gates PASS** using the independent cue-aligned trial permitted by WO-008. The submitted trial has a timing error at C00. Both trial renders meet the peak limit. WO-004 also has an open provenance exception. The Lead should address the findings below before closing the owner handoffs.

| Owner submission | Pinned commit |
|---|---|
| WO-003 · Phase 2A · `phase02/audio-stems` | `cb1831e0fe3c164eb50641b0fd80dd84538d0092` |
| WO-004 · Phase 2B · `phase02/motion-studies` | `dfb69026e9573ce5a965dc8bb5156b5d31aec708` |

## Gate decisions

| QA_GATES.md item | Verdict | Independent evidence |
|---|---|---|
| Six stems and format | PASS | Six stereo 48,000 Hz PCM s24le WAV files. Each SHA-256 matches the pinned manifest. |
| Loudness records and cue-aligned sum | PASS | All six EBU R128 readings match at 0.1 dB precision. The reconstructed sum peaks at −2.1 dBTP, 1.1 dB below the ceiling. |
| Transient indices | PASS | The measured first crossings agree exactly with a01, a02 and a04. |
| Boundary clicks, DC and tails | PASS | All 12 stereo boundaries are exactly zero. The greatest absolute channel mean is below 0.003 of one 24-bit code. The loudest final 50 ms peaks at −74.24 dBFS. |
| Motion coverage, hashes and reference timestamps | PASS | Both digests and all six reference time entries checked. M01 shows contrasting folds and billows. M02 shows five separately tumbling shapes. |
| Isolation, fps and duration | PASS | Both studies decode at 60 fps. No text, UI or evidence of a source-footage re-cut in the inspected frames. |
| G.1 ownership and inventory | PASS | One unique commit per owner, zero out-of-scope paths, zero unmanifested assets, zero committed study binaries. |
| Phase 2 auto-fails | PASS | No wrong-rate stem, tracked study video or observed re-cut. |

## Findings for the owners

1. **Submitted C00 alignment FAIL.** The first 9,600 stereo sample frames of the local trial match the first 9,600 of a02 exactly. The file begins at sample 0 and its marked onset lands at sample 480. The remaining timeline is anchored to sample 0, as verified by the later overlaps. This puts the onset 10 ms late, 80 samples beyond the ±1 tick allowance in TIMELINE_CUES §3. The owner report describes a02 as transient-aligned. Lead should correct that claim and refresh the trial and its digest using pre-roll. The stem itself and its marker pass.
2. **WO-004 deliverable 3 incomplete.** Both study entries supply a versioned simulator, source timestamps and seed. Neither has the requested prompt. Neon should record the prompt if used, or explicitly document that no prompt applied to a scripted simulation. CONTRACT §9.2 requires prompts for raw plates, and the Phase 2 checklist requires study hashes and timestamps. This is a separate dispatch requirement.
3. **Integration conflict.** `git merge-tree --write-tree cb1831e dfb6902` reports an add/add conflict in `qa/phase02/REPORT.md`. At integration preserve both owners' results and replace the stale pending-studies note. This audit changed neither report.

## Audio measurements

FFmpeg 9.1 measured integrated loudness and true peak. The last column gives the largest absolute channel mean in full-scale units, measured after decoding the delivered PCM. Small quantization residuals explain the difference from the owner's pre-encode DC figures.

| ID | Stereo frames | LUFS | dBTP | Last 50 ms peak dBFS | Max abs DC |
|---|---:|---:|---:|---:|---:|
| a01 | 20,160 | −28.5 | −7.6 | −119.39 | 2.54e−10 |
| a02 | 24,000 | −26.0 | −6.4 | −90.24 | 2.14e−10 |
| a03 | 393,600 | −22.7 | −10.0 | −76.68 | 3.82e−11 |
| a04 | 91,200 | −24.8 | −4.5 | −93.61 | 2.35e−10 |
| a05 | 288,000 | −11.8 | −4.8 | −80.26 | 8.40e−11 |
| a06 | 201,600 | −21.6 | −8.2 | −74.24 | 8.28e−11 |

The largest step immediately inside either endpoint was six 24-bit codes. All stems join digital silence without a sample discontinuity. This is an objective boundary-click check. Transients were independently located at the first stereo absolute sample reaching 10% of that stem's peak. The 1 ms RMS windows immediately before and after each marker confirm the onset.

| ID | Manifest sample | Measured sample | Before → after, dBFS |
|---|---:|---:|---:|
| a01 | 480 | 480 | −64.69 → −17.23 |
| a02 | 480 | 480 | −39.55 → −13.38 |
| a04 | 504 | 504 | −36.35 → −18.80 |
| a05 supplementary | 502 | 502 | −34.61 → −16.72 |

### Trial comparison

| Input | Stereo frames | LUFS | dBTP | SHA-256 |
|---|---:|---:|---:|---|
| Local `qa/phase02/trial_sum.wav` | 1,064,800 | −16.3 | −2.1 | `755acc88a5e2d026ff147bbb7e7f582ae35e1584d464737f03c607d33b4830bc` |
| Temporary `independent.wav` | 1,065,280 | −16.2 | −2.1 | `2d6dd38f45cfc2f20e499e3a2de83335d6532e5e3c2c298439b8b34fa395c6c6` |

The independent render preserves the 480-sample lead-in, with widget time zero at output frame 480. Each placement uses the canonical tick and subtracts the stem's marked transient. I used 50 ms sine-squared edge fades for the two duration-limited cues and the reported −2 dB gain on C16. The fade length is an audit choice. The interactive a01 occurs before the deterministic trial. After compensating for pre-roll, the two mixes agree within one 24-bit code throughout sample frames 408,296–761,897, including all three overlapping stems there. Independently shifting just a02 in the owner's render also produced −2.1 dBTP.

## Motion studies

| ID | ffprobe output | Reference timestamps listed | SHA-256 matches manifest |
|---|---|---|---|
| M01 | H.264 yuv420p, 1920×1080, 60/1, 240 frames, 4.000 s | 00:24.560, 00:30.000, 00:32.000 | `cbb8ec755ee8a42704d090d84479b7f796f6a7d84f1b7c8c32c0cc60ba13b66a` |
| M02 | H.264 yuv420p, 1920×1080, 60/1, 150 frames, 2.500 s | 00:24.000, 00:24.560, 00:24.960 | `26fac5a4b7faf56a8b4a38d36e3a09680b00e7e3ce4cc5553fbf4252b7e2e436` |

Both files decode as 8-bit video with nominal and average rates of 60/1. Both declare sRGB in the manifest. The streams have no explicit transfer tag, so the declaration cannot be independently confirmed from the container.

- **M01** · Inspected every 21st frame from 0 through 231 plus 239. Against black, a bright lower core expands into orange folds. By frames 84–147, darker ochre outer billows roll across the hotter interior. The silhouette and internal occlusions keep changing through the last sample.
- **M02** · Inspected every 13th frame from 0 through 143 plus 149. Five separate curved silhouettes are visible at frames 65 and 104. Their apparent widths and orientations change as they spread, rise and fall against a plain grey gradient.
- Across the 26 samples there are no visible captions, interface elements, source scenery or editorial cuts. These are visual sampling findings. Frame counts come from decoding both full clips.

## Reproduction and ownership

Run from the audit checkout with the Phase 4 Python dependencies and FFmpeg. Set `local` to the original checkout containing the ignored files. The temporary index reads the study commit without switching the shared checkout.

```sh
set -eu
export local=../plesetsk-topol-m
tmp=$(mktemp -d)
export tmp
git archive cb1831e assets/audio | tar -xf - -C "$tmp"
git archive dfb6902 assets/motion_studies | tar -xf - -C "$tmp"
git log --name-status --oneline 0a4ba9a..cb1831e
git log --name-status --oneline 0a4ba9a..dfb6902
GIT_INDEX_FILE="$tmp/index" git read-tree dfb6902
GIT_INDEX_FILE="$tmp/index" git ls-files assets/motion_studies
git check-ignore -v assets/motion_studies/M01_smoke_folds.mp4 assets/motion_studies/M02_sabot_tumbling.mp4 qa/phase02/trial_sum.wav
sha256sum "$tmp"/assets/audio/*.wav "$local"/qa/phase02/trial_sum.wav "$local"/assets/motion_studies/*.mp4
python3 scripts/verify_assets.py --audit-phase2 --manifest "$tmp/assets/audio/MANIFEST.json" \
  --trial-sum "$local/qa/phase02/trial_sum.wav" --out-dir "$tmp/audio-check"
for f in "$local"/assets/motion_studies/*.mp4
do
  ffprobe -v error -count_frames -show_entries stream=codec_name,width,height,r_frame_rate,avg_frame_rate,nb_read_frames,duration,pix_fmt,color_transfer,bits_per_raw_sample -of compact "$f"
  case "$f" in
    *M01*) step=21; end=239;;
    *M02*) step=13; end=149;;
  esac
  ffmpeg -v error -i "$f" -vf "select='not(mod(n,$step))+eq(n,$end)',scale=448:252,tile=4x4:nb_frames=13:padding=2:color=gray" -frames:v 1 "$tmp/$(basename "$f" | cut -c1-3).jpg"
done
```

The audio branch adds six WAVs, their manifest and the owner report. The study branch adds its manifest and the owner report. The study index listed only `assets/motion_studies/.gitkeep` and `assets/motion_studies/MANIFEST.json`. Ignore rules at lines 11 and 23 cover the MP4s and trial WAV respectively. The merged validator exited 0 with `PASS Phase 2 file audit, 0 failures`. The independent PCM check below tests placement separately.

```sh
PYTHONPATH=scripts python3 - <<'PY'
import json, os, subprocess
from pathlib import Path
import numpy as np
from verify_phase01 import block

d, local = Path(os.environ["tmp"]), Path(os.environ["local"])
doc = json.loads((d/"assets/audio/MANIFEST.json").read_text())
trial = doc["trial_sum"]
c = block("cues")
assert c["locked"] and c["clock"]["tick_hz"] == 120
rows = {r["id"]: r for r in c["cues"]}
def pcm(path):
    b = subprocess.check_output(["ffmpeg","-v","error","-i",str(path),"-f","f64le","-"])
    return np.frombuffer(b, "<f8").reshape(-1, 2)
mix = pcm(local/trial["local_file"])
stems = {}
for e in doc["assets"]:
    x = pcm(d/"assets/audio"/e["file"])
    stems[e["id"]] = x, e
    a = abs(x).max(axis=1)
    assert a[0] == a[-1] == 0
    if "transient_sample" in e:
        assert np.flatnonzero(a >= .1*a.max())[0] == e["transient_sample"]
    print(e["id"], abs(x.mean(0)).max(), 20*np.log10(a[-2400:].max()),
          abs(np.diff(x, axis=0)[[0,-1]]).max()*2**23)
pre = stems["a02"][1]["transient_sample"]
assert np.array_equal(mix[:9600], stems["a02"][0][:9600])
out = np.zeros((len(mix)+pre, 2))
for key,v in trial["cues_used"].items():
    row = rows[key]
    x,e = stems[v["stem"]]
    assert row["audio"] == Path(e["file"]).stem and v["tick"] == row["tick"]
    i = pre + 400*row["tick"] - e.get("transient_sample", 0)
    if "dur_ticks" in v:
        assert row["dur_ticks"] == v["dur_ticks"]
        x = x[:400*row["dur_ticks"]].copy()
        w = np.sin(np.linspace(0,np.pi/2,2400))**2
        x[:2400] *= w[:,None]
        x[-2400:] *= w[::-1,None]
        if key == "C16":
            x *= 10**(-2/20)
    out[i:i+len(x)] += x
sub = (out[pre:]-mix)[408296:761898]
print("overlap residual in LSB", abs(sub).max()*2**23)
subprocess.run(["ffmpeg","-v","error","-f","f64le","-ar","48000","-ac","2","-i","-",
                "-c:a","pcm_s24le",str(d/"independent.wav")], input=out.astype("<f8").tobytes(), check=True)
PY
sha256sum "$tmp/independent.wav"
for f in "$tmp"/assets/audio/*.wav "$local/qa/phase02/trial_sum.wav" "$tmp/independent.wav"
do
  ffprobe -v error -show_entries stream=codec_name,sample_rate,channels,bits_per_sample,duration_ts -of compact "$f"
  ffmpeg -hide_banner -nostats -i "$f" -af ebur128=peak=true -f null - 2>&1 | sed -n '/Summary:/,$p' | grep -E 'I:|Peak:'
done
```

**Auditor sign-off · Astra 6.3 · 2026-12-16.** Phase 2 technical gates pass for `cb1831e` and `dfb6902` using the independently aligned trial. The submitted C00 placement and WO-004 prompt omission remain owner findings. Final acceptance belongs to the Lead.

---

## WO-015 · Phase 2A remaster delta · 16 December 2026

**Auditor sign-off — Astra 6.3, commit `82298937873804e34395416bbeb0ff325598a669`.** The six stem files, marker placements and summed peak pass the Phase 2 audio limits. **The recorded trial differs from the locked C02 envelope.** The Lead should regenerate the trial from the locked curve and refresh its manifest digest and loudness. Phase 2B is unchanged.

The audit ran at `b680ff4` with identical audio files to `8229893`. All six SHA-256 digests matched. FFprobe confirmed stereo, 48 kHz, 24-bit `pcm_s24le` throughout. FFmpeg 9.1 measured the following values with `ebur128=peak=true`. Digital silence means all 2,400 final stereo frames were zero. The maximum absolute channel mean was 2.55 × 10⁻¹⁰ full scale or less. All stems start and end at digital zero.

| Stem | Frames | LUFS | dBTP | Last 50 ms peak, dBFS | Marker / first 10% crossing |
|---|---:|---:|---:|---|---|
| a01 | 20,160 | −28.5 | −7.6 | −119.39 | 480 / 480 |
| a02 | 24,000 | −26.0 | −6.4 | −90.24 | 480 / 480 |
| a03 | 393,600 | −20.4 | −8.5 | Digital silence | Unmarked |
| a04 | 76,800 | −15.5 | −5.0 | Digital silence | 480 / 284 |
| a05 | 374,400 | −11.9 | −5.5 | Digital silence | 480 / 227 |
| a06 | 201,600 | −22.5 | −8.2 | Digital silence | Unmarked |

The four declared markers are exactly 480 samples. The earlier audit’s first-stereo-peak crossing rule places a04 and a05 respectively 196 and 253 samples earlier, both within 400 samples. Sample 480 is a scheduling marker on those two waveforms. Exact equality to the earlier threshold definition is unconfirmed.

The a01 and a02 files were unchanged. The reference digest was `44b71eaa8bf40210ad5386105b488af42129e54297c04b322e9a6ad265dc89b4`. Mono waveform correlations after aligning the declared source windows were 0.9413, 0.9575, 0.9910 and 0.7600 for a03–a06 respectively, with 18–95 Hz filtering for the last comparison. The changed paths are confined to the Lead’s audio, owner report and gate records. The Ban 6 source and build scan found no reference-media paths or video decoder linkage in `src/`. Runtime playback loads offline WAVs.

### Independent trial evidence

Both renders used 1,017,280 stereo frames, 480 frames of pre-roll, the six locked placements and C16 at −2 dB with 50 ms sine-squared edges. The interactive a01 precedes the trial. The locked C02 gain keys are at local ticks 0, 18, 900 and 940. Moving the inner keys to 36 and 860 reproduced the submitted file byte for byte. Only those keys differed between the reconstructions.

| Reconstruction | LUFS | dBTP | SHA-256 |
|---|---:|---:|---|
| Locked timeline | −13.6 | −2.9 | `564b1e98b5982d2bf186a84f08fceaeb7b0050617d737bbd6d3db118ed67f244` |
| Submitted envelope | −13.7 | −2.9 | `98dc8a9475a1270db6562cd212828e228a1a08b9625573e10708a392b96f1d5d` |

The verifier passed the reconstructed submitted trial with zero failures. The locked render failed only the submitted digest check. Both peaks clear the −1.0 dBTP ceiling. A separate build of `src/tests/test_audio.cpp` against the current mixer confirmed the 480-frame origin and −2.905 dBFS sample peak. Five stale assertions failed at lines 39 (twice), 57, 58 and 77. Fable should update the old lengths, markers, offsets and peak expectation. No owner files were edited.

```sh
out=$(mktemp -d)
python3 scripts/audit_audio_mix.py --out-dir "$out"
python3 scripts/verify_assets.py --audit-phase2 --manifest assets/audio/MANIFEST.json \
  --trial-sum "$out/submitted.wav" --out-dir "$out/submitted-check"
python3 scripts/verify_assets.py --audit-phase2 --manifest assets/audio/MANIFEST.json \
  --trial-sum "$out/locked.wav" --out-dir "$out/locked-check"
```
