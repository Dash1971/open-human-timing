"""Clock decision boundaries, pairing and reported results."""

import csv
import unittest
from importlib.util import find_spec
from pathlib import Path

from rhythm import STYLES, wait

ROOT = Path("study/reserve")


def read(path):
    with path.open() as f:
        return list(csv.DictReader(f))


@unittest.skipUnless(find_spec("numpy") and find_spec("chess"), "research packages")
class ClockTest(unittest.TestCase):
    def test_equality_and_quantization(self):
        import numpy as np

        from study.reserve_eval import COST, floor_policy

        left = 1.0
        floor = COST + 0.05
        self.assertAlmostEqual(wait(2, left, COST) + floor, 0.9)
        self.assertAlmostEqual(wait(2, left, COST, reserve=0) + floor, left)

        def desired(ix, bank):
            return np.array([0.01, 0.92, 1, 2])

        unlimited = floor_policy(desired, False)(None, left)
        clipped = floor_policy(desired, True)(None, left)
        self.assertAlmostEqual(unlimited[0], floor)
        np.testing.assert_array_equal(unlimited >= left, [False, False, False, True])
        self.assertTrue((clipped < left).all())

    def test_increment_cannot_rescue_an_expired_move(self):
        from types import SimpleNamespace

        import numpy as np

        from study.bullet_eval import replay

        b = SimpleNamespace(
            base=1,
            inc=1,
            records=[{}],
            speeds=np.array([[0, 1, 2], [2, 1, 0]]),
            step=[np.array([i]) for i in range(3)],
            id=np.zeros(3, dtype=int),
            played=np.ones(3, dtype=bool),
        )
        target = np.array([[1.0, 0.9, 0.9], [2.0, 1.01, 0.5], [0.2, 0.2, 1.2]])

        def think(ix, bank):
            return target[ix]

        end, _, bank, _ = replay(b, think)
        np.testing.assert_array_equal(end, [[0, 1, 2]])
        np.testing.assert_allclose(bank, [[1.0, 1.0, 1.1]])
        np.testing.assert_array_equal(replay(b, think, True)[0], [[-1, -1, -1]])
        np.testing.assert_array_equal(replay(b, think, True, 1.0)[0], [[0, 0, 0]])

    def test_portable_sampler_on_long_lines(self):
        from rhythm import Rhythm
        from study.bullet_eval import COST, Pressure, replay
        from study.fit import positions
        from study.reserve_eval import ORDER, load

        model = Rhythm.load("models/rhythm.json")
        records = [g for g, _ in load("development")]
        for c in ORDER:
            g = max((r for r in records if r["tc"] == c), key=lambda r: len(r["moves"]))
            b = Pressure([g], repeats=1)
            moves = list(positions(g))
            for guard in (False, True):
                end = replay(b, b.raw, guard)[0][0]
                for draw, (w, z) in enumerate(b.speeds.T):
                    clock = [float(b.base)] * 2
                    lost = -1
                    for j, (ply, material, h, n) in enumerate(moves):
                        side = ply % 2
                        left = clock[side]
                        t = model.target(
                            float(b.draws[j, draw]),
                            base=b.base,
                            inc=b.inc,
                            left=left,
                            ply=ply,
                            material=material,
                            entropy=h,
                            legal=n,
                            style=STYLES[(w, z)[side]],
                        )
                        delay = (
                            wait(t, left, COST) if guard else max(0, t - COST - 0.05)
                        )
                        cost = COST + 0.05 + delay
                        if cost >= left:
                            lost = j
                            break
                        clock[side] = left - cost + b.inc
                    self.assertEqual(lost, end[draw], (c, guard, draw))


class ResultTest(unittest.TestCase):
    def test_coverage(self):
        for folder, n in [(ROOT, 1118), (ROOT / "development", 1219)]:
            rows = read(folder / "overview.csv")
            main = [r for r in rows if r["policy"] == "v2"]
            self.assertEqual(len({r["control"] for r in main}), 11)
            self.assertEqual(sum(int(r["games"]) for r in main), n)
            styles = read(folder / "personalities.csv")
            solo = read(folder / "one-side.csv")
            for r in rows:
                for mode in ("protected", "natural"):

                    def select(items, mode=mode, r=r):
                        return [
                            s
                            for s in items
                            if s["mode"] == mode
                            and all(s[k] == r[k] for k in ("control", "policy"))
                        ]

                    group = select(styles)
                    self.assertEqual([s["style"] for s in group], list(STYLES))
                    self.assertAlmostEqual(
                        sum(float(s["own_flag"]) for s in group) * 0.4,
                        float(r[mode]),
                        places=6,
                    )
                    self.assertEqual(len(select(solo)), 5)
                    for s, a in zip(group, select(solo), strict=True):
                        self.assertEqual(s["style"], a["style"])
                        self.assertGreaterEqual(
                            float(a["bot_expiry"]), float(s["own_flag"])
                        )
                        self.assertLessEqual(
                            float(a["bot_expiry"]) + float(a["human_opponent_expiry"]),
                            1.000001,
                        )
                if not r["control"].endswith("+0"):
                    self.assertEqual(float(r["protected"]), 0)

    def test_bullet_reproduction(self):
        old = read(Path("study/bullet/continuation.csv"))
        current = read(ROOT / "horizons.csv")
        for r in current:
            if r["control"] not in ("60+0", "60+1", "120+1"):
                continue
            previous = [
                a["bot_flag"]
                for a in old
                if a["control"] == r["control"]
                and a["extra_moves"] == r["extra_moves"]
                and (a["policy"] == "v2") == (r["policy"] == "v2")
                and int(a["guard"]) == int(r["mode"] == "protected")
            ]
            self.assertEqual(previous, [r["game_rate"]])
