import unittest
from importlib.util import find_spec


@unittest.skipUnless(find_spec("numpy"), "requires numpy")
class GuardTests(unittest.TestCase):
    def test_current_matches_runtime_and_tier_boundaries(self):
        from research.guard_replay import BASELINE, SUBMIT, charge, tier
        from timing import wait_seconds

        for base, inc in [(60, 0), (139, 1), (140, 1), (439, 1), (440, 1)]:
            for clock in (0.05, 1, 5, 13, 150, 500):
                for target in (0.15, 2, 7, 13, 999):
                    actual = charge(
                        clock,
                        target,
                        tier(base, inc)[1],
                        BASELINE.fraction,
                        BASELINE.reserve,
                        0.1,
                    )
                    expected = wait_seconds(
                        target, base=base, inc=inc, left=clock, elapsed=0.1
                    )
                    self.assertAlmostEqual(actual, 0.1 + SUBMIT + expected)

    def test_full_game_both_sides_against_scalar_sampler(self):
        import numpy as np

        from research.guard_replay import GRID, SUBMIT, simulate, tier
        from timing import SPEEDS, Lookup

        model = Lookup.load("models/enhanced.json")
        g = {
            "base": 60,
            "inc": 0,
            "ratings": [1900, 1150],
            "turns": [(0.0, 1), (1.8, 26), (2.2, 38)] * 50,
            "flag": True,
        }
        rules = GRID[::5] + (GRID[-1],)
        result = simulate(model, g, 88, rules, runs=1)
        draws = np.random.default_rng(88).integers(65535, size=(len(g["turns"]), 25))
        for k, rule in enumerate(rules):
            games = []
            sides = [[] for _ in SPEEDS]
            factors = list(SPEEDS.values())
            for idx in range(25):
                styles = divmod(idx, 5)
                clocks = [60.0, 60.0]
                totals = np.zeros((2, 6))
                for i, (entropy, legal) in enumerate(g["turns"]):
                    side = i % 2
                    u = (draws[i, idx] + 0.5) / 65535
                    target = (
                        model.sample(
                            u,
                            base=60,
                            inc=0,
                            ply=i + 2,
                            rating=g["ratings"][side],
                            left=clocks[side],
                            entropy=entropy,
                            legal=legal,
                        )
                        * factors[styles[side]]
                    )
                    if rule.capped:
                        target = min(tier(60, 0)[1], target)
                    previous_low = i >= 2 and clocks[side] <= 5
                    available = clocks[side] - 0.095067
                    extra = max(
                        0,
                        min(
                            target - 0.095067, available * rule.fraction - rule.reserve
                        ),
                    )
                    extra += rule.excess * max(0, target - 0.095067 - extra)
                    clocks[side] = available - extra - SUBMIT
                    final = i == len(g["turns"]) - 1
                    if clocks[side] <= 0:
                        totals[side, 3:] = [1, int(final), int(previous_low)]
                        break
                    if not final:
                        totals[side, :2] += [1, 0.095067 + extra + SUBMIT]
                        if clocks[side] <= 5:
                            totals[side, 2] = 1
                for side in (0, 1):
                    sides[styles[side]].append(totals[side])
                games.append([*totals[:, :2].sum(axis=0), *totals[:, 2:].max(axis=0)])
            np.testing.assert_allclose(result[k, 0], np.mean(games, axis=0), atol=1e-9)
            np.testing.assert_allclose(result[k, 1:], np.mean(sides, axis=1), atol=1e-9)

    def test_final_opportunity_only_changes_flags(self):
        from unittest.mock import patch

        import numpy as np

        from research.guard_replay import Rule, simulate

        rule = Rule(False, 1.0, 0.0)
        g = {
            "base": 2,
            "inc": 3,
            "ratings": [1600, 1600],
            "turns": [(1, 8)] * 3,
            "flag": True,
        }
        tiny = np.full((4, 25), 0.15)
        huge = np.full((4, 25), 60.0)
        with patch(
            "research.guard_replay.sample_bands", side_effect=[tiny, tiny, huge]
        ):
            row = simulate(None, g, 1, [rule], runs=1)[0, 0]
        self.assertEqual(row[0], 2)
        self.assertEqual(row[3], 1)
        self.assertEqual(row[4], 1)
        self.assertEqual(row[5], 1)
        self.assertEqual(row[2], 1)

    def test_mixed_game_rates_and_own_rates(self):
        import numpy as np

        from research.guard_replay import GRID, simulate
        from timing import Lookup

        g = {
            "base": 120,
            "inc": 1,
            "ratings": [1500, 1700],
            "turns": [(2.1, 40)] * 140,
            "flag": False,
        }
        x = simulate(Lookup.load("models/enhanced.json"), g, 14, GRID, runs=3)
        np.testing.assert_allclose(
            x[:, 0, [0, 1, 3]], 2 * x[:, 1:].mean(axis=1)[:, [0, 1, 3]]
        )
        self.assertEqual(x[:, :, 4].max(), 0)
        self.assertTrue((x[:, :, 5] <= x[:, :, 3]).all())
        self.assertTrue((x[:, :, 5] <= x[:, :, 2]).all())
        self.assertTrue((x[:, 0, 2] >= x[:, 1:, 2].mean(axis=1) - 1e-9).all())
        self.assertTrue((x[:, 0, 3] <= 1).all())

    def test_clock_and_player_labels(self):
        from research.guard_score import human_sides, human_stats

        g = {
            "tc": "60+1",
            "inc": 1,
            "clocks": [60, 60, 59, 58, 57, 56, 55, 54, 53, 52, 5, 10, 4],
            "flag": True,
        }
        sides = human_sides([g], [g])[0]
        self.assertEqual(sides[1, 3], 1)
        self.assertEqual(sides[0, 3], 0)
        self.assertEqual(sides[0, 2], 1)
        self.assertEqual(sides[1, 2], 0)
        self.assertEqual(human_stats(g), [11, 117, True, True, 0, False])

        g["clocks"][-2] = 6
        self.assertTrue(human_stats(g)[5])
        self.assertTrue(human_sides([g], [g])[0, 1, 5])

    def test_zero_reserve_kept_separate(self):
        from research.guard_replay import GRID
        from research.guard_score import POOLS, choose

        cs = {k: [r.reserve for r in GRID] for k in (*POOLS, "all")}
        for row in choose(cs).values():
            self.assertEqual(row["protected"].reserve, 0.1)
            self.assertEqual(row["unrestricted"].reserve, 0.0)

    def test_soft_does_not_extend_a_short_think(self):
        from research.guard_replay import SUBMIT, charge

        # 21s left after processing. 10% minus .1 s leaves a 2s budget.
        for desired, expected in ((0.0, 0.0), (1.0, 1.0), (2.0, 2.0), (6.0, 3.0)):
            spent = charge(21.1, desired + 0.1, float("inf"), 0.1, 0.1, 0.1, 0.25)
            self.assertAlmostEqual(spent, 0.1 + expected + SUBMIT)

    def test_objective_weights_exact_controls_before_pooling(self):
        import numpy as np

        from research.guard_score import loss, scores

        games = [
            {"tc": f"{base}+0", "base": base, "inc": 0}
            for base in [60, 60, 120, 180, 600]
        ]
        # Equal and opposite pace errors in the two Bullet clocks cannot cancel.
        obs = np.array([[10.0, 20.0, 0.0, 1.0, 0.0]] * 5)
        pred = obs.copy()
        pred[:3, 1] = [10.0, 10.0, 40.0]
        results = scores(pred[:, None, None], obs, games)
        self.assertAlmostEqual(results["bullet"][0], (2 * 0.5 + 1.0) / 9)
        self.assertAlmostEqual(results["all"][0], (2 * 0.5 + 1.0) / 27)
        self.assertAlmostEqual(
            loss(np.array([2.0, 0.5, 0.25]), np.array([2.2, 0.4, 0.35])), 0.1
        )
