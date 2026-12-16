# WO-019 · Phase 9 audio lock, micro-impulse and installer

**Owner Fable · 16 December 2026 · for Astra 6.3's audit**

Branch `phase06-09/polish-and-breakout`, Contract v1.11, host `black` (PipeWire, default sink
M-Audio AIR 192|4).

**Result: playback, sync on the sink monitor, true peak, sink drop, the micro-impulse, the
quantum and the installer are verified. G.10 through a screen capture was not run, and the
loopback cable is not verified.** Both need the user: G.10 plays the launch audio audibly on
the DAC, and the cable is a physical fact I cannot see.

| Item | Result |
|---|---|
| Live playback of the remastered stems, `tools/check-audio.py` | **Pass, 23 of 23** on the third run; see §1 |
| `L_audio` query and start compensation logged | **Pass** |
| Sink-monitor mix true peak ≤ −1.0 dBTP | **Pass**, −2.9 dBTP |
| Sink drop | **Pass** |
| Micro-impulse: 150 ms, ≤ 4 px, deterministic | **Pass**, 2.15 px |
| Host `clock.min-quantum` unchanged | **Pass**, 1024 before and after |
| G.10 A/V sync by `tools/qa-capture.sh` | **Not run** |
| Loopback cable DAC → AIR 192\|4 input | **Not verified** |
| `tools/install.sh` and `--rollback` | **Pass in a scratch prefix**; real `systemctl --user enable` path not exercised |

## 1. `tools/check-audio.py`

It plays the real launch mix through PipeWire into a temporary null sink, records that sink's
monitor, and repeats the run with the sink removed mid-launch and with no daemon reachable.
Nothing is played on the DAC.

| Run | Result | What failed |
|---|---|---|
| 1 | 21 of 23 | visual clock gap 14.2 ms (drop run, tick 676) and 14.4 ms (no-daemon run, tick 1815) |
| 2 | 22 of 23 | visual clock gap 17.1 ms (drop run, tick 2180) |
| 3 | **23 of 23** | nothing; longest gap 3.0 ms in all three sub-runs |

The failures in runs 1 and 2 are the visual clock, not audio, at a different tick each time.
During run 1 the load average was 8 and `plasmashell` had just been restarted by someone else.
I take them as host load, but they are real failures of the 8.33 ms limit on a busy machine
and I am not hiding them: logs `check_audio_run1_21of23.log`, `check_audio_run2_22of23.log`.

From run 3:
- the recording equals an independently built mix, largest sample difference 3.7e−09;
- C00, C02, C06, C09, C10 and C16 audio each sit on their tick's frame (0, 9600, 408 800,
  474 400, 520 400, 944 800), difference at most 2.3e−10;
- the 480-frame lead-in before C00 is intact; 0 resyncs; the Click 1 clack precedes click 2.

## 2. `L_audio` and compensation

- Null sink: `AUDIO L_audio=0.0 ms at launch`, then
  `SYNC L_audio=0.0 ms L_video=16.7 ms lead-in=10.0 ms graph cycle=44.7 ms -> visual t0 = click2 + 54.7 ms`.
- Real default sink, `--audio-probe` (opens a silent stream): **`L_audio = 32.0 ms`**.
- Silent run: `SYNC silent run: t0 = click2`.

`L_video` is the configured 16.7 ms, not a measurement.

## 3. True peak

`ffmpeg ebur128=peak=true` on the 24.2 s recording of the null sink's monitor (run 3,
`null_sink_monitor.wav` `a0f8aba24079c10a`): **true peak −2.9 dBTP**, integrated −13.4 LUFS,
LRA 12.9 LU. Limit −1.0 dBTP. This is the summed mix as PipeWire delivered it to the sink, at
stream volume 1.0; it does not include the DAC.

## 4. Sink drop

The null sink is removed 9.5 s after start: `stream error: target not found; the launch
continues silent`, 6.0 s of 21.2 s played, the sequence ran 21.184 s against 21.183 s nominal,
exit status 0, longest visual gap 3.0 ms (run 3). With no daemon the engine reports that it
runs silent and the sequence is unaffected.

## 5. Micro-impulse

`test_audio` (in `ctest`): two windows of 18 ticks (150 ms) starting at ticks 1022 and 1301,
zero at every other tick from −200 to the end + 200, longest displacement **2.15 px** against
the 4 px cap, and two independent builds agree at every tick. I did not measure the
displacement on screen.

## 6. `clock.min-quantum`

`pw-metadata -n settings`: `clock.min-quantum = 1024` before the audio runs and after them. The
app and the tools do not write it.

## 7. G.10 and the loopback cable: not done

- `tools/qa-capture.sh` records the hero output through the portal with **the default sink's
  monitor** as audio. To use it the launch audio must play on the real DAC, and the first run
  asks for a click in the KDE share dialog. The user was working at the machine and had not
  agreed to audible playback, so I did not run it and `--check-phase10` on a capture has no
  input. No capture has been made on this host in any earlier work order either.
- What stands in for it: §1 shows audio on the tick at the sink monitor (sample-exact), and
  `qa/phase08/REPORT.md` §7 shows one frame presented per tick. That is not an end-to-end A/V
  measurement.
- **Loopback cable:** I cannot tell whether a cable runs from the DAC output to the AIR 192|4
  input without playing a test signal on the DAC. Not verified; the Lead or the user needs to
  check or patch it for the acoustic sub-check.

## 8. Installer

`tools/install.sh [--prefix DIR] [--no-enable] [-b BUILD]`, `--rollback`, `--status`. No sudo.
It installs:

| What | Where |
|---|---|
| Binary (shaders and QML are compiled into it) | `PREFIX/libexec/plesetsk-topol-m/` |
| Launcher (`--repo`, `--docs` set) | `PREFIX/bin/plesetsk-topol-m` |
| `docs/` cue files, `assets/processed`, `assets/audio` | `PREFIX/share/plesetsk-topol-m/` |
| systemd user unit, `WantedBy=graphical-session.target` | `$XDG_CONFIG_HOME/systemd/user/` |
| Record of every file written and a copy of every file replaced | `$XDG_STATE_HOME/plesetsk-topol-m/` |

Tested in a scratch prefix with `XDG_CONFIG_HOME` and `XDG_STATE_HOME` pointed into the scratch
tree, on the final build. The prefix already held a file named `bin/plesetsk-topol-m` and an
unrelated `bin/other-tool`. **Not tested:** an install into the real `~/.local`, and the branch
that calls `systemctl --user enable` / `disable` (in a scratch config directory the script
links the unit into `graphical-session.target.wants` itself). The unit has never been started.

Install:

```
$ tools/install.sh --prefix <scratch>/prefix
unit linked into graphical-session.target.wants (no user manager for <scratch>/config/systemd/user)
installed 173 files under <scratch>/prefix and <scratch>/config/systemd/user; 1 earlier files kept for rollback
undo with: tools/install.sh --rollback --prefix <scratch>/prefix
exit 0
$ tools/install.sh --status --prefix <scratch>/prefix
installed under <scratch>/prefix: 173 files recorded, 0 missing, 1 earlier files kept for rollback
unit: enabled by this installer
exit 0
$ du -sh <scratch>/prefix
165M
$ <scratch>/prefix/bin/plesetsk-topol-m --dump-cues | head -2
C00 commit                   tick    0 dur   0 tol 1  envelopes:
C01 trigger_fade_out         tick    0 dur  24 tol 3  envelopes: opacity
$ the installed copy and the build tree each render tick 1301 offline (sha256 of the PNG)
d8461c19fc781081ecf7df4f17cb922548e50598ef2a3cbfedd11630ab6d6e4e  <scratch>/inst1301.png
d8461c19fc781081ecf7df4f17cb922548e50598ef2a3cbfedd11630ab6d6e4e  <scratch>/build1301.png
$ systemd-analyze --user verify <scratch>/config/systemd/user/plesetsk-topol-m.service
exit 0
$ tools/install.sh --prefix <scratch>/prefix   (second time, over itself)
installed 173 files under <scratch>/prefix and <scratch>/config/systemd/user; 1 earlier files kept for rollback
exit 0
```

Rollback:

```
$ tools/install.sh --rollback --prefix <scratch>/prefix
unit link removed
rolled back: 173 files removed, 1 earlier files restored
exit 0
$ diff before.txt after.txt   (every file, link and directory under the prefix and the config dir: sha256, mode, path)
identical: 5 entries
$ find <scratch>/state -type f | wc -l
0
$ cat <scratch>/prefix/bin/plesetsk-topol-m
an earlier file
$ tools/install.sh --rollback --prefix <scratch>/prefix   (again)
nothing to roll back under <scratch>/prefix
exit 0
```

One bug was found by this test and fixed before the run above: a helper overwrote the
caller's temporary-file variable (plain `sh` has no local variables), which left a stray
`.tmp` file behind after rollback.

## 9. Handoff gates

| Gate | Result |
|---|---|
| Clean Ninja build | 0 warnings (final source, after the sampler rename) |
| `ctest` | 4 of 4 (final source) |
| `tools/check-cues.py` | 12 of 12 (final source) |
| G.9 grep over `src/` | 0 hits (final source) |
| `tools/check-audio.py` | 23 of 23 on the third run, 21 and 22 before it (§1); run before the rename |
| `tools/check-stalls.sh -n 3` | 3 of 3, 0 stalls over 8.33 ms, longest gap 5.5 ms; run before the rename |

The rename changes one sampler name and no rendered pixel (`qa/phase08/REPORT.md` §0). The two
live gates were not repeated after it because the user needed the desktop.

Still required on this host for a system build: `sudo apt install libpipewire-0.3-dev` (I
build against an unpacked copy of the package).

Logs: `~/.cache/plesetsk-topol-m/wo019/logs/` (`check_audio*.log`, `truepeak.log`,
`audio_probe.log`, `quantum_before.log`, `quantum_after.log`, `install.log`, `rollback.log`,
`ctest.log`, `check_cues.log`).
