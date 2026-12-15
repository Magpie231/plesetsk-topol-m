#!/usr/bin/env python3
"""Cross-check the C++ CUES(t) evaluation, all 12 envelopes, every tick.

Ten envelopes are compared with scripts/phase01_look.py, which reads the same
canonical `yaml cues` block. That evaluator rejects `opacity` and `occlusion`
because they start at 1, so those two are compared with a second, independent
evaluator below that also applies the pre-cue defaults ratified in CONTRACT
v1.7 (TIMELINE_CUES section 4). The pre-cue values of all 12 are checked over
the 120 ticks before C00. Fails on any difference above 1e-9.

Usage: tools/check-cues.py [BUILD_DIR]
"""
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import phase01_look as look  # noqa: E402  (read-only use of the Phase 1 evaluator)
import verify_phase01 as qa  # noqa: E402

PRE = 120  # ticks dumped before C00
build = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "build/src"
dump = subprocess.check_output([build / "test_cues", ROOT / "docs", "--dump"], text=True)
rows = qa.block("cues")["cues"]
tick_of = {r["id"]: r["tick"] for r in rows}
end = rows[-1]["tick"]
limits = dict(angle_curve=180, light=1, smoke=1, haze_px=2, veil=1, bloom_k=0.15, shadow=1,
              shock_px=6, gain=1, sprite_opacity=1)


def default_before(name, tick):
    """Pre-cue defaults, CONTRACT v1.7."""
    if name == "opacity":
        return 1.0
    if name == "occlusion" and tick >= tick_of["C06"]:
        return 1.0
    return 0.0


def independent(name):
    """Per-cue local keys, smoothstep per pair, endpoints held, defaults before."""
    out = np.empty(PRE + end + 1)
    for i, tick in enumerate(range(-PRE, end + 1)):
        v = default_before(name, tick)
        for r in rows:
            keys = r["params"].get(name)
            if not isinstance(keys, list):
                continue
            local = tick - r["tick"]
            if local < keys[0][0]:
                break
            if local >= keys[-1][0]:
                v = keys[-1][1]
                continue
            for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
                if t0 <= local < t1:
                    x = (local - t0) / (t1 - t0)
                    if r["params"]["curve"] == "smoothstep":
                        x = x * x * (3 - 2 * x)
                    v = v0 + (v1 - v0) * x
        out[i] = v
    return out


worst, checked = 0.0, 0
for line in dump.splitlines():
    name, *values = line.split()
    mine = np.array(values, dtype=float)
    assert len(mine) == PRE + end + 1, (name, len(mine))
    ref = independent(name)
    how = "independent evaluator"
    if name in limits:
        phase1 = look.envelope(rows, name, limits[name])
        assert len(phase1) == end + 1
        d1 = float(np.abs(ref[PRE:] - phase1).max())
        assert d1 <= 1e-9, f"{name}: the two reference evaluators disagree by {d1}"
        how = "Phase 1 evaluator + independent evaluator"
    diff = float(np.abs(mine - ref).max())
    worst = max(worst, diff)
    checked += 1
    pre = sorted(set(mine[:PRE]))
    print(f"{name:15s} {len(mine)} ticks  max |C++ - reference| = {diff:.3g}  before C00: {pre}  ({how})")
ok = worst <= 1e-9 and checked == 12
print("PASS" if ok else "FAIL", f"{checked} of 12 envelopes agree to {worst:.3g}")
sys.exit(0 if ok else 1)
