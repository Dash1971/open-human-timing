"""Cross-check the portable implementation with the research kernel, then benchmark it."""

import json
import statistics
import time

import numpy as np

from study.tempo_fit import MODEL, ROOT, batches, sampler
from tempo import STYLES, Tempo, delay


def vectors():
    model = Tempo.load(MODEL)
    rows = []
    rng = np.random.default_rng(78451)

    def add(v, expected=None):
        s = model.target(**v)
        if expected is not None:
            assert abs(expected - s) < 1e-7, (v, s, expected)
        rows.append([v, s, delay(s, 0.095067)])

    for b in batches("development"):
        p = sampler(b, model.table, model.table["rules"][b.tc])
        chosen = rng.choice(b.ix, 24, replace=False)
        target = p(chosen, b.left[chosen])
        for i, j in enumerate(chosen):
            for k in range(5):
                col = 5 * k + k
                v = {
                    "base": b.base,
                    "inc": b.inc,
                    "ply": int(b.j[j]) + 2,
                    "left": float(b.left[j, 0]),
                    "legal": int(b.legal[j]),
                    "material": 6 if b.phase[j] == 2 else 12,
                    "entropy": float(b.h[j]),
                    "style": STYLES[k],
                    "u": float(b.draws[j, col]),
                    "block": float(b.block_u[j, col]),
                    "game": float(b.game_u[j, col]),
                }
                add(v, target[i, col])
    for ply in (0, 1, 2, 9, 10, 19, 20, 31, 32, 49, 50, 99):
        for i, left in enumerate((0, 0.1, 1, 5, 10, 32.5, 60, 120)):
            for u in (0.0, 0.99, 0.9999999999999):
                add(
                    {
                        **v,
                        "base": 60 if i < 7 else 75,
                        "inc": 1,
                        "ply": ply,
                        "left": left,
                        "u": u,
                        "game": u,
                        "block": u,
                        "legal": 1 if i == 1 else 20,
                        "entropy": [None, 0.9, 2.1, 0.89][i % 4],
                        "material": [8, 9][i % 2],
                    }
                )
    (ROOT / "vectors.json").write_text(json.dumps(rows, separators=(",", ":")) + "\n")
    return model, rows


if __name__ == "__main__":
    model, rows = vectors()
    samples = []
    for _ in range(6):
        start = time.process_time_ns()
        checksum = sum(
            delay(model.target(**rows[i % len(rows)][0]), 0.095067)
            for i in range(30000)
        )
        samples.append((time.process_time_ns() - start) / 3e7)
    print(
        len(rows), "Python CPU microseconds", statistics.median(samples[1:]), checksum
    )
