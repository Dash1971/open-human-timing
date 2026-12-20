import unittest
from importlib.util import find_spec


@unittest.skipUnless(
    find_spec("numpy") and find_spec("chess"), "needs research packages"
)
class BulletMiddleTests(unittest.TestCase):
    def test_opening_probe_only_changes_one_plus_middle_clock_band(self):
        from research.one_plus import OpeningProbe
        from timing import Lookup, path

        model = Lookup.load("models/enhanced.json")
        probe = OpeningProbe(model, 5)
        start = {
            "base": 60,
            "inc": 1,
            "left": 60,
            "ply": 2,
            "entropy": 1.3,
            "rating": 1500,
        }
        self.assertEqual(list(path("enhanced", **start))[1], "p0t2")
        self.assertNotEqual(probe.weights(**start), model.weights(**start))
        self.assertIs(probe.knots, model.knots)
        for left in (30, 60, 64.99):
            turn = start | {"left": left, "ply": 9}
            self.assertEqual(
                probe.weights(**turn), model.weights(**(turn | {"left": 65}))
            )
        for exception in (
            {"ply": 10},
            {"left": 29.99},
            {"left": 65},
            {"inc": 0, "left": 35},
            {"base": 120},
            {"inc": 2},
        ):
            turn = start | exception
            self.assertEqual(probe.weights(**turn), model.weights(**turn))

    def test_boundaries_and_discounts(self):
        import numpy as np

        from research.bullet_middle import REDUCTIONS, adjust
        from timing import SPEEDS

        line = {"base": 60, "inc": 1, "turns": [(1.0, 25)] * 72}
        raw = np.full((len(REDUCTIONS), 5), 4.0)
        target = raw * np.array(list(SPEEDS.values()))
        for j, label in [(30, 1), (31, 2), (68, 2), (69, 1)]:
            actual = adjust(line, j, label, 7, raw, target, 2.0)
            np.testing.assert_allclose(actual[0], target[0])
            np.testing.assert_allclose(actual[2], [2.9, 3.4, 4, 5.2, 6.4])
            np.testing.assert_allclose(actual[-1], [4, 4, 4, 5.2, 6.4])
        for j, label in [(29, 2), (70, 2), (31, 3), (32, 4), (33, 5), (34, 6)]:
            np.testing.assert_array_equal(
                adjust(line, j, label, 50, raw, target, 2.0), target
            )
        line["turns"][31] = (0.0, 1)
        np.testing.assert_array_equal(adjust(line, 31, 1, 50, raw, target, 2.0), target)
        pressured = adjust(line, 30, 1, 6.99, raw, target, 2.0)
        np.testing.assert_array_equal(
            pressured, np.broadcast_to(pressured[0], target.shape)
        )
        self.assertLess(pressured[0, 1], target[0, 1])

    def test_high_uncertainty_long_draw_unchanged(self):
        import numpy as np

        from research.bullet_middle import REDUCTIONS, adjust

        line = {"base": 60, "inc": 0, "turns": [(2.5, 25)] * 40}
        raw = np.tile([5.99, 6.0, 7.0], (len(REDUCTIONS), 1))
        for label in (3, 6):
            np.testing.assert_allclose(
                adjust(line, 30, label, 60, raw, raw * 0.7, 2.0),
                np.tile([5.99 * 0.7, 6.0, 7.0], (len(REDUCTIONS), 1)),
            )

    def test_unmodified_replay_and_opening_match(self):
        import numpy as np

        from research.bullet import trace
        from research.bullet_middle import REDUCTIONS, replay
        from timing import Lookup

        model = Lookup.load("models/enhanced.json")
        for base, inc in ((60, 0), (60, 1), (120, 1)):
            line = {
                "base": base,
                "inc": inc,
                "id": 8,
                "ratings": [1234, 1420],
                "flag": True,
                "turns": [(1.4, 24)] * 85,
            }
            labels = [0] * 10 + [2, 3, 1] * 25
            banks, _, _, reference, stats = trace(model, line, labels)
            summary, flags, _, history, _, _ = replay(
                model, line, labels, True, REDUCTIONS
            )
            selected, outcomes, _, clocks, _, _ = replay(model, line, labels, True)
            row = REDUCTIONS.index(0 if (base, inc) == (60, 1) else 50)
            np.testing.assert_array_equal(selected[0], summary[row])
            np.testing.assert_array_equal(outcomes[:, 0], flags[:, row])
            np.testing.assert_array_equal(summary[0], stats)
            np.testing.assert_array_equal(flags[:, 0], reference)
            for side in (0, 1):
                recorded = np.stack(history[side])
                np.testing.assert_array_equal(
                    np.stack(clocks[side])[:, 0], recorded[:, row]
                )
                np.testing.assert_array_equal(recorded[:, 0], banks[:-1][side::2])
                np.testing.assert_array_equal(recorded[:15, -1], recorded[:15, 0])
                self.assertTrue((recorded[15, -1] < recorded[15, 0]).any())
