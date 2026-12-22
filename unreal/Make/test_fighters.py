"""The bodies of the fighters on a recorded duel, without Unreal: they stand, hold their swords and never jerk."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
UNREAL = HERE.parent
SOURCE = UNREAL / "Source/FFCombat/Private"


class Bodies(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = tempfile.TemporaryDirectory()
        cls.run_ = Path(cls.folder.name) / "run"
        subprocess.run(["c++", "-std=c++20", "-O2", "-Wall", "-Wextra", "-Wshadow", "-Werror", f"-I{SOURCE}", HERE / "fighter_test/run.cpp",
                        SOURCE / "FFBodyPose.cpp", SOURCE / "FFCostume.cpp", "-o", cls.run_], check=True)

    @classmethod
    def tearDownClass(cls):
        cls.folder.cleanup()

    def measured(self, pictures):
        done = subprocess.run([self.run_, HERE / "fighter_test/plate.txt", UNREAL / "Data/duel.txt", str(pictures)], capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr)
        return json.loads(done.stdout)

    def test_a_whole_duel(self):
        for pictures in (1, 3):  # 60 and 180 a second
            with self.subTest(pictures=pictures):
                got = self.measured(pictures)
                self.assertTrue(got["numbers"], "a joint has no place")
                self.assertLess(got["slide"], 0.001, "a standing foot slides (metres in a picture)")
                self.assertGreater(got["lowest_ankle"], 0.08, "a foot sinks into the ground")
                self.assertLess(got["limbs"], 0.025, "a limb is stretched")
                self.assertLess(got["hand_mean"], 0.002, "hands are off the grip")
                self.assertLess(got["hand_99"], 0.05, "hands are off the grip")
                self.assertLess(got["turn_99"], 15, "bones turn too fast (radians a second)")
                self.assertLess(got["turn_worst"], 80, "a bone jumps")
                self.assertLess(got["cloth_99"], 0.06, "cloth lies inside a leg")

    def test_same_every_time(self):
        self.assertEqual(self.measured(1), self.measured(1))


class Court(unittest.TestCase):
    """The place around the duel, with even stones instead of the pictures of the pack."""

    def setUp(self):
        try:
            import numpy
        except ImportError:
            self.skipTest("needs numpy")
        sys.path.insert(0, str(HERE))
        import court
        self.np, self.court = numpy, court
        self.flat = lambda u, v: numpy.ones_like(u)

    def test_feet_stand_on_the_stones(self):
        corners = self.court.floor(lambda u, v: self.np.sin(u * 40) * 0.5 + 0.5).parts["cobble"][0][0]
        near = corners[self.np.hypot(corners[:, 0], corners[:, 2]) < 8]
        self.assertLessEqual(near[:, 1].max(), 1e-6)
        self.assertGreater(near[:, 1].min(), -0.03)

    def test_everything_is_seen_from_outside(self):
        for shape in (self.court.floor(self.flat), self.court.side(self.flat)):
            for material, parts in shape.parts.items():
                for corners, normals, _, triangles in parts:
                    a, b, c = (corners[triangles[:, k]] for k in range(3))
                    faces = self.np.cross(b - a, c - a)
                    real = self.np.linalg.norm(faces, axis=1) > 1e-7
                    along = (faces * normals[triangles[:, 0]]).sum(1)[real]
                    self.assertGreater((along > 0).mean(), 0.99, material)

    def test_round_bars_face_outwards(self):
        shape = self.court.Shape()
        shape.tube("iron", [(0, 0, 0), (0, 0.5, 0), (0, 1, 0)], 0.1)
        corners, normals, _, _ = shape.parts["iron"][0]
        self.assertTrue(((corners * [1, 0, 1] * normals).sum(1) > 0.09).all())
        block = self.court.Shape()
        block.block("iron", (-1, -1, -1), (1, 1, 1), 0.1)
        for corners, normals, _, _ in block.parts["iron"]:
            self.assertGreater((corners.mean(0) * normals[0]).sum(), 0.9)

    def test_the_sides_meet(self):
        np, court = self.np, self.court
        corners = np.concatenate([p[0] for p in court.side(self.flat).parts["block"]])
        self.assertGreater(court.WIDE * court.SIDES, 2 * np.pi * court.RADIUS)
        self.assertLess(corners[:, 2].max(), 1.1, "nothing stands where they fight")


class Files(unittest.TestCase):
    def test_quaternions(self):
        try:
            import numpy as np
        except ImportError:
            self.skipTest("needs numpy")
        sys.path.insert(0, str(HERE))
        import fighter_files
        import stage
        rng = np.random.default_rng(1)
        for q in [*rng.normal(size=(50, 4)), np.array([1.0, 0, 0, 0]), np.array([0, 1.0, 0, 1e-4]), np.array([0, 0, 1.0, 0])]:
            q = q / np.linalg.norm(q)
            m = stage.matrix({"rotation": q.tolist()})
            back = fighter_files.quaternion(m)
            self.assertAlmostEqual(abs(float(back @ q)), 1.0, places=6)


if __name__ == "__main__":
    unittest.main()
