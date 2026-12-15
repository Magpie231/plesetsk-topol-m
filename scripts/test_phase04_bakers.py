#!/usr/bin/env python3
"""Run with python3 scripts/test_phase04_bakers.py -v after installing requirements-phase04.txt."""
from contextlib import redirect_stdout
import io
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import numpy as np

import audit_inputs as inputs
import bake_bluenoise as blue
import bake_curl as curl
import bake_lut as lut
from baker_io import LUMA, read_png, register, save_json, save_png, seam_metrics, sha
from verify_assets import BACKGROUNDS, halo, verify


class TemporaryFiles(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.out = Path(temp.name)

    def check(self, expected, phase=4):
        with redirect_stdout(io.StringIO()):
            result = verify(self.out/"MANIFEST.json", self.out, phase)
        report = (self.out/"VERIFY.md").read_text()
        self.assertEqual(result, expected, report)
        self.assertIn("PASS" if expected else "FAIL", report)
        return report


class Bakers(TemporaryFiles):
    def test_blue_permutation_and_spectrum(self):
        a = blue.generate()
        np.testing.assert_array_equal(a, blue.generate())
        self.assertEqual(a.shape, (256, 256, 4))
        for ch in a.transpose(2, 0, 1):
            np.testing.assert_array_equal(np.bincount(ch.ravel()), np.full(256, 256))
            self.assertLess(blue.spectrum(ch)["low_high_ratio"], .1)
        with self.assertRaises(ValueError):
            blue.spectrum(np.random.default_rng(0).random((256, 256)))

    def test_periodic_curl(self):
        data, stats = curl.generate()
        np.testing.assert_array_equal(data, curl.generate()[0])
        self.assertLess(stats["max_divergence"], 1e-4)
        seam_metrics(data)
        ramp = np.tile(np.arange(256, dtype=np.uint16), (256, 1))
        for image in (ramp, ramp.T):
            with self.assertRaisesRegex(ValueError, "seam"):
                seam_metrics(image)

    def test_clip_and_gamma(self):
        pixels = np.array([[127, 128, 249], [250, 2, 2], [2, 250, 2], [2, 2, 255]], np.uint16)
        np.testing.assert_allclose(lut.unclipped(pixels*257), (pixels[:1]/255.)**2.4)

    @staticmethod
    def fixture():
        return {"R02": np.array([[.84, .51, .1], [.4, .22, .09]]),
                "R04": np.array([[.3, .12, .05]]), "R05": np.array([[.06, .05, .04]])}

    def test_join_and_peak(self):
        c = lut.ThermalCurve(self.fixture())
        h = 1e-7
        rgb = c.evaluate(lut.JOIN+np.array([-h, 0, h]))
        np.testing.assert_allclose(rgb[[0, 2]], np.stack([rgb[1]]*2), atol=1e-6)
        left, right = np.diff(np.log(rgb @ LUMA))/h
        self.assertAlmostEqual(left, right, delta=1e-4)
        self.assertGreater(c.evaluate(0).max(), 1.)

    def test_exr_png_round_trip_and_determinism(self):
        record = dict(id="fixture", frame=1, clipped=0, total=2, used_for_fit=True)
        with patch.object(lut, "collect", return_value=([record], self.fixture())):
            with redirect_stdout(io.StringIO()):
                lut.bake(self.out)
                first = {p.name: sha(p) for p in self.out.iterdir()}
                lut.bake(self.out)
                self.assertEqual(first, {p.name: sha(p) for p in self.out.iterdir()})
        self.check(True)

    def test_real_register_when_available(self):
        samples = lut.block("samples")["samples"]
        frames = Path(os.environ.get("PHASE04_FRAMES", lut.FRAMES))
        if not all((frames/f"{e['frame']:05d}.png").exists() for e in samples[:6]):
            self.skipTest("extract Phase 1 frames to test real media")
        records, fit = lut.collect(frames)
        self.assertEqual(len(records), 6)
        self.assertEqual(set(fit), {"R02", "R04", "R05"})
        self.assertFalse(records[0]["used_for_fit"])
        self.assertGreater(records[0]["clipped"], 0)
        curve = lut.ThermalCurve(fit)
        self.assertTrue(np.all(np.diff(curve.evaluate(np.linspace(0, 1, 1024)) @ LUMA) < 0))


class Verification(TemporaryFiles):
    def setUp(self):
        super().setUp()
        self.data = np.zeros((24, 24, 4), np.uint16)
        self.data[5:19, 5:19] = [16384, 16384, 16384, 32768]
        self.data[6:18, 6:18] = [32768, 32768, 32768, 65535]
        self.sheet = self.out/"contact"/"test.png"

    def test_clean_contact(self):
        self.assertEqual(halo(self.data, self.sheet), [0]*4)
        sheet = read_png(self.sheet)
        self.assertEqual(sheet.shape, (48, 48, 3))
        np.testing.assert_array_equal(sheet[::24, ::24].reshape(-1, 3), BACKGROUNDS*255)

    def test_halo_threshold_and_dilation(self):
        self.data[5, 6:9, :3] = 0
        halo(self.data, self.sheet)
        self.data[5, 9, :3] = 0
        with self.assertRaisesRegex(ValueError, "halo"):
            halo(self.data, self.sheet)
        self.data[5, 6:10, :3] = 16384
        self.data[3, 6:10, :3] = 65535
        with self.assertRaisesRegex(ValueError, "halo"):
            halo(self.data, self.sheet)

    def sprite(self):
        save_png(self.out/"test.png", self.data)
        register(self.out, "test.py", [("test.png", "sprite", "fixture", False, [])])
        path = self.out/"MANIFEST.json"
        doc = json.loads(path.read_text())
        doc["assets"][0].update(alpha="premultiplied", blend="opaque")
        save_json(path, doc)
        return path, doc

    def test_manifest_checks(self):
        path, doc = self.sprite()
        self.check(True)
        for key, value in (("sha256", "a"*64), ("width", 2048), ("height", 42),
                           ("alpha", "straight"), ("blend", "n/a"), ("transfer", "srgb"),
                           ("upscale_factor", 2.1), ("source", ""), ("bit_depth", 8)):
            with self.subTest(key=key):
                save_json(path, dict(doc, assets=[dict(doc["assets"][0], **{key: value})]))
                self.check(False)
        save_json(path, doc)
        (self.out/"extra.png").touch()
        self.assertIn("unmanifested", self.check(False))

    def test_additive_exception(self):
        self.data[0, 0, 0] = 2
        path, doc = self.sprite()
        self.assertIn("premultiplication", self.check(False))
        doc["assets"][0]["blend"] = "opaque+additive"
        save_json(path, doc)
        self.check(True)

    def test_matte_and_alignment(self):
        black = self.data[..., :3].copy()
        white = 65535-black
        a = inputs.silhouette(black)
        b = inputs.silhouette(white, True)
        inputs.check_pair(a, np.roll(b, 1, 0))
        inputs.check_pair(a, b, exact=True)
        with self.assertRaisesRegex(ValueError, "match exactly"):
            inputs.check_pair(a, np.roll(b, 1, 0), exact=True)
        with self.assertRaisesRegex(ValueError, "1 px"):
            inputs.check_pair(a, np.roll(b, 2, 1))
        black[0, 0, 0] = 1
        with self.assertRaisesRegex(ValueError, "background"):
            inputs.silhouette(black)
        with self.assertRaisesRegex(ValueError, "2048"):
            inputs.check_plate("plate", black, {}, self.out)

    def test_plate_manifest(self):
        for name in sorted(inputs.PLATES):
            image = np.zeros((32, 2048, 3), np.uint8)
            image[10:22, 50:2000] = 76
            if name.startswith("P06_"):
                image = np.zeros((3840, 2160, 3), np.uint8)
                image[71:-71, 928:1231] = 36
            if name.endswith("_white"):
                image = 255-image
            save_png(self.out/(name+".png"), image)
        register(self.out, "test.py", [(name+".png", "raw", "fixture", False, [])
                                       for name in inputs.PLATES])
        path = self.out/"MANIFEST.json"
        doc = json.loads(path.read_text())
        for entry in doc["assets"]:
            entry.update(phase=3, prompt="test", model="test", transfer="srgb")
            if entry["id"].startswith("K00"):
                entry["role"] = "look_target_only"
        save_json(path, doc)
        self.check(True, 3)
        self.assertEqual(len(inputs.PAIRS), 8)
        self.assertEqual(len(inputs.PLATES), 25)
        doc["assets"] = [e for e in doc["assets"] if e["id"] != "P06_hull_white"]
        save_json(path, doc)
        self.check(False, 3)

    def test_portrait_orientation(self):
        e = dict(model="fixture", version="1", prompt="fixture", alpha="none", upscale_factor=1.)
        with self.assertRaisesRegex(ValueError, "portrait"):
            inputs.check_plate("P06_hull", np.zeros((32, 3840, 3), np.uint8), e, self.out)

    def test_audio_limits(self):
        entry = dict(id="a01", width=0, height=0, alpha="none", blend="n/a", transfer="linear",
                     sample_rate_hz=48000, channels=2, num_samples=48000, bit_depth=24,
                     integrated_lufs=-18., true_peak_dbtp=-1., tail_50ms_peak_dbfs=-65.,
                     duration_s=1., dc_offset_max=0., transient_sample=100)
        with patch.object(inputs, "measure", return_value=entry):
            inputs.check_audio("fixture", entry)
            inputs.check_audio("fixture", entry, True)
            entry["tail_50ms_peak_dbfs"] = -60.
            with self.assertRaisesRegex(ValueError, "tail"):
                inputs.check_audio("fixture", entry)
            entry["true_peak_dbtp"] = -.9
            with self.assertRaisesRegex(ValueError, "trial"):
                inputs.check_audio("fixture", entry, True)


if __name__ == "__main__":
    unittest.main()
