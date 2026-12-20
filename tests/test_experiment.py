import unittest
from importlib.util import find_spec


@unittest.skipUnless(find_spec("numpy") and find_spec("chess"), "offline dependencies")
class ExperimentTests(unittest.TestCase):
    def test_score_with_ties(self):
        import numpy as np

        from research.score import distribution_score

        x = np.array([3.0, 0.0, 3.0, 4.0])
        p = np.array([0.1, 0.4, 0.3, 0.2])
        for y in (0, 1.5, 3, 10):
            expected = p @ abs(x - y) - 0.5 * p @ abs(x[:, None] - x) @ p
            self.assertAlmostEqual(distribution_score(x, p, y), expected)

    def test_projection_matches_runtime(self):
        import numpy as np

        from research.score import scores
        from timing import SPEEDS, wait_seconds

        for base, inc in [(60, 0), (120, 1), (180, 0), (300, 5), (900, 10)]:
            for left in [3, 5, 6, 40, base]:
                row = {"base": base, "inc": inc, "left": left, "seconds": 2}
                times = np.array([0.15, 2, 4, 13])
                w = np.array([0.1, 0.4, 0.3, 0.2])
                for factor in SPEEDS.values():
                    projected = scores(row, times, w, np.array([[factor, 1]]), 0.19)[1]
                    manual = 0.19 + w @ [
                        wait_seconds(
                            t, base=base, inc=inc, left=left, elapsed=0.19, style=factor
                        )
                        for t in times
                    ]
                    self.assertAlmostEqual(projected, manual)

    def test_pace_uses_same_side_increment(self):
        from research.pace import segments

        game = {
            "tc": "180+2",
            "inc": 2,
            "clocks": [x for i in range(31) for x in (180 - i, 180 - 2 * i)],
        }
        self.assertEqual(list(segments([game], "180+2")), [[3, 3], [4, 4]])

    def test_fit_and_sparse_backoff(self):
        from research.fit import fit
        from timing import Lookup

        row = {
            "base": 60,
            "inc": 0,
            "ply": 16,
            "rating": 1500,
            "left": 55,
            "legal": 20,
            "entropy": 1.1,
        }
        sample = [dict(row, seconds=x) for x in [0, 1, 2, 1, 2, 1, 3, 1]]
        table = fit(sample + [dict(row, rating=900, seconds=4)], "enhanced")
        model = Lookup(table)
        self.assertEqual(model.weights(**dict(row, rating=900)), model.rows["p1t3h2"])
        self.assertEqual(model.weights(**row), model.rows["p1t3h2r1"])
        self.assertEqual(sum(model.weights(**row)), 65535)
