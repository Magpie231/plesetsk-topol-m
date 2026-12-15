# TIMELINE_CUES — Deterministic `CUES(t)` Schema

> **Status:** schema v1.0, bootstrap · 2026-12-15. **Values are locked in Phase 1** (owner:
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
| `id` | `Cnn` | Stable ID, never renumbered. New cues take the next free number. |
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
locked: false                   # Locked in Phase 1
clock: {tick_hz: 120, ref_fps: 25, ref_id: aLLJIVimP7M}
seeds:                          # fixed for determinism (CONTRACT §3.6); change = amendment
  sabots: 0x544F504D            # "TOPM"
  smoke:  0x504C4553            # "PLES"
  micro:  0x50555348            # idle micro-life
shots: []                       # Phase 1: {id: S01, first_frame, last_frame, camera: "...", use: [timing|colour|motion]}
cues:
  - {id: C00, name: commit,                tick: 0,    dur_ticks: null, tol_ticks: 1, ref: null, derived: false, anchor: A05_hover_trigger,    params: {},                         audio: a02_detent_thud,     phase: 6}
  - {id: C01, name: trigger_fade_out,      tick: null, dur_ticks: null, tol_ticks: 3, ref: null, derived: false, anchor: A05_hover_trigger,    params: {curve: smoothstep},        audio: null,                phase: 6}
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
  - {id: C16, name: return_to_idle,        tick: null, dur_ticks: null, tol_ticks: 6, ref: null, derived: true,  anchor: null,                 params: {},                         audio: null,                phase: 8}
```

Fixed now from the CONTRACT, and not re-measured: C00 = 0; the lid stop angle ≈ 125°; the
shockwave cap (6 px) and heat-haze cap (2 px); the overlay mapping window C00 → C16; and the
side-flash window C09 → C12.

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
locked: false   # Locked in Phase 1
samples: []     # {id: R01, use: lut_core|lut_mid|lut_smoke|fold|puddle|sabot|lid, shot, frame, ts, polygon_px: [[x,y],...], clipped_pct}
```

## 6. Phase 1 lock procedure
1. `ffprobe` the local reference (see [`refs/README.md`](../refs/README.md)), and record the
   container fps, frame count and sha256 in the Phase 1 report.
2. Build `shots`. Measure every cue inside a single shot (§2). Fill `tick`, `dur_ticks`, `ref`
   and `params`.
3. Fill `samples` (§5) and the CONTRACT §5.3 `anchors`, scale and camera.
4. Set both `locked: true`, then submit them as one amendment (CONTRACT changelog entry) for the
   lead to merge.
