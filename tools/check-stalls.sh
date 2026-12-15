#!/bin/sh
# check-stalls.sh: CONTRACT 5.1 (v1.9 D-5). The overlay and side-flash
# surfaces are created, mapped and warmed at startup and stay dormant, so
# going live at C00 and C09 must not stall the GUI thread.
#
# Runs full silent sequences on the real outputs (about 27 s each) and passes
# when, in every run,
#   - no gap between two polls of the sequence clock exceeds one tick
#     (8.33 ms), anywhere in the sequence, C00 and C09 included;
#   - the dormant surfaces present no frame while dormant.
# With -c the old behaviour (map on demand) is run once for comparison; its
# result is reported and does not affect the exit status.
#
# Usage: tools/check-stalls.sh [-n RUNS] [-a ASSET_DIR] [-b BUILD_DIR] [-c] [-p]
#   -a   Phase 4 asset directory (default: assets/processed; empty = scaffold)
#   -p   draw the calibration pattern instead of the scene
set -eu
ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
RUNS=3; BUILD="$ROOT/build/src"; ASSETS=; COMPARE=; PATTERN=
while getopts n:a:b:cp opt; do
    case $opt in
        n) RUNS=$OPTARG ;; a) ASSETS=$OPTARG ;; b) BUILD=$OPTARG ;; c) COMPARE=1 ;; p) PATTERN=--test-pattern ;;
        *) sed -n '2,17p' "$0"; exit 2 ;;
    esac
done
BIN="$BUILD/plesetsk-topol-m"
[ -x "$BIN" ] || { echo "FAIL build $BIN first"; exit 2; }
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
fail=0
run() {  # $1 = log file, rest = extra arguments
    log=$1; shift
    set -- --no-audio --fire-after 4000 --quit-after-sequence $PATTERN "$@"
    [ -z "$ASSETS" ] || set -- "$@" --assets "$ASSETS"
    timeout 60 "$BIN" "$@" > "$log" 2>&1 || { echo "FAIL the run exited with status $?"; return 1; }
}
report() {  # $1 = log file; prints one line and returns 1 on a stall or a dormant frame
    python3 - "$1" <<'PY'
import re, sys
log = open(sys.argv[1]).read()
m = re.search(r"STALLS over 8.33 ms on the GUI thread: (\d+)\s*(\(.*\))?", log)
g = re.search(r"longest clock gap ([\d.]+) ms after tick (\d+)", log)
if not m or not g:
    print("FAIL the sequence did not report its end"); sys.exit(1)
stalls = int(m.group(1))
dormant = sum(int(x) for x in re.findall(r"FRAMES before launch: ptm-(?:overlay|side)\S* total=\d+ dormant=(\d+)", log))
dormant += sum(int(x) for x in re.findall(r"FRAMES ptm-(?:overlay|side)\S* total=\d+ dormant=(\d+)", log))
frames = dict(re.findall(r"FRAMES (ptm-(?:widget|overlay)) total=(\d+)", log))
cost = re.search(r"SCENE state and bindings per tick on the GUI thread: mean ([\d.]+) ms, longest ([\d.]+) ms", log)
near = [t for t in map(int, re.findall(r"ms after tick (\d+)", m.group(2) or "")) if t <= 2 or 1184 <= t <= 1190]
ok = stalls == 0 and dormant == 0
print(("PASS" if ok else "FAIL"),
      f"stalls over 8.33 ms: {stalls} (at C00 or C09: {len(near)}), longest clock gap {g.group(1)} ms after tick {g.group(2)},",
      f"frames presented while dormant: {dormant}, widget/overlay frames {frames.get('ptm-widget', '?')}/{frames.get('ptm-overlay', '?')} of 2542 ticks"
      + (f", scene cost per tick mean {cost.group(1)} ms, longest {cost.group(2)} ms" if cost else ""))
if m.group(2): print("     ", m.group(2))
sys.exit(0 if ok else 1)
PY
}
i=1
while [ "$i" -le "$RUNS" ]; do
    printf 'run %d: ' "$i"
    if run "$T/run$i.log"; then report "$T/run$i.log" || fail=1; else fail=1; fi
    i=$((i + 1))
done
if [ -n "$COMPARE" ]; then
    printf 'comparison, surfaces mapped on demand (not counted): '
    if run "$T/cmp.log" --map-on-demand; then report "$T/cmp.log" || true; fi
fi
[ $fail = 0 ] && echo "OK no GUI-thread stall over 8.33 ms; dormant surfaces stayed dormant" || { echo "check-stalls FAILED"; exit 1; }
