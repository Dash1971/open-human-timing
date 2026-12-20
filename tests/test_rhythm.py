import json
import math
import unittest
from importlib.util import find_spec
from pathlib import Path

from rhythm import STYLES, Rhythm, band, phase, stage, wait


class PortableTests(unittest.TestCase):
    def setUp(self):
        self.model = Rhythm.load("models/rhythm.json")

    def test_vectors(self):
        cases = json.loads(Path("study/data/vectors.json").read_text())
        self.assertEqual(len(cases), 600)
        for args, goal, delay in cases:
            value = self.model.target(**args)
            self.assertAlmostEqual(value, goal)
            self.assertAlmostEqual(wait(value, args["left"], 0.095067), delay)
            self.assertGreaterEqual(delay, 0)
            self.assertLessEqual(delay, max(0, args["left"] - 0.245067) + 1e-8)

    def test_phase_and_clock(self):
        self.assertEqual(
            [stage(p) for p in (9, 10, 19, 20, 31, 32, 49, 50)],
            [0, 1, 1, 2, 2, 3, 3, 4],
        )
        self.assertEqual(
            [phase(p, m) for p, m in [(19, 8), (20, 8), (20, 9)]], [0, 2, 1]
        )
        self.assertEqual(band(60, 60, 1, 2), 5)
        self.assertEqual(band(47, 60, 1, 18), 5)
        self.assertEqual(band(46, 60, 1, 18), 4)
        self.assertEqual(band(60, 60, 1, 32), 4)
        self.assertEqual(band(2, 60, 1, 32), 0)
        self.assertEqual(band(6, 60, 1, 32), 1)

    def test_bounds(self):
        data = {
            "base": 75,
            "inc": 1,
            "ply": 38,
            "legal": 23,
            "material": 14,
            "left": 60,
        }
        for v in (0, 0.07, 0.5, 0.75, 0.99, 0.9999999):
            seconds = [self.model.target(v, style=s, **data) for s in STYLES]
            self.assertEqual(seconds, sorted(seconds))
        for bad in (
            {"u": 1},
            {"u": -0.1},
            {"inc": -1},
            {"base": 0},
            {"entropy": math.nan},
            {"style": "other"},
            {"legal": 0},
        ):
            with self.assertRaises(ValueError):
                self.model.target(**(data | {"u": 0.2} | bad))
        self.assertEqual(wait(1, 8, 1), 0)
        self.assertEqual(wait(10, 0.12, 0.09), 0)
        with self.assertRaises(ValueError):
            wait(-1, 2, 0)

    @unittest.skipUnless(
        find_spec("numpy") and find_spec("chess"), "needs research packages"
    )
    def test_scalar_matches_replay(self):
        import numpy as np

        from study.fit import games, positions
        from study.replay import Batch

        seen = set()
        for g in games("train"):
            if g["tc"] in seen:
                continue
            seen.add(g["tc"])
            b = Batch([g], 123)
            predictions = b.targets(self.model.table)(
                np.arange(len(b.j)), b.before_bank
            )
            for j, (ply, m, h, n) in enumerate(positions(g)):
                for r in (0, 7, 12, 24, 49):
                    y = self.model.target(
                        b.draws[j, r],
                        base=g["base"],
                        inc=g["inc"],
                        ply=ply,
                        left=b.before[j],
                        material=m,
                        legal=n,
                        entropy=h,
                        style=STYLES[b.speeds[j % 2, r]],
                    )
                    if b.before[j] > 0:
                        self.assertAlmostEqual(y, predictions[j, r], places=7)
        self.assertEqual(len(seen), 11)
