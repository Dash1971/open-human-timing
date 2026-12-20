"""Cross-check the vectorized experiment against the unmodified sampler."""

import unittest
from importlib.util import find_spec


@unittest.skipUnless(find_spec("numpy"), "offline replay requires numpy")
class ClockReplayTests(unittest.TestCase):
    def test_remaining_clock_rule_still_binds_with_no_ceiling(self):
        from research.replay import debit

        for left, wait in [(60, 2.75), (10, 0.25), (5, 0), (1, 0)]:
            self.assertAlmostEqual(
                debit(left + 0.2, 999, float("inf"), 0.2, 0.05), left - wait - 0.05
            )

    def test_whole_game_matches_runtime(self):
        import numpy as np

        from research.replay import COSTS, FIELDS, SUBMIT, simulate
        from timing import SPEEDS, Lookup, wait_seconds

        model = Lookup.load("models/enhanced.json")
        # Deliberately long alternating line to reach time pressure and flags.
        for base, inc in [(60, 0), (120, 1), (180, 0), (300, 3), (600, 0), (900, 10)]:
            g = {
                "base": base,
                "inc": inc,
                "ratings": [1250, 2050],
                "turns": [(0.11, 2), (1.9, 34), (0.0, 1), (2.3, 41)] * 60,
            }
            scores = simulate(model, g, [0] * 242, 211, runs=1)
            for i, cost in enumerate(COSTS):
                for k, style in enumerate(SPEEDS.values()):
                    rng = np.random.default_rng(211)
                    left = [float(base)] * 2
                    spent = 0.0
                    moves = 0
                    flagged = False
                    for ply, (entropy, legal) in enumerate(g["turns"], 2):
                        side = ply % 2
                        u = (rng.integers(65535) + 0.5) / 65535
                        target = model.sample(
                            u,
                            base=base,
                            inc=inc,
                            ply=ply,
                            rating=g["ratings"][side],
                            left=left[side],
                            entropy=entropy,
                            legal=legal,
                        )
                        turn = (
                            cost
                            + SUBMIT
                            + wait_seconds(
                                target,
                                base=base,
                                inc=inc,
                                left=left[side],
                                elapsed=cost,
                                style=style,
                            )
                        )
                        left[side] -= turn
                        if left[side] <= 0:
                            flagged = True
                            break
                        left[side] += inc
                        spent += turn
                        moves += 1
                    row = dict(zip(FIELDS, scores[i, 0, k], strict=True))
                    self.assertEqual(row["flags"], flagged)
                    self.assertEqual(row["moves"], moves)
                    self.assertAlmostEqual(row["seconds"], spent)

    def test_increment_cannot_rescue_a_flag(self):
        from research.replay import FIELDS, simulate
        from timing import Lookup

        model = Lookup.load("models/enhanced.json")
        game = {"base": 1, "inc": 20, "ratings": [1250, 1750], "turns": [(0.6, 4)] * 3}
        # The final stress scenario takes a full second before submission.
        scores = simulate(model, game, [1] * 5, 0, runs=2)
        self.assertTrue((scores[-1, :, :, FIELDS.index("flags")] == 2).all())
        self.assertTrue((scores[-1, :, :, FIELDS.index("moves")] == 0).all())

    def test_observed_clocks_are_diagnostics_only(self):
        import numpy as np

        from research.replay import FIELDS, simulate
        from timing import Lookup

        model = Lookup.load("models/enhanced.json")
        game = {
            "base": 60,
            "inc": 0,
            "ratings": [1400, 1800],
            "turns": [(1.8, 35)] * 100,
        }
        a, b = [simulate(model, game, [c] * 102, 345, runs=4) for c in (0, 60)]
        error = FIELDS.index("clock_error")
        np.testing.assert_array_equal(
            np.delete(a, error, axis=-1), np.delete(b, error, axis=-1)
        )
        self.assertTrue((a[..., error] != b[..., error]).any())

    def test_one_minute_ceiling_is_redundant(self):
        import numpy as np

        from research.replay import simulate
        from timing import Lookup

        game = {
            "base": 60,
            "inc": 0,
            "ratings": [1500, 1500],
            "turns": [(1.7, 30)] * 80,
        }
        a = simulate(Lookup.load("models/enhanced.json"), game, [0] * 82, 17, runs=5)
        np.testing.assert_array_equal(a[0, 0], a[0, -1])
