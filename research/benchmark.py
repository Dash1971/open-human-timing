"""Measure only the additional work on an existing Maia probability vector."""

import json
import random
import statistics
import time
from pathlib import Path

from timing import BotTiming, Lookup


def run():
    rng = random.Random(330)
    # Synthetic, normalized vectors spanning forced through wide legal move sets.
    cases = []
    for i in range(1024):
        logits = [rng.expovariate(1) for _ in range(1 + i % 64)]
        s = sum(logits)
        tc = [(60, 0), (120, 1), (180, 0), (300, 3), (600, 0), (900, 10)][i % 6]
        cases.append(
            (
                [x / s for x in logits],
                tc,
                rng.uniform(1, tc[0]),
                rng.randrange(2, 120),
                rng.randrange(800, 2400),
            )
        )
    results = {}
    for variant in ("clock", "entropy", "enhanced"):
        file = Path("models") / (variant + ".json")
        lookup = Lookup.load(file)
        bot = BotTiming(speed="normal")
        cpu, wall = [], []
        for j in range(81):
            t0 = time.process_time_ns()
            t1 = time.perf_counter_ns()
            for probs, (base, inc), left, ply, rating in cases:
                bot.wait(
                    lookup,
                    random=rng.random,
                    base=base,
                    inc=inc,
                    left=left,
                    elapsed=0.095,
                    ply=ply,
                    rating=rating,
                    probabilities=probs,
                )
            if j:
                wall.append((time.perf_counter_ns() - t1) / 1024000)
                cpu.append((time.process_time_ns() - t0) / 1024000)
        results[variant] = {
            "bytes": file.stat().st_size,
            "rows": len(lookup.rows),
            "mean_process_us": round(statistics.mean(cpu), 3),
            "median_wall_us": round(statistics.median(wall), 3),
            "p95_block_mean_wall_us": round(sorted(wall)[75], 3),
        }
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    run()
