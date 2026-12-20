import math
import unittest
from dataclasses import FrozenInstanceError
from random import Random

from timing import SPEEDS, VARIANTS, BotTiming, Lookup, uncertainty, wait_seconds


class TimingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model = Lookup.load("models/enhanced.json")
        cls.state = {"base": 300, "inc": 3, "left": 180, "rating": 1600, "ply": 34}

    def test_entropy(self):
        self.assertEqual(uncertainty([1]), 0)
        self.assertAlmostEqual(uncertainty([0.5, 0.5]), math.log(2))
        for vector in [[], [0.2], [-0.1, 1.1], [math.nan], [math.inf]]:
            with self.assertRaises(ValueError):
                uncertainty(vector)

    def test_config_survives_clock_changes(self):
        for name in SPEEDS:
            bot = BotTiming.from_config(
                {"timingStyle": name, "humanTiming": True, "history": False}
            )
            self.assertEqual(BotTiming.from_config(bot.to_config()), bot)
            for base, inc in [(60, 0), (300, 3), (900, 10)]:
                bot.wait(
                    self.model,
                    random=lambda: 0.3,
                    base=base,
                    inc=inc,
                    left=base,
                    elapsed=0.1,
                    ply=22,
                    rating=1600,
                    probabilities=[0.6, 0.4],
                )
                self.assertEqual(bot.speed, name)
            with self.assertRaises(FrozenInstanceError):
                bot.speed = "normal"

    def test_config_validation(self):
        self.assertEqual(BotTiming.from_config({}), BotTiming("normal"))
        for config in [{"humanTiming": "false"}, {"timingStyle": "medium"}]:
            with self.assertRaises((TypeError, ValueError)):
                BotTiming.from_config(config)

    def test_disabled_and_time_trouble_never_draw(self):
        for enabled, left in [(False, 120), (True, 5), (True, 5.1)]:
            bot = BotTiming(enabled=enabled)
            self.assertEqual(
                bot.wait(
                    self.model,
                    random=lambda: self.fail("drew timing"),
                    rating=1600,
                    base=300,
                    inc=3,
                    left=left,
                    ply=10,
                    elapsed=0.2,
                ),
                0,
            )

    def test_speed_once_before_cap_and_elapsed(self):
        t = Lookup(
            {
                "version": 1,
                "variant": "clock",
                "knots": [[60, 2]],
                "rows": {"": [0] * 7 + [65535] + [0] * 12},
            }
        )
        for speed, factor in SPEEDS.items():
            self.assertAlmostEqual(
                BotTiming(speed).wait(t, random=lambda: 0.2, elapsed=0.2, **self.state),
                factor - 0.2,
            )

    def test_caps_and_reserve(self):
        for base, inc, cap in [(139, 1, 3), (140, 1, 4.5), (439, 1, 4.5), (440, 1, 9)]:
            self.assertAlmostEqual(
                wait_seconds(100, base=base, inc=inc, left=base, elapsed=0.2), cap - 0.2
            )
        self.assertAlmostEqual(
            wait_seconds(8, base=60, inc=0, left=15.5, elapsed=0.5), 0.5
        )
        self.assertEqual(wait_seconds(0.4, base=60, inc=0, left=40, elapsed=0.5), 0)

    def test_reproducible_and_separate_rng(self):
        move_rng = Random(7)
        timing_rng = Random(7)
        p = [0.85, 0.1, 0.05]
        calls = [
            BotTiming().wait(
                self.model,
                random=timing_rng.random,
                elapsed=0.1,
                probabilities=p,
                **self.state,
            )
            for _ in range(30)
        ]
        self.assertGreater(len(set(calls)), 1)
        self.assertEqual(move_rng.random(), Random(7).random())
        self.assertEqual(p, [0.85, 0.1, 0.05])

    def test_custom_control_and_sparse_fallback(self):
        for v in VARIANTS:
            lookup = Lookup.load(f"models/{v}.json")
            for draw in (0, 0.3, 0.9999999):
                target = lookup.sample(
                    draw,
                    base=287,
                    inc=4,
                    left=47,
                    ply=1000,
                    top=1.0,
                    entropy=0.0,
                    legal=1,
                )
                self.assertTrue(math.isfinite(target) and target >= 0)
        self.assertEqual(self.model.weights(**self.state), self.model.rows["p2t2"])

    def test_uses_position(self):
        a = self.model.weights(entropy=0.2, legal=25, **self.state)
        b = self.model.weights(entropy=2.3, legal=25, **self.state)
        self.assertNotEqual(a, b)
        self.assertEqual(
            self.model.weights(entropy=0.2, legal=25, seconds=80, **self.state), a
        )
