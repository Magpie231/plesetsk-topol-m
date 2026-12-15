"""Small in-memory regression cases. No evidence is written or locked here."""
import unittest
from unittest.mock import patch

import numpy as np
import yaml
import verify_phase01 as qa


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


if __name__ == "__main__":
    unittest.main()
