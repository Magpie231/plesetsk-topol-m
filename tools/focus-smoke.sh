#!/bin/sh
# focus-smoke.sh: gate G.8 smoke test for the scaffold (CONTRACT 7.3, Ban #7).
#
# Runs one full sequence (about 22 s) with an empty scene, so nothing is
# visible. Meanwhile a temporary KWin script reports every window activation,
# and WAYLAND_DEBUG records what the surfaces ask for. Passes when
#   - the active window never changes while the overlay is mapped,
#   - no surface ever gets wl_keyboard.enter or wl_pointer.enter,
#   - every layer surface sets keyboard interactivity 0,
#   - only the widget has a non-empty input region, and it is the A05 rect.
# It does not inject key presses or clicks: that needs an input-injection
# tool and belongs to the full G.8 run in Phase 8.
# Usage: tools/focus-smoke.sh [BUILD_DIR]
set -eu
ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
BIN="${1:-$ROOT/build/src}/plesetsk-topol-m"
T=$(mktemp -d); trap 'qdbus6 org.kde.KWin /Scripting org.kde.kwin.Scripting.unloadScript ptm-focusprobe >/dev/null 2>&1 || true; rm -rf "$T"' EXIT
cat > "$T/probe.js" <<'JS'
function rep(tag, w) {
    callDBus("org.ptm.FocusProbe", "/", "org.ptm.FocusProbe", tag, w ? String(w.resourceClass) : "none");
}
rep("initial", workspace.activeWindow);
workspace.windowActivated.connect(function (w) { rep("activated", w); });
JS
# Nobody owns org.ptm.FocusProbe; dbus-monitor sees the calls all the same.
timeout 40 dbus-monitor --session "interface='org.ptm.FocusProbe'" > "$T/monitor" 2>&1 &
sleep 0.5
id=$(qdbus6 org.kde.KWin /Scripting org.kde.kwin.Scripting.loadScript "$T/probe.js" ptm-focusprobe)
qdbus6 org.kde.KWin "/Scripting/Script$id" org.kde.kwin.Script.run
sleep 0.5
WAYLAND_DEBUG=1 timeout 32 "$BIN" --fire-after 1000 --quit-after-sequence > "$T/wl" 2>&1 || { echo "FAIL the sequence did not finish"; exit 1; }
sleep 0.5
fail=0
n() { grep -cE -- "$1" "$2" || true; }
check() { if [ "$2" = "$3" ]; then echo "PASS $1: $2"; else echo "FAIL $1: got $2, want $3"; fail=1; fi; }
check "active window at start" "$(grep -A1 'member=initial' "$T/monitor" | sed -n 's/.*string "\(.*\)"/\1/p' | head -1 | sed 's/..*/known/')" "known"
check "window activations during the sequence" "$(n 'member=activated' "$T/monitor")" 0
check "wl_keyboard.enter events" "$(n 'wl_keyboard#[0-9]+\.enter' "$T/wl")" 0
check "wl_pointer.enter events" "$(n 'wl_pointer#[0-9]+\.enter' "$T/wl")" 0
surfaces=$(n '-> zwlr_layer_shell_v1#[0-9]+\.get_layer_surface' "$T/wl")
check "layer surfaces with keyboard interactivity 0" "$(n '-> zwlr_layer_surface_v1#[0-9]+\.set_keyboard_interactivity\(0\)' "$T/wl")" "$surfaces"
check "keyboard interactivity other than 0" "$(n 'set_keyboard_interactivity\([1-9]' "$T/wl")" 0
check "non-empty input regions (the widget only)" "$(n '-> wl_region#[0-9]+\.add' "$T/wl")" 1
check "widget input region is A05" "$(sed -n 's/.*-> wl_region#[0-9]*\.add(\(.*\))/\1/p' "$T/wl")" "3360, 1836, 384, 216"
check "surfaces with an input region set" "$(n '-> wl_surface#[0-9]+\.set_input_region\(wl_region' "$T/wl")" "$surfaces"
grep -E 'ptm\.surface (overlay|.*side flash)' "$T/wl" | sed 's/^[0-9:.]* //'
[ $fail = 0 ] && echo "PASS focus smoke: $surfaces layer surfaces, focus untouched" || { echo "FAIL focus smoke"; exit 1; }
