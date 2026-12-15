#!/usr/bin/env python3
"""Screen capture worker for tools/qa-capture.sh (CONTRACT 6, v1.7 D-1).

xdg-desktop-portal ScreenCast -> PipeWire -> GStreamer. Captures the chosen
output to a Matroska file with the default sink's monitor as 48 kHz stereo
audio, and reports frame count, mean rate and late intervals (longer than
1.5 x 8.33 ms, the Phase 10 dropped-frame rule) as JSON on the last line.

The first run needs one click in the KDE share dialog (pick the hero output).
The portal's restore token is kept in ~/.local/state/plesetsk-topol-m/, so
later runs start without a dialog.

Usage: tools/qa_cast.py --out FILE.mkv [--seconds 10] [--encode h265|av1|none] [--kbps 100000]
                        [--no-audio] [--consent-timeout 60]
"""
import argparse
import json
import os
import statistics
import subprocess
import sys
from pathlib import Path

import dbus
import dbus.mainloop.glib
import gi

gi.require_version("Gst", "1.0")
from gi.repository import GLib, Gst  # noqa: E402

TOKEN = Path.home() / ".local/state/plesetsk-topol-m/screencast.token"
PORTAL = "org.freedesktop.portal.Desktop"
# No B-frames, one reference frame, a keyframe every second and an explicit
# constant bitrate. With the encoder's defaults (three reference frames,
# automatic bitrate) the file had missing-reference errors and ran to about
# 600 Mbit/s; with these settings every captured frame decodes.
ENCODERS = {
    "h265": "vapostproc ! video/x-raw,format=NV12 ! vah265enc b-frames=0 ref-frames=1 key-int-max=120"
            " rate-control=cbr bitrate={kbps} ! h265parse",
    "av1": "vapostproc ! video/x-raw,format=NV12 ! vaav1enc key-int-max=120 rate-control=cbr bitrate={kbps} ! av1parse",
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
        self.caps = ""
        self.no_pts = self.back_pts = self.repaired = self.approximate = 0
        self.stopping = False
        self.ended = set()
        self.last_enc_pts = None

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
            enc = (os.environ.get("PTM_ENCODER") or ENCODERS[a.encode]).format(kbps=a.kbps)
            tail = f"{enc} ! identity name=enc ! queue ! mux. matroskamux name=mux timecodescale=100000 ! filesink location={a.out}"
            if a.audio:
                # The monitor of the default sink, forced to 48 kHz stereo.
                sink = subprocess.check_output(["pactl", "get-default-sink"], text=True).strip()
                tail += (f" pulsesrc name=asrc device={sink}.monitor ! audio/x-raw,rate=48000,channels=2 ! audioconvert"
                         " ! audio/x-raw,rate=48000,channels=2 ! flacenc ! queue ! mux.")
        # A bare `path=<node>` fails with "target not found" on PipeWire 1.6 /
        # WirePlumber 0.5.21: the stream must also declare itself a video
        # capture stream before the session manager links it to KWin's node.
        src_args = (f'fd={fd} path={int(node)} '
                    'stream-properties="p,media.class=(string)Stream/Input/Video,media.type=(string)Video,'
                    'media.category=(string)Capture,media.role=(string)Screen"')
        desc = f"pipewiresrc name=src {src_args} do-timestamp=true ! queue max-size-buffers=32 ! {tail}"
        print("pipeline:", desc)
        try:
            self.pipe = Gst.parse_launch(desc)
        except GLib.Error as exc:
            self.error = f"GStreamer cannot build the pipeline: {exc.message}"
            self.loop.quit()
            return
        src = self.pipe.get_by_name("src")
        src.get_static_pad("src").add_probe(Gst.PadProbeType.BUFFER, self.on_buffer)
        asrc = self.pipe.get_by_name("asrc")
        if asrc:
            asrc.get_static_pad("src").add_probe(Gst.PadProbeType.BUFFER, self.end_branch)
        enc = self.pipe.get_by_name("enc")
        if enc:
            enc.get_static_pad("src").add_probe(Gst.PadProbeType.BUFFER, self.on_encoded)
        self.pipe.get_bus().add_signal_watch()
        self.pipe.get_bus().connect("message::error", self.on_error)
        self.pipe.get_bus().connect("message::eos", lambda *_: self.loop.quit())
        self.streaming = True
        self.pipe.set_state(Gst.State.PLAYING)
        GLib.timeout_add_seconds(a.seconds, self.stop)

    def end_branch(self, pad, info):
        """Once stopping, end this branch from its own streaming thread.

        Sending end-of-stream to the live sources from the main thread can
        block for good: it needs the stream lock, which the 120 fps capture
        thread takes again as soon as it lets go. Here the thread that owns
        the lock sends it, and every later buffer is dropped.
        """
        if not self.stopping:
            return Gst.PadProbeReturn.OK
        if pad not in self.ended:
            self.ended.add(pad)
            pad.get_peer().send_event(Gst.Event.new_eos())
        return Gst.PadProbeReturn.DROP

    def on_buffer(self, pad, info):
        if self.stopping:
            return self.end_branch(pad, info)
        if not self.pts:
            self.caps = pad.get_current_caps().to_string()
        self.pts.append(info.get_buffer().pts)
        return Gst.PadProbeReturn.OK

    def on_encoded(self, pad, info):
        self.encoded += 1
        buf = info.get_buffer()
        if buf.pts == Gst.CLOCK_TIME_NONE:
            # h265parse drops the presentation time on a few frames, and
            # matroskamux discards a frame without one, which breaks every
            # frame up to the next keyframe. The encoder emits exactly one
            # frame per captured frame, in order (no B-frames), so frame k
            # gets back the time of captured frame k. (PyGObject holds an
            # extra reference in a probe; release it for the write.)
            self.no_pts += 1
            k = self.encoded - 1
            last = self.last_enc_pts if self.last_enc_pts is not None else -1
            want = self.pts[k] if k < len(self.pts) else Gst.CLOCK_TIME_NONE
            if want == Gst.CLOCK_TIME_NONE or want <= last:
                # The muxer also discards a frame that does not move forward.
                want = buf.dts if buf.dts != Gst.CLOCK_TIME_NONE and buf.dts > last else last + 100000
                self.approximate += 1
            buf.mini_object.refcount -= 1
            buf.pts = want
            buf.mini_object.refcount += 1
            if buf.pts == want:
                self.repaired += 1
        elif self.last_enc_pts is not None and buf.pts <= self.last_enc_pts:
            self.back_pts += 1
        if buf.pts != Gst.CLOCK_TIME_NONE:
            self.last_enc_pts = buf.pts
        return Gst.PadProbeReturn.OK

    def on_error(self, bus, msg):
        err, dbg = msg.parse_error()
        self.error = f"GStreamer: {err.message} ({dbg})"
        self.loop.quit()

    def stop(self):
        # Let the muxer finish the file: wait for EOS, at most 15 s.
        self.stopping = True
        if self.args.encode == "none":
            self.loop.quit()
        GLib.timeout_add_seconds(15, self.eos_timeout)
        return False

    def eos_timeout(self):
        self.error = "the pipeline did not reach end-of-stream within 15 s"
        self.loop.quit()
        return False

    def report(self):
        if getattr(self, "pipe", None):
            # Tearing a live PipeWire source down can block; never let that
            # hang the capture. The file is already closed at end-of-stream.
            import threading
            self.exit_code = self.summary()
            sys.stdout.flush()
            threading.Timer(4.0, lambda: os._exit(self.exit_code)).start()
            self.pipe.set_state(Gst.State.NULL)
            return self.exit_code
        return self.summary()

    def summary(self):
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
        stats = {"frames": n, "seconds": round(span, 3), "fps": round((n - 1) / span, 2),
                 "interval_ms_median": round(statistics.median(gaps), 3), "interval_ms_max": round(max(gaps), 3),
                 "late_intervals": late, "late_percent": round(100 * late / len(gaps), 2),
                 "encoded_frames": self.encoded if self.args.encode != "none" else None,
                 "encoded_without_pts": self.no_pts, "pts_repaired": self.repaired, "pts_repaired_approximately": self.approximate, "encoded_pts_not_increasing": self.back_pts,
                 "caps": self.caps}
        if self.args.encode != "none":
            # Capture time of every frame, in order: frame index, seconds from the first frame.
            with open(self.args.out + ".frames.csv", "w") as f:
                f.write("frame,seconds\n")
                f.writelines(f"{i},{(t - self.pts[0]) / 1e9:.6f}\n" for i, t in enumerate(self.pts))
        print("STATS " + json.dumps(stats))
        return 0


def main():
    import faulthandler
    import signal
    faulthandler.register(signal.SIGUSR1, all_threads=True)   # `kill -USR1` prints every thread's stack
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--seconds", type=int, default=10)
    p.add_argument("--encode", choices=["none", *ENCODERS], default="h265")
    p.add_argument("--kbps", type=int, default=100000, help="video bitrate, kbit/s")
    p.add_argument("--no-audio", dest="audio", action="store_false")
    p.add_argument("--out", default="qa-capture.mkv")
    p.add_argument("--consent-timeout", type=int, default=60)
    args = p.parse_args()
    dbus.mainloop.glib.DBusGMainLoop(set_as_default=True)
    Gst.init(None)
    cast = Cast(args)
    cast.start()
    sys.exit(cast.report())


if __name__ == "__main__":
    main()
