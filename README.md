# plesetsk-topol-m

A 1:1 photorealistic KDE Plasma 6 desktop widget of an **RT-2PM2 Topol-M** silo launch at
**Plesetsk Cosmodrome**. It is rendered live in Qt6/QML with qsb GLSL shaders at native
4K / 120 Hz HDR, and breaks out over the desktop through a click-through Wayland layer-shell
overlay.

> **Status: Phase 1 signed off (Contract v1.5); Phases 2 & 3 unblocked.** Reference dissection,
> locked `CUES(t)` (`C00`–`C17`), S01 anchors/camera solve (`px_per_m = 162.9`), and sample
> register (`R01`–`R09`) are audited by Fable (`qa/phase01/AUDIT.md`) and merged to `main`.
> - **Production Bible:** **[`docs/CONTRACT.md`](docs/CONTRACT.md)** (where anything disagrees, the contract wins).
> - **Active Work Orders (for all agents):** **[`docs/WORK_ORDERS.md`](docs/WORK_ORDERS.md)** — scan `origin/main:docs/WORK_ORDERS.md` for `OPEN` work orders assigned to your role.

## What it does

- **Idle:** a soft-feathered, borderless, blue-noise-dithered vignette of the wet, overcast
  Plesetsk silo pad on DP-1 melts into the wallpaper. Idle micro-life keeps it alive.
- **Trigger:** hovering the bottom-right corner fades in a brushed-steel Russian toggle housing.
  **Click 1** flips up the red safety guard with a mechanical clack and reveals the backlit
  **`ПУСК`** switch. **Click 2** lands with a heavy detent thud and fires the launch.
- **Launch:** hydraulic blast-lid swing (~125°), cold-launch (mortar) ejection, curved black
  sabot strips on ballistic arcs, collar-level solid-fuel fireball, and a self-shadowed
  ochre-grey smoke column. The effects include 3-layer HDR bloom, GGX wet-puddle specular, and
  1-bounce relighting.
- **Breakout:** a transient full-screen overlay on DP-1, click-through and focus-free, carries
  the hull, sabots, bloom, smoke and an amber light spill over open windows and panels. The
  inner edges of the side monitors flash at ignition. Audio is locked to the cue timeline
  through PipeWire.

| Reference | |
|---|---|
| Primary (visual + timing) | <https://www.youtube.com/watch?v=aLLJIVimP7M>: Russian MoD multi-angle Plesetsk Topol-M launch |
| Secondary | <https://en.wikipedia.org/wiki/File:Sarmat-launch.webm> |

## Target platform

Debian `forky/sid` · KDE Plasma 6.7+ (Wayland) · Qt 6 QML + `/usr/lib/qt6/bin/qsb` · LayerShellQt ·
PipeWire · AMD RX 7900 XT · Ryzen 7 9800X3D

| Output | Mode | Role |
|---|---|---|
| `DP-1` | 3840×2160 @ 120 Hz, HDR | Hero: widget + breakout overlay |
| `HDMI-A-1` | 1920×1080 landscape (left of DP-1) | Inner-edge ignition flash |
| `DP-2` | 1080×1920 portrait (right of DP-1) | Inner-edge ignition flash |

Side-monitor geometry is read at runtime. The table shows the host as measured on 2026-12-15
(CONTRACT §0.3).

## Repository layout & ownership

```text
plesetsk-topol-m/
├── README.md
├── .gitignore
├── docs/
│   ├── CONTRACT.md              # Production Bible: standards, paths, anchors, Ban List, Done Means
│   ├── TIMELINE_CUES.md         # Deterministic CUES(t) schema (locked in Phase 1)
│   ├── QA_GATES.md              # Pass/Fail sign-off checklists, Phases 1–10
│   └── WORK_ORDERS.md           # Lead dispatch board: OPEN / IN_REVIEW / DONE agent work orders
├── refs/
│   └── README.md                # Reference URLs + local fetch commands (media gitignored)
├── assets/
│   ├── raw_plates/              # Astra 6.3 (per v1.6): shadowless #000000 matte plates + Master Key Art
│   ├── motion_studies/          # Gemini (Neon): smoke/sabot motion studies (binaries gitignored)
│   ├── processed/               # Astra 6.3: 4K premultiplied RGBA, PBR, curl/6-way maps, HDR LUT
│   └── audio/                   # Phase 2 PipeWire foley stems
├── scripts/                     # Astra 6.3: process_plates.py, verify_assets.py, bakers
├── src/                         # Fable: Qt6 QML, qsb GLSL, layer-shell breakout, PipeWire audio
├── tools/                       # Fable: snap-stage.sh, qa-capture.sh, install.sh (--rollback)
└── qa/                          # Per-phase reports & sign-off (large captures gitignored)
```

**No agent edits outside its owned directories** (CONTRACT §5.2). `docs/`, `refs/README.md`,
this README and `.gitignore` belong to the project lead; changes to them go through a proposal
and the lead merges.

## Roadmap

| # | Phase | Owner | Gate |
|---|---|---|---|
| 1 | Frame-by-frame dissection of `aLLJIVimP7M`; lock `CUES(t)`, anchors, camera solve | Astra 6.3 / Lead | ☑ |
| 2 | Mastered foley stems + Neon smoke/sabot motion studies | Lead / Gemini (Neon) | ☐ |
| 3 | 4K-target `#000000` matte plates + peak-ignition Master Key Art | Astra 6.3 (v1.6) | ☐ |
| 4 | 4K processing, PBR stack, curl + 6-way maps, HDR thermal LUT, `ПУСК` typography, 4-background verify | Astra 6.3 | ☐ |
| 5 | Dormant 2.5D scene, dithered vignette, idle micro-life, native 4K still QA | Fable | ☐ |
| 6 | Guard state machine, ~125° lid swing, mortar ejection, ballistic sabots | Fable | ☐ |
| 7 | Fireball, self-shadowed smoke, 3-layer HDR bloom, GGX puddles, relighting, shockwave/haze | Fable | ☐ |
| 8 | Two-surface Wayland breakout, desktop light spill, side-monitor flash | Fable | ☐ |
| 9 | Frame-accurate PipeWire audio lock + 150 ms micro-impulse | Fable | ☐ |
| 10 | Native 4K/120 Hz capture audited against `aLLJIVimP7M` | Fable / Astra 6.3 | ☐ |

Each phase's Pass/Fail checklist and sign-off block is in
[`docs/QA_GATES.md`](docs/QA_GATES.md).

### Open items recorded at bootstrap
- **Phase 10 capture backend.** `wf-recorder` cannot capture on KWin, which has no
  wlr-screencopy protocol. A KWin-compatible backend must be chosen by amendment before Phase 10
  (CONTRACT §6).
- **`assets/audio/` owner.** Held by the lead until it is delegated (CONTRACT §5.2).

## Non-negotiables (summary; the full list is CONTRACT §5.4)

Linear FP16 lighting · AgX filmic tone mapping with HDR headroom · 256² blue-noise dithering on every
gradient · full PBR stack with GGX + Schlick (Blinn-Phong banned) · reference-sampled HDR thermal
LUT (hardcoded fire ramps banned) · alpha-dilated premultiplied sprites verified on 4 backgrounds ·
no generated text · no procedural architecture · no reference video at runtime · never steal focus ·
≤ 8.33 ms peak frame time at native 3840×2160.
