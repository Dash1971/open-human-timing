"""Human-only summaries. Avoid inferred fractions of a second."""

from collections import defaultdict
from math import sqrt

import numpy as np

from rhythm import ambiguity, band, phase, stage
from study.fit import LEVELS, PHASES, POOLS, games, pool, positions
from study.score import save, stats


def interval(n, k):
    z = 1.96
    middle = (k + z * z / 2) / (n + z * z)
    margin = z * sqrt(k * (1 - k / n) + z * z / 4) / (n + z * z)
    return middle - margin, middle + margin


def analyze(splits=("train", "dev", "test")):
    risk = defaultdict(list)
    turn = defaultdict(list)
    clocks = defaultdict(list)
    strata = defaultdict(lambda: [[], []])
    totals = []
    speed = defaultdict(list)
    for split in splits:
        for more in (False, True):
            size = count = 0
            for g in games(split, more):
                size += 1
                c = g["clocks"]
                count += len(c) - 2
                base, inc, tc = g["base"], g["inc"], g["tc"]
                keys = (POOLS[pool(g)], tc)
                for key in keys:
                    for k in (5, 10, 16, 26, 36):
                        if len(c) >= 2 * k:
                            clocks[key, k].extend(c[2 * k - 2 : 2 * k])
                    if len(c) >= 52:
                        for side in (0, 1):
                            first = base + 15 * inc - c[30 + side]
                            later = c[30 + side] + 10 * inc - c[50 + side]
                            speed[key].append(
                                [first / (base + 40 * inc), later / (base + 40 * inc)]
                            )
                if more:
                    continue
                for key in keys:
                    risk[key].append(
                        [
                            g["ending"] == "outoftime",
                            g["ending"] == "timeout",
                            min(c[2:]) - inc <= 5,
                        ]
                    )
                for ply, m, h, n in positions(g):
                    if ply >= len(c):
                        continue
                    left = c[ply - 2]
                    duration = left + inc - c[ply]
                    group = PHASES[phase(ply, m)]
                    level = LEVELS[ambiguity(h, n)]
                    for key in keys:
                        for kind in ("All", level):
                            turn[key, group, kind].append(duration)
                        if level in ("Low", "High"):
                            strata[
                                key,
                                group,
                                tc,
                                stage(ply),
                                band(left, base, inc, ply),
                                g["ratings"][ply % 2] // 400,
                            ][int(level == "High")].append(duration)
            totals.append([split, "clocks" if more else "detailed", size, count])
    save("counts", "split type games turns", totals)
    flags = []
    for k, v in sorted(risk.items()):
        f, d, low = np.sum(v, axis=0)
        flags.append([k, len(v), f, d, low, f / len(v), *interval(len(v), f)])
    save(
        "human-games", "group games flags disconnects low flag_rate ci_lo ci_hi", flags
    )
    desc = "mean sd p10 median p90 p99"
    save(
        "human-turns",
        "group phase level turns " + desc + " under_one_bin",
        [
            [*k, len(v), *stats(np.array(v)), np.mean(np.array(v) == 0)]
            for k, v in sorted(turn.items())
        ],
    )
    save(
        "human-clocks",
        "group move sides " + desc,
        [[*k, len(v), *stats(np.array(v))] for k, v in sorted(clocks.items())],
    )
    save(
        "human-speed",
        "group sides early_sd later_sd correlation",
        [
            [k, len(v), *np.std(v, axis=0), np.corrcoef(np.array(v).T)[0, 1]]
            for k, v in sorted(speed.items())
            if len(v) > 2
        ],
    )
    matched = defaultdict(list)
    for (key, p, *_), (lo, hi) in strata.items():
        if lo and hi:
            matched[key, p].append([min(len(lo), len(hi)), np.mean(lo), np.mean(hi)])
    rows = []
    for k, v in sorted(matched.items()):
        n, x, y = np.array(v).T
        a, b = np.average([x, y], weights=n, axis=1)
        rows.append([*k, len(n), int(n.sum()), a, b, b / a if a else ""])
    save("human-matched", "group phase strata weight low_s high_s ratio", rows)


if __name__ == "__main__":
    analyze()
