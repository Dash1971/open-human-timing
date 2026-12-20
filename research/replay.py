"""Paired full-line clock rollouts. All times are seconds. No runtime changes."""

import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

from timing import RATIOS, SPEEDS, Lookup, scale

RUNS = 128
COSTS = (0.095067, 0.5, 1.0)
SUBMIT = 0.05
CAPS = {"current": 1.0, "1.5x": 1.5, "2x": 2.0, "3x": 3.0, "none": np.inf}
FIELDS = (
    "flags",
    "new_flags",
    "avoided_flags",
    "under5",
    "under10pct",
    "moves",
    "seconds",
    "over8",
    "over30",
    "clock_error",
    "min_left",
)


def tier(base, inc):
    estimate = base + 40 * inc
    return (
        ("bullet", 3.0)
        if estimate < 180
        else ("blitz", 4.5)
        if estimate < 480
        else ("rapid", 9.0)
    )


def debit(left, target, cap, cost, submit=SUBMIT):
    """Return clock at receipt, before flag test and increment."""
    available = left - cost
    wait = np.maximum(
        0.0, np.minimum(np.minimum(target, cap) - cost, available * 0.05 - 0.25)
    )
    return available - wait - submit


def sample_bands(model, g, ply, h, legal, tickets):
    # Enumerate the four possible clock bands once instead of evaluating
    # the exact same histogram separately on each Monte Carlo path.
    base, inc = g["base"], g["inc"]
    duration = base + 40 * inc
    values = np.array(RATIOS) * scale(model.knots, base, inc)
    values[0] = 0.15
    targets = []
    for fraction in (0.04, 0.20, 0.50, 0.90):
        row = model.weights(
            base=base,
            inc=inc,
            left=fraction * duration,
            ply=ply,
            entropy=h,
            legal=legal,
            rating=g["ratings"][ply % 2],
        )
        targets.append(values[np.searchsorted(np.cumsum(row), tickets, side="right")])
    return np.array(targets)


def simulate(model, g, observed, seed, runs=RUNS):
    # Dimensions are processing cost, ceiling, speed, replicate.
    base, inc = g["base"], g["inc"]
    cap = tier(base, inc)[1] * np.array(list(CAPS.values()))[None, :, None, None]
    speed = np.array(list(SPEEDS.values()))[None, None, :, None]
    cost = np.array(COSTS)[:, None, None, None]
    shape = (len(COSTS), len(CAPS), len(SPEEDS), runs)
    clocks = np.full((2, *shape), base, dtype=float)
    live = np.ones(shape, dtype=bool)
    minimum = np.full(shape, base, dtype=float)
    error, seconds, moves, over8, over30 = np.zeros((5, *shape))
    rng = np.random.default_rng(seed)
    run = np.arange(runs)
    for ply, (h, legal) in enumerate(g["turns"], 2):
        left = clocks[ply % 2]
        bands = sample_bands(model, g, ply, h, legal, rng.integers(65535, size=runs))
        index = np.searchsorted(
            (0.08, 0.30, 0.65), left / (base + 40 * inc), side="right"
        )
        target = bands[index, run] * speed
        remain = debit(left, target, cap, cost)
        minimum = np.where(live, np.minimum(minimum, np.maximum(remain, 0)), minimum)
        # The increment cannot rescue a player who has already flagged.
        live &= remain > 0
        spent = left - remain
        moves += live
        seconds += spent * live
        over8 += live & (spent >= 8)
        over30 += live & (spent >= 30)
        # The PGN clocks are used only in this diagnostic, never as state.
        error += abs(remain + inc - observed[ply]) * live
        left[live] = remain[live] + inc
    flags = ~live
    baseline = flags[:, 0:1]
    return np.stack(
        [
            v.sum(axis=-1)
            for v in (
                flags,
                flags & ~baseline,
                baseline & ~flags,
                minimum <= 5,
                minimum <= base * 0.1,
                moves,
                seconds,
                over8,
                over30,
                error,
                minimum,
            )
        ],
        axis=-1,
    )


def evaluate(root, split, model):
    games = json.loads((root / (split + ".json")).read_text())
    sums = defaultdict(list)
    with (root / (split + "-replay.jsonl")).open() as f:
        for i, (line, obs) in enumerate(zip(f, games, strict=True)):
            g = json.loads(line)
            assert g["id"] == i and len(g["turns"]) == len(obs["moves"]) - 2
            assert all(g[k] == obs[k] for k in ("ratings", "base", "inc"))
            results = simulate(model, g, obs["clocks"], [330, int(split == "long"), i])
            for label in ("all", tier(g["base"], g["inc"])[0], obs["tc"]):
                sums[label].append(results)
    return sums


def summarize(sums, split, out):
    for label, lines in sums.items():
        total = np.sum(lines, axis=0)
        n = len(lines) * RUNS
        for j, cost in enumerate(COSTS):
            for k, cap in enumerate(CAPS):
                for s, speed in enumerate(SPEEDS):
                    m = dict(zip(FIELDS, total[j, k, s], strict=True))
                    moves = m["moves"]
                    out.writerow(
                        [
                            split,
                            label,
                            cost,
                            cap,
                            speed,
                            len(lines),
                            n,
                            int(m["flags"]),
                            int(m["new_flags"]),
                            int(m["avoided_flags"]),
                            sum(int(x[j, k, s, 0] > 0) for x in lines),
                            *np.round(
                                [
                                    100 * m["flags"] / n,
                                    100 * m["under5"] / n,
                                    100 * m["under10pct"] / n,
                                    m["min_left"] / n,
                                    m["seconds"] / moves,
                                    100 * m["over8"] / moves,
                                    100 * m["over30"] / moves,
                                    m["clock_error"] / moves,
                                ],
                                5,
                            ),
                        ]
                    )


if __name__ == "__main__":
    root = Path(sys.argv[1])
    model = Lookup.load("models/enhanced.json")
    with open("results/replay.csv", "w", newline="") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow(
            [
                "sample",
                "group",
                "processing_s",
                "cap",
                "speed",
                "lines",
                "runs",
                "flags",
                "new_flags",
                "avoided_flags",
                "lines_with_flags",
                "flag_pct",
                "under5_pct",
                "under10pct_pct",
                "mean_min_s",
                "mean_turn_s",
                "ge8s_pct",
                "ge30s_pct",
                "clock_mae_s",
            ]
        )
        for split in ("test", "long"):
            summarize(evaluate(root, split, model), split, out)
