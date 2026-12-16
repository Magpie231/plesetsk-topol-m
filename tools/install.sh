#!/bin/sh
# install.sh: install the widget for the current user, or undo that.
#
#   tools/install.sh [-b BUILD_DIR] [--prefix DIR] [--no-enable]
#   tools/install.sh --rollback [--prefix DIR] [--no-enable]
#   tools/install.sh --status   [--prefix DIR]
#
# Nothing here needs root. Everything goes under the prefix (default
# ~/.local) and the user's systemd directory:
#
#   PREFIX/libexec/plesetsk-topol-m/plesetsk-topol-m   the binary (its shaders
#                                                      and QML are compiled in)
#   PREFIX/bin/plesetsk-topol-m                        launcher: runs the binary
#                                                      on the installed data
#   PREFIX/share/plesetsk-topol-m/docs/                CONTRACT.md, TIMELINE_CUES.md
#                                                      (the cues and anchors it parses)
#   PREFIX/share/plesetsk-topol-m/assets/processed/    Phase 4 textures
#   PREFIX/share/plesetsk-topol-m/assets/audio/        Phase 2 stems
#   $XDG_CONFIG_HOME/systemd/user/plesetsk-topol-m.service
#
# Unless --no-enable is given, the unit is enabled for graphical-session.target
# (it starts at the next login; start it now with
# `systemctl --user start plesetsk-topol-m`).
#
# Rollback restores what was there before the first install: every file this
# script wrote is removed, every file it replaced is put back from its backup,
# directories it created are removed if empty, and the unit is stopped and
# disabled if this script enabled it. The record of all that is kept in
# $XDG_STATE_HOME/plesetsk-topol-m/<prefix id>/.
set -eu

ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
NAME=plesetsk-topol-m
BUILD="$ROOT/build/src"
PREFIX="${HOME}/.local"
MODE=install
ENABLE=1

while [ $# -gt 0 ]; do
    case $1 in
        -b) BUILD=$2; shift 2 ;;
        --prefix) PREFIX=$2; shift 2 ;;
        --prefix=*) PREFIX=${1#--prefix=}; shift ;;
        --no-enable) ENABLE=0; shift ;;
        --rollback) MODE=rollback; shift ;;
        --status) MODE=status; shift ;;
        -h|--help) sed -n '2,27p' "$0"; exit 0 ;;
        *) echo "install.sh: unknown argument: $1" >&2; exit 2 ;;
    esac
done

[ "$(id -u)" -ne 0 ] || { echo "install.sh: run as the desktop user, not as root" >&2; exit 2; }
case $PREFIX in /*) ;; *) PREFIX="$PWD/$PREFIX" ;; esac

CONFIG="${XDG_CONFIG_HOME:-$HOME/.config}"
STATE_ROOT="${XDG_STATE_HOME:-$HOME/.local/state}/$NAME"
# One record per prefix, so that a trial install elsewhere never mixes with the real one.
STATE="$STATE_ROOT/$(printf '%s' "$PREFIX" | cksum | cut -d' ' -f1)"
MANIFEST="$STATE/files"          # one installed path per line
MADE_DIRS="$STATE/dirs"          # directories this script created, in creation order
BACKUP="$STATE/backup"           # replaced files, under their full path
UNIT_DIR="$CONFIG/systemd/user"
UNIT="$UNIT_DIR/$NAME.service"
DATA="$PREFIX/share/$NAME"
BIN="$PREFIX/libexec/$NAME/$NAME"
LAUNCHER="$PREFIX/bin/$NAME"

say() { printf '%s\n' "$*"; }

# systemctl is used only when the unit lives where the user's manager looks.
manager() {
    [ "$UNIT_DIR" = "$HOME/.config/systemd/user" ] || return 1
    command -v systemctl >/dev/null 2>&1 || return 1
    systemctl --user show-environment >/dev/null 2>&1
}

status() {
    if [ ! -f "$MANIFEST" ]; then say "not installed under $PREFIX"; return 0; fi
    n=$(wc -l < "$MANIFEST"); missing=0
    while IFS= read -r f; do [ -e "$f" ] || missing=$((missing + 1)); done < "$MANIFEST"
    kept=0; [ ! -d "$BACKUP" ] || kept=$(find "$BACKUP" -type f | wc -l)
    say "installed under $PREFIX: $n files recorded, $missing missing, $kept earlier files kept for rollback"
    if [ -f "$STATE/enabled" ]; then say "unit: enabled by this installer"; else say "unit: not enabled by this installer"; fi
}

# ---- rollback ---------------------------------------------------------------
rollback() {
    if [ ! -f "$MANIFEST" ]; then say "nothing to roll back under $PREFIX"; return 0; fi
    if [ -f "$STATE/enabled" ]; then
        if manager; then
            systemctl --user disable --now "$NAME.service" >/dev/null 2>&1 || true
            say "unit stopped and disabled"
        else
            rm -f "$UNIT_DIR/graphical-session.target.wants/$NAME.service"
            rmdir "$UNIT_DIR/graphical-session.target.wants" 2>/dev/null || true
            say "unit link removed"
        fi
    fi
    removed=0
    while IFS= read -r f; do
        if [ -e "$f" ] || [ -L "$f" ]; then rm -f "$f"; removed=$((removed + 1)); fi
    done < "$MANIFEST"
    restored=0
    if [ -d "$BACKUP" ]; then
        # Paths are stored under $BACKUP with their full original path.
        find "$BACKUP" \( -type f -o -type l \) | while IFS= read -r b; do
            dest=${b#"$BACKUP"}
            mkdir -p "$(dirname "$dest")"
            cp -a "$b" "$dest"
        done
        restored=$(find "$BACKUP" \( -type f -o -type l \) | wc -l)
    fi
    # Directories this script made, deepest first; one that still holds
    # anything (somebody else's file) stays.
    if [ -f "$MADE_DIRS" ]; then
        sort -r "$MADE_DIRS" | while IFS= read -r d; do rmdir "$d" 2>/dev/null || true; done
    fi
    rm -rf "$STATE"
    rmdir "$STATE_ROOT" 2>/dev/null || true
    manager && systemctl --user daemon-reload >/dev/null 2>&1 || true
    say "rolled back: $removed files removed, $restored earlier files restored"
}

# ---- install ----------------------------------------------------------------
make_dir() {   # like mkdir -p, recording every directory that did not exist
    mk_d=$1; mk_todo=
    while [ ! -d "$mk_d" ]; do mk_todo="$mk_d
$mk_todo"; mk_d=$(dirname "$mk_d"); done
    printf '%s' "$mk_todo" | while IFS= read -r mk_n; do
        [ -n "$mk_n" ] || continue
        mkdir "$mk_n"; printf '%s\n' "$mk_n" >> "$MADE_DIRS"
    done
}

put() {   # put SRC DEST [MODE]: copy one file, keeping whatever it replaces
    # (plain sh has no local variables: these names are used nowhere else)
    put_src=$1; put_dest=$2; put_mode=${3:-644}
    make_dir "$(dirname "$put_dest")"
    if { [ -e "$put_dest" ] || [ -L "$put_dest" ]; } && ! grep -qxF "$put_dest" "$MANIFEST"; then
        mkdir -p "$BACKUP$(dirname "$put_dest")"
        cp -a "$put_dest" "$BACKUP$put_dest"
    fi
    # Write beside the target and rename: a running copy keeps its old file.
    put_tmp="$put_dest.tmp.$$"
    cp "$put_src" "$put_tmp"; chmod "$put_mode" "$put_tmp"; mv -f "$put_tmp" "$put_dest"
    grep -qxF "$put_dest" "$MANIFEST" || printf '%s\n' "$put_dest" >> "$MANIFEST"
}

install_all() {
    SRC_BIN="$BUILD/$NAME"
    [ -x "$SRC_BIN" ] || { echo "install.sh: no binary at $SRC_BIN (build first, or pass -b)" >&2; exit 2; }
    for need in "$ROOT/docs/CONTRACT.md" "$ROOT/docs/TIMELINE_CUES.md" "$ROOT/assets/processed/MANIFEST.json" \
                "$ROOT/assets/audio/MANIFEST.json"; do
        [ -f "$need" ] || { echo "install.sh: missing $need" >&2; exit 2; }
    done
    # The shaders and the QML are resources inside the binary; an executable
    # without them would start and draw nothing.
    # (Qt stores resource names as UTF-16, hence the tr.)
    if ! tr -d '\000' < "$SRC_BIN" | grep -aq 'output.frag.qsb' || ! tr -d '\000' < "$SRC_BIN" | grep -aq 'smoke.frag.qsb'; then
        echo "install.sh: $SRC_BIN does not contain the compiled shaders" >&2; exit 2
    fi

    mkdir -p "$STATE"
    [ -f "$MANIFEST" ] || : > "$MANIFEST"
    [ -f "$MADE_DIRS" ] || : > "$MADE_DIRS"

    put "$SRC_BIN" "$BIN" 755
    put "$ROOT/docs/CONTRACT.md" "$DATA/docs/CONTRACT.md"
    put "$ROOT/docs/TIMELINE_CUES.md" "$DATA/docs/TIMELINE_CUES.md"
    for dir in processed audio; do
        find "$ROOT/assets/$dir" -maxdepth 1 -type f | sort | while IFS= read -r f; do
            put "$f" "$DATA/assets/$dir/$(basename "$f")"
        done
    done

    tmp=$(mktemp)
    cat > "$tmp" <<EOF
#!/bin/sh
# Written by tools/install.sh. Runs the widget on the installed data.
exec "$BIN" --repo "$DATA" --docs "$DATA/docs" "\$@"
EOF
    put "$tmp" "$LAUNCHER" 755
    cat > "$tmp" <<EOF
# Written by tools/install.sh.
[Unit]
Description=Plesetsk Topol-M launch widget
PartOf=graphical-session.target
After=graphical-session.target

[Service]
ExecStart=$LAUNCHER
Restart=on-failure
RestartSec=5
Slice=app.slice

[Install]
WantedBy=graphical-session.target
EOF
    put "$tmp" "$UNIT"
    rm -f "$tmp"

    # The installed copy must be able to read its own cues and anchors.
    if ! "$LAUNCHER" --dump-cues > /dev/null 2>&1; then
        echo "install.sh: the installed copy cannot read its cues; rolling back" >&2
        rollback; exit 1
    fi

    if [ "$ENABLE" = 1 ]; then
        if manager; then
            systemctl --user daemon-reload
            if systemctl --user is-enabled "$NAME.service" >/dev/null 2>&1 && [ ! -f "$STATE/enabled" ]; then
                say "unit was already enabled; left as it was"
            else
                systemctl --user enable "$NAME.service" >/dev/null 2>&1
                : > "$STATE/enabled"
                say "unit enabled for graphical-session.target (start now: systemctl --user start $NAME)"
            fi
        else
            make_dir "$UNIT_DIR/graphical-session.target.wants"
            ln -sf "$UNIT" "$UNIT_DIR/graphical-session.target.wants/$NAME.service"
            : > "$STATE/enabled"
            say "unit linked into graphical-session.target.wants (no user manager for $UNIT_DIR)"
        fi
    else
        say "unit installed, not enabled (--no-enable)"
    fi
    kept=0; [ ! -d "$BACKUP" ] || kept=$(find "$BACKUP" -type f | wc -l)
    say "installed $(wc -l < "$MANIFEST") files under $PREFIX and $UNIT_DIR; $kept earlier files kept for rollback"
    say "undo with: tools/install.sh --rollback --prefix $PREFIX"
}

case $MODE in
    install) install_all ;;
    rollback) rollback ;;
    status) status ;;
esac
