"""Fit clock histograms, then model how human ranks vary with move uncertainty."""

import json
from bisect import bisect_left
from collections import defaultdict
from pathlib import Path

import chess
import numpy as np

from rhythm import ambiguity, band, phase, stage
from study.collect import CONTROLS

DATA = Path("study/data")
OUT = Path("study/results")
POOLS = ("Bullet", "Blitz", "Rapid")
PHASES = ("Opening", "Middlegame", "Endgame")
LEVELS = ("Forced", "Low", "Medium", "High")
EDGES = [
    0.06,
    0.40,
    1.40,
    2.45,
    3.5,
    4.5,
    5.5,
    6.5,
    8.5,
    10.5,
    13.5,
    17.5,
    22.5,
    29.5,
    39.5,
    54.5,
    74.5,
    99.5,
    139.5,
    199.5,
    299.5,
    449.5,
    649.5,
    999.5,
]
RANKS = np.linspace(0, 1, 17)


def games(split, more=False):
    file = DATA / (split + ("-clocks" if more else "") + ".jsonl")
    with file.open() as f:
        for line in f:
            yield json.loads(line)


def pool(g):
    d = g["base"] + 40 * g["inc"]
    return 0 if d < 180 else 1 if d < 480 else 2


def positions(g):
    b = chess.Board()
    for m in g["moves"][:2]:
        b.push_uci(m)
    for ply, (h, n) in enumerate(g["turns"], 2):
        assert b.legal_moves.count() == n
        material = (
            (b.bishops | b.knights).bit_count()
            + 2 * b.rooks.bit_count()
            + 4 * b.queens.bit_count()
        )
        yield ply, material, h, n
        if ply < len(g["moves"]):
            b.push_uci(g["moves"][ply])


def cdf(count):
    values = np.cumsum(count, dtype=float)
    return np.round(values / values[-1], 8).tolist()


def smooth(count, prior, strength):
    return (count + strength * prior) / (count.sum() + strength)


def fit():
    counts = defaultdict(lambda: np.zeros(len(EDGES) - 1))
    for more in (False, True):
        for g in games("train", more):
            c = g["clocks"]
            tc, inc = g["tc"], g["inc"]
            for ply, (a, b) in enumerate(zip(c, c[2:]), 2):
                if a <= 0:
                    continue
                i = min(len(EDGES) - 2, max(0, bisect_left(EDGES, a + inc - b) - 1))
                s = stage(ply)
                k = band(a, g["base"], inc, ply)
                for key in (tc, (tc, s), (tc, k, "bank"), (tc, s, k)):
                    counts[key][i] += 1
    table = {
        "version": 2,
        "edges": EDGES,
        "ranks": RANKS.tolist(),
        "controls": [],
        "clock": {},
        "style": [0.5, 0.25],
        "pace": [1.0, 1.0, 1.0],
    }
    for tc in CONTROLS:
        base, inc = map(int, tc.split("+"))
        table["controls"].append([base, inc, tc, pool({"base": base, "inc": inc})])
        hist = table["clock"][tc] = []
        assert counts[tc].sum() > 0
        global_p = counts[tc] / counts[tc].sum()
        for s in range(5):
            for k in range(6):
                by_time = smooth(counts[tc, k, "bank"], global_p, 10)
                by_stage = smooth(counts[tc, s], global_p, 10)
                prior = by_time if k < 4 else 0.6 * by_time + 0.4 * by_stage
                hist.append(cdf(smooth(counts[tc, s, k], prior, 25)))
    # A rounded clock can occupy a whole range of quantiles. Spread its
    # contribution uniformly over that range rather than taking its midpoint.
    ranks = np.zeros((15, len(RANKS) - 1))
    for g in games("train"):
        c, inc = g["clocks"], g["inc"]
        for ply, m, h, n in positions(g):
            if ply >= len(c) or c[ply - 2] <= 0:
                continue
            left = c[ply - 2]
            idx = stage(ply) * 6 + band(left, g["base"], inc, ply)
            row = table["clock"][g["tc"]][idx]
            i = min(len(row) - 1, max(0, bisect_left(EDGES, left + inc - c[ply]) - 1))
            lo, hi = row[i - 1] if i else 0, row[i]
            assert hi > lo
            w = np.diff(np.clip((RANKS - lo) / (hi - lo), 0, 1))
            p = phase(ply, m) * 5
            ranks[p + ambiguity(h, n)] += w
            ranks[p + 4] += w
    table["position"] = [cdf(r + 3) for r in ranks]
    return table
