#!/usr/bin/env python3
"""Exercise the comparator without local reference media or a desktop session."""

import io
import subprocess
import tempfile
import unittest
from contextlib import redirect_stdout
from fractions import Fraction as F
from pathlib import Path

import numpy as np
import OpenEXR
import phase10_checks as checks
import phase10_compare as compare
from baker_io import save_png, sha
from PIL import Image


class Fixture(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)


class Matching(Fixture):
    def test_milestones(self):
        stills, cues, _ = compare.plan()
        ticks = {s.frame: s.tick for s in stills}
        self.assertEqual(
            set(ticks), {0, 100, 112, 185, 206, 232, 240, 259, 264, 600, 614, 750, 800}
        )
        for frame in (0, 185, 206, 232, 240, 264):
            self.assertEqual(ticks[frame], cues[compare.STILLS[frame]]["tick"])
        self.assertLess(cues["C04"]["tick"], ticks[100])
        self.assertLess(ticks[100], cues["C05"]["tick"])
        self.assertEqual(ticks[600], cues["C08"]["tick"])
        self.assertEqual(ticks[614] - cues["C09"]["tick"], 48)
        self.assertEqual(ticks[800] - ticks[750], 240)
        self.assertEqual(
            [s.tick for s in compare.plan(1500)[0] if s.shot == "S04"], [1500, 1740]
        )
        with self.assertRaises(ValueError):
            compare.plan(2400)

    def test_nonuniform_times_and_offset(self):
        times = np.array([0, 8000, 16000, 25000, 34000, 55000])
        self.assertEqual(compare.nearest(times, 0, F(12, 1000)), 1)
        self.assertEqual(compare.nearest(times, 2, F(9, 1000)), 3)
        with self.assertRaisesRegex(ValueError, "no capture"):
            compare.nearest(times, 0, F(45, 1000))

    def test_mkv_by_index_and_count(self):
        path = self.root / "input.mkv"
        raw = b"".join(bytes([v, 50, 90]) * 1280 * 720 for v in (11, 22, 33, 44))
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-f",
                "rawvideo",
                "-pix_fmt",
                "rgb24",
                "-s",
                "1280x720",
                "-r",
                "25",
                "-i",
                "-",
                "-c:v",
                "ffv1",
                path,
            ],
            input=raw,
            check=True,
        )
        times = np.array([0, 8200, 16900, 24900])
        indices = [compare.nearest(times, n, F(0)) for n in (3, 1, 1)]
        selected = compare.extract(path, times, indices, self.root)
        self.assertEqual(list(selected), [1, 3])
        for i in selected:
            rgb, alpha = compare.load_sdr(selected[i])
            self.assertFalse(alpha)
            self.assertEqual(rgb[0, 0].tolist(), [(i + 1) * 11, 50, 90])
        with self.assertRaisesRegex(ValueError, "count mismatch"):
            compare.extract(path, times[:-1], [1], self.root)

    def test_image_formats(self):
        p = self.root / "test.png"
        save_png(p, np.full((720, 1280, 4), 128 * 257, np.uint16))
        rgb, alpha = compare.load_sdr(p)
        self.assertTrue(alpha)
        self.assertEqual(int(rgb.max()), 64)
        save_png(p, np.ones((20, 40, 3), np.uint8))
        with self.assertRaisesRegex(ValueError, "720p"):
            compare.load_sdr(p)


class Timing(Fixture):
    def setUp(self):
        super().setUp()
        _, self.cues, self.shots = compare.plan()
        self.observed = {
            k: (
                F(r["tick"], 120),
                F(r["tick"] + r["dur_ticks"], 120) if r["dur_ticks"] else None,
            )
            for k, r in self.cues.items()
        }

    def outcomes(self):
        return checks.timing(self.cues, self.shots, self.observed)

    def test_all_cues_and_onset_tolerances(self):
        self.assertTrue(all(r["passed"] for r in self.outcomes().values()))
        start, end = self.observed["C02"]
        for n, ok in ((1, True), (2, False)):
            self.observed["C02"] = (start + F(n, 120), end + F(n, 120))
            self.assertEqual(self.outcomes()["C02"]["passed"], ok)
        del self.observed["C16"]
        self.assertFalse(self.outcomes()["C16"]["passed"])
        self.observed["C03"] = (self.observed["C03"][0], None)
        self.assertFalse(self.outcomes()["C03"]["passed"])

    def test_both_duration_boundaries(self):
        row = self.outcomes()["C04"]
        start = self.observed["C04"][0]
        for sign in (-1, 1):
            for us, ok in ((40000, True), (40001, False)):
                self.observed["C04"] = (
                    start,
                    start + row["reference"] + F(sign * us, 1000000),
                )
                self.assertEqual(self.outcomes()["C04"]["passed"], ok)

    def test_cut_and_csv(self):
        with self.assertRaisesRegex(ValueError, "continuous"):
            checks.reference_duration(self.cues["C04"], {"S01": (0, 110)})
        p = self.root / "times.csv"
        p.write_text("cue,start_frame,end_frame\nC00,1,\nC01,1,2\n")
        times = [0, 8100, 17000]
        self.assertEqual(
            checks.observations(p, times, F(81, 10000))["C01"], (0, F(89, 10000))
        )
        for row in ("C01,1,0", "C01,0,4", "C00,0,"):
            p.write_text("cue,start_frame,end_frame\nC00,1,\n" + row + "\n")
            with self.assertRaises(ValueError):
                checks.observations(p, times, F(0))


class Rules(Fixture):
    def test_banned_sources_and_clean_control(self):
        for d in ("src", "tools", "assets/processed"):
            folder = self.root / d
            folder.mkdir(parents=True)
            (folder / "manifest.json").write_text("{}")
        shader = self.root / "src/scene.frag"
        shader.write_text(
            "// Blinn-Phong\nvec3 cold=vec3(.2,.2,.2);\nfloat f=pow(1.-vh,5.);"
        )
        (self.root / "tools/qa-capture.sh").write_text("ffmpeg -i output.mkv -f null -")
        self.assertEqual(checks.scan(self.root), (5, []))
        shader.write_text(
            "vec3 fire=vec3(\n1.,.37,.02);\nfloat s=pow(max(dot(n,h),0.),p);"
        )
        (self.root / "src/CMakeLists.txt").write_text(
            "target_link_libraries(foo avcodec)"
        )
        (self.root / "tools/test.py").write_text(
            "x='../../refs/movie.mkv'\nload('assets/motion_studies/clip')"
        )
        (self.root / "assets/processed/K00_art.png").write_bytes(b"\0")
        hits = checks.scan(self.root)[1]
        self.assertCountEqual(
            [r for _, _, r in hits],
            [
                "literal fire RGB",
                "Blinn-Phong heuristic",
                "reference path",
                "reference path",
                "video decoder",
                "key art",
            ],
        )
        self.assertIn(("src/scene.frag", 1, "literal fire RGB"), hits)


class Comparison(Fixture):
    def test_sheet_layout_and_repeatability(self):
        ref = np.full((720, 1280, 3), 38, np.uint8)
        candidate = np.full_like(ref, 191)
        p = self.root / "proof.png"
        still = compare.plan()[0][0]

        def draw():
            compare.sheet(p, still, ref, candidate, {"L01": 4.25}, "OFFLINE", "srgb")
            return sha(p)

        self.assertEqual(draw(), draw())
        with Image.open(p) as im:
            self.assertEqual(im.size, (2560, 804))
            self.assertEqual(im.getpixel((1300, 84)), (191,) * 3)
            self.assertLess(im.getpixel((1279, 84))[0], 38)
            self.assertGreater(len(im.crop((0, 0, 2560, 84)).getcolors(5000)), 10)

    def test_full_report_positive_and_negative(self):
        stills, cues, _ = compare.plan()
        offline = self.root / "dumps"
        refs = self.root / "frames"
        out = self.root / "out"
        observations = self.root / "observed.csv"
        observations.write_text(
            "cue,start_tick,end_tick\n"
            + "".join(
                f"{k},{r['tick']},{r['tick'] + r['dur_ticks']}\n"
                for k, r in cues.items()
            )
        )
        for s in stills:
            value = 255 if s.label == "R01" else 70 + s.frame % 90
            ref = np.full((720, 1280, 3), value, np.uint8)
            save_png(refs / f"{s.frame:05d}.png", ref.astype(np.uint16) * 257)
            save_png(offline / f"tick_{s.tick:04d}.png", ref)
        exr = offline / "tick_0000.exr"
        OpenEXR.File({}, {c: np.ones((720, 1280), np.float16) for c in "RGBA"}).write(
            str(exr)
        )
        args = [
            "--offline",
            str(offline),
            "--refs",
            str(refs),
            "--full-report",
            "--out-dir",
            str(out),
            "--transfer",
            "bt1886",
        ]
        with redirect_stdout(io.StringIO()):
            self.assertEqual(
                compare.main([*args, "--observations", str(observations)]), 0
            )
        text = (out / "comparison.md").read_text()
        self.assertIn("17/17 within", text)
        self.assertIn("18/18 observations", text)
        self.assertIn("1 paired EXRs", text)
        self.assertEqual(len(list(out.glob("*.png"))), 13)
        save_png(offline / "tick_0000.png", np.zeros_like(ref))
        with redirect_stdout(io.StringIO()):
            self.assertEqual(compare.main(args), 1)
        text = (out / "comparison.md").read_text()
        self.assertIn("SDR regions | FAIL", text)
        self.assertIn("Visual timing | MISSING", text)


if __name__ == "__main__":
    unittest.main()
