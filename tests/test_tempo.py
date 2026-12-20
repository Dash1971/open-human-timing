"""Release invariants and a complete independent scalar replay of the longest lines."""

import csv
import json
import math
import unittest
from importlib.util import find_spec
from pathlib import Path

from tempo import STYLES, Tempo, delay

ROOT = Path("study/tempo")
MODEL = Tempo.load("models/tempo.json")


class Portable(unittest.TestCase):
    def test_table(self):
        t = MODEL.table
        self.assertEqual(len(t["rules"]), 11)
        self.assertEqual(t["rules"].keys(), t["times"].keys())
        for rows in t["times"].values():
            self.assertEqual(len(rows), 24)
            for row in rows:
                self.assertEqual(len(row), len(t["quantiles"]))
                self.assertEqual(row, sorted(row))
                self.assertTrue(all(math.isfinite(x) and x >= 0 for x in row))
        for row in t["position"]:
            self.assertTrue(all(x < y for x, y in zip([0] + row, row)))
            self.assertEqual(row[-1], 1)

    def test_reference(self):
        rows = json.loads((ROOT / "vectors.json").read_text())
        self.assertEqual(len(rows), 1608)
        for args, total, wait in rows:
            self.assertAlmostEqual(total, MODEL.target(**args), places=8)
            self.assertAlmostEqual(wait, delay(total, 0.095067), places=8)
        for key, value in (
            ("u", 1),
            ("game", -1),
            ("style", "slowest"),
            ("block", math.nan),
            ("legal", 0),
        ):
            with self.assertRaises(ValueError):
                MODEL.target(**(args | {key: value}))

    def test_expiry(self):
        self.assertAlmostEqual(delay(1.4, 0.2), 1.15)
        self.assertEqual(delay(0.1, 0.1), 0)
        args = {
            "base": 60,
            "inc": 1,
            "left": 0.25,
            "material": 8,
            "legal": 20,
            "entropy": 2.4,
            "u": 0.99,
            "game": 0.99,
            "block": 0.99,
            "style": "very-slow",
        }
        for i in [0, 1]:
            self.assertEqual(MODEL.target(ply=i, **args), 0)
        self.assertGreater(MODEL.target(ply=60, **args), args["left"])

    def test_publication(self):
        def read(file):
            with (ROOT / "validation" / (file + ".csv")).open() as f:
                return list(csv.DictReader(f))

        games = read("games")
        self.assertEqual(len(games), 1023)
        pairs = read("pairs")
        self.assertEqual(len(pairs), 11 * 25 * 4)
        for row in read("scores"):
            c, m = row["control"], row["model"]
            lines = [r for r in games if r["control"] == c]
            block = [r for r in pairs if r["control"] == c and r["model"] == m]
            self.assertEqual(len(lines), int(row["games"]))
            self.assertEqual(sum(int(r["games"]) for r in block), len(lines) * 100)
            total = sum(int(r["white_flags"]) + int(r["black_flags"]) for r in block)
            self.assertAlmostEqual(total / 100, sum(float(r[m]) for r in lines))
            for field, metric in [(m, "simulated"), ("human", "human")]:
                self.assertAlmostEqual(
                    float(row[metric]),
                    sum(float(r[field]) for r in lines) / len(lines),
                    places=6,
                )

    @unittest.skipUnless(
        find_spec("chess") and find_spec("numpy"), "optional research packages"
    )
    def test_long_lines(self):
        from study.bullet_eval import COST, replay
        from study.fit import positions
        from study.tempo_fit import batches, sampler

        for b in batches("test"):
            policy = sampler(b, MODEL.table, MODEL.table["rules"][b.tc])
            ends = replay(b, policy)[0]
            i = int(b.turns.argmax())
            line = list(positions(b.records[i]))
            start = int((b.id == i).argmax())
            for col, styles in enumerate(b.speeds.T):
                clocks = [b.base] * 2
                end = -1
                for j, (ply, material, entropy, legal) in enumerate(line):
                    s = j % 2
                    v = MODEL.target(
                        base=b.base,
                        inc=b.inc,
                        ply=ply,
                        material=material,
                        entropy=entropy,
                        legal=legal,
                        left=clocks[s],
                        style=STYLES[styles[s]],
                        u=b.draws[start + j, col],
                        game=b.game_u[start + j, col],
                        block=b.block_u[start + j, col],
                    )
                    clocks[s] -= max(COST + 0.05, v)
                    if clocks[s] <= 0:
                        end = j
                        break
                    clocks[s] += b.inc
                self.assertEqual(end, ends[i, col], (b.tc, col))
