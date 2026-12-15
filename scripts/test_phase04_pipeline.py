#!/usr/bin/env python3
"""WO-011 regression tests. Optionally compare two independent dry runs."""

import argparse
import json
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from bake_sixway import cells, illuminate
from baker_io import read_png, seam_metrics, sha
from plate_color import lanczos3, limit_fringe, push_pull, type_mask, unmatte
from process_plates import FONTS, encode, wet_mask
from verify_assets import display, halo
from verify_pbr import backlight, check_inventory, complete_set, project_controls, sweep


class Matte(unittest.TestCase):
    def test_two_background(self):
        colour = np.array([0.45, 0.005, 0.013])
        alpha = np.array([[0.0, 0.2, 0.72, 1.0]])
        observed = colour * alpha[..., None]
        black = encode(display(observed))
        white = encode(display(observed + 1 - alpha[..., None]))
        rgb, a = unmatte(black, None, white)
        np.testing.assert_allclose(a, alpha, atol=4e-5)
        np.testing.assert_allclose(rgb * a[..., None], observed, atol=4e-5)
        with self.assertRaisesRegex(ValueError, "companion"):
            unmatte(white, None, black)

    def test_coverage_and_dilation(self):
        alpha = np.zeros((17, 25), np.float32)
        alpha[6:11, 8:16] = 1
        alpha[6, 8:16] = 0.5
        rgb = np.array([0.6, 0.01, 0.23]) * alpha[..., None]
        black = encode(display(rgb))
        straight, a = unmatte(black, alpha)
        result = push_pull(straight, a)
        self.assertLess(np.abs(result - [0.6, 0.01, 0.23]).max(), 0.0001)
        np.testing.assert_allclose(result * a[..., None], rgb, atol=4e-5)
        with self.assertRaisesRegex(ValueError, "coverage"):
            unmatte(black, np.roll(alpha, 1, 0))

    def test_lanczos(self):
        a = np.zeros((21, 17), np.float32)
        a[:, 6:] = 1
        self.assertIs(lanczos3(a, a.shape), a)
        resized = lanczos3(a, (42, 34))
        self.assertTrue((resized >= 0).all() and (resized <= 1).all())
        self.assertTrue(((resized > 0) & (resized < 1)).any())
        rgb = lanczos3(np.repeat(a[..., None], 3, axis=2), (42, 34))
        np.testing.assert_allclose(rgb[..., 0], resized, atol=1.0e-6)

    def test_four_backgrounds(self):
        a = np.zeros((48, 52), np.float32)
        a[15:25, 19:31] = 1.0
        a[14, 19:31] = 0.7
        rgb = np.full((*a.shape, 3), 0.14, np.float32)
        rgb[14] = 1
        with TemporaryDirectory() as folder:
            out = Path(folder) / "sheet.png"

            def check():
                return halo(encode(np.dstack([rgb * a[..., None], a])), out)

            with self.assertRaisesRegex(ValueError, "halo"):
                check()
            limit_fringe(rgb, a)
            self.assertEqual(check(), [0] * 4)
            self.assertEqual(read_png(out).shape, (96, 104, 3))


class Materials(unittest.TestCase):
    def test_wet_registration(self):
        mask = wet_mask((2160, 3840))
        self.assertTrue(mask[586 * 3, 978 * 3])
        self.assertFalse(mask[125, 121])
        self.assertFalse(mask[1780, 1720])

    def test_open_licensed_type(self):
        for key in ("P08", "P01", "P02", "P03"):
            with self.subTest(key):
                mask, font = type_mask(key, (2160, 3840), FONTS)
                self.assertTrue((mask == 1).any() and ((mask > 0) & (mask < 1)).any())
                self.assertEqual(font["licence"], "OFL-1.1")
                self.assertEqual(font["text"], "ПУСК" if key == "P08" else "04")

    def test_inverted_green(self):
        source = np.array([[10, 20, 0, -0.8, 0.6, 0, -1, 0], [2, 4, 1, 0, 0, 0, -1, 0]], float)
        normals = np.array([[0, 0.6, 0.8], [1, 0, 0]], float)
        sweep(normals, project_controls(source))
        with self.assertRaisesRegex(ValueError, "OpenGL"):
            sweep(normals * [1, -1, 1], project_controls(source))

    def test_backlight(self):
        rgba = np.full((16, 16, 4), 65535, np.uint16)
        normal = np.zeros((16, 16, 3), np.float32)
        normal[:, :, 2] = 1
        self.assertEqual(backlight(normal, rgba, rgba[..., 3]), 0.0)
        normal[5:10, 5:10, 2] = -1
        with self.assertRaisesRegex(ValueError, "rear|rise"):
            backlight(normal, rgba, rgba[..., 3])


class Volume(unittest.TestCase):
    def test_missing_atlas(self):
        files = complete_set()
        self.assertEqual(len(files), 137)
        check_inventory(files)
        files.remove("sixway_BBF.png")
        with self.assertRaisesRegex(ValueError, "sixway_BBF"):
            check_inventory(files)

    def test_occlusion(self):
        d = np.full((9, 9, 9), 0.4, np.float32)
        rlt, bbf, alpha = illuminate(d)
        self.assertGreater(rlt[4, -1, 0], rlt[4, 0, 0])
        np.testing.assert_allclose(rlt[:, ::-1, 0], rlt[:, :, 1])
        np.testing.assert_allclose(rlt[::-1, :, 2], bbf[:, :, 0])
        self.assertGreater(bbf[4, 4, 2], bbf[4, 4, 1])
        np.testing.assert_allclose(alpha, 1 - np.exp(-3.6), atol=1.0e-6)

    def test_volume_repeatability_and_motion(self):
        sample = {"radius": 0.3, "cx": 0.5, "cy": 0.5, "area": 0.6, "heat": 0.4}

        def run():
            return list(
                cells(
                    np.zeros((64, 64, 2), np.float32),
                    np.full((64, 64), 0.5, np.float32),
                    [sample, sample],
                    depth=12,
                )
            )

        a, b = run(), run()
        for x, y in zip(a[0], b[0], strict=True):
            np.testing.assert_array_equal(x, y)
            seam_metrics(encode(x))
        self.assertGreater(np.mean(abs(a[0][-1] - a[1][-1])), 0.001)


def compare(first, second):
    """Check every file and sidecar produced by the five bakers, excluding QA reports."""

    def inventory(folder):
        doc = json.loads((folder / "MANIFEST.json").read_text())
        files = {"MANIFEST.json"}
        for e in doc["assets"]:
            files.add(e["file"])
            files.update(e["sidecars"])
        check_inventory(e["file"] for e in doc["assets"])
        return {p: sha(folder / p) for p in sorted(files)}

    if first.resolve() == second.resolve():
        raise ValueError("Use independent output directories")
    a, b = inventory(first), inventory(second)
    different = sorted(k for k in a.keys() | b.keys() if a.get(k) != b.get(k))
    if different:
        raise ValueError(f"Non-deterministic outputs: {different}")
    print(f"PASS {len(a)} byte-identical files including manifest and sidecars")


if __name__ == "__main__":
    p = argparse.ArgumentParser(add_help=False)
    p.add_argument("--compare", nargs=2, type=Path)
    args, remaining = p.parse_known_args()
    if args.compare:
        compare(*args.compare)
    unittest.main(argv=[sys.argv[0], *remaining])
