"""What stands about the team's start leaves the building ground, the ways, the water and the ore free."""
import json
import pathlib
import sys
import unittest

import numpy as np
from scipy.ndimage import binary_dilation, label

WORLD = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(WORLD))
import yard_blocks  # noqa: E402

CELL, HALF = .25, 75


def away(points, line):
    """The least distance of each point to a line of straight pieces."""
    least = np.full(len(points), np.inf)
    for a, b in zip(line[:-1], line[1:]):
        way = b - a
        t = np.clip((points - a) @ way / max(way @ way, 1e-9), 0, 1)
        least = np.minimum(least, np.linalg.norm(points - a - t[:, None] * way, axis=1))
    return least


class Yard(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        shaped = json.loads((WORLD / "shaped.json").read_text("utf-8"))
        cls.yard, cls.brooks = shaped["yard"], shaped["brooks"]
        boxes = np.array([b for _, b in yard_blocks.build(cls.yard, lambda x, z: 0.0)]) / 1000
        # Metres east and SOUTH of the yard's middle, as shaped.json counts.
        west, east = boxes[:, 0] - cls.yard["x"], boxes[:, 3] - cls.yard["x"]
        north, south = cls.yard["z"] - boxes[:, 5], cls.yard["z"] - boxes[:, 2]
        cls.boxes = np.stack([west, north, east, south], 1)
        cls.low, cls.high = boxes[:, 1], boxes[:, 4]
        # Points all over every box, half a metre apart at most.
        cls.points = np.concatenate([np.stack(np.meshgrid(np.linspace(a, c, int((c - a) * 2) + 2),
                                                          np.linspace(b, d, int((d - b) * 2) + 2)), -1).reshape(-1, 2)
                                     for a, b, c, d in cls.boxes])

    def test_the_building_ground_stays_free(self):
        w, n, e, s = self.yard["level"]
        x, z = self.points.T
        self.assertFalse(((x > w) & (x < e) & (z > n) & (z < s)).any())

    def test_ways_water_and_ore_stay_free(self):
        for path in self.yard["paths"]:
            self.assertGreater(away(self.points, np.array(path, float)).min(), 2.0, path)
        for brook in self.brooks:
            line = (np.array(brook["points"]) - [self.yard["x"], self.yard["z"]]) * [1, -1]
            self.assertGreater(away(self.points, line).min(), 3.5)
        east, south, reach = self.yard["iron_ground"]
        self.assertGreater(np.linalg.norm(self.points - [east, south], axis=1).min(), reach + 2)
        # The iron vein north of the yard, at 1795 2080 on the map.
        vein = [1795 - self.yard["x"], self.yard["z"] - 2080]
        self.assertGreater(np.linalg.norm(self.points - vein, axis=1).min(), 14)
        for oak in self.yard["oaks"]:
            self.assertGreater(np.linalg.norm(self.points - oak, axis=1).min(), 3)

    def test_nobody_is_shut_in(self):
        many = int(2 * HALF / CELL)
        taken = np.zeros((many, many), bool)
        at = lambda v: np.clip(((v + HALF) / CELL).astype(int), 0, many - 1)
        # What is higher than a step and begins below a head.
        for (w, n, e, s), low, high in zip(self.boxes, self.low, self.high):
            if high > .5 and low < 1.8:
                taken[at(np.array(n)):at(np.array(s)) + 1, at(np.array(w)):at(np.array(e)) + 1] = True
        groups, _ = label(~binary_dilation(taken, np.ones((3, 3)), int(.3 / CELL)))
        shut = np.bincount(groups.ravel())[1:]
        shut = np.delete(shut, groups[0, 0] - 1)
        # Gaps inside a thing are no places; a square metre would be one.
        self.assertLess(max(shut, default=0) * CELL ** 2, 1.0)


if __name__ == "__main__":
    unittest.main()
