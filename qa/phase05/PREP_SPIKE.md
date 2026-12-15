# Phase 5 preparation · scaffold notes and Phase 10 capture spike (WO-007)

**Fable · 2026-12-16 · branch `phase05/wayland-scaffold`**
These are preparation notes. They are not the Phase 5 report and request no sign-off.
Host `black`: Plasma 6.7.4 (KWin, Wayland), Qt 6.11.2, LayerShellQt 6.7.4, Mesa 26.3.2 (RADV),
RX 7900 XT, DP-1 3840×2160 @ 120 Hz with HDR enabled.

## 1. What needs a decision from the lead

| # | Item | Detail |
|---|---|---|
| D-1 | **Capture backend for Phase 10 (CONTRACT §6 blocker)** | Portal ScreenCast → PipeWire → GStreamer captures DP-1 at 3840×2160 and up to 120 fps, unattended after one consent (§4). It is the only candidate that works. Three things are open: 7 % of frame intervals were late, the stream is 8-bit SDR, and the VA-API encode step is not clean yet. |
| D-2 | **How HDR is negotiated** | Qt's swap-chain report alone is misleading on this host. The working path sets the colour space on the window as well (§3). This should be written into CONTRACT §1.2. |
| D-3 | **G.5(c) "≥ 16-bit effective precision on GPU"** | Not reachable inside the RGBA16F chain the contract mandates: a half float has 11 significant bits. Textures are exact (§2.3). The gate wording needs to say which stage it measures. |
| D-4 | **Envelopes that start above zero** | `C01.opacity` and `C08.occlusion` begin at 1. The loader returns 0 before the first cue that carries an envelope. Phase 6 needs the intended value before `C01` and `C08` stated in `TIMELINE_CUES.md`. |

## 2. Scaffold verification

All commands run from the repository root after `cmake --build build/src`.

| Check | Command | Result |
|---|---|---|
| Clean build | `cmake -S src -B build/src -G Ninja && cmake --build build/src` | 0 compiler warnings, 0 errors. 6 shaders compiled to `.qsb` at build time. |
| `CUES(t)` unit tests | `ctest --test-dir build/src` | 2/2 pass. |
| `CUES(t)` against Phase 1 | `tools/check-cues.py` | 10 envelopes × 2,543 ticks agree with `scripts/phase01_look.py` to 2.8e-14. |
| Offline pipeline | `src/tests/test_pipeline.sh build/src/plesetsk-topol-m` | Pass (§2.2, §2.3). |
| Native 4K asserts | `tools/snap-stage.sh -p -t 1301` | Pass (§2.1). |
| HDR on the wire | `tools/check-hdr.sh` | Pass (§3). |
| G.8 smoke | `tools/focus-smoke.sh` | Pass (§2.4). |
| G.9 Ban List grep | `git grep -nEi 'refs/\|assets/motion_studies/\|K00\|libav(codec\|format)\|Qt.*Multimedia\|gstreamer\|libvlc\|libmpv' -- src` | 0 hits. `ldd` shows no decoder library. |

### 2.1 `tools/snap-stage.sh`

```text
PASS DP-1 mode: 3840x2160@120 (want 3840x2160@120)
PASS DP-1 scale: 1 (want 1)
PASS widget output: DP-1
PASS widget surface buffer: 3840x2160
PASS widget device pixel ratio: 1
INFO backend=Vulkan swapchain="HDRExtendedSrgbLinear (scRGB, FP16)" hdr=yes surface_colour_space=ext-linear-sRGB (requested via QtWayland) minNits=0 maxNits=1000
PASS offline frame(t) size: 3840x2160
PASS PNG size on disk: 3840x2160
INFO tick 1301 -> …/stage_t1301.png  sha256 06cecb1b45a7de29511d8464600567a0d1ff031f0194fff50f493638f5985a6b
PASS snap-stage: native 3840x2160 throughout
```

The hero output name is read from the canonical anchors block. Each failed assert exits non-zero.
The still is the calibration pattern, because no asset exists yet. The same tick rendered twice
gives byte-identical PNGs.

### 2.2 Bloom energy and HDR headroom

Offline, calibration pattern, scene-linear readback of the 3840×2160 FP16 target:

```text
tick 1301, bloom off:        luminance_sum=271244.632024 peak=12.234375
tick 1301, bloom on k=0.15:  luminance_sum=271077.464700 peak=11.664062
bloom energy ratio 0.99938 (must be within 0.98 .. 1.02)
```

The pyramid has 7 levels. Levels 1, 5 and 7 carry the core, scatter and veil weights
(0.45 / 0.40 / 0.15, renormalised when the veil is off). The chain is switched off while
`bloom_k` is 0, so it costs nothing at idle. Kernel scales and weights are starting values for
Phase 7.

### 2.3 Premultiplied round trip

`plesetsk-topol-m --roundtrip` writes a 64×64 16-bit premultiplied PNG, loads it through
`RawTexture`, draws it 1:1 and reads the target back.

```text
target=RGBA32F max_error=0.0020 LSB16  edge_texel=[32768.00 12345.00 1.00 32768.00] expect=[32768 12345 1 32768] PASS
target=RGBA16F max_error=31.8008 LSB16 edge_texel=[32767.50 12343.81 1.00 32767.50] expect=[32768 12345 1 32768] PASS
```

- No second premultiply: the edge texel comes back as stored.
- Qt's own image path is not usable for assets. It uploaded the same image as 8-bit RGBA
  (maximum error 128 of 65,535). `RawTexture` uploads 32-bit float instead.
- An RGBA16F target keeps the value to within one half-float step (32 of 65,535, or 0.125 of an
  8-bit step). See D-3.

### 2.4 Surfaces and the G.8 smoke test

One full sequence with an empty scene, logged with `WAYLAND_DEBUG` and a temporary KWin script:

```text
-> zwlr_layer_shell_v1.get_layer_surface(…, wl_output DP-1,     1 bottom,  "ptm-widget")
-> zwlr_layer_shell_v1.get_layer_surface(…, wl_output DP-1,     3 overlay, "ptm-overlay")
-> zwlr_layer_shell_v1.get_layer_surface(…, wl_output DP-2,     3 overlay, "ptm-side-DP-2")
-> zwlr_layer_shell_v1.get_layer_surface(…, wl_output HDMI-A-1, 3 overlay, "ptm-side-HDMI-A-1")
each: set_anchor(15)  set_exclusive_zone(-1)  set_keyboard_interactivity(0)
widget input region: wl_region.add(3360, 1836, 384, 216)   = A05 on the 4K canvas
overlay and side input regions: empty

PASS window activations during the sequence: 0
PASS wl_keyboard.enter events: 0
PASS wl_pointer.enter events: 0
overlay mapped at tick 0, unmapped at C17
side flash mapped at tick 1186 (C09), unmapped at tick 1464 (C12)
```

- Side outputs are found at run time. The inner edge comes from output geometry: the right
  edge of HDMI-A-1 and the left edge of DP-2 on this host. Nothing names a side or orientation.
- **Not covered:** injected key presses and clicks. That needs an input-injection tool and
  belongs to the full G.8 run in Phase 8. The pointer was not over `A05` during the run, so
  the hotspot itself is untested.
- **Phase 8 note:** the side surfaces drew their first frame 33 ms after the map request. That
  is over the ±1 refresh tolerance of §7.4 on a 60 Hz output. Phase 8 should map them, fully
  transparent, a little before `C09`.

## 3. HDR negotiation on DP-1 (CONTRACT §1.2)

**Result: HDR output is negotiated, as an FP16 extended-linear-sRGB (scRGB) surface. It works
only when the application also sets the colour space on the window.**

1. With `QSG_RHI_HDR=scrgb` Qt RHI (Vulkan) creates a swap chain it reports as
   `HDRExtendedSrgbLinear`, and the buffers are FP16 (DRM format `AB4H`).
2. On this host that alone does nothing. Mesa's Vulkan WSI attached no `wp_color_manager_v1`
   image description to the surface, with either `scrgb` or `hdr10`, and KWin then read the
   buffers as sRGB-encoded.
3. Setting `QSurfaceFormat::setColorSpace(SRgbLinear)` on the window makes QtWayland create and
   set the description. KWin reports it ready:

```text
-> wp_color_manager_v1.create_parametric_creator(…)
-> wp_image_description_creator_params_v1.set_primaries_named(1)   sRGB
-> wp_image_description_creator_params_v1.set_tf_named(5)          extended linear
wp_image_description_v1.ready(…)
-> wp_color_management_surface_v1.set_image_description(…)
```

Evidence that KWin changes how it reads the buffer, from full-screen Spectacle screenshots of
the calibration pattern with the SDR tone map held constant:

| Run | Grey patch | Ramp at x = 1920 | Ramp at x = 3600 |
|---|---:|---:|---:|
| Offline PNG (reference) | 174 | 111 | 141 |
| SDR swap chain | 174 | 110 | 140 |
| scRGB swap chain, no colour space on the window | **108** | **40** | **67** |
| scRGB swap chain, colour space set on the window | 173 | 110 | 139 |

The third row is the failure: 108 is the linear value of 174 shown as if it were sRGB-encoded.

- `tools/check-hdr.sh` asserts the wire evidence and exits non-zero without it. The widget also
  logs an `HDR FALLBACK` warning if Qt returns an SDR swap chain. Neither fallback is silent.
- With the description set, scRGB 1.0 lands on KWin's SDR white (203 nits on DP-1).
- **Not verified:** that values above 1.0 actually reach the panel above SDR white. A
  screenshot is SDR and cannot show it. Someone has to look at DP-1 with
  `plesetsk-topol-m --test-pattern --fire-after 500`, or measure it.
- Qt reports `maxNits=1000` for every surface, the SDR side outputs included, so that number
  is not per output.
- The side surfaces use the same FP16 format and the SDR transform; KWin converts for the SDR
  outputs.
- The HDR tone map is AgX applied to scene ÷ headroom, then × headroom, with headroom 4. That
  is a starting value for Phase 7, not a calibrated one.

## 4. Phase 10 capture backend spike (CONTRACT §6 blocker)

| Candidate | Tested | Result on `black` |
|---|---|---|
| `wf-recorder` 0.6.0 | Earlier (CONTRACT §6) | Does not run: KWin has no `wlr-screencopy`. |
| Spectacle 6.7.4 command line, `spectacle -b -n -R s -o FILE` | Twice | **No file produced.** The process either exited at once or ran until killed. There is no documented way to stop a background recording, and screen mode expects a screen to be picked. Not automatable as it stands. |
| `ffmpeg -f kmsgrab` | Once | Fails to open the device. It needs `CAP_SYS_ADMIN`, and `ffmpeg` has no capability set. It would also bypass KWin's compositing of HDR. |
| Portal ScreenCast → PipeWire → GStreamer `pipewiresrc` | Measured, with the lead at the desk for the one consent click | **Works.** See below. |
| OBS 33.0.3 | Not run | Its PipeWire source uses the same portal and dialog, and it is configured through its GUI. It adds nothing that the GStreamer path lacks for a scripted capture. |

### Portal path, measured (`tools/capture-spike.py`)

Source: the scaffold's calibration pattern running a full sequence on DP-1, 10 s windows.
PipeWire 1.6.12, WirePlumber 0.5.21, GStreamer 1.28.10.

| Run | Stream | Frames | Mean rate | Median interval | Max interval | Intervals over 12.5 ms |
|---|---|---:|---:|---:|---:|---:|
| Raw 1 | 3840×2160, DMA-BUF `AR24` | 1104 in 9.88 s | 111.7 fps | 8.33 ms | 25.0 ms | 82 (7.43 %) |
| Raw 2 | same | 1241 in 10.71 s | 115.8 fps | 8.33 ms | 25.0 ms | 88 (7.10 %) |
| H.265 + audio | same | 1203 in 10.68 s | 112.5 fps | 8.33 ms | 100.0 ms | 78 (6.49 %) |

- **Resolution:** native 3840×2160, zero-copy DMA-BUF, maximum rate 120/1.
- **Automation:** viable. After the first consent the portal's restore token started every
  later run with no dialog.
- **Late frames: about 7 % of intervals exceed 12.5 ms.** KWin sends frames on damage, so this
  figure cannot tell capture drops from frames the scaffold itself presented late. Phase 10
  allows zero. It needs the scaffold's own presentation timing (Phase 5, G.6) before it can be
  attributed.
- **Colour: the stream is 8-bit `AR24`, so SDR.** KWin tone-maps the HDR output for the cast. The
  Phase 10 comparison against `K00` would be made on KWin's SDR rendition, not on the HDR
  signal. That needs a contract decision.
- **Encode: not clean.** `vah265enc` at defaults kept pace (1203 of 1203 frames encoded) and
  muxed audio from the sink monitor, but the file was 744 MB for 10 s and only 865 frames
  decoded (missing-reference errors). One retry with B-frames off did not finish and was
  killed. Audio arrived as mono 44.1 kHz FLAC; it needs explicit caps. A/V sync was not
  measured.
- **Trap:** a bare `pipewiresrc path=<node>` fails with "target not found". It attached once
  the stream declared `media.class=Stream/Input/Video` and the capture role; the tool does this.

**Recommendation: portal ScreenCast → PipeWire → GStreamer.** It is the only candidate that
captures KWin at native 4K without extra privileges and can be scripted. Before Phase 10 it
needs: a working encoder setting (or raw capture to a fast disk and an offline encode), the
late-frame figure attributed, an A/V sync measurement, and a ruling on SDR capture.

## 5. Other notes for later phases

- **Dither noise:** `assets/processed/bluenoise_256.png` does not exist yet (WO-006). The
  scaffold logs a warning and uses a built-in high-passed stand-in. It is not gate-valid for G.3.
- **Tone map and coverage:** the output pass tone-maps the straight colour and multiplies the
  coverage back. Additive glow with low coverage will need attention in Phases 7 and 8.
- **Trigger:** the two-click guard logic is Phase 6. The scaffold has `--dev-trigger` (a click on
  `A05` starts the sequence) and `--fire-after`.
- **Not measured here:** frame time and idle GPU load (G.6). There is nothing representative to
  draw yet.
