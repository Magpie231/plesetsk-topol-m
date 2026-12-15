#!/bin/sh
# snap-stage.sh: native 4K verification (CONTRACT 5.1, gate G.6 resolution part).
#
# Asserts, and exits non-zero on any mismatch:
#   1. the hero output mode is 3840x2160@120 and its scale is 1;
#   2. the widget's surface buffer is 3840x2160;
#   3. the offline frame(t) render is 3840x2160.
# Then writes the still for the requested tick.
#
# Usage: tools/snap-stage.sh [-t TICK] [-o OUT.png] [-e OUT.exr] [-p] [-b BUILD_DIR]
#   -p   draw the calibration pattern (the scaffold has no scene content yet)
set -eu
ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
TICK=0; OUT=; EXR=; PATTERN=; BUILD="$ROOT/build/src"
while getopts t:o:e:pb: opt; do
    case $opt in
        t) TICK=$OPTARG ;; o) OUT=$OPTARG ;; e) EXR=$OPTARG ;; p) PATTERN=--test-pattern ;; b) BUILD=$OPTARG ;;
        *) sed -n '2,12p' "$0"; exit 2 ;;
    esac
done
BIN="$BUILD/plesetsk-topol-m"
[ -x "$BIN" ] || { echo "FAIL build $BIN first: cmake -S src -B build/src -G Ninja && cmake --build build/src"; exit 2; }
[ -n "$OUT" ] || OUT="$ROOT/qa/phase05/stage_t$(printf %04d "$TICK").png"
mkdir -p "$(dirname "$OUT")"
fail=0
check() { if [ "$2" = "$3" ]; then echo "PASS $1: $2"; else echo "FAIL $1: got '$2', want '$3'"; fail=1; fi; }

# The hero output name comes from the canonical anchors block, not from here.
HERO=$("$BIN" --dump-cues 2>&1 | sed -n 's/.* canvas \([^ ]*\) 3840 x 2160.*/\1/p')
[ -n "$HERO" ] || { echo "FAIL cannot read the hero output from docs/CONTRACT.md"; exit 1; }

# 1. Output mode and scale, from KScreen.
python3 - "$HERO" <<'PY' || fail=1
import json, subprocess, sys
hero = sys.argv[1]
outs = json.loads(subprocess.check_output(["kscreen-doctor", "-j"]))["outputs"]
o = next((o for o in outs if o["name"] == hero), None)
if o is None:
    print(f"FAIL output {hero} not found"); sys.exit(1)
m = next(m for m in o["modes"] if m["id"] == o["currentModeId"])
mode = f'{m["size"]["width"]}x{m["size"]["height"]}@{round(m["refreshRate"])}'
ok = mode == "3840x2160@120" and o["scale"] == 1
print(("PASS" if mode == "3840x2160@120" else "FAIL"), f"{hero} mode: {mode} (want 3840x2160@120)")
print(("PASS" if o["scale"] == 1 else "FAIL"), f"{hero} scale: {o['scale']} (want 1)")
sys.exit(0 if ok else 1)
PY

# 2. Surface buffer: map the widget for one frame and read its report.
REPORT=$(timeout 10 "$BIN" --probe 2>&1 | grep 'REPORT role=ptm-widget' || true)
[ -n "$REPORT" ] || { echo "FAIL the widget did not map (is this a Wayland session with layer-shell?)"; exit 1; }
field() { echo "$REPORT" | sed -n "s/.* $1=\([^ ]*\).*/\1/p"; }
check "widget output" "$(field output)" "$HERO"
check "widget surface buffer" "$(field buffer)" "3840x2160"
check "widget device pixel ratio" "$(field dpr)" "1"
echo "INFO $(echo "$REPORT" | sed 's/.*backend=/backend=/')"
echo "$REPORT" | grep -q 'hdr=yes' || echo "FINDING no HDR swap chain: SDR fallback in use (CONTRACT 1.2)"

# 3. Offline frame(t).
set -- --offline --tick "$TICK" --out "$OUT" $PATTERN
[ -z "$EXR" ] || set -- "$@" --exr "$EXR"
LINE=$("$BIN" "$@" 2>/dev/null | grep '^frame ') || { echo "FAIL offline render"; exit 1; }
check "offline frame(t) size" "$(echo "$LINE" | sed -n 's/.* size=\([^ ]*\).*/\1/p')" "3840x2160"
check "PNG size on disk" "$(python3 -c 'import sys;from PIL import Image;print("%dx%d"%Image.open(sys.argv[1]).size)' "$OUT")" "3840x2160"
echo "INFO tick $TICK -> $OUT  sha256 $(sha256sum "$OUT" | cut -d' ' -f1)"

[ $fail = 0 ] && echo "PASS snap-stage: native 3840x2160 throughout" || { echo "FAIL snap-stage"; exit 1; }
