"""Tests of calm.py that need no Unreal: python3 -m unittest -q test_calm, in this folder."""
import unittest

import numpy as np

import calm


def bricks(noise):
    """Two tones side by side with a joint between them, and specks all over."""
    a = np.full((256, 256, 3), 150.0)
    a[:, 128:] = 90
    a[:, 124:132] = 200
    return np.clip(a + np.random.default_rng(1).normal(0, noise, a.shape), 0, 255).astype("u1")


NEEDS = unittest.skipUnless(calm.uniform_filter, "needs scipy")


class Calm(unittest.TestCase):
    @NEEDS
    def test_noise_goes_and_edges_stay(self):
        before = bricks(12)
        after = calm.calm("brick_laid", before)[0].astype(float)
        self.assertLess(after[:, 20:100].std(), before[:, 20:100].astype(float).std() * .5)
        step = after[:, 124:132].mean() - after[:, 100:118].mean()
        self.assertGreater(step, 35)
        self.assertAlmostEqual(after[:, 20:100].mean(), 150, delta=3)

    @NEEDS
    def test_slopes_stay_slopes(self):
        flat = np.zeros((128, 128, 3), "u1")
        flat[:] = (128, 128, 255)
        made = calm.calm("stone_cut", bricks(5)[:128, :128], flat, flat)[1].astype(float)
        self.assertLess(np.abs(np.linalg.norm(made / 127.5 - 1, axis=2) - 1).max(), .03)

    def test_sheets_of_many_pictures_are_left_alone(self):
        self.assertTrue(calm.left("kit") and calm.left("belt_1_far") and calm.left("melt3"))
        self.assertFalse(calm.left("oak"))


if __name__ == "__main__":
    unittest.main()
