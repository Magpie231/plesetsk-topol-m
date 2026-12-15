# src: runtime scaffold (WO-007, Phase 5 preparation)

A standalone Qt 6 / QML application that creates its layer-shell surfaces through LayerShellQt
(CONTRACT §7.1). It holds no scene content yet: with no options every surface is transparent.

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
and embedded in the binary. CMake prints three "qml plugin … will not be linked" warnings on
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
| `app/noise.*` | Loads `assets/processed/bluenoise_256.png`; until it exists, a logged stand-in. |
| `qml/Pipeline.qml` | Shared chain: scene (linear RGBA16F) → bloom → AgX → encoding → dither. |
| `qml/Bloom.qml` | 13-tap down / tent up pyramid with the three layer weights. |
| `shaders/` | `output.frag` (bloom mix, AgX SDR and HDR, sRGB or extended-linear encoding, R2 blue-noise TPDF dither), `bloom_down.frag`, `bloom_up.frag`, `side_flash.frag`, and two test shaders. |
| `tests/` | `test_cues.cpp`, `test_audio.cpp`, `test_pipeline.sh`. |

## Run

```sh
build/src/plesetsk-topol-m                      # widget only, transparent
build/src/plesetsk-topol-m --probe              # map the widget, print its surface report, exit
build/src/plesetsk-topol-m --fire-after 1000 --quit-after-sequence   # one full C00 → C17 run
build/src/plesetsk-topol-m --offline --tick 1301 --out f.png --exr f.exr --stats
build/src/plesetsk-topol-m --audio-probe        # print the sink latency L_audio and exit
build/src/plesetsk-topol-m --no-audio --fire-after 1000 --quit-after-sequence   # silent run
build/src/plesetsk-topol-m --help
```

`--fire-after` also plays the Click 1 clack 600 ms before the launch, standing in for the
two-click guard until Phase 6. Audio checks that make no sound: `tools/check-audio.py`.

`--test-pattern` draws a calibration pattern (ramp, patch, one analytic emitter). It exists for
the pipeline tests and is not scene content.
