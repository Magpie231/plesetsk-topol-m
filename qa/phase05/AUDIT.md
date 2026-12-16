# Phase 5 independent audit · WO-018

**Astra 6.3 · 16 December 2026 · Contract v1.11**

I built and tested Fable's [4e40213](https://github.com/Magpie231/plesetsk-topol-m/commit/4e40213cfe518da56db5e5cb6169ee02824222c2) in a detached worktree. The audit branch starts at `678849c`. Results apply only to the reviewed revision. Commands below use the detached root, `$main` for the checkout of `678849c` containing the merged auditors, and `$w` for scratch storage (`/tmp/wo018` on this host). No owner source or evidence was changed.

**Verdict — hold Phase 5 sign-off.** Eight checklist items passed. The idle GPU measurement exceeded the limit on a busy desktop. Desktop clicks still need a manual check. The OpenGL dither lookup also needs a durable fix in WO-019.

## Checklist

| Phase 5 item | Verdict | Independent evidence |
|---|---|---|
| Widget and input region | PASS | Wayland and the widget report agree on bottom, DP-1, full output, four anchors, exclusive zone −1, keyboard none and A05 only. |
| G.6 native size | PASS | DP-1 at 3840 × 2160 and 120 Hz, scale and DPR 1. The live buffer, offline render and PNG all measure 3840 × 2160. The still matches the owner's bytes. |
| Idle composite | PASS | Over 4,152,153 pixels, mean ΔE00 0.014 and p99 0.031 against limits 2 and 5. Maximum 38.539. |
| Linear FP16 and single decode | PASS | The upload path requires linear products. The test texture kept its premultiplied edge and passed both precision round trips. |
| HDR | PASS | Vulkan negotiated HDRExtendedSrgbLinear (scRGB, FP16), hdr=yes, ext-linear-sRGB, 0–1000 nits. No fallback. |
| Tone mapper | PASS | `output.frag` uses the AgX base transform before display encoding and dithering. The linear readback bypasses display processing. |
| G.3 banding | PASS | No constant blocks in either named mask. See the exposure caveat below. |
| G.5 GPU precision | PASS | Premultiplication, all three LUT samples, 16-bit gradient precision and native asset scale passed. |
| Micro-life and G.6 idle load | FAIL on this run | +3.245 percentage points against a strict limit below 2. A quiet-host repeat and visual cadence check remain open. |
| Desktop clicks outside A05 | NOT PASSED · Lead check | The protocol smoke test passed. The Lead still needs to open the context menu and use a desktop icon outside A05 on the live desktop. |

## Scope and regression checks

**G.1 PASS.** `git diff --name-only 5d5e960..4e40213` covers one commit, 17 paths under `src/` and three owner reports in Phases 5–7. Zero paths outside dispatch scope. No assets changed. I checked every SHA-256 in `assets/processed/MANIFEST.json`, including its sidecar mappings. All 137 products and 22 sidecars matched, with no unlisted files. Manifest SHA-256 `6f99e438a47611b9994225e5482fdd071ee8d49681375aa0bb7784d868201202`.

**G.9 PASS for this delta.** The comparator's `phase10_checks.scan(Path.cwd())` ran against the detached tree, covering 227 files under `src/`, `tools/` and `assets/processed/` with zero hits. The independent grep below returned no matches (exit 1). The pad shader samples plates. Review of the changed shaders found no procedural architecture, literal fire ramp, Blinn-Phong or unbloomed point sprites. The raw plates retain their prior audit.

```sh
git grep -inE 'refs/|assets/motion_studies|K00|libav|avcodec|avformat|ffmpeg|decodebin|QMediaPlayer|QVideoSink|VideoCapture|libvlc|mpv|dav1d' -- src
PYTHONPATH="$main/scripts" python3 -c 'from pathlib import Path; import phase10_checks; print(phase10_checks.scan(Path.cwd()))'
```

I unpacked Debian `libpipewire-0.3-dev` and `libspa-0.2-dev` 1.6.12-1+b1 locally with `apt download` and `dpkg-deb -x`, set the local pkg-config prefixes to the unpacked `usr` directory and pointed its development symlink at the installed `libpipewire-0.3.so.0`. No system installation was needed.

```sh
export PKG_CONFIG_PATH="$w/deps/root/usr/lib/x86_64-linux-gnu/pkgconfig"
cmake -S src -B build/src -G Ninja -DCMAKE_BUILD_TYPE=RelWithDebInfo
cmake --build build/src --parallel 5
ctest --test-dir build/src --output-on-failure
python3 tools/check-cues.py
python3 tools/check-audio.py
tools/snap-stage.sh -o "$w/stage_t0000.png"
build/src/plesetsk-topol-m --self-check
build/src/plesetsk-topol-m --idle-match
```

| Check | Result |
|---|---|
| Clean Ninja build | 50 steps, zero compiler errors or warnings. CMake emitted the four Qt plugin notices documented in `src/README.md`. |
| CTest | 4/4 passed in 7.65 s, including pipeline. |
| Cue evaluator | 12/12 envelopes matched with maximum difference 0. |
| Audio | 23/23 passed. Maximum sample difference 3.73 × 10⁻⁹ on the null sink. Longest visual clock gaps were 3.0, 3.5 and 5.1 ms for sync, drop and no daemon. |
| Round trip | Maximum 0.0020 LSB16 at RGBA32F and 31.8008 LSB16 at RGBA16F. The synthetic bloom energy ratio was 0.99938. |
| G.5 | Edge at (1769, 1613) differed by 0.001 LSB16 on upload and 5.333 through half float. Full P03 maxima were 0.0013 and 20.8330 LSB16. LUT relative errors at 0, 341 and 1023 were 3.73 × 10⁻⁸, 3.99 × 10⁻⁸ and 5.29 × 10⁻⁸. Largest scale across 15 plates was 1.000. |

The six intermediate layer format declarations in `BaseScene.qml`, `Bloom.qml` and `Pipeline.qml` use RGBA16F. `assets.cpp` rejects non-linear transfers and checks the albedo alpha declaration. `premultexture.cpp` reinterprets the premultiplication flag and uploads raw channel data. All 137 manifest entries are linear. The round trip tests preservation of those values. The separate source and manifest checks establish where decoding occurs.

## Stage and G.3 evidence

My render and the owner's `qa/phase05/stage_t0000.png` both hash to `359d6855faeb5214550050ce24806536533cb16b018ccee0c016b66c4f57581a`. I verified and reused the owner's masks to compare identical regions. I ran the auditor against my own render.

```sh
python3 "$main/scripts/audit_runtime_gates.py" --check-g3 --bits 8 \
  --capture "$w/stage_t0000.png" --mask sky="$w/mask_sky.png" \
  --mask vignette="$w/mask_vignette.png" --out-dir "$w/g3"
```

| Mask | Constant / eligible 9 × 9 windows | Ratio | Mask SHA-256 |
|---|---:|---:|---|
| Sky | 0 / 3,901,691 | 0% | `2989ca940901f8c49ee79d95045a2460f71ca43a4e8f1b39b699191871feb44e` |
| Vignette | 0 / 166,763 | 0% | `733de2b6533fa77d89ac8be23b92639854dc3a283c0c60f049cefbd534bafa9d` |

The limit is strictly below 0.5%. The checker tests RGB. I separately ran `banding` on both RGB and alpha across the wider feather where 4 < alpha < 251. Each returned 0 / 2,535,461. I saw dither at the boosted corner and no stepped bands. At +3 EV, 97.52% of the masked sky was white, so that preview alone cannot establish smoothness. The original native-scale sky sample showed no visible contour.

| Scratch image | SHA-256 |
|---|---|
| `g3/sky_plus3ev.png` | `40b83a76120b543f49cd816120c103f0f673bbd3880eb85c66ad1ad311dc42ef` |
| `g3/vignette_plus3ev.png` | `8101cbff09ab336800a17618825149be1de99d2003cede9cc01aa90892696ac7` |

## Multi-sampler review for WO-019

I compared `layout(binding = …)` in the GLSL with `qsb -d` on the clean build's `build/src/.qsb/shaders/*.frag.qsb` and followed the QML properties to their providers. All 13 fragment shaders agreed by binding number and name. Reflection lists samplers in a different order, so matching by array position would give a misleading result.

| Shader | Bindings in ascending slot order starting at 1 | QML source |
|---|---|---|
| `pad.frag` | sky, albedo, nra, hmm, shadow, bounce, curl | `BaseScene.qml` binds `skyT`, `padA`, `padN`, `padH`, `shadowPass`, `apron32`, `curlT`. The height and material map requests nearest filtering. |
| `sprite.frag` | albedo, nra, hmm | `PlateSprite.qml` forwards three separate properties. Both `BaseScene.qml` and `FxScene.qml` pass matching colour, normal and material providers for each instance. |
| `smoke.frag` | rlt, bbf, lut, curl | `FxScene.qml` provides `smoke.rlt`, `smoke.bbf`, `lut` and `curl` through separate texture items. |
| `output.frag` | scene, bloom, flow, noise | `Pipeline.qml` maps flow to `asset:curl` and noise to `builtin:noise`. When bloom is inactive, its deliberate fallback is the scene texture. |

**The three requested shaders passed the binding check. The output dither still depends on texture upload order in offline OpenGL.** I captured the unmodified binary with apitrace 13.0 and followed `glGetUniformLocation`, `glUniform1i`, `glActiveTexture` and `glBindTexture` through each draw. This goes beyond QSB reflection, which alone missed the problem.

```sh
apitrace trace --api gl -o "$w/offline.trace" build/src/plesetsk-topol-m --offline --tick 1301 --stats
apitrace dump --color=never --grep='gl(ActiveTexture|BindTexture|TexImage2D|TexSubImage2D|UseProgram|GetUniformLocation|Uniform1i|DrawElements|ShaderSource)' "$w/offline.trace"
```

- Pad draw 3594 used distinct objects 10, 8, 9, 4, 3, 5 and 11 on units 1–7. The auxiliary targets measured 960 × 540 and 120 × 68.
- All 14 sprite draws used separate triples on units 1–3. Each triple had one RGBA32F and two RGBA16F textures at matching sizes.
- All 20 smoke draws used objects 56, 57, 54 and 55 on units 1–4. The two 1536 × 1024 atlases were distinct, followed by the 1024 × 1 LUT and 256 × 256 curl map.
- Across 30 declared sampler names, only `noise` differed between QSB reflection and generated GLSL 150. The GLSL submitted to the driver declares and samples `_noise`. At call 2900 Qt looked up `noise` and received −1. The output draws assigned scene, bloom and flow to units 1–3, with no assignment for the fourth sampler. The default unit 0 still held the last uploaded texture, object 72 (256 × 256 RGBA32F noise), after object 71 (RGBA16F flow). That explains how the current order can pass G.3 while the binding remains implicit. The trace covers offline OpenGL only. Live Vulkan descriptor assignments were outside this trace.

**WO-019 recommendation.** Rename the sampler and the matching `Pipeline.qml` property from `noise` to `blueNoiseTex`, keeping binding 4. In scratch storage I compiled the renamed GLSL with `qsb --glsl 150`, regenerated the two Qt resource objects with `rcc`, and linked those with the original build objects. The tick-zero trace for that experiment returned location 23, set it explicitly to texture unit 4 and applied `GL_NEAREST` and `GL_REPEAT`. The variant's PNG was byte-identical to the reviewed stage still and both G.3 counts remained zero. The experiment establishes the offline binding fix. Fable owns the source change and live regression check.

Scratch trace SHA-256 `68d65cee5d42976c3547f47df315251efd56023e7c5f473292300c95068aceec`. Object and call numbers are local to that trace.

## Live desktop and idle evidence

I ran `WAYLAND_DEBUG=1 build/src/plesetsk-topol-m --no-audio --probe` with the real assets. The widget requested layer 1 (bottom), anchors 15, zone −1, keyboard interactivity 0, and exactly one rectangle at (3360, 1836), size 384 × 216. The same surface reported DP-1, DPR 1 and a native buffer.

For the separate `tools/focus-smoke.sh "$w/quiet"` check, a scratch wrapper invoked the reviewed executable with `--no-audio --assets "$w/empty"` and forwarded the script arguments. This kept the test silent and used the empty scaffold described by the tool. Four surfaces set input regions and keyboard interactivity 0. There was one nonempty region, exactly A05. Window activations, keyboard enters and pointer enters were all zero. This checks the protocol. It does not exercise physical mouse input or replace the later G.8 typing and click test.

### Idle load and motion

I sampled `/sys/class/drm/card0/device/gpu_busy_percent` on the card with the connected DP-1. Each complete window contains 600 reads on absolute monotonic deadlines 100 ms apart. I calculated the arithmetic mean over all 600 values for each state and subtracted the stopped mean from the idle mean. No spike trimming or averaging across runs. Other desktop applications stayed open.

For cadence I started `QSG_RENDER_TIMING=1 build/src/plesetsk-topol-m --no-audio` and allowed eight seconds for startup. Over 60 s only one window rendered. Grouping render records separated by at most 40 ms as one update gave 598 groups, median interval 100 ms and p99 107 ms. The longest gap, 343 ms, occurred at 58.5 s during another renderer's run. This supports 10 Hz activity but cannot establish judder-free presentation. I excluded that overlapping load comparison (43.663% stopped and 49.107% idle). I discarded all incomplete sampling windows.

For the load checks below I used the default executable without profiling flags. Each idle measurement started at least nine seconds after launch, after the widget had reported its native buffer. I restarted any window if a second instance appeared during the 200 ms process checks.

| Run | Stopped mean | Idle mean | Increase | Stopped / idle p90 | Result |
|---|---:|---:|---:|---|---|
| Unprofiled | 47.332% | 50.577% | +3.245 pp | 57% / 66% | FAIL |

GPU use with the widget stopped reached 100% on 16 samples. The stopped ten-second means ranged from 42.63% to 56.56%. The measured increase fails the numeric limit. This busy desktop prevents a reliable estimate of the widget’s isolated cost. A further stopped window averaged 44.083%, but other renderer instances interrupted all three attempts to pair it with a full idle minute. I left other users’ applications running. Repeat on a quiet desktop before closing G.6.

| Scratch CSV | SHA-256 |
|---|---|
| `repeat/before2.csv` | `e2543931e0d79453d361b896ab7ad2e2ad3542231428a5b1d6e12a63a8698d76` |
| `repeat/idle1.csv` | `c484c57c61943f288bd05c3f13384e9a2ea391f31c9f8d65bfde01bb65858ce3` |

## Auditor sign-off

**Astra 6.3 · 16 December 2026 · reviewed `4e40213cfe518da56db5e5cb6169ee02824222c2`.** I sign the independent results above and withhold Phase 5 acceptance. Fable should address the sampler name and repeat idle profiling. The Lead should verify desktop context menus and icon interaction outside A05, and check the idle motion by eye. No changes to the runtime or to the gate status are included.

## WO-020 delta · 16 December 2026

**Auditor Astra 6.3 · reviewed `f891f09f709db3d12b12a3d047acf44bc40e86ce` under Contract v1.12 · HOLD.** The GL dither defect is fixed. G.6 still fails the idle budget. The Lead's desktop context menu and icon check remains open.

I built the detached revision in a fresh worktree on black, using the WO-018 unpacked PipeWire 1.6.12 headers. CMake RelWithDebInfo, Ninja, zero compiler warnings, CTest 4/4. `python3 tools/check-cues.py` passed 12/12 with maximum error zero. All 37 changed paths in `3e04e25..f891f09` are under the assigned source, tools and Phase 5–9 owner report paths. G.9 found zero violations in 230 files via `phase10_checks.scan`. A second `git grep` of src for reference paths, K00 and video libraries/players found zero matches. These results apply to all five audit notes. All measurements refer to the detached build, excluding subsequent renderer experiments.

### GL and banding

I traced the OpenGL `--offline --tick 0` render with apitrace. Call 2466 returned uniform location 23 for program 18's blueNoiseTex. Calls 3851–3857 select unit 4 and texture 59, assign sampler 23 to 4, set min and mag filters to GL_NEAREST and both wrap axes to GL_REPEAT. Calls 3908–3910 repeat the binding before the draw at 3920. The resulting 3840×2160 PNG has SHA256 `359d6855faeb5214550050ce24806536533cb16b018ccee0c016b66c4f57581a`. Running `scripts/audit_runtime_gates.py --check-g3 --bits 8` with the registered masks gave 0/3,901,691 constant sky windows and 0/166,763 vignette windows. G.5 self-check passed. Idle match mean ΔE00 was 0.014 and p99 was 0.031 across 4,152,153 pixels.

### G.6 repeat

I sampled card0 gpu_busy_percent on a monotonic clock every 100 ms for 60 seconds per window. No other project renderer ran during this bracket. I preserved the existing desktop and used the ordinary idle view with audio disabled. Each series has 600 samples, maximum sampling error 0.07 ms and no 100% samples.

| Local start | State | Mean busy | CSV SHA256 |
|---|---|---:|---|
| 11:48:34 | stopped | 30.460% | `2ad8a6660ccea921160e575c2d56b8c0f72d17896c2a96160029a2338d098b48` |
| 11:49:43 | idle | 43.980% | `b1a15fc4db170858ae818cbebac186938d51af977a9bc13b737862dbd14ece03` |
| 11:50:47 | stopped | 38.325% | `0b490e190d1130af0194488987fbf1f55cc21b8739d7f6244e6e88eb6900ed29` |

Idle rose **13.52 percentage points** over the preceding baseline and **5.655 points** over the following baseline. Both exceed the <2 limit. Baseline drift limits attribution to this process. The live hero buffer was 3840×2160 at DPR 1. In a separate QSG_RENDER_TIMING and QSG_RHI_PROFILE run the peak reported GPU frame times were 2.526 ms for the widget, 1.756 ms for the overlay and ≤0.128 ms for either side. Initial widget and overlay sync plus render took 133 and 13 ms before launch. Subsequent sync and render rounded to 0 ms in Qt's whole-ms log. Scene updates peaked at 1.45 ms. Presentation intervals include swap waits and reached 10.0 ms on the widget. I withhold G.6 acceptance.
