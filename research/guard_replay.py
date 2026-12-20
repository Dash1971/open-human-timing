"""Offline comparison of clock budgets. The move list is fixed, each clock is simulated."""

import json
import sys
from dataclasses import dataclass
from itertools import product
from pathlib import Path

import numpy as np

from research.replay import SUBMIT, sample_bands, tier
from timing import SPEEDS, Lookup

STYLES = list(SPEEDS)
REPEATS = 16
COST = 0.095067


@dataclass(frozen=True)
class Rule:
    capped: bool
    fraction: float
    reserve: float
    excess: float = 0.0

    @property
    def name(self):
        ceiling = "cap" if self.capped else "open"
        if self.excess:
            return f"soft-{round(self.fraction * 100)}-{round(self.reserve * 1000)}-{round(self.excess * 100)}"
        return f"{ceiling}-{round(self.fraction * 100)}-{round(self.reserve * 1000)}"


# A zero reserve is diagnostic only. It can consume the submission allowance.
HARD = tuple(
    Rule(*p)
    for p in product(
        (True, False),
        (0.05, 0.10, 0.20, 0.35, 0.50, 0.75, 0.90, 1.0),
        (0.25, 0.10, 0.0),
    )
)
SOFT = tuple(
    Rule(False, f, 0.10, x)
    for f, x in product((0.05, 0.10, 0.20, 0.35, 0.50, 0.75), (0.10, 0.25, 0.50))
)
GRID = HARD + SOFT
BASELINE = GRID[0]
UNCAPPED = Rule(False, 0.05, 0.25)


def charge(left, target, cap, fraction, reserve, cost, excess=0.0):
    available = left - cost
    delay = np.maximum(
        0.0, np.minimum(np.minimum(target, cap) - cost, available * fraction - reserve)
    )
    # Retain only part of a requested wait beyond the budget. No extra
    # waiting is introduced if the model already finished within budget.
    return cost + delay + SUBMIT + excess * np.maximum(0.0, target - cost - delay)


def load_lines(root, split):
    observations = json.loads((root / (split + ".json")).read_text())
    ids = json.loads((root / (split + "-ids.json")).read_text())
    status = json.loads((root / "status.json").read_text())
    with (root / (split + "-replay.jsonl")).open() as f:
        for i, (line, g, key) in enumerate(zip(f, observations, ids, strict=True)):
            rec = json.loads(line)
            assert rec["id"] == i and all(
                rec[k] == g[k] for k in ("base", "inc", "ratings")
            )
            assert len(rec["turns"]) == len(g["moves"]) - 2 + int(bool(key))
            rec["flag"] = status[key] == "outoftime" if key else False
            if key and not rec["flag"]:
                rec["turns"].pop()
            yield rec


def lookup_fraction(clock, base, inc, j, opening_through):
    """j starts at White's second move. Each side has earned j // 2 increments."""
    if j // 2 + 2 <= opening_through:
        return np.clip((clock - (j // 2) * inc) / base, 0, 1)
    return clock / (base + 40 * inc)


def simulate(
    model,
    g,
    seed,
    rules=GRID,
    runs=REPEATS,
    cost=COST,
    spread=1.0,
    *,
    adjust=None,
    record=None,
    return_flags=False,
    opening_through=0,
):
    """Each White speed meets each Black speed. Return game and per-style side totals."""
    base, inc = g["base"], g["inc"]
    ceiling = tier(base, inc)[1]
    cap = np.array([ceiling if r.capped else np.inf for r in rules])[:, None]
    fraction = np.array([r.fraction for r in rules])[:, None]
    reserve = np.array([r.reserve for r in rules])[:, None]
    excess = np.array([r.excess for r in rules])[:, None]
    pairs = np.repeat(list(product(range(5), repeat=2)), runs, axis=0).T
    factors = np.asarray(list(SPEEDS.values()))[pairs]
    if spread != 1.0:
        factors = 1.0 + (factors - 1.0) * spread
    n = pairs.shape[1]
    shape = (len(rules), n)
    left = np.full((2, *shape), base, dtype=float)
    moves, seconds = np.zeros((2, 2, *shape))
    low, flags, last, after_low = np.zeros((4, 2, *shape), dtype=bool)
    live = np.ones(shape, dtype=bool)
    rng = np.random.default_rng(seed)
    indices = np.arange(n)
    # No engine prediction is conditioned on a PGN time, result or speed label.
    for j, (entropy, legal) in enumerate(g["turns"]):
        side = j % 2
        clock = left[side]
        bands = sample_bands(
            model, g, j + 2, entropy, legal, rng.integers(65535, size=n)
        )
        pressure = np.searchsorted(
            (0.08, 0.30, 0.65),
            lookup_fraction(clock, base, inc, j, opening_through),
            side="right",
        )
        raw = bands[pressure, indices]
        target = raw * factors[side]
        if adjust is not None:
            target = adjust(j, clock, raw, target)
        spent = charge(clock, target, cap, fraction, reserve, cost, excess)
        previous_low = (j >= 2) & (clock - inc <= 5)
        remaining = clock - spent
        flagged = live & (remaining <= 0)
        flags[side] |= flagged
        after_low[side] |= flagged & previous_low
        live &= ~flagged
        # The missing final decision is only a flag opportunity. There is no
        # corresponding completed human move for pace or time trouble.
        if g["flag"] and j == len(g["turns"]) - 1:
            last[side] = flagged
            break
        if record is not None:
            record(j, clock, spent, live, pairs[side])
        low[side] |= live & (remaining <= 5)
        moves[side] += live
        seconds[side] += spent * live
        clock[:] = remaining + inc
    # Aggregate the 25 pairings. A side row is a player's own risk, never the
    # probability that either player flags. Keep a separate game-level row.
    per_game = np.stack(
        [
            moves.sum(axis=0),
            seconds.sum(axis=0),
            low.any(axis=0),
            flags.any(axis=0),
            last.any(axis=0),
            after_low.any(axis=0),
        ],
        axis=-1,
    ).mean(axis=1)
    sides = np.stack([moves, seconds, low, flags, last, after_low], axis=-1).reshape(
        2, len(rules), 5, 5, runs, 6
    )
    per_style = (sides[0].mean(axis=(2, 3)) + sides[1].mean(axis=(1, 3))) / 2
    summary = np.concatenate([per_game[:, None, :], per_style], axis=1)
    return (summary, flags) if return_flags else summary


def run(root, split, rules=GRID, cost=COST):
    model = Lookup.load("models/enhanced.json")
    return np.stack(
        [
            simulate(
                model, g, [735, int(split == "validation"), g["id"]], rules, cost=cost
            )
            for g in load_lines(root, split)
        ]
    )


if __name__ == "__main__":
    root, split = Path(sys.argv[1]), sys.argv[2]
    np.save(root / (split + ".npy"), run(root, split))
