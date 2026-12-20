import unittest
from importlib.util import find_spec


@unittest.skipUnless(
    find_spec("numpy") and find_spec("chess"), "needs research packages"
)
class BulletTests(unittest.TestCase):
    def test_move_ranges(self):
        from research.bullet import stages

        for j, stage in enumerate(("02-06", "07-16", "17-26", "27-36", "37-46", "47+")):
            move = (2, 7, 17, 27, 37, 47)[j]
            self.assertEqual(stages(2 * (move - 2)), stage)
            self.assertEqual(stages(2 * (move - 2) + 1), stage)

    def test_same_clock_includes_increment_and_guard(self):
        from types import SimpleNamespace
        from unittest.mock import Mock

        from research.bullet import same_clock
        from timing import RATIOS

        mass = [0] * len(RATIOS)
        mass[RATIOS.index(3.6)] = 65535
        model = SimpleNamespace(
            knots=[(60, 2.0), (160, 2.0)], weights=Mock(return_value=mass)
        )
        game = {
            "base": 60,
            "inc": 1,
            "ratings": [1234, 1567],
            "turns": [(2.5, 24)] * 12,
        }
        for label in (3, 6):
            x = same_clock(model, game, 11, label, 50)
            self.assertAlmostEqual(x[0, 2], 7.2 * 0.55)
            self.assertAlmostEqual(x[1, 5], 7.25)
            self.assertEqual(model.weights.call_args.kwargs["rating"], 1567)
            self.assertGreater(same_clock(model, game, 11, label, 7)[1, 2], 0)
            self.assertEqual(same_clock(model, game, 11, label, 6)[1, 2], 0)
            self.assertGreater(same_clock(model, game, 11, label, 6)[1, 3], 0)
        self.assertEqual(same_clock(model, game, 11, 2, 50)[1, 2], 0)

    def test_trace_reconstructs_first_flag_and_unplayed_turn(self):
        import numpy as np

        from research.bullet import FAST, trace
        from research.long_thinks import run_line
        from timing import Lookup, scale

        model = Lookup.load("models/enhanced.json")
        g = {
            "id": 3,
            "base": 60,
            "inc": 0,
            "ratings": [1500, 1700],
            "flag": True,
            "turns": [(2.25, 20)] * 121,
        }
        labels = [0] * 10 + [3] * 111
        banks, live, _, flags, summary = trace(model, g, labels)
        reference, _ = run_line(
            model, g, labels, scale(model.knots, 60, 0), [10, 15, 20, 25]
        )
        np.testing.assert_array_equal(summary, reference[FAST])
        survives = np.logical_and.accumulate(banks > 0, axis=0)
        np.testing.assert_array_equal(live, survives[:-1])
        self.assertTrue(flags.any())
        first = np.argmax(banks <= 0, axis=0)
        for side in (0, 1):
            np.testing.assert_array_equal(
                flags[side], (~survives[-1]) & (first % 2 == side)
            )
