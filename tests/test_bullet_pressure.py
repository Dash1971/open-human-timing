import json
import unittest
from importlib.util import find_spec
from pathlib import Path

from rhythm import bullet_trial, wait


class BulletTrialTest(unittest.TestCase):
    def test_contract(self):
        rows = json.loads(Path("study/bullet/cases.json").read_text())
        for row, expected in rows:
            t = bullet_trial(**row)
            self.assertAlmostEqual(t, expected)
            self.assertGreaterEqual(t, row["seconds"])
            self.assertLessEqual(
                wait(t, row["left"], 0.095067), max(0, row["left"] - 0.245067) + 1e-10
            )

    def test_limits(self):
        def apply(**kw):
            return bullet_trial(
                **(
                    {
                        "seconds": 1.0,
                        "base": 60,
                        "inc": 1,
                        "left": 2,
                        "ply": 32,
                        "legal": 20,
                    }
                    | kw
                )
            )

        self.assertEqual(apply(), 1.60)
        self.assertEqual(apply(left=5), 1.30)
        self.assertEqual(apply(left=6), 1.0)
        self.assertEqual(apply(legal=1), 1.0)
        self.assertEqual(apply(ply=31), 1.0)
        self.assertEqual(apply(base=180), 1.0)
        self.assertEqual(apply(inc=2), 1.0)
        self.assertEqual(apply(base=120, left=6), 1.30)
        self.assertEqual(apply(inc=0, left=1), 1.30)
        self.assertAlmostEqual(apply(seconds=0.1), 0.25)
        self.assertEqual(apply(seconds=0), 0.0)

    @unittest.skipUnless(find_spec("numpy") and find_spec("chess"), "research packages")
    def test_replay(self):
        import numpy as np

        from study.bullet_eval import (
            BASE,
            CHOSEN,
            TABLE,
            candidate,
            groups,
            observed,
            replay,
        )

        for b in groups("fresh"):
            base = candidate(b, BASE)
            update = candidate(b, CHOSEN[b.tc])
            original = b.run(TABLE)
            changed = replay(b, update)
            simulated = replay(b, base)
            np.testing.assert_array_equal(original[-1], simulated[0] >= 0)
            np.testing.assert_array_equal(original[1][16], changed[-1][16])
            old = base(b.ix, b.left)
            new = update(b.ix, b.left)
            for ix in range(len(b.j)):
                expected = bullet_trial(
                    old[ix, 0],
                    base=b.base,
                    inc=b.inc,
                    left=b.left[ix, 0],
                    legal=b.legal[ix],
                    ply=b.j[ix] + 2,
                )
                self.assertAlmostEqual(new[ix, 0], expected, places=9)
            self.assertTrue((new >= old).all())
            if b.inc:
                self.assertFalse((replay(b, update, True)[0] >= 0).any())
                self.assertFalse(observed(b, update, True)[1].any())
