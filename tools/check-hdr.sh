#!/bin/sh
# check-hdr.sh: is HDR output really negotiated on the hero output? (CONTRACT 1.2)
#
# Qt reporting an HDR swap chain is not enough: the compositor must also be
# told how to read the buffers. This maps the widget for one frame with
# WAYLAND_DEBUG and checks, on the wire, that
#   - the buffers are FP16 (DRM format AB4H),
#   - an image description with sRGB primaries and the extended-linear
#     transfer function was created and reported ready by the compositor,
#   - it was set on the widget's surface.
# Exits non-zero if any of these is missing.
# Usage: tools/check-hdr.sh [BUILD_DIR]
set -eu
ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
BIN="${1:-$ROOT/build/src}/plesetsk-topol-m"
LOG=$(mktemp); trap 'rm -f "$LOG"' EXIT
WAYLAND_DEBUG=1 timeout 10 "$BIN" --probe >"$LOG" 2>&1 || { echo "FAIL the widget did not map"; exit 1; }
fail=0
grep 'REPORT role=ptm-widget' "$LOG" | sed 's/.*REPORT /REPORT /'
has() { if grep -qE -- "$2" "$LOG"; then echo "PASS $1"; else echo "FAIL $1"; fail=1; fi; }
has "Qt swap chain is extended linear sRGB"            'swapchain="HDRExtendedSrgbLinear'
has "buffers are FP16 (AB4H)"                          'create_immed\(new id wl_buffer#[0-9]+, 3840, 2160, 1211384385'
has "image description: sRGB primaries"                'set_primaries_named\(1\)'
has "image description: extended linear transfer"      'set_tf_named\(5\)'
has "compositor accepted the image description"        'wp_image_description_v1#[0-9]+\.ready'
has "image description set on a surface"               'wp_color_management_surface_v1#[0-9]+\.set_image_description'
[ $fail = 0 ] && echo "PASS HDR output negotiated and tagged" || { echo "FINDING HDR not fully negotiated: SDR fallback (CONTRACT 1.2)"; exit 1; }
