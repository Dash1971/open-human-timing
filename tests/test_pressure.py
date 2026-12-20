import unittest
from importlib.util import find_spec
from unittest.mock import patch


@unittest.skipUnless(find_spec("numpy"), "requires numpy")
class PressureTests(unittest.TestCase):
    def test_thresholds_and_monotonicity(self):
        import numpy as np

        from research.pressure import pressure_target
        from timing import SPEEDS

        # 10+5, 185s on the clock includes the five seconds just earned.
        self.assertEqual(pressure_target(185, 12, 18, 600, 5, 0.3, 0.25), 18)
        self.assertEqual(pressure_target(95, 12, 18, 600, 5, 0.3, 0.25), 11.5)
        self.assertEqual(pressure_target(5, 12, 18, 600, 5, 0.3, 0.25), 5)
        self.assertEqual(pressure_target(5, 2, 1, 600, 5, 0.3, 0.25), 1)
        self.assertEqual(pressure_target(1, 12, 18, 600, 5, 0, 0), 18)
        targets = np.array(list(SPEEDS.values())) * 10
        clocks = np.linspace(0, 100, 101)[:, None]
        adjusted = pressure_target(clocks, 10, targets, 100, 0, 0.3, 0.25)
        np.testing.assert_allclose(adjusted[0], 2.5)
        np.testing.assert_allclose(adjusted[30], targets)
        self.assertTrue((adjusted <= targets).all())
        self.assertTrue((np.diff(adjusted, axis=0) >= -1e-12).all())
        self.assertTrue((np.diff(adjusted, axis=1) >= -1e-12).all())

    def test_fixed_rows_preserve_draws_and_clocks(self):
        import numpy as np

        from research.guard_replay import simulate
        from research.pressure import BUDGETS, GRID, replay
        from timing import Lookup

        g = {
            "id": 4,
            "base": 60,
            "inc": 1,
            "ratings": [1510, 2200],
            "turns": [(1.8, 19)] * 100,
            "flag": True,
        }
        model = Lookup.load("models/enhanced.json")
        before = simulate(model, g, [735, 1, 4], rules=BUDGETS)
        after = replay(model, g, GRID, True)
        np.testing.assert_array_equal(before, after[: len(BUDGETS)])
        for k in (0, 1, 3, 4, 5):
            np.testing.assert_allclose(after[:, 0, k], 2 * after[:, 1:, k].mean(axis=1))
        self.assertTrue((after[:, :, 5] <= after[:, :, 3]).all())

    def test_pace_excludes_flags_and_final_unplayed_decision(self):
        import numpy as np

        from research.guard_replay import REPEATS
        from research.pressure import PHASES, USUAL, Policy, recorder, replay

        g = {
            "id": 4,
            "base": 60,
            "inc": 0,
            "ratings": [1510, 2200],
            "turns": [(1, 19)] * 3,
            "flag": True,
        }
        tiny = np.full((4, 25 * REPEATS), 0.4)
        huge = np.full_like(tiny, 1000)
        for turns, expected in [
            ([tiny, tiny, tiny], 2),
            ([tiny, huge, tiny], 1),
            ([tiny, tiny, huge], 2),
        ]:
            totals = np.zeros((1, 5, len(PHASES), 2))
            with patch("research.guard_replay.sample_bands", side_effect=turns):
                replay(
                    None,
                    g,
                    [Policy(USUAL, 0.3, 0.25)],
                    True,
                    record=recorder(totals, g),
                )
            np.testing.assert_array_equal(totals[0, :, 0, 0], expected * REPEATS * 5)
            self.assertEqual(totals[0, :, 1:].sum(), 0)

    def test_independent_scalar_low_clock_trace(self):
        import numpy as np

        from research.guard_replay import COST, REPEATS, SUBMIT
        from research.pressure import USUAL, Policy, replay
        from timing import SPEEDS

        # Same requested time on every move makes clock feedback observable.
        for inc in (0, 1):
            g = {
                "id": 2,
                "base": 60,
                "inc": inc,
                "ratings": [1200, 1400],
                "turns": [(1, 20)] * 120,
                "flag": False,
            }
            with patch(
                "research.guard_replay.sample_bands",
                return_value=np.full((4, 25 * REPEATS), 4.0),
            ):
                row = replay(None, g, [Policy(USUAL, 0.3, 0.25)], True)[0, 0]
            samples = []
            for white in SPEEDS.values():
                for black in SPEEDS.values():
                    clock = [60.0, 60.0]
                    seconds = 0.0
                    low = False
                    for j in range(120):
                        side = j % 2
                        before = clock[side] - inc
                        reach = max(0, min(1, before / 18))
                        target = 1 + (4 * (white, black)[side] - 1) * reach
                        wait = target - COST
                        budget = max(0, (clock[side] - COST) * 0.2 - 0.1)
                        spent = COST + 0.5 * (wait + min(budget, wait)) + SUBMIT
                        clock[side] -= spent
                        if clock[side] <= 0:
                            samples.append([j, seconds, low, 1, 0, before <= 5])
                            break
                        seconds += spent
                        low |= clock[side] <= 5
                        clock[side] += inc
                    else:
                        samples.append([120, seconds, low, 0, 0, 0])
            np.testing.assert_allclose(row, np.mean(samples, axis=0), atol=1e-10)

    def test_fixed_and_adaptive_fit_use_separate_candidates(self):
        from research.pressure import GRID, pick

        choice = pick("rapid", list(range(len(GRID))))
        self.assertEqual(choice["fixed_fit"].start, 0)
        self.assertGreater(choice["adaptive_fit"].start, 0)
        self.assertEqual(choice["pressure"].budget, choice["previous"].budget)
        self.assertEqual(
            choice["pressure_broad"].budget, choice["previous_broad"].budget
        )

    def test_opening_classes_use_earned_increment_and_both_sides(self):
        import numpy as np

        from research.pressure import PHASES, opening_counts, recorder

        g = {"base": 60, "inc": 2}
        opening = np.full((2, 1, 3), np.nan)
        record = recorder(np.zeros((1, 5, len(PHASES), 2)), g, opening)
        record(
            8,
            np.array([[60, 62, 60]]),
            np.array([[2.0, 2.0, 2.0]]),
            np.array([[True, True, True]]),
            np.array([0, 1, 2]),
        )
        record(
            9,
            np.array([[55, 68, 60]]),
            np.array([[2.0, 2.0, 80.0]]),
            np.array([[True, True, False]]),
            np.array([0, 1, 2]),
        )
        flags = np.array([[[True, False, False]], [[False, False, True]]])
        counts = opening_counts(opening, flags, g, [1.0, 2.0, 3.0, 4.0])
        np.testing.assert_array_equal(counts[0, :, 0], [1, 1, 1, 1, 0])
        np.testing.assert_array_equal(counts[0, :, 1], [0, 0, 1, 0, 0])

    def test_observed_opening_bands_match_human_rows(self):
        import numpy as np

        from research.pressure import early_cuts, human_sides, opening_counts

        games = [
            {
                "base": 60,
                "inc": 1,
                "tc": "60+1",
                "flag": i % 2 == 1,
                "clocks": [60, 60] * 5 + [61 - i, 51 + i],
            }
            for i in range(10)
        ]
        sides = human_sides(games, games)
        openings = np.array([g["clocks"][-2:] for g in games]).T[:, None, :]
        counts = opening_counts(
            openings,
            sides[:, :, 3].T[:, None, :].astype(bool),
            games[0],
            early_cuts(games)["60+1"],
        )
        for band in range(5):
            cohort = sides[sides[:, :, 6] == band]
            np.testing.assert_array_equal(
                counts[0, band], [len(cohort), cohort[:, 3].sum()]
            )
