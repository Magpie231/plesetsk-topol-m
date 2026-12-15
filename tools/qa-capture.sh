#!/bin/sh
# qa-capture.sh: Phase 10 screen and audio capture on KWin (CONTRACT 6, v1.7 D-1).
#
# Records the hero output through xdg-desktop-portal ScreenCast -> PipeWire ->
# GStreamer, with the default sink's monitor as audio, then verifies the file:
#   - video is 3840x2160, audio is 48 kHz stereo;
#   - every captured frame decodes, with zero decoder errors;
# and logs frame-interval statistics and the SHA-256. The capture time of
# every frame is written next to the file as OUT.frames.csv; use those times,
# not the container's, for timing work (see qa/phase09/PREP_AUDIO_CAPTURE.md). Exits non-zero if any
# check fails. It records whatever is on the output: start the widget first.
# KWin sends frames only when the screen changes, so a still screen yields few.
#
# The first run asks once, in the KDE share dialog, which screen to share.
#
# Usage: tools/qa-capture.sh [-s SECONDS] [-o OUT.mkv] [-c h265|av1] [-b KBPS] [-z]
#   -s  capture length, default 10
#   -o  output file, default ~/.cache/plesetsk-topol-m/qa-capture-<time>.mkv
#       (not /tmp: that is RAM on this host, and a 22 s capture is about 300 MB)
#   -b  video bitrate in kbit/s, default 100000
#   -z  also fail if any frame interval exceeds 12.5 ms (the Phase 10 rule)
set -eu
ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
SECONDS_=10; OUT=; CODEC=h265; KBPS=100000; STRICT=0
while getopts s:o:c:b:z opt; do
    case $opt in
        s) SECONDS_=$OPTARG ;; o) OUT=$OPTARG ;; c) CODEC=$OPTARG ;; b) KBPS=$OPTARG ;; z) STRICT=1 ;;
        *) sed -n '2,20p' "$0"; exit 2 ;;
    esac
done
[ -n "$OUT" ] || OUT="${XDG_CACHE_HOME:-$HOME/.cache}/plesetsk-topol-m/qa-capture-$(date +%Y%m%d-%H%M%S).mkv"
mkdir -p "$(dirname "$OUT")"
LOG=$(mktemp); trap 'rm -f "$LOG"' EXIT
fail=0
check() { if [ "$2" = "$3" ]; then echo "PASS $1: $2"; else echo "FAIL $1: got '$2', want '$3'"; fail=1; fi; }

# Hard limit: capture length plus time for consent and for the file to close.
if ! PYTHONUNBUFFERED=1 timeout -k 5 $((SECONDS_ + 90)) python3 -u "$ROOT/tools/qa_cast.py" \
        --seconds "$SECONDS_" --encode "$CODEC" --kbps "$KBPS" --out "$OUT" >"$LOG" 2>&1; then
    tail -n 6 "$LOG" | cut -c1-300
    echo "FAIL capture did not complete"; exit 1
fi
STATS=$(sed -n 's/^STATS //p' "$LOG")
[ -n "$STATS" ] || { echo "FAIL no statistics from the capture"; exit 1; }
stat() { printf '%s' "$STATS" | python3 -c "import json,sys; print(json.load(sys.stdin)['$1'])"; }

probe() { ffprobe -v fatal -select_streams "$1" -show_entries "stream=$2" -of csv=p=0 "$OUT" | head -1; }
check "video size" "$(probe v:0 width,height)" "3840,2160"
check "audio rate and channels" "$(probe a:0 sample_rate,channels)" "48000,2"
# ffmpeg's null muxer complains when two frames fall inside one of its own
# time units; that is about its output, not about decoding, and is left out.
check "decoder errors, video" "$(ffmpeg -v error -i "$OUT" -map 0:v -f null - 2>&1 | grep -vc 'non monotonically increasing dts to muxer' || true)" "0"
check "decoder errors, audio" "$(ffmpeg -v error -i "$OUT" -map 0:a -f null - 2>&1 | wc -l)" "0"
check "decoded frames = captured frames" \
    "$(ffprobe -v fatal -count_frames -select_streams v:0 -show_entries stream=nb_read_frames -of csv=p=0 "$OUT")" "$(stat frames)"
check "encoded frames = captured frames" "$(stat encoded_frames)" "$(stat frames)"

check "frames whose lost timestamp was restored" "$(stat pts_repaired)" "$(stat encoded_without_pts)"
echo "INFO timestamps restored after h265parse: $(stat pts_repaired), of which approximate: $(stat pts_repaired_approximately)"
echo "INFO stream: $(stat caps | cut -c1-110)"
echo "INFO frames $(stat frames) in $(stat seconds) s = $(stat fps) fps; interval median $(stat interval_ms_median) ms, max $(stat interval_ms_max) ms"
echo "INFO intervals over 12.5 ms: $(stat late_intervals) ($(stat late_percent) %)"
[ "$STRICT" = 0 ] || check "late intervals (Phase 10 allows none)" "$(stat late_intervals)" "0"
echo "INFO $OUT  $(du -m "$OUT" | cut -f1) MB  sha256 $(sha256sum "$OUT" | cut -d' ' -f1)"
[ $fail = 0 ] && echo "PASS qa-capture" || { echo "FAIL qa-capture"; exit 1; }
