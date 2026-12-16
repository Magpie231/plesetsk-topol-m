# src: runtime (Phase 5 to 8 preparation, WO-007 / WO-010 / WO-013)

A standalone Qt 6 / QML application that creates its layer-shell surfaces through LayerShellQt
(CONTRACT §7.1). The scene is drawn from the Phase 4 products listed in `assets/processed/MANIFEST.json`.
Until that directory exists the program runs as an empty scaffold: every surface is transparent.
`--assets <dir>` points it at another bake, for example a preview made with
`scripts/process_plates.py --all --out-dir <dir>`.

## Build

```sh
sudo apt install --no-install-recommends qt6-base-dev qt6-base-private-dev qt6-declarative-dev \
  qt6-declarative-private-dev qt6-shadertools-dev qt6-wayland-dev liblayershellqtinterface-dev \
  libyaml-cpp-dev libopenexr-dev libpipewire-0.3-dev ninja-build
cmake -S src -B build/src -G Ninja -DCMAKE_BUILD_TYPE=RelWithDebInfo
cmake --build build/src
ctest --test-dir build/src
```

Shaders are GLSL 440 sources in `shaders/`, compiled to `.qsb` at build time by `qt_add_shaders`
and embedded in the binary. A line `//#include "name.glsl"` is replaced by `shaders/lib/name.glsl`
at configure time. CMake prints four "qml plugin … will not be linked" warnings on
Debian; they concern static Qt builds and can be ignored.

## Layout

| Path | Purpose |
|---|---|
| `app/cues.*` | Parses the `yaml anchors` and `yaml cues` blocks straight from `docs/` and evaluates envelopes on integer 120 Hz ticks. |
| `app/sequence.*` | Sequence clock. State is a pure function of the tick; a late frame jumps to the right tick. |
| `app/surfaces.*` | The widget, breakout overlay and side-flash surfaces, and the swap-chain report. |
| `app/offline.*` | Offline `frame(t)` renderer: float render target at an exact size, PNG and OpenEXR output. |
| `app/premultexture.*` | `RawTexture`: loads premultiplied assets with no second premultiply, 16-bit data as 32-bit float. |
| `app/audio.*` | Reads the WAV stems and `assets/audio/MANIFEST.json`, lays the stems on the cue ticks, renders the launch mix, and builds the micro-impulse table. No audio device, no decoder library. |
| `app/audioengine.*` | PipeWire playback. Each buffer is positioned from the monotonic clock and the sink's reported delay; it never blocks the visual clock and sets no quantum or latency property. |
| `app/assets.*` | Loads the Phase 4 manifest: checks every entry is linear, keeps premultiplied albedo as stored, decodes `_height` to metres, crops each sprite to its content, and packs three textures per plate (`.albedo` RGBA32F, `.nra` and `.hmm` RGBA16F). Thermal LUT with `peak_linear`, six-way atlases, curl maps. |
| `app/scene.*` | Scene maths, a pure function of the tick: Phase 1 camera, plane homographies for the lid and guard hinges, hull and sabot ballistics, plume, shockwave, trigger state machine. |
| `app/scenebridge.*` | Hands the per-tick state to QML as matrices and vectors, and drives the trigger from hover and clicks. |
| `app/selfcheck.*` | `--self-check` (gate G.5), `--idle-match`, `--lid-blend`, `--relight-stats`, `--cue-trace` (C00 to C08 against `tol_ticks`), `--backlit` (gate G.4 at run time). |
| `app/noise.*` | Loads `assets/processed/bluenoise_256.png`; until it exists, a logged stand-in. |
| `qml/Pipeline.qml` | Shared chain: scene (linear RGBA16F) → bloom → AgX → encoding → dither. |
| `qml/BaseScene.qml` | Widget draw list: sky, pad, relighting, lid, launch toggle. |
| `qml/FxScene.qml` | Overlay draw list: hull, sabots, fireball, smoke, spill. Nothing is drawn by both. |
| `qml/PlateSprite.qml` | One plate through a homography, with shutter blur and relighting. |
| `qml/Bloom.qml` | 13-tap down / tent up pyramid with the three layer weights. |
| `shaders/` | `pad.frag` (base scene, GGX relighting, bounce, fog, vignette, micro-life), `shadow.frag`, `apron.frag`, `sprite.frag`, `fireball.frag`, `smoke.frag` (six-way), `spill.frag`, `output.frag` (sub-pixel impulse, shockwave and haze displacement, bloom mix, AgX SDR and HDR, encoding, blue-noise dither), `bloom_down.frag`, `bloom_up.frag`, `side_flash.frag`, two test shaders, and `lib/` (camera and PBR functions). |
| `tests/` | `test_cues.cpp`, `test_audio.cpp`, `test_scene.cpp`, `test_pipeline.sh`. |

## Run

```sh
build/src/plesetsk-topol-m                      # widget only, transparent
build/src/plesetsk-topol-m --probe              # map the widget, print its surface report, exit
build/src/plesetsk-topol-m --fire-after 1000 --quit-after-sequence   # one full C00 → C17 run
build/src/plesetsk-topol-m --offline --tick 1301 --out f.png --exr f.exr --stats
build/src/plesetsk-topol-m --audio-probe        # print the sink latency L_audio and exit
build/src/plesetsk-topol-m --no-audio --fire-after 1000 --quit-after-sequence   # silent run
build/src/plesetsk-topol-m --assets DIR --self-check     # gate G.5 readback
build/src/plesetsk-topol-m --assets DIR --idle-match     # idle composite against P01
build/src/plesetsk-topol-m --assets DIR --lid-blend 427:1022
build/src/plesetsk-topol-m --assets DIR --relight-stats 1301
build/src/plesetsk-topol-m --cue-trace
build/src/plesetsk-topol-m --backlit 1301
# Live: block the GUI thread for 50 ms at tick 600 and log where the next poll lands.
build/src/plesetsk-topol-m --no-audio --fire-after 3000 --quit-after-sequence --inject-stall 600:50
# Calibration only: override look constants (names in scenebridge.cpp), e.g. the smoke light sweep.
build/src/plesetsk-topol-m --offline --tick 1420 --tune smokeLightAz=90 --out sweep.png
build/src/plesetsk-topol-m --assets DIR --offline --tick 0 --trigger 116 --thrown --out t.png
# Offline still as it looks over a black desktop (opaque RGB). Without it the PNG is straight
# RGBA, which cannot hold light that is only added: fire, spill and bloom past the vignette.
build/src/plesetsk-topol-m --offline --tick 1301 --over-black --out f.png
build/src/plesetsk-topol-m --offline --tick 1301 --only fx --out fx.png    # one draw list: base or fx
# Phase 8 alignment: the widget draws green crosses, the overlay magenta ones displaced by dx,dy.
build/src/plesetsk-topol-m --no-audio --align-marks 7,5
build/src/plesetsk-topol-m --help
```

With assets loaded, the pointer over `A05` fades the toggle in, the first click flips the guard
and the second starts the sequence. `tools/check-stalls.sh` runs full sequences and fails on any
GUI-thread gap over one tick.

`--fire-after` starts a sequence without the two clicks and plays the Click 1 clack 600 ms before it. Audio checks that make no sound: `tools/check-audio.py`.

`tools/install.sh` copies the build, the launcher, `docs/` and the processed assets under a
prefix (default `~/.local`), writes a systemd user unit and enables it; `--rollback` removes
exactly what it wrote and puts back any file it replaced, `--status` lists the state,
`--no-enable` leaves the unit disabled. It never uses sudo.

`tools/check-g8.py` is the full G.8 run: a full-screen catcher window on the hero output,
200 characters typed and 10 points clicked through uinput while the overlay is live. It takes
over the keyboard focus and the pointer for about 30 s, and stops at once (exit status 3) when
somebody else is using them. `tools/focus-smoke.sh` is the part that injects nothing.

`--test-pattern` draws a calibration pattern (ramp, patch, one analytic emitter). It exists for
the pipeline tests and is not scene content.
