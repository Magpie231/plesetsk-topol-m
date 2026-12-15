"""Small in-memory regression cases. No evidence is written or locked here."""
import unittest
from unittest.mock import patch

import numpy as np
import yaml
import verify_phase01 as qa
import phase01_look as look


class Phase01Checks(unittest.TestCase):
    def test_no_duplicate_yaml_keys(self):
        with self.assertRaisesRegex(ValueError, "duplicate"):
            yaml.load("locked: false\nlocked: true", Loader=qa.CanonicalLoader)

    def test_ranges(self):
        row = dict(camera="Wide", use=["colour"])
        rows = [dict(row, id="S01", first_frame=0, last_frame=2),
                dict(row, id="S02", first_frame=3, last_frame=4)]
        self.assertEqual(qa.shots(rows, 5)["S02"], (3, 4))
        for count in (4, 6):
            self.assertRaises(ValueError, qa.shots, rows, count)
        for start in (2, 4):
            rows[1]["first_frame"] = start
            self.assertRaises(ValueError, qa.shots, rows, 5)

    def test_reference(self):
        index = {"S01": (0, 3)}
        row = dict(shot="S01", frame=3, ts="00:00.120")
        qa.reference(row, index)
        self.assertRaises(ValueError, qa.reference, dict(row, frame=4, ts="00:00.160"), index)
        self.assertRaises(ValueError, qa.reference, dict(row, ts="00:00.119"), index)

    def test_bounds(self):
        self.assertFalse(qa.geometry(dict(type="rect", xywh=[0.9, 0, 0.2, 1])))
        self.assertFalse(qa.geometry(dict(type="polyline", xy=[[0, 0], [1, -0.1]])))
        self.assertFalse(qa.geometry(dict(type="point", xy=[True, 1])))
        self.assertTrue(qa.geometry(dict(type="point", xy=[0, 1])))

    def test_clip_threshold_and_polygon(self):
        rgb = np.full((720, 1280, 3), 249, dtype=np.uint8)
        rgb[0, 0, 2] = 250
        row = dict(id="R01", use="fold", frame=0, clipped_pct=25,
                   polygon_px=[[0, 0], [1, 0], [1, 1], [0, 1]])
        with patch.object(qa, "pixels", return_value=rgb):
            self.assertEqual(qa.clipping(row), (1, 4))
            for changes in [dict(clipped_pct=0), dict(use="lut_mid"), dict(use="lut_smoke"),
                            dict(polygon_px=[[0, 0], [1280, 0], [0, 2]])]:
                self.assertRaises(ValueError, qa.clipping, dict(row, **changes))

    def test_approved_colour_frames(self):
        rows = qa.block("samples")["samples"]
        qa.colour_coverage(rows)
        for key in ("R02", "R03"):
            for change in (dict(frame=600, ts="00:24.000"), dict(shot="S04"),
                           dict(ts="00:24.000"), dict(id="R99"), dict(use="puddle")):
                with self.subTest(key=key, change=change):
                    changed = [dict(r, **change) if r["id"] == key else r for r in rows]
                    with self.assertRaisesRegex(ValueError, key):
                        qa.coverage(changed)

    def test_partial_register_still_fails(self):
        rows = [r for r in qa.block("samples")["samples"] if r["id"] in
                {"R01", "R02", "R03", "R04", "R05", "R06", "R07"}]
        with self.assertRaisesRegex(ValueError, "missing sample categories"):
            qa.coverage(rows)

    def test_display_caps(self):
        for name, cap in (("shock_px", 6), ("haze_px", 2), ("bloom_k", 0.15)):
            params = {"curve": "smoothstep", name: [[0, 0], [2, cap]]}
            row = dict(id="test", params=params, dur_ticks=2)
            qa.display_caps([row])
            for key in ([2, cap+0.01], [3, 0], [2, -1], [2, True], [0, 0]):
                params[name][-1] = key
                with self.assertRaisesRegex(ValueError, name):
                    qa.display_caps([row])
            params[name][-1] = [2, cap]
            params[name + "_max"] = cap + 1
            with self.assertRaisesRegex(ValueError, name):
                qa.display_caps([row])

    def test_tick_order(self):
        data = qa.block("cues")
        for i, row in enumerate(data["cues"]):
            row["tick"] = i
        for index, invalid in [(0, 1), (1, None), (7, 5), (17, 18.5)]:
            data["cues"][index]["tick"] = invalid
            with self.assertRaisesRegex(ValueError, "non-decreasing"):
                qa.cues(data, {}, {})
            data["cues"][index]["tick"] = index

    def test_reset_boundary(self):
        rows = qa.block("cues")["cues"]
        for row in rows[14:16]:
            row.update(tick=3, dur_ticks=7)
        rows[16]["tick"] = 10
        rows[17]["tick"] = 10 + rows[16]["dur_ticks"]
        qa.reset(rows)
        rows[15]["dur_ticks"] += 1
        self.assertRaises(ValueError, qa.reset, rows)
        rows[15]["dur_ticks"] -= 1
        rows[17]["tick"] -= 1
        self.assertRaises(ValueError, qa.reset, rows)
        rows[17]["tick"] += 1
        rows[17]["dur_ticks"] = 1
        self.assertRaises(ValueError, qa.reset, rows)


class LookChecks(unittest.TestCase):
    def test_preview_endpoints(self):
        _, data, curves = look.preview()
        self.assertEqual(len(curves["light"]), data["cues"][-1]["tick"] + 1)
        self.assertTrue(all(v[0] == v[-1] == 0 for v in curves.values()))

    def test_light_jump(self):
        rows = qa.block("cues")["cues"]
        rows[10]["params"]["light"][0][1] = 0.5
        with self.assertRaisesRegex(ValueError, "discontinuity"):
            look.envelope(rows, "light", 1)

    def test_approved_frame_uses_exact_polygons(self):
        rgb = np.zeros((720, 1280, 3), dtype=np.uint8)
        with patch.object(look, "reference_image", return_value=rgb):
            regions = list(look.grading_regions(614))
        self.assertEqual([row["id"] for row, _, _ in regions], ["R02", "R03"])
        for row, _, valid in regions:
            self.assertFalse(valid.all())
            x, y, r, b = row["box"]
            np.testing.assert_array_equal(valid, qa.polygon_mask(row)[y:b, x:r])

    def test_colour_distance(self):
        self.assertAlmostEqual(look.delta_e((50, 2.6772, -79.7751),
                                             (50, 0, -82.7485)), 2.0425, places=4)
        np.testing.assert_allclose(look.lab(np.ones(3)), [100, 0, 0], atol=1e-6)

    def test_native_scale_and_mask(self):
        ref = np.array([[[30, 70, 110], [255, 255, 255]]], dtype=np.uint8)
        valid = ref.max(2) < 250
        four_k = ref.repeat(3, axis=0).repeat(3, axis=1)
        four_k[:, 3:] = 0
        self.assertAlmostEqual(look.compare(ref, valid, four_k, "bt1886"), 0.0)
        four_k[:, :3] = 255
        self.assertGreater(look.compare(ref, valid, four_k, "bt1886"), 6)
        with self.assertRaisesRegex(ValueError, "capture"):
            look.compare(ref, valid, four_k[1:], "bt1886")


if __name__ == "__main__":
    unittest.main()
