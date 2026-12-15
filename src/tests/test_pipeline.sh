#!/bin/sh
# Offline pipeline tests: premultiplied round trip, bloom energy, HDR headroom,
# frame size and determinism. Usage: test_pipeline.sh <plesetsk-topol-m binary>
set -eu
BIN=$1
T=$(mktemp -d)
trap 'rm -rf "$T"' EXIT
fail=0

"$BIN" --roundtrip 2>/dev/null | tee "$T/rt" ; grep -q FAIL "$T/rt" && fail=1
[ "$(grep -c PASS "$T/rt")" = 2 ] || fail=1

# Bloom must not add or remove energy (CONTRACT 3.3, gate G.7: within 2 %).
off=$("$BIN" --offline --test-pattern --bloom-k 0 --stats 2>/dev/null | sed -n 's/.*luminance_sum=\([0-9.]*\) peak=\([0-9.]*\)/\1 \2/p')
on=$("$BIN" --offline --test-pattern --bloom-k 0.15 --stats 2>/dev/null | sed -n 's/.*luminance_sum=\([0-9.]*\) peak=\([0-9.]*\)/\1 \2/p')
echo "bloom off: sum peak = $off"
echo "bloom on : sum peak = $on"
python3 - $off $on <<'PY' || fail=1
import sys
s0, p0, s1, p1 = map(float, sys.argv[1:])
r = s1 / s0
print(f"bloom energy ratio {r:.5f} (must be within 0.98 .. 1.02)")
print(f"scene-linear peak before bloom {p0:.3f} (HDR headroom needs > 1.0)")
sys.exit(0 if 0.98 <= r <= 1.02 and p0 > 1.0 else 1)
PY

# Native-size frame, twice: same tick must give the same bytes.
"$BIN" --offline --test-pattern --tick 1301 --out "$T/a.png" 2>/dev/null
"$BIN" --offline --test-pattern --tick 1301 --out "$T/b.png" 2>/dev/null
python3 - "$T/a.png" "$T/b.png" <<'PY' || fail=1
import sys, hashlib
from PIL import Image
a, b = sys.argv[1:]
size = Image.open(a).size
same = hashlib.sha256(open(a, 'rb').read()).digest() == hashlib.sha256(open(b, 'rb').read()).digest()
print(f"offline frame {size[0]}x{size[1]}, repeat render identical: {same}")
sys.exit(0 if size == (3840, 2160) and same else 1)
PY

[ $fail = 0 ] && echo "OK pipeline" || { echo "pipeline FAILED"; exit 1; }
