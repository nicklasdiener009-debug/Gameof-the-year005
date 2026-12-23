"""Lighter versions of plants stay within their triangles, their place and what they cover."""
import pathlib
import sys
import unittest

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import lighter  # noqa: E402
import plants  # noqa: E402


class Lighter(unittest.TestCase):
    def test_steps_of_a_heather(self):
        (part,), most = plants.heather(5).values(), lighter.of_shape("heather_1")
        whole = lighter.face(part["p"], part["i"])[1].sum()
        for many in most:
            one = lighter.step(part, many)
            self.assertLessEqual(len(one["i"]), many)
            self.assertEqual(one["i"].max() + 1, len(one["p"]))
            self.assertEqual({len(one[key]) for key in ("p", "n", "uv", "c")}, {len(one["p"])})
            self.assertTrue((one["p"].min(0) > part["p"].min(0) - .06).all() and (one["p"].max(0) < part["p"].max(0) + .06).all())
            self.assertGreater(lighter.face(one["p"], one["i"])[1].sum(), .35 * whole)

    def test_a_flat_sheet_keeps_its_outline(self):
        x, z = (a.ravel() for a in np.meshgrid(np.arange(9.0), np.arange(9.0)))
        corner = np.arange(64) + np.arange(64) // 8
        i = np.concatenate([np.stack([corner, corner + 9, corner + 1], 1), np.stack([corner + 1, corner + 9, corner + 10], 1)])
        p = np.stack([x, 0 * x, z], 1)
        less = lighter.fewer(p, i, 2)
        self.assertEqual(len(less), 2)
        self.assertAlmostEqual(lighter.face(p, less)[1].sum(), 64)

    def test_the_same_every_time(self):
        part, = plants.reed(3).values()
        a, b = lighter.step(part, 60), lighter.step(part, 60)
        self.assertTrue((a["p"] == b["p"]).all())


if __name__ == "__main__":
    unittest.main()
