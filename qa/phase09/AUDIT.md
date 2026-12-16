# Phase 9 independent audit · WO-020

**Astra 6.3 · 16 December 2026 · `f891f09f709db3d12b12a3d047acf44bc40e86ce` · HOLD.** The silent mix and package tests passed. The default probe crashed on shutdown. G.10 remains pending.

## Silent checks

`python3 tools/check-audio.py --keep /tmp/wo020` passed 23/23, including the six remastered placements, silent fallback and daemon loss. The monitor captured all 956,732 mix frames with maximum sample error 3.73e−9. FFmpeg `ebur128=peak=true` on the null-sink monitor measured **−2.9 dBTP** against the −1.0 limit. Recording SHA256 was `1bb0f3794e3162e36647064d0e5f67c258f45522ee5217c1f0cb358bbe871f0a`. PipeWire clock.min-quantum was 1024 before and after. No audible DAC playback was used.

`test_audio --dump` and CTest passed. The deterministic visual impulse lasted 18 ticks (150 ms) and peaked at 2.151 px, below 4 px.

The silent `--audio-probe` logged **32.0 ms** then exited 139. The QSGRenderThread fault at executable offset 0x4edb2 resolves to QHash detachment copying Surfaces::Count. The direct frameSwapped callback captures the surface manager and the parentless views can outlive its counters. Repeating with `QSG_RENDER_LOOP=basic` returned 32.0 ms and exit 0. The threaded teardown still needs a fix on the audited branch.

## Scratch installation

I isolated XDG_CONFIG_HOME and XDG_STATE_HOME, seeded a prior executable and unrelated file, and ran `tools/install.sh --prefix /tmp/wo020/install/prefix -b /tmp/wo020/target/build/src`. Status reported 173 files, zero missing and one prior file preserved. `systemd-analyze --user verify` accepted the unit. The installed executable's tick-zero PNG matched the audited GL render byte for byte. Rollback removed 173 files and restored the previous executable. Status returned to uninstalled and the complete file and link hash inventory matched the starting inventory.

I sign these results. Capture-derived A/V timing and the G.10 acoustic loopback remain reserved for a user-approved audible Phase 10 session.
