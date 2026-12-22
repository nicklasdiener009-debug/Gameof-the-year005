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
