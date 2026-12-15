# TIMELINE_CUES — Deterministic `CUES(t)` Schema

> **Status:** schema v1.1, proposed widget reset · 2026-12-15. **Values are locked in Phase 1** (owner:
> Astra 6.3; the lead merges). Governing rules: [`CONTRACT.md`](CONTRACT.md) §0.2, §3.6, §8.
> The `yaml cues` block in §4 is canonical and machine-read by `src/`, `tools/` and `scripts/`.
> Nothing may keep a hand-edited copy.

---

## 1. Clocks

| Clock | Definition |
|---|---|
| **Widget clock `t`** | Seconds since **C00** (Click 2 commit, after the latency compensation in CONTRACT §8), on the monotonic clock. Canonical unit: the integer **tick** at **120 Hz**. Seconds = tick / 120. One tick = 8.333 ms. |
| **Reference clock** | `aLLJIVimP7M` at **25 fps** (verified 2026-12-15, 1280×720). One reference frame = 40 ms ≈ 4.8 ticks. Positions are written as a **frame index** (0-based, from `ffprobe`) plus `mm:ss.fff`. |

**Precision:** a timestamp measured from the reference is good to ±½ frame (±20 ms). A cue
derived from it is quantised to the nearest tick. Its tolerance is listed per cue, and is never
tighter than ±3 ticks unless the cue was measured from audio (§3).

## 2. The multi-angle problem (read before measuring)

The primary reference is an **edited, multi-angle** cut. The same moment can appear in several
shots, and time jumps at every cut. The widget, however, is **one continuous fixed camera**.
Therefore:

1. Phase 1 first builds the **shot table** (§4 `shots`), marking every cut by frame index.
2. **An event's duration is measured inside one continuous shot only.** Never subtract
   timestamps across a cut.
3. The widget timeline is assembled by **chaining** durations from C00. Wherever two shots
   overlap the same event, the overlap is used to cross-check consistency, and the shots must
   agree within ±1 frame.
4. Each cue records the shot it was measured in (`ref.shot`). If a duration has no single
   continuous shot covering it, that cue is marked `derived: true` and the Phase 1 report
   explains the derivation.

## 3. Cue record schema

| Field | Type | Meaning |
|---|---|---|
| `id` | `Cnn` | Stable after lock. The v1.1 amendment moves the idle boundary to C17 before the first lock. |
| `name` | string | snake_case event name |
| `tick` | int \| null | Widget time in 120 Hz ticks. `null` = not yet locked (Phase 1). |
| `dur_ticks` | int \| null | Duration, for events that have one |
| `tol_ticks` | int | Allowed ± deviation in Phase 10 |
| `ref` | `{shot, frame, ts}` \| null | Where it was measured in `aLLJIVimP7M` |
| `derived` | bool | `true` if chained across shots (§2.4) |
| `anchor` | anchor ID \| null | From CONTRACT §5.3 |
| `params` | map | Cue parameters, e.g. emitter `(pos, radius, linear_intensity, kelvin)`, envelope keys, lid angle |
| `audio` | stem ID \| null | From CONTRACT §8 |
| `phase` | int | The build phase that implements the cue |

Rules:
- `tick` values are strictly non-decreasing in ID order, with C00 = 0.
- An audio-onset cue (`audio` set) is aligned on the stem's transient. Its tolerance is ±1 tick.
- Envelope parameters are keyed by tick and interpolated with a stated curve (`linear`,
  `smoothstep`, `hermite`). There is no implicit easing.

## 4. Canonical block

The event list and its order are fixed now, from launch physics and the CONTRACT UX
(§7.2). Timings, shots and parameters are **Locked in Phase 1**.

```yaml cues
schema: 1
version: 0                      # evidence revision, independent of schema
locked: false                   # Locked in Phase 1
clock: {tick_hz: 120, ref_fps: 25, ref_id: aLLJIVimP7M}
seeds:                          # fixed for determinism (CONTRACT §3.6); change = amendment
  sabots: 0x544F504D            # "TOPM"
  smoke:  0x504C4553            # "PLES"
  micro:  0x50555348            # idle micro-life
shots:
  - {id: S01, first_frame: 0,    last_frame: 308,  camera: "Low wide apron view, treeline across centre", use: [timing, colour, motion]}
  - {id: S02, first_frame: 309,  last_frame: 543,  camera: "Long lens across forest, tilts up to sky", use: [colour, motion]}
  - {id: S03, first_frame: 544,  last_frame: 706,  camera: "Ground-level wide angle, horizon at lower edge", use: [timing, colour, motion]}
  - {id: S04, first_frame: 707,  last_frame: 855,  camera: "Low clearing view framed by branches", use: [colour, motion]}
  - {id: S05, first_frame: 856,  last_frame: 1192, camera: "Elevated oblique wide angle, white edge at right", use: [timing, motion]}
  - {id: S06, first_frame: 1193, last_frame: 1562, camera: "Wide side view between towers", use: [colour, motion]}
  - {id: S07, first_frame: 1563, last_frame: 1651, camera: "Distant view across treetops, pale cloud", use: [colour, motion]}
  - {id: S08, first_frame: 1652, last_frame: 1652, camera: "Black end frame, no camera image", use: [timing]}
cues:
  - {id: C00, name: commit,                tick: 0,    dur_ticks: 0,    tol_ticks: 1, ref: null, derived: true,  anchor: A05_hover_trigger,    params: {},                         audio: a02_detent_thud,     phase: 6}
  - {id: C01, name: trigger_fade_out,      tick: 0,    dur_ticks: 24,   tol_ticks: 3, ref: null, derived: true,  anchor: A05_hover_trigger,    params: {curve: smoothstep},        audio: null,                phase: 6}
  - {id: C02, name: hydraulics_start,      tick: null, dur_ticks: null, tol_ticks: 3, ref: null, derived: false, anchor: A02_lid_hinge_axis,   params: {},                         audio: a03_hatch_hydraulics, phase: 6}
  - {id: C03, name: lid_unlatch,           tick: null, dur_ticks: null, tol_ticks: 3, ref: null, derived: false, anchor: A02_lid_hinge_axis,   params: {},                         audio: null,                phase: 6}
  - {id: C04, name: lid_swing_begin,       tick: null, dur_ticks: null, tol_ticks: 3, ref: null, derived: false, anchor: A02_lid_hinge_axis,   params: {angle_curve: []},          audio: null,                phase: 6}
  - {id: C05, name: lid_open_stop,         tick: null, dur_ticks: null, tol_ticks: 3, ref: null, derived: false, anchor: A02_lid_hinge_axis,   params: {angle_deg: 125, overshoot_deg: null}, audio: null,     phase: 6}
  - {id: C06, name: mortar_ejection,       tick: null, dur_ticks: null, tol_ticks: 1, ref: null, derived: false, anchor: A07_ignition_origin,  params: {eject_velocity_mps: null, shock_px_max: 6}, audio: a04_mortar_thump, phase: 6}
  - {id: C07, name: sabot_separation,      tick: null, dur_ticks: null, tol_ticks: 3, ref: null, derived: false, anchor: A06_sabot_spawn_ring, params: {count: null, radial_mps: null}, audio: null,        phase: 6}
  - {id: C08, name: hull_clears_collar,    tick: null, dur_ticks: null, tol_ticks: 3, ref: null, derived: false, anchor: A03_collar_rim,       params: {},                         audio: null,                phase: 6}
  - {id: C09, name: first_stage_ignition,  tick: null, dur_ticks: null, tol_ticks: 1, ref: null, derived: false, anchor: A07_ignition_origin,  params: {emitter: null, shock_px_max: 6}, audio: a05_motor_roar, phase: 7}
  - {id: C10, name: peak_ignition,         tick: null, dur_ticks: null, tol_ticks: 3, ref: null, derived: false, anchor: A07_ignition_origin,  params: {emitter: null, bloom_k: null, veil: true}, audio: a06_sub_bass, phase: 7}
  - {id: C11, name: plume_column_formed,   tick: null, dur_ticks: null, tol_ticks: 3, ref: null, derived: false, anchor: A07_ignition_origin,  params: {plume_lights: null},       audio: null,                phase: 7}
  - {id: C12, name: hull_exits_canvas_top, tick: null, dur_ticks: null, tol_ticks: 3, ref: null, derived: false, anchor: null,                 params: {},                         audio: null,                phase: 8}
  - {id: C13, name: emitter_fades,         tick: null, dur_ticks: null, tol_ticks: 3, ref: null, derived: false, anchor: A07_ignition_origin,  params: {curve: null},              audio: null,                phase: 7}
  - {id: C14, name: smoke_dissipation,     tick: null, dur_ticks: null, tol_ticks: 6, ref: null, derived: true,  anchor: null,                 params: {curve: null},              audio: null,                phase: 7}
  - {id: C15, name: heat_haze_fade,        tick: null, dur_ticks: null, tol_ticks: 6, ref: null, derived: true,  anchor: A03_collar_rim,       params: {haze_px_max: 2},           audio: null,                phase: 7}
  - id: C16
    name: lid_close
    tick: null
    dur_ticks: 120
    tol_ticks: 1
    ref: null
    derived: true
    anchor: A02_lid_hinge_axis
    params:
      curve: smoothstep
      angle_curve: [[0, 125], [120, 0]]  # local widget ticks, degrees, provisional art direction
    audio: a03_hatch_hydraulics
    phase: 6
  - {id: C17, name: return_to_idle,        tick: null, dur_ticks: 0,    tol_ticks: 6, ref: null, derived: true,  anchor: null,                 params: {},                         audio: null,                phase: 8}
```

C00 is tick zero. The shockwave and heat-haze caps remain 6 px and 2 px. The overlay
runs from C00 to C17 and the side flash from C09 to C12. The derived C16 animation
starts after both C14 and C15 finish. Its local keys run from the open pose (nominally
125°) back to the closed pose. C17 occurs at C16.tick + C16.dur_ticks.

## 5. Reference sample register (Phase 1 → Phase 4 hand-off)

Phase 1 also records the reference regions consumed by later phases, so that Phase 4 and the
Phase 10 audit sample exactly the same pixels.

| Use | Reference timestamps (brief) | Recorded per sample |
|---|---|---|
| Thermal LUT: blackbody core | peak-ignition frames (from C09/C10 shots) | shot, frame index, polygon in reference pixels, clipped-pixel % |
| Thermal LUT: sodium-orange mid-plume | **`00:24`, `00:30`** | as above |
| Thermal LUT: cooling ochre-brown smoke / outer billows | **`00:32`** | as above |
| Inner-fold incandescence vs cold outer billows (CONTRACT §3.1) | **`00:24`, `00:32`** | as above |
| Wet-puddle specular streak look | the shot with the best apron view during ignition | as above |
| Sabot count and trajectories | the C07 shot(s) | per-strip track, frame by frame |
| Lid angle curve | the C04–C05 shot | angle per frame, measured against `A02` |

```yaml samples
version: 0
locked: false
# Frame 600 lacks a developed mid-plume and inner fold. R02 and R03 are
# candidates from the same shot, pending review of the timestamp discrepancy.
samples:
  - {id: R01, use: lut_core, shot: S01, frame: 259, ts: "00:10.360", polygon_px: [[474,237],[703,208],[799,411],[544,488],[435,389]], clipped_pct: 100.000000}
  - {id: R02, use: lut_mid, shot: S03, frame: 614, ts: "00:24.560", polygon_px: [[728,537],[745,534],[763,562],[747,571]], clipped_pct: 0.000000}
  - {id: R03, use: fold, shot: S03, frame: 614, ts: "00:24.560", polygon_px: [[611,535],[631,531],[644,550],[630,566],[612,558]], clipped_pct: 0.000000}
  - {id: R04, use: lut_mid, shot: S04, frame: 750, ts: "00:30.000", polygon_px: [[500,577],[511,570],[523,587],[506,594]], clipped_pct: 0.000000}
  - {id: R05, use: lut_smoke, shot: S04, frame: 800, ts: "00:32.000", polygon_px: [[934,381],[979,367],[1019,406],[1038,466],[974,486],[941,444]], clipped_pct: 0.000000}
  - {id: R06, use: fold, shot: S04, frame: 800, ts: "00:32.000", polygon_px: [[187,431],[239,416],[273,456],[261,510],[217,531],[179,482]], clipped_pct: 0.000000}
  - {id: R07, use: puddle, shot: S01, frame: 240, ts: "00:09.600", polygon_px: [[939,586],[995,577],[1041,576],[1018,593],[948,604]], clipped_pct: 0.000000}
```

## 6. Phase 1 lock procedure
1. `ffprobe` the local reference (see [`refs/README.md`](../refs/README.md)), and record the
   container fps, frame count and sha256 in the Phase 1 report.
2. Build `shots`. Measure every cue inside a single shot (§2). Fill `tick`, `dur_ticks`, `ref`
   and `params`.
3. Fill `samples` (§5) and the CONTRACT §5.3 `anchors`, scale and camera.
4. Set `version: 1` and `locked: true` in all three canonical blocks, then submit them together (CONTRACT changelog entry) for the
   lead to merge.
