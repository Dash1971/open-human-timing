"""Common contract vectors and CPU measurements. No services or network."""

import json
import random
import statistics
import time
from pathlib import Path

from rhythm import STYLES, Rhythm, wait


def vectors(model):
    rng = random.Random(710)
    for i in range(600):
        base, inc = rng.choice(
            [(b, c) for b, c, *_ in model.table["controls"]]
            + [(75, 2), (420, 0), (90, 1)]
        )
        ply = rng.choice([0, 1, 2, 9, 10, 19, 20, 31, 32, 49, 50, 83])
        left = rng.choice(
            [
                0,
                inc + 1,
                inc + 5,
                rng.uniform(0, base),
                base,
                (base + 40 * inc) * 0.30,
                (base + 40 * inc) * 0.65,
            ]
        )
        row = {
            "u": rng.choice([0.0, 1.0 - 1e-13, rng.random(), rng.random()]),
            "base": base,
            "inc": inc,
            "left": left,
            "ply": ply,
            "material": rng.choice([0, 8, 9, 20]),
            "legal": rng.choice([1, 25, 40]),
            "entropy": rng.choice([None, 0, 0.89, 0.9, 2.09, 2.1, 3.1]),
            "style": STYLES[i % 5],
        }
        target = model.target(**row)
        yield [row, target, wait(target, left, 0.095067)]


if __name__ == "__main__":
    model = Rhythm.load("models/rhythm.json")
    cases = list(vectors(model))
    Path("study/data/vectors.json").write_text(
        json.dumps(cases, separators=(",", ":")) + "\n"
    )
    timings = []
    for _ in range(6):
        start = time.process_time_ns()
        total = 0.0
        for i in range(30000):
            args = dict(cases[i % len(cases)][0], ply=38, left=45)
            total += wait(model.target(**args), 45, 0.095067)
        timings.append((time.process_time_ns() - start) / 30000 / 1000)
    print("Python CPU us", statistics.median(timings[1:]), "checksum", total)
