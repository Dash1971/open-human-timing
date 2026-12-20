import unittest
from importlib.util import find_spec


@unittest.skipUnless(
    find_spec("numpy") and find_spec("chess"), "needs research packages"
)
class FullnessTests(unittest.TestCase):
    def test_earned_increments_and_cutoff(self):
        import numpy as np

        from research.guard_replay import lookup_fraction

        for base, inc in ((60, 0), (60, 1), (120, 1)):
            for end in (10, 16):
                for side in (0, 1):
                    self.assertEqual(lookup_fraction(base, base, inc, side, end), 1)
                    j = 2 * (end - 2) + side
                    earned = (end - 2) * inc
                    left = np.array(
                        [base + earned, base * 0.65 + earned, base * 0.3 + earned, 0]
                    )
                    np.testing.assert_allclose(
                        lookup_fraction(left, base, inc, j, end), [1, 0.65, 0.3, 0]
                    )
                    np.testing.assert_array_equal(
                        lookup_fraction(left, base, inc, j + 2, end),
                        left / (base + 40 * inc),
                    )
                    np.testing.assert_array_equal(
                        lookup_fraction(left, base, inc, j, 0), left / (base + 40 * inc)
                    )
        # 60 s still showing on move 10 means 8 s were spent, one per increment.
        self.assertAlmostEqual(lookup_fraction(60, 60, 1, 16, 10), 52 / 60)
        self.assertLess(lookup_fraction(46, 60, 1, 16, 10), 0.65)

    def test_replay_pairs_and_real_clock(self):
        import numpy as np

        from research.bullet_middle import replay
        from timing import Lookup

        model = Lookup.load("models/enhanced.json")
        for base, inc in ((60, 0), (60, 1), (120, 1)):
            line = {
                "base": base,
                "inc": inc,
                "id": 9,
                "ratings": [1370, 1920],
                "turns": [(1.2, 25)] * 60,
                "flag": False,
            }
            labels = [0] * 10 + [1, 2, 3, 2, 1] * 10
            times = [
                replay(model, line, labels, True, opening_through=k)[3]
                for k in (0, 10, 16)
            ]
            for side in (0, 1):
                old, short, long = [np.stack(t[side]) for t in times]
                np.testing.assert_array_equal(short[:9], long[:9])
                if not inc:
                    np.testing.assert_array_equal(old, long)
                if (base, inc) == (60, 1):
                    self.assertTrue((old[0] != long[0]).any())
                    self.assertTrue((short[9] != long[9]).any())
                # No path earns extra clock time at the transition.
                self.assertTrue((np.diff(long, axis=0) <= inc).all())

    def test_paired_clock_metrics(self):
        import numpy as np

        from research.fullness import compare

        rows = [
            (1, 50, np.array([[38, 42], [48, 52], [50, 50]])),
            (1, 40, np.array([[28, 32], [38, 42], [40, 40]])),
        ]
        old, short, long = list(compare(rows))
        np.testing.assert_allclose(old, [0, 2, 45, 35, 10, 10, 0, 0, 0])
        np.testing.assert_allclose(short, [10, 2, 45, 45, 2, 0, -10, -10, -10])
        np.testing.assert_allclose(long, [16, 2, 45, 45, 0, 0, -10, -10, -10])
