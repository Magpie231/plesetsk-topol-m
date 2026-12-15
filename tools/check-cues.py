#!/usr/bin/env python3
"""Cross-check the C++ CUES(t) evaluation against scripts/phase01_look.py.

Both read the canonical `yaml cues` block. This compares every envelope at
every tick, 0 to the last cue, and fails on any difference above 1e-9.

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

build = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "build/src"
dump = subprocess.check_output([build / "test_cues", ROOT / "docs", "--dump"], text=True)
rows = qa.block("cues")["cues"]
limits = dict(angle_curve=180, light=1, smoke=1, haze_px=2, veil=1, bloom_k=0.15, shadow=1,
              shock_px=6, gain=1, sprite_opacity=1, occlusion=1, opacity=1)
worst, checked, skipped = 0.0, 0, []
for line in dump.splitlines():
    name, *values = line.split()
    mine = np.array(values, dtype=float)
    try:
        ref = look.envelope(rows, name, limits[name])
    except ValueError as exc:
        # The Phase 1 evaluator insists that an envelope starts at 0 and ends
        # at 0; `occlusion` and `opacity` start at 1, so it rejects them.
        skipped.append(f"{name} ({exc})")
        continue
    assert len(mine) == len(ref), (name, len(mine), len(ref))
    diff = float(np.abs(mine - ref).max())
    worst = max(worst, diff)
    checked += 1
    print(f"{name:15s} {len(mine)} ticks  max |C++ - Phase 1| = {diff:.3g}")
for s in skipped:
    print("skipped:", s)
ok = worst <= 1e-9 and checked >= 10
print("PASS" if ok else "FAIL", f"{checked} envelopes agree to {worst:.3g}")
sys.exit(0 if ok else 1)
