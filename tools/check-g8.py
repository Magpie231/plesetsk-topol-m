#!/usr/bin/env python3
"""Gate G.8, full run: focus and click-through under the breakout overlay.

A full-screen catcher window (it logs every key and every press it gets) is put
on the hero output and given focus. One silent sequence is then run. While the
overlay is live (C00 to C17) this script types a 200-character string at
20 characters per second and clicks 10 points, through two virtual input
devices made with uinput. It passes when

  - the catcher received 200/200 characters, in order;
  - the catcher received 10/10 presses, each within 1 px of where it was aimed;
  - the catcher was the active window the whole time, C17 included.

The pointer mapping is proved first: the pointer is moved (no button) to a
point on the catcher and the catcher must report it there. Nothing is clicked
unless that holds, so a wrong mapping cannot click on anything else. A key is
sent only while the catcher is the active window, and a button only when the
catcher reports the pointer on the aimed point; otherwise the run stops at
once (exit status 3), so a machine in use receives no stray input.

It needs write access to /dev/uinput and the python3 evdev and PyQt6 modules, and it
takes over the keyboard focus and the pointer for about 30 seconds.

Usage: tools/check-g8.py [--build DIR] [--hero NAME] [--log FILE]
"""
import argparse
import json
import os
import random
import re
import subprocess
import sys
import tempfile
import threading
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

CATCHER = r"""
import json, sys, time
from PyQt6.QtCore import QEvent, Qt
from PyQt6.QtGui import QGuiApplication, QPainter, QColor, QFont
from PyQt6.QtWidgets import QApplication, QWidget


def say(**o):
    print("G8 " + json.dumps(o), flush=True)


class Catcher(QWidget):
    def __init__(self):
        super().__init__()
        self.text = ""
        self.setWindowTitle("ptm-g8-catcher")
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

    def paintEvent(self, ev):
        p = QPainter(self)
        p.fillRect(self.rect(), QColor("#101418"))
        p.setPen(QColor("#d0d6dc")); p.setFont(QFont("monospace", 20))
        p.drawText(self.rect().adjusted(40, 40, -40, -40), Qt.TextFlag.TextWrapAnywhere, self.text)

    def resizeEvent(self, ev):
        say(ev="size", w=self.width(), h=self.height())

    def changeEvent(self, ev):
        if ev.type() == QEvent.Type.ActivationChange:
            say(ev="active", on=self.isActiveWindow(), t=time.time())

    def keyPressEvent(self, ev):
        if ev.text():
            self.text += ev.text()
            say(ev="text", n=len(self.text), text=self.text)
            self.update()

    def mouseMoveEvent(self, ev):
        say(ev="move", x=ev.position().x(), y=ev.position().y())

    def mousePressEvent(self, ev):
        say(ev="press", x=ev.position().x(), y=ev.position().y(), t=time.time())


app = QApplication(sys.argv[:1])
w = Catcher()
for s in QGuiApplication.screens():
    if s.name() == sys.argv[1]:
        w.setScreen(s); w.setGeometry(s.geometry())
w.showFullScreen()
say(ev="ready", screen=w.screen().name())
sys.exit(app.exec())
"""

ACTIVATE = r"""
var ws = workspace.windowList ? workspace.windowList() : workspace.stackingOrder;
for (var i = 0; i < ws.length; ++i)
    if (ws[i].caption === "ptm-g8-catcher") workspace.activeWindow = ws[i];
"""


def outputs():
    """Name -> (x, y, w, h) of every enabled output, and the bounding box of all."""
    txt = re.sub(r"\x1b\[[0-9;]*m", "", subprocess.run(["kscreen-doctor", "-o"], capture_output=True, text=True).stdout)
    out, name = {}, None
    for line in txt.splitlines():
        m = re.match(r"\s*Output:\s+\d+\s+(\S+)", line)
        if m:
            name = m.group(1)
        m = re.match(r"\s*Geometry:\s+(\d+),(\d+)\s+(\d+)x(\d+)", line)
        if m and name:
            out[name] = tuple(int(v) for v in m.groups())
    x1 = max(x + w for x, y, w, h in out.values())
    y1 = max(y + h for x, y, w, h in out.values())
    return out, (x1, y1)


class Reader(threading.Thread):
    """Collects the JSON lines one process prints."""

    def __init__(self, proc, tag, raw):
        super().__init__(daemon=True)
        self.proc, self.tag, self.raw, self.events, self.lines = proc, tag, raw, [], []
        self.lock = threading.Lock()

    def run(self):
        for line in self.proc.stdout:
            line = line.rstrip("\n")
            self.raw.write(f"[{self.tag}] {line}\n")
            with self.lock:
                self.lines.append((time.time(), line))
                i = line.find("G8 {")
                if i >= 0:
                    try:
                        self.events.append(json.loads(line[i + 3:]))
                    except ValueError:
                        pass

    def find(self, pred):
        with self.lock:
            return [e for e in self.events if pred(e)]

    def wait(self, pred, timeout):
        end = time.time() + timeout
        while time.time() < end:
            got = self.find(pred)
            if got:
                return got[-1]
            time.sleep(0.02)
        return None

    def wait_line(self, text, timeout):
        end = time.time() + timeout
        while time.time() < end:
            with self.lock:
                for t, line in self.lines:
                    if text in line:
                        return t
            time.sleep(0.02)
        return None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--build", default=os.path.join(ROOT, "build", "src"))
    ap.add_argument("--hero", default="DP-1")
    ap.add_argument("--log", default=None, help="keep the raw output of both processes here")
    args = ap.parse_args()

    try:
        from evdev import AbsInfo, UInput, ecodes as e
    except ImportError:
        print("SKIP python3 evdev is not installed")
        return 3
    if not os.access("/dev/uinput", os.W_OK):
        print("SKIP /dev/uinput is not writable for this user")
        return 3
    binary = os.path.join(args.build, "plesetsk-topol-m")
    if not os.access(binary, os.X_OK):
        print(f"FAIL build {binary} first")
        return 2

    outs, (span_w, span_h) = outputs()
    if args.hero not in outs:
        print(f"FAIL output {args.hero} not found among {sorted(outs)}")
        return 2
    hx, hy, hw, hh = outs[args.hero]

    tmp = tempfile.mkdtemp(prefix="ptm-g8-")
    raw = open(args.log or os.path.join(tmp, "raw.log"), "w")
    catcher = os.path.join(tmp, "catcher.py")
    open(catcher, "w").write(CATCHER)
    js = os.path.join(tmp, "activate.js")
    open(js, "w").write(ACTIVATE)

    keys = {c: getattr(e, "KEY_" + c.upper()) for c in "abcdefghijklmnopqrstuvwxyz0123456789"}
    keys[" "] = e.KEY_SPACE
    kbd = UInput({e.EV_KEY: list(keys.values())}, name="ptm-g8-keyboard")
    ptr = UInput({e.EV_KEY: [e.BTN_LEFT, e.BTN_RIGHT],
                  e.EV_ABS: [(e.ABS_X, AbsInfo(0, 0, 65535, 0, 0, 0)), (e.ABS_Y, AbsInfo(0, 0, 65535, 0, 0, 0))]},
                 name="ptm-g8-pointer")
    procs = []

    def move(px, py):          # hero-output pixel -> the device's 0..65535 over all outputs
        ptr.write(e.EV_ABS, e.ABS_X, round((hx + px + 0.5) / span_w * 65535))
        ptr.write(e.EV_ABS, e.ABS_Y, round((hy + py + 0.5) / span_h * 65535))
        ptr.syn()

    def cleanup():
        for p in procs:
            if p.poll() is None:
                p.terminate()
        kbd.close()
        ptr.close()
        subprocess.run(["qdbus6", "org.kde.KWin", "/Scripting", "org.kde.kwin.Scripting.unloadScript", "ptm-g8-activate"],
                       capture_output=True)

    try:
        time.sleep(1.0)        # the compositor needs a moment to take up the new devices
        cat = subprocess.Popen([sys.executable, catcher, args.hero], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        procs.append(cat)
        cr = Reader(cat, "catcher", raw)
        cr.start()
        if not cr.wait(lambda v: v["ev"] == "ready", 10):
            print("FAIL the catcher window did not start")
            return 1
        time.sleep(0.8)
        if not cr.find(lambda v: v["ev"] == "active" and v["on"]):
            r = subprocess.run(["qdbus6", "org.kde.KWin", "/Scripting", "org.kde.kwin.Scripting.loadScript", js, "ptm-g8-activate"],
                               capture_output=True, text=True)
            subprocess.run(["qdbus6", "org.kde.KWin", f"/Scripting/Script{r.stdout.strip()}", "org.kde.kwin.Script.run"], capture_output=True)
        if not cr.wait(lambda v: v["ev"] == "active" and v["on"], 5):
            print("FAIL the catcher window could not be given focus")
            return 1
        size = cr.find(lambda v: v["ev"] == "size")[-1]
        if (size["w"], size["h"]) != (hw, hh):
            print(f"FAIL the catcher is {size['w']}x{size['h']}, not the hero output's {hw}x{hh}")
            return 1

        # Prove the pointer mapping before any button is pressed.
        probe = (hw // 2 + 37, hh // 2 - 53)
        move(probe[0] - 9, probe[1] - 9)
        time.sleep(0.15)
        move(*probe)
        got = cr.wait(lambda v: v["ev"] == "move" and abs(v["x"] - probe[0]) <= 1 and abs(v["y"] - probe[1]) <= 1, 3)
        if not got:
            seen = cr.find(lambda v: v["ev"] == "move")
            print(f"FAIL pointer mapping: aimed at {probe}, the catcher saw {seen[-1] if seen else 'no motion'}; nothing was clicked")
            return 1
        print(f"pointer mapping: aimed at {probe} on {args.hero}, the catcher saw ({got['x']:.0f}, {got['y']:.0f})")

        app = subprocess.Popen([binary, "--no-audio", "--fire-after", "2500", "--quit-after-sequence"],
                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        procs.append(app)
        ar = Reader(app, "widget", raw)
        ar.start()
        t0 = ar.wait_line("overlay live at tick 0", 30)
        if t0 is None:
            print("FAIL the overlay never went live")
            return 1

        rng = random.Random(8)
        text = "".join(rng.choice("abcdefghijklmnopqrstuvwxyz0123456789    ") for _ in range(200)).strip().ljust(200, "x")
        # Ten points spread over the output, away from its very edges.
        points = [(round(hw * fx), round(hh * fy)) for fx, fy in
                  [(0.08, 0.12), (0.31, 0.22), (0.52, 0.09), (0.77, 0.18), (0.93, 0.41),
                   (0.66, 0.55), (0.45, 0.78), (0.21, 0.63), (0.11, 0.9), (0.88, 0.86)]]
        clicks_at = [1.0 + 1.9 * i for i in range(10)]          # seconds after C00: spread to about tick 2170
        text0 = len(cr.find(lambda v: v["ev"] == "press"))

        # Safety: input is injected only while the catcher is the active window.
        # The moment it is not (somebody is using the machine), the run stops,
        # so that nothing is typed or clicked into another window.
        abort = threading.Event()

        def focused():
            act = cr.find(lambda v: v["ev"] == "active")
            return bool(act) and act[-1]["on"]

        def typist():
            start = t0 + 2.0                                    # 200 characters at 20 per second: ticks 240 to 1440
            for i, ch in enumerate(text):
                while time.time() < start + i / 20.0:
                    time.sleep(0.001)
                if abort.is_set() or not focused():
                    abort.set()
                    return
                kbd.write(e.EV_KEY, keys[ch], 1); kbd.syn()
                time.sleep(0.012)
                kbd.write(e.EV_KEY, keys[ch], 0); kbd.syn()

        th = threading.Thread(target=typist, daemon=True)
        th.start()
        for at, (px, py) in zip(clicks_at, points):
            while time.time() < t0 + at:
                time.sleep(0.002)
            if abort.is_set() or not focused():
                abort.set()
                break
            move(px - 3, py - 3)
            time.sleep(0.02)
            move(px, py)
            time.sleep(0.04)
            # Press only if the catcher itself reports the pointer on the point.
            seen = cr.find(lambda v: v["ev"] == "move")
            if not seen or abs(seen[-1]["x"] - px) > 1 or abs(seen[-1]["y"] - py) > 1 or not focused():
                abort.set()
                break
            ptr.write(e.EV_KEY, e.BTN_LEFT, 1); ptr.syn()
            time.sleep(0.04)
            ptr.write(e.EV_KEY, e.BTN_LEFT, 0); ptr.syn()
        th.join()
        if abort.is_set():
            print("ABORTED the catcher lost focus or the pointer was moved by something else: the machine is in use. "
                  "Nothing more was typed or clicked. Run again when nobody is using the keyboard and mouse.")
        t_end = ar.wait_line("overlay dormant", 40)
        app.wait(timeout=40)
        time.sleep(0.4)

        typed = cr.find(lambda v: v["ev"] == "text")
        received = typed[-1]["text"] if typed else ""
        presses = cr.find(lambda v: v["ev"] == "press")[text0:]
        # Each aimed point is matched to a press within 1 px. A press that
        # matches none was not sent by this script (somebody used the real mouse).
        matched, used = [], set()
        for px, py in points:
            hit = next((i for i, p in enumerate(presses) if i not in used and abs(p["x"] - px) <= 1 and abs(p["y"] - py) <= 1), None)
            if hit is not None:
                used.add(hit)
            matched.append(hit)
        hits = sum(1 for m in matched if m is not None)
        stray = [p for i, p in enumerate(presses) if i not in used]
        lost = cr.find(lambda v: v["ev"] == "active" and not v["on"])
        same = sum(1 for a, b in zip(text, received) if a == b)
        span = (t_end - t0) if t_end else float("nan")
        last_click = clicks_at[-1]
        print(f"overlay live for {span:.2f} s (C00 to C17); typing from 2.00 s to 12.00 s, clicks from {clicks_at[0]:.1f} s to {last_click:.1f} s after C00")
        ok = True
        for name, good, detail in [
            ("characters received", received == text, f"{same}/200 in order, {len(received)} received"),
            ("clicks received", hits == 10, f"{hits}/10 within 1 px; {len(stray)} other presses seen that this script did not send"),
            ("focus unchanged at C17", not lost and t_end is not None and last_click < span, f"{len(lost)} focus losses"),
            ("widget exit status", app.returncode == 0, f"status {app.returncode}"),
        ]:
            print(("PASS " if good else "FAIL ") + name + ": " + detail)
            ok = ok and good
        for (px, py), m in zip(points, matched):
            print(f"  click aimed ({px}, {py}) " + (f"received ({presses[m]['x']:.0f}, {presses[m]['y']:.0f})" if m is not None else "NOT received there"))
        for p in stray:
            print(f"  press not sent by this script at ({p['x']:.0f}, {p['y']:.0f})")
        if abort.is_set():
            print("G.8 NOT ESTABLISHED (run disturbed)")
            return 3
        print("G.8 " + ("PASS" if ok else "FAIL"))
        return 0 if ok else 1
    finally:
        cleanup()
        raw.close()


if __name__ == "__main__":
    sys.exit(main())
