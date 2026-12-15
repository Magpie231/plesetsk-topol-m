#!/usr/bin/env python3
"""Exercise the production CLI with generated evidence and controlled failures."""

import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

import audit_audio_mix as mixer
import audit_runtime_gates as gates
import numpy as np
import OpenEXR
from bake_bluenoise import generate
from baker_io import read_png, save_png


class Fixtures(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)

    def run_check(self, mode, expected, *args):
        output = io.StringIO()
        with redirect_stdout(output):
            code = gates.main(
                [f"--check-{mode}", "--out-dir", str(self.root)] + [str(v) for v in args]
            )
        self.assertEqual(code, 0 if expected else 1, output.getvalue())
        data = json.loads((self.root / f"{mode}.json").read_text())
        self.assertEqual(data["passed"], expected)
        if "error" in data:
            self.fail(data["error"])
        return data["results"]

    def png(self, name, image):
        path = self.root / (name + ".png")
        save_png(path, image)
        return path

    def exr(self, name, rgb):
        path = self.root / (name + ".exr")
        planes = {
            c: np.ascontiguousarray(rgb[..., i], dtype=np.float16) for i, c in enumerate("RGB")
        }
        OpenEXR.File({}, planes).write(str(path))
        return path

    def frames(self, times):
        p = self.root / "video.mkv.frames.csv"
        p.write_text(
            "frame,seconds\n" + "".join(f"{i},{t / 1e6:.6f}\n" for i, t in enumerate(times))
        )
        return p


class Gradients(Fixtures):
    def test_blue_noise_and_banded(self):
        image = np.tile(np.arange(64, dtype=np.uint8) // 16 + 30, (64, 1))
        mask = self.png("region", np.ones_like(image))
        args = ["--mask", f"vignette={mask}", "--capture"]
        bad = self.run_check("g3", False, *args, self.png("bands", image))
        self.assertGreater(bad["vignette"]["ratio"], 0.005)
        noise = generate(64)[..., 0]
        good = self.run_check("g3", True, *args, self.png("dither", image + (noise > 127)))
        self.assertEqual(good["vignette"]["constant"], 0)
        crop = read_png(self.root / "vignette_plus3ev.png")
        self.assertGreater(crop.min() / 65535, image.max() / 255)

    def test_10_bit_low_bits_and_packing(self):
        codes = np.tile(np.arange(64, dtype=np.uint16) % 2 + 400, (64, 1))
        for mode, data in (
            ("lsb", codes),
            ("msb", codes << 6),
            ("scaled", np.rint(codes * (65535.0 / 1023)).astype(np.uint16)),
        ):
            self.run_check(
                "g3",
                True,
                "--capture",
                self.png("ten", data),
                "--bits",
                10,
                "--packing",
                mode,
                "--mask",
                f"sky={self.png('region', np.ones((64, 64), np.uint8))}",
            )
        with self.assertRaises(ValueError):
            gates.output_codes(codes << 6, 10, "lsb")

    def test_excluded_endpoints_and_mask(self):
        image = np.zeros((9, 27, 3), np.uint8)
        image[:, 9:18, 1] = 71
        image[:, 18:] = 255
        region = np.ones(image.shape[:2], bool)
        result = gates.banding(image, region, 255)
        self.assertEqual(result["eligible"], 17)
        self.assertEqual(result["constant"], 1)
        region[:, 11] = False
        self.assertEqual(gates.banding(image, region, 255)["constant"], 0)
        with self.assertRaisesRegex(ValueError, "eligible"):
            gates.banding(image[:, :9], region[:, :9], 255)

    def test_exact_half_percent_fails(self):
        codes = np.tile(np.arange(208, dtype=np.uint8) + 10, (9, 1))
        codes[:, :9] = 20
        result = gates.banding(codes, np.ones_like(codes, bool), 255)
        self.assertEqual(result["ratio"], 0.005)
        self.assertFalse(result["passed"])


class HDR(Fixtures):
    def test_hdr_and_fog(self):
        before = np.full((32, 32, 3), 0.125, np.float32)
        before[4, 4] = 4
        before[26, 26] = 2
        top = np.zeros((32, 32), np.uint8)
        top[:8] = 1
        args = [
            "--before",
            self.exr("base", before),
            "--mask",
            f"core={self.png('top', top)}",
            "--mask",
            f"puddle={self.png('bottom', 1 - top)}",
        ]
        edges = before.copy()
        edges[:] = 0.25
        edges[:, 16:] = 0.75
        off = self.exr("off", edges)
        for name in ("mast", "treeline"):
            args.extend(["--fog-off", f"{name}={off}"])
        for scale, retention, ok in [(1.0, 0.9, True), (1.05, 0.9, False), (1.0, 0.65, False)]:
            with self.subTest(scale=scale, retention=retention):
                on = self.exr("fog", 0.1 + edges * retention)
                post = self.exr(
                    "bloom", scale * (0.875 * before + 0.125 * np.roll(before, 1, axis=0))
                )
                r = self.run_check(
                    "g7",
                    ok,
                    *args,
                    "--after",
                    post,
                    "--fog-on",
                    f"mast={on}",
                    "--fog-on",
                    f"treeline={on}",
                )
                self.assertAlmostEqual(r["energy"]["ratio"], scale, places=3)
                self.assertAlmostEqual(r["treeline"]["retention"], retention, places=3)
                self.assertEqual(r["core"]["peak"], 4)

    def test_headroom_and_inverted_fog(self):
        a = np.ones((10, 10, 3), np.float32)
        a[:4] *= 2
        mask = a[..., 0] > 1
        result = gates.bloom(a, a, {"core": mask, "puddle": ~mask})
        self.assertFalse(result["puddle"]["passed"])
        self.assertLess(gates.contrast(a, 3 - a), 0)
        with self.assertRaisesRegex(ValueError, "overlap"):
            gates.bloom(a, a, {"core": mask, "puddle": mask})

    def test_fp16_readback_and_nonfinite(self):
        path = self.root / "buffer.npy"
        data = np.ones((24, 24, 4), np.float16)
        np.save(path, data)
        self.assertEqual(gates.linear_image(path).shape, (24, 24, 3))
        data[0, 0, 0] = np.nan
        np.save(path, data)
        with self.assertRaisesRegex(ValueError, "non-finite"):
            gates.linear_image(path)


class Capture(Fixtures):
    def test_sidecar_rate_and_drop(self):
        times = np.rint(np.arange(121) * 1e6 / 120).astype(int)
        clean = self.run_check("phase10", True, "--frames-csv", self.frames(times))
        self.assertEqual(clean["sidecar"]["late_frames"], [])
        dropped = self.run_check(
            "phase10", False, "--frames-csv", self.frames(np.delete(times, 60))
        )
        self.assertEqual(dropped["sidecar"]["late_frames"], [60])
        for gap, passed in [(12500, True), (12501, False)]:
            self.run_check("phase10", passed, "--frames-csv", self.frames([0, 8333, 8333 + gap]))

    def test_sidecar_integrity(self):
        for times in ([0, 8333, 8333], [0, 8333, 2], [12, 8333, 16666], [0, 100]):
            with self.assertRaises(ValueError):
                gates.frame_times(self.frames(times))
        path = self.frames([0, 8333, 16666])
        path.write_text(path.read_text().replace("2,0.", "3,0."))
        with self.assertRaisesRegex(ValueError, "frame number"):
            gates.frame_times(path)

    def test_qsg_cross_check(self):
        times = [0, 8333, 16667, 33333]
        log = self.root / "qsg.log"
        log.write_text(
            "".join(
                f"qt.scenegraph.time.renderloop: [window 0x1][gui thread] syncAndRender: frame rendered in 3ms, perWindowFrameDelta={d}\n"
                for d in [8, 8, 17]
            )
        )
        result = self.run_check(
            "phase10", False, "--frames-csv", self.frames(times), "--qsg-log", log
        )
        self.assertEqual(result["qsg"]["late_intervals_near_capture_gap"], [3])
        log.write_text(
            "".join(
                f"12:00:00.{s} [window 0x2][render thread] frame rendered in 2ms\n"
                for s in ("000", "008", "017")
            )
        )
        self.run_check("phase10", True, "--frames-csv", self.frames(times[:-1]), "--qsg-log", log)
        log.write_text("unrelated log")
        with self.assertRaisesRegex(ValueError, "no QSG"):
            gates.qsg_check(log, None, np.array(times))

    def test_audio_frames_and_latency(self):
        spec, cues, stems, last = mixer.inputs()
        mix = mixer.render(spec, cues, stems, last)
        marks = self.root / "visual.csv"
        marks.write_text(
            "cue,frame\n" + "".join(f"{name},{q['tick']}\n" for name, q in cues.items())
        )
        times = np.rint(np.arange(last + 1) * 1e6 / 120).astype(int)
        audio = self.root / "monitor.wav"
        mixer.write_trial(audio, np.pad(mix, ((960, 0), (0, 0))))
        args = [
            "--frames-csv",
            self.frames(times),
            "--audio",
            audio,
            "--visual-cues",
            marks,
            "--audio-start-ms",
            -10,
        ]
        ok = self.run_check("phase10", True, *args, "--av-correction-ms", -20)
        for key in mixer.CUES:
            self.assertAlmostEqual(ok[key]["error_ms"], 0, places=3)
        boundary = self.run_check("phase10", True, *args, "--av-correction-ms", -20 + 1000 / 120)
        self.assertTrue(boundary["C16"]["passed"])
        # Capture and acoustic offsets each fit one tick but differ by more than one tick.
        mismatch = self.run_check(
            "phase10",
            False,
            *args,
            "--av-correction-ms",
            -14,
            "--loopback",
            audio,
            "--loopback-start-ms",
            -10,
            "--loopback-correction-ms",
            -26,
        )
        self.assertAlmostEqual(mismatch["loopback_C06"]["agreement_ms"], 12)
        bad = self.run_check("phase10", False, *args, "--av-correction-ms", 0)
        self.assertFalse(bad["C10"]["passed"])
        self.assertAlmostEqual(bad["C10"]["error_ms"], 20, places=3)

    def test_shift_one_overlapping_cue_and_silence(self):
        spec, cues, stems, last = mixer.inputs()
        mix = mixer.render(spec, cues, stems, last)
        marks = {k: v["tick"] * 1e6 / 120 for k, v in cues.items()}
        delay = 401
        start = spec["pre_roll_samples"] + cues["C10"]["tick"] * 400
        sub = stems["a06"][1]
        mix[start : start + len(sub)] -= sub
        mix[start + delay : start + delay + len(sub)] += sub
        result = gates.alignment(mix.mean(1), marks, -10, 0)
        self.assertEqual([key for key, v in result.items() if not v["passed"]], ["C10"])
        self.assertAlmostEqual(result["C10"]["error_ms"], 401 / 48)
        silence = gates.alignment(np.zeros(len(mix)), marks, -10, 0)
        self.assertFalse(any(row["passed"] for row in silence.values()))

    def test_independent_trial(self):
        inputs = mixer.inputs()
        for submitted in (False, True):
            mix = mixer.render(*inputs, submitted=submitted)
            path = self.root / "trial.wav"
            mixer.write_trial(path, mix)
            if submitted:
                # Preserve byte-for-byte reproduction of the 8229893 submission.
                self.assertEqual(
                    gates.sha(path),
                    "98dc8a9475a1270db6562cd212828e228a1a08b9625573e10708a392b96f1d5d",
                )
            else:
                self.assertEqual(gates.sha(path), inputs[0]["local_sha256"])
                # The locked C02 reaches full gain at +18 ticks.
                sample = inputs[0]["pre_roll_samples"] + (24 + 18) * mixer.PER_TICK
                expected = inputs[2]["a02"][1][sample] + inputs[2]["a03"][1][18 * mixer.PER_TICK]
                np.testing.assert_allclose(mix[sample], expected)
            self.assertEqual(len(mix), 1017280)

    def test_sdr_colour(self):
        ref = np.full((720, 1280, 3), 110, np.uint8)
        self.png("00000", ref.astype(np.uint16) * 257)
        args = [
            "--frames-csv",
            self.frames([0, 8333, 16667]),
            "--refs",
            self.root,
            "--transfer",
            "bt1886",
            "--colour",
        ]
        clean = self.run_check("phase10", True, *args, f"0={self.png('sdr', ref)}")
        self.assertAlmostEqual(clean["L01"]["delta_e00"], 0)
        self.run_check("phase10", False, *args, f"0={self.png('sdr', ref + 70)}")


if __name__ == "__main__":
    unittest.main()
