import unittest
from importlib.util import find_spec


@unittest.skipUnless(
    find_spec("numpy") and find_spec("chess"), "needs research packages"
)
class LongThinksTests(unittest.TestCase):
    def test_only_high_uncertainty_outside_pressure_on_long_draws(self):
        import numpy as np

        from research.long_thinks import targets

        raw = np.tile([29.99, 30, 40, 40], (3, 1))
        target = 0.45 * raw
        bank = np.tile([60, 10, 9.99, 30], (3, 1))
        for label in (0, 1, 2, 4, 5):
            np.testing.assert_array_equal(
                targets(label, bank, 100, raw, target, 10), target
            )
        for label in (3, 6):
            out = targets(label, bank, 100, raw, target, 10)
            np.testing.assert_array_equal(out[0], target[0])
            np.testing.assert_allclose(out[1:], [[29.99 * 0.45, 30, 18, 40]] * 2)

    def test_order_and_personalities(self):
        import numpy as np

        from research.long_thinks import targets
        from timing import SPEEDS

        raw = np.tile([0, 20, 29.99, 30, 35, 60], (3, 1))
        for speed in SPEEDS.values():
            with self.subTest(speed=speed):
                target = speed * raw
                out = targets(3, 100, 100, raw, target, 10)
                np.testing.assert_array_equal(out[:, :3], target[:, :3])
                self.assertTrue((np.diff(out, axis=1) >= -1e-10).all())
                if speed >= 1:
                    np.testing.assert_array_equal(out[1], target[1])
                self.assertAlmostEqual(out[2, -1], 60)

    def test_paired_filters_and_increment(self):
        import numpy as np

        from research.long_thinks import paired_rates

        # White has three bands in the middle. Black has the same three
        # labels but the first decision was forced. The endgame stands alone.
        game = {
            "base": 100,
            "inc": 2,
            "clocks": [100, 100, 100, 100, 99, 98, 71, 67, 43, 37],
        }
        line = {"turns": [(0, 2), (0, 1)] + [(0, 12)] * 6}
        labels = [1, 1, 2, 2, 3, 3, 6, 6]
        np.testing.assert_array_equal(paired_rates(game, line, labels, 10), [[0, 0, 1]])
        game["clocks"][4] = 11
        self.assertEqual(paired_rates(game, line, labels, 10).shape, (0, 3))

    def test_replay_matches_base_and_skips_last_flag_opportunity(self):
        import numpy as np

        from research.long_thinks import run_line
        from research.phase import BASELINE, play
        from timing import Lookup, scale

        model = Lookup.load("models/enhanced.json")
        game = {
            "id": 4,
            "base": 300,
            "inc": 3,
            "turns": [(2.5, 28)] * 39,
            "flag": True,
            "ratings": [1500, 1600],
        }
        labels = [0] * 10 + [3] * 29
        stats, views = run_line(
            model, game, labels, scale(model.knots, 300, 3), [500, 600, 700, 800]
        )
        np.testing.assert_array_equal(
            stats[0], play(model, game, labels, [BASELINE], True)[0]
        )
        self.assertTrue((views[1, :, 1:] == 0).all())
        for counts, limit in zip(views, (28, 8), strict=True):
            self.assertTrue((counts[:, :, :2] == 0).all())
            self.assertTrue((counts[:, :, :, 0].sum(axis=(1, 2)) <= limit * 400).all())
            self.assertTrue((counts[:, :, :, 1] > 0).any())

    def test_prior_speed_banding_uses_only_earlier_pace(self):
        from unittest.mock import patch

        from research.pace_check import elapsed, selected

        game = {"base": 60, "inc": 1, "clocks": [60, 60, 59, 61, 58, 60]}
        self.assertEqual(elapsed(game, 2), [4, 2])
        # Two controls in the same pool with disjoint paces. Each contributes
        # one observation per quintile, regardless of the subsequent result.
        sample = [
            (tc, base + n, str(n))
            for tc, base in [("60+0", 2), ("120+1", 18)]
            for n in range(5)
        ]
        with patch("research.pace_check.pairs", return_value=sample):
            rows = list(selected(None))
        self.assertEqual(
            [keys for p, _, _, keys in rows if p == "bullet"],
            [[str(i)] * 2 for i in range(5)],
        )

    def test_prior_and_follow_up_are_ordered_and_color_aware(self):
        from types import SimpleNamespace
        from unittest.mock import MagicMock, patch

        from research.pace_check import pairs

        def game(time, name, result, plies):
            fields = {
                "White": name,
                "Black": "B",
                "WhiteElo": "1500",
                "BlackElo": "1500",
                "TimeControl": "60+0",
                "Site": "https://lichess.org/abcdefg" + name,
                "UTCDate": "2026.10.01",
                "UTCTime": time,
                "Termination": result,
            }
            head = '[Event "Rated Bullet game"]\n' + "".join(
                f'[{k} "{v}"]\n' for k, v in fields.items()
            )
            return head + "\n" + "[%clk 0:01:00] " * 2 + "[%clk 0:00:48] " * (plies - 2)

        # B as Black moves next in the second game and therefore owns this
        # potential time forfeit. Archive order need not be chronological.
        raw = (
            game("00:14:00", "Z", "Time forfeit", 13)
            + game("00:01:00", "Y", "Normal", 32)
            + '[Event "'
        ).encode()
        with (
            patch("research.pace_check.HASHES", {}),
            patch("research.pace_check.hashlib.sha256") as digest,
            patch(
                "research.pace_check.subprocess.run",
                return_value=SimpleNamespace(stdout=raw),
            ),
        ):
            digest.return_value.hexdigest.return_value = (
                "fd03d80a49fe10f770d5001c1d2b983a33e3b8fc519ba6e633e8a3c45df19733"
            )
            self.assertEqual(list(pairs(MagicMock())), [("60+0", 12, "abcdefgZ")])
