#!/usr/bin/env python3
"""Phase 10 capture spike: xdg-desktop-portal ScreenCast -> PipeWire -> GStreamer.

Measures what the portal path delivers on this host: stream size and format,
frame count, mean rate, and frames later than 1.5 x 8.33 ms (the Phase 10
dropped-frame rule). Optionally encodes to a Matroska file with audio from the
default sink monitor.

The first run needs one click in the KDE share dialog (pick the hero output).
The portal's restore token is kept in ~/.local/state/plesetsk-topol-m/, so
later runs start without a dialog.

Usage: tools/capture-spike.py [--seconds 10] [--encode none|h265|h264|av1]
                              [--audio] [--out FILE.mkv] [--consent-timeout 60]
"""
import argparse
import os
import statistics
import sys
from pathlib import Path

import dbus
import dbus.mainloop.glib
import gi

gi.require_version("Gst", "1.0")
from gi.repository import GLib, Gst  # noqa: E402

TOKEN = Path.home() / ".local/state/plesetsk-topol-m/screencast.token"
PORTAL = "org.freedesktop.portal.Desktop"
ENCODERS = {
    "h265": "vapostproc ! video/x-raw,format=NV12 ! vah265enc ! h265parse",
    "h264": "vapostproc ! video/x-raw,format=NV12 ! vah264enc ! h264parse",
    "av1": "vapostproc ! video/x-raw,format=NV12 ! vaav1enc ! av1parse",
}


class Cast:
    def __init__(self, args):
        self.args = args
        self.loop = GLib.MainLoop()
        self.bus = dbus.SessionBus()
        self.portal = dbus.Interface(self.bus.get_object(PORTAL, "/org/freedesktop/portal/desktop"),
                                     "org.freedesktop.portal.ScreenCast")
        self.sender = self.bus.get_unique_name()[1:].replace(".", "_")
        self.count = 0
        self.session = None
        self.error = None
        self.pts = []
        self.encoded = 0

    def call(self, method, args, options, then):
        self.count += 1
        token = f"ptm{self.count}"
        path = f"/org/freedesktop/portal/desktop/request/{self.sender}/{token}"

        def response(code, results):
            if code != 0:
                self.error = f"{method.__name__ if hasattr(method, '__name__') else method}: portal response {code} (1 = cancelled by the user, 2 = ended)"
                self.loop.quit()
            else:
                then(results)

        self.bus.add_signal_receiver(response, "Response", "org.freedesktop.portal.Request", PORTAL, path)
        options["handle_token"] = token
        method(*args, dbus.Dictionary(options, signature="sv"))

    def start(self):
        self.call(self.portal.CreateSession, (), {"session_handle_token": "ptmsession"}, self.created)
        GLib.timeout_add_seconds(self.args.consent_timeout, self.no_consent)
        self.loop.run()

    def no_consent(self):
        if not self.pts and self.error is None and not getattr(self, "streaming", False):
            self.error = f"no answer to the share dialog within {self.args.consent_timeout} s"
            self.loop.quit()
        return False

    def created(self, results):
        self.session = results["session_handle"]
        options = {"types": dbus.UInt32(1), "multiple": False, "cursor_mode": dbus.UInt32(1),
                   "persist_mode": dbus.UInt32(2)}
        if TOKEN.exists():
            options["restore_token"] = TOKEN.read_text().strip()
        self.call(self.portal.SelectSources, (self.session,), options,
                  lambda _: self.call(self.portal.Start, (self.session, ""), {}, self.started))

    def started(self, results):
        if "restore_token" in results:
            TOKEN.parent.mkdir(parents=True, exist_ok=True)
            TOKEN.write_text(str(results["restore_token"]))
        node, props = results["streams"][0]
        print(f"stream: node {int(node)}, size {tuple(int(v) for v in props.get('size', ()))}, "
              f"source_type {int(props.get('source_type', 0))}")
        fd = self.portal.OpenPipeWireRemote(self.session, dbus.Dictionary({}, signature="sv")).take()
        os.set_inheritable(fd, True)
        a = self.args
        tail = "fakesink sync=false"
        if a.encode != "none":
            tail = f"{ENCODERS[a.encode]} ! identity name=enc ! mux. matroskamux name=mux ! filesink location={a.out}"
            if a.audio:
                tail += " pulsesrc device=@DEFAULT_MONITOR@ ! audioconvert ! flacenc ! queue ! mux."
        # A bare `path=<node>` fails with "target not found" on PipeWire 1.6 /
        # WirePlumber 0.5.21: the stream must also declare itself a video
        # capture stream before the session manager links it to KWin's node.
        src_args = (f'fd={fd} path={int(node)} '
                    'stream-properties="p,media.class=(string)Stream/Input/Video,media.type=(string)Video,'
                    'media.category=(string)Capture,media.role=(string)Screen"')
        desc = f"pipewiresrc name=src {src_args} do-timestamp=true ! queue max-size-buffers=16 ! {tail}"
        print("pipeline:", desc)
        self.pipe = Gst.parse_launch(desc)
        src = self.pipe.get_by_name("src")
        src.get_static_pad("src").add_probe(Gst.PadProbeType.BUFFER, self.on_buffer)
        enc = self.pipe.get_by_name("enc")
        if enc:
            enc.get_static_pad("src").add_probe(Gst.PadProbeType.BUFFER, self.on_encoded)
        self.pipe.get_bus().add_signal_watch()
        self.pipe.get_bus().connect("message::error", self.on_error)
        self.streaming = True
        self.pipe.set_state(Gst.State.PLAYING)
        GLib.timeout_add_seconds(a.seconds, self.stop)

    def on_buffer(self, pad, info):
        if not self.pts:
            print("caps:", pad.get_current_caps().to_string())
        self.pts.append(info.get_buffer().pts)
        return Gst.PadProbeReturn.OK

    def on_encoded(self, pad, info):
        self.encoded += 1
        return Gst.PadProbeReturn.OK

    def on_error(self, bus, msg):
        err, dbg = msg.parse_error()
        self.error = f"GStreamer: {err.message} ({dbg})"
        self.loop.quit()

    def stop(self):
        self.pipe.send_event(Gst.Event.new_eos())
        GLib.timeout_add(700, self.loop.quit)
        return False

    def report(self):
        if getattr(self, "pipe", None):
            self.pipe.set_state(Gst.State.NULL)
        if self.error:
            print("FAIL", self.error)
            return 1
        n = len(self.pts)
        if n < 3:
            print(f"FAIL only {n} frames arrived (the screen must be changing: the compositor sends frames on damage)")
            return 1
        gaps = [(b - a) / 1e6 for a, b in zip(self.pts, self.pts[1:])]
        span = (self.pts[-1] - self.pts[0]) / 1e9
        late = sum(g > 1.5 * 1000 / 120 for g in gaps)
        print(f"frames {n} in {span:.2f} s = {(n - 1) / span:.2f} fps; interval ms: median {statistics.median(gaps):.2f}, "
              f"max {max(gaps):.2f}; intervals over 12.5 ms: {late} ({100 * late / len(gaps):.2f} %)")
        if self.args.encode != "none":
            print(f"encoded frames {self.encoded} of {n} captured; file {self.args.out} "
                  f"({Path(self.args.out).stat().st_size / 1e6:.1f} MB)")
        return 0


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--seconds", type=int, default=10)
    p.add_argument("--encode", choices=["none", *ENCODERS], default="none")
    p.add_argument("--audio", action="store_true")
    p.add_argument("--out", default="capture-spike.mkv")
    p.add_argument("--consent-timeout", type=int, default=60)
    args = p.parse_args()
    dbus.mainloop.glib.DBusGMainLoop(set_as_default=True)
    Gst.init(None)
    cast = Cast(args)
    cast.start()
    sys.exit(cast.report())


if __name__ == "__main__":
    main()
