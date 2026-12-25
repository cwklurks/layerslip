"""Small deterministic checks for the geometry scorer. Run with python test_score.py."""
import unittest

import numpy as np

import score


def plane(z, n=10):
    y, x = np.mgrid[:n, :n] * 6.0 + 98.0
    return np.stack((np.full_like(y, z), y, x), -1)


def brute(point, tri):
    """Independent all-faces formula using edge-side signs and plane distances."""
    a, b, c = tri[:, 0], tri[:, 1], tri[:, 2]
    n = np.cross(b - a, c - a)
    norm2 = (n * n).sum(1)
    inside = norm2 > 1e-14
    edge = np.full(len(tri), np.inf)
    for v, w in ((a, b), (b, c), (c, a)):
        delta, q = w - v, point - v
        inside &= (np.cross(delta, q) * n).sum(1) >= 0
        fraction = (delta * q).sum(1) / np.maximum((delta * delta).sum(1), 1e-20)
        diff = q - np.clip(fraction, 0, 1)[:, None] * delta
        edge = np.minimum(edge, (diff * diff).sum(1))
    face = ((point - a) * n).sum(1) ** 2 / np.maximum(norm2, 1e-20)
    return np.sqrt(np.where(inside, face, edge).min())


class Geometry(unittest.TestCase):
    center = [100.0] * 3

    def test_shift_and_thresholds(self):
        for shift in (0, 3, 3.01, 5, 5.01, 6, 6.01, 10, 10.01, 18):
            for row in score.score(plane(300 + shift), plane(300), self.center, 10):
                self.assertAlmostEqual(row["candidate_cm2"], 54 ** 2 * 1e-6)
                for d in score.CUTS:
                    for name in "PRF":
                        self.assertEqual(row[name + str(d)], float(shift <= d))

    def test_ring_endpoints(self):
        # Centroids have lateral offsets (0, 0) and (2, 2) from the radius axis.
        for z, counts in ((220, (1, 1)), (750, (1, 2)), (1550, (0, 1))):
            a = plane(z, 2)
            for row, count in zip(score.score(a, a, self.center, 10), counts):
                self.assertAlmostEqual(row["reference_cm2"], count * 18 * 1e-6)
                self.assertEqual(row["F6"], float(count > 0))

    def test_target_outside_ring(self):
        # The second plane is outside the short ring but can match its two source faces.
        row = score.score(plane(749, 2), plane(754, 2), self.center, 10)[0]
        self.assertEqual((row["P6"], row["R6"], row["F6"]), (1, 0, 0))

    def test_holes_and_empty_outputs(self):
        a = plane(300)
        b = a.copy()
        b[4, 4] = -1
        self.assertEqual(len(score.triangles(a)) - len(score.triangles(b)), 8)
        b[3:7, 3:7] = np.nan
        row = score.score(b, a, self.center, 10)[0]
        self.assertEqual(row["P6"], 1.0)
        self.assertLess(row["R6"], 1.0)
        swapped = score.score(a, b, self.center, 10)[0]
        self.assertEqual(row["R6"], swapped["P6"])
        self.assertEqual(row["F6"], swapped["F6"])
        row = score.score(np.full_like(a, -1), a, self.center, 10)[0]
        self.assertEqual((row["P6"], row["R6"], row["F6"]), (0, 0, 0))

    def test_brute_force(self):
        rng = np.random.default_rng(103)
        a = plane(320, 14)
        a[..., 0] += rng.uniform(-6, 6, a.shape[:2])
        a[1, 1] = a[0, 1]
        a[4:6, 6:8] = -1
        tri = score.triangles(a)
        points = rng.uniform([300, 90, 90], [340, 185, 185], (125, 3))
        points = np.vstack((points, tri[0], tri[4].mean(0)))
        direct = np.array([brute(p, tri) for p in points])
        result = score.distances(points, tri)
        near = direct <= 10.0
        np.testing.assert_array_equal(result <= 10.0, near)
        np.testing.assert_allclose(result[near], direct[near], atol=1e-9, rtol=0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
