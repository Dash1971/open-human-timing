"""Fit a small table of continuous move-time quantiles from centisecond clocks."""

import json
from pathlib import Path
from statistics import NormalDist

import numpy as np

from study.bullet_eval import Pressure
from study.replay import inv, offset
from study.reserve_eval import ORDER, load

ROOT = Path("study/tempo")
MODEL = Path("models/tempo.json")
Q = np.array(
    [
        0,
        0.005,
        0.01,
        0.025,
        0.05,
        0.075,
        *np.arange(0.1, 0.91, 0.05),
        0.925,
        0.95,
        0.965,
        0.98,
        0.985,
        0.99,
        0.993,
        0.995,
        0.997,
        0.998,
        0.999,
        0.9995,
        1.0,
    ]
).round(5)
Z = np.arange(-4.0, 4.01, 0.04)
P = np.array([NormalDist().cdf(v) for v in Z]).round(10)


def batches(sample, repeats=1):
    if sample == "test":
        rows = list(
            map(json.loads, (ROOT / "evaluation.jsonl").read_text().splitlines())
        )
    else:
        rows = [g for g, _ in load(sample)]
    for i, c in enumerate(ORDER):
        b = Pressure(
            [g for g in rows if g["tc"] == c],
            11031 + 100 * ["development", "fresh", "test"].index(sample) + i,
            repeats,
        )
        b.seed = 9000 + i
        b.unit = b.duration / 40
        b.period = np.where(b.phase == 2, 5, b.stage)
        yield b


def adjust(left, unit, inc):
    # Stage effects are fitted separately. Compress the distribution as time runs down.
    return (
        unit * np.minimum(1.0, (left + 3.5 * inc + 0.25 * unit) / (12 * unit)) ** 0.55
    )


def cell(left, unit, period):
    return period * 4 + np.searchsorted(
        [2 * unit, 5 * unit, 13 * unit], left, side="right"
    )


def make_table():
    raw = []
    for k, b in enumerate(batches("development")):
        left = b.left.ravel()
        # A timeout tells us only a lower bound. Keep completed durations and
        # the lower bounds in severe pressure, never turn a long absence into a think.
        use = b.played | (left < 2 * b.unit)
        t = np.where(b.played, np.maximum(0, b.duration_s), left)
        y = t / adjust(left, b.unit, b.inc)
        raw.append(
            np.column_stack(
                (
                    np.full(len(t), k),
                    np.full(len(t), b.pool),
                    cell(left, b.unit, b.period),
                    b.phase,
                    b.level,
                    y,
                )
            )[use]
        )
    source, pool, key, phase, level, y = np.vstack(raw).T
    order = y.argsort()
    tables = {}
    for i, c in enumerate(ORDER):
        p = pool[source == i][0]
        table = []
        own = source == i
        for j in range(24):
            # Shrink sparse cells toward the same stage and pressure in
            # related controls. Include this control's adjacent clock bands.
            matched = key == j
            close = (key // 4 == j // 4) & (abs(key - j) == 1)
            near = (key % 4 == j % 4) & (key // 4 >= 2)
            w = (own & matched).astype(float)
            for eligible, n in [
                (matched & (pool == p), 45),
                (close & own, 22),
                (matched, 12),
                (near & own, 10),
            ]:
                w += eligible * (n / max(1, eligible.sum()))
            if w.sum() == 0:
                w = own & (key // 4 == j // 4)
            ix = order[w[order] > 0]
            weights = w[ix]
            # Piecewise interpolation of a weighted empirical CDF. Avoid
            # stretching the last interval to a single extreme from a tiny prior.
            grid = (np.cumsum(weights) - weights * 0.5) / weights.sum()
            table.append(
                np.interp(np.clip(Q, 0.0005, 0.9995), grid, y[ix]).round(6).tolist()
            )
        tables[c] = table
    # Conditional ranks model how Maia uncertainty reshapes each distribution.
    np.linspace(0, 1, 33)
    counts = np.zeros((15, 32))
    for i, c in enumerate(ORDER):
        for j, curve in enumerate(tables[c]):
            ix = (source == i) & (key == j)
            if not ix.any():
                continue
            r = np.interp(y[ix], curve, Q)
            r[y[ix] == 0] = np.interp(0, curve, Q) * 0.5
            np.add.at(
                counts,
                (
                    (5 * phase[ix] + level[ix]).astype(int),
                    np.minimum(31, (r * 32).astype(int)),
                ),
                1,
            )
    counts += 5
    return {
        "version": 3,
        "probs": P.tolist(),
        "quantiles": Q.tolist(),
        "times": tables,
        "position": (counts.cumsum(1) / counts.sum(1)[:, None]).round(8).tolist(),
    }


def noise(b):
    # Stable for each side over one game, one five-turn block, and one decision.
    rng = np.random.default_rng(b.seed)
    shape = (len(b.records), 2, b.speeds.shape[1])
    a = rng.random(shape)
    d = rng.random((b.j.max() // 10 + 1, *shape))
    game = (a + b.speeds[None, :, :]) / 5
    b.game_u = a[b.id, b.j % 2]
    b.block_u = d[b.j // 10, b.id, b.j % 2]
    b.noise = (
        np.interp(game[b.id, b.j % 2], P, Z),
        np.interp(b.block_u, P, Z),
        np.interp(b.draws, P, Z),
    )


def sampler(b, t, config):
    if not hasattr(b, "noise"):
        noise(b)
    game, block, turn = b.noise
    a0, a1, d0, d1, d2, pace, pressure, late = config
    a = np.where(b.j[:, None] < 18, a0, a1)
    d = np.choose(b.phase[:, None], [d0, d1, d2])
    u = np.interp(game * a + block * d + turn * np.sqrt(1 - a * a - d * d), Z, P)
    rank = inv(
        u,
        (5 * b.phase + b.level)[:, None],
        offset(t["position"]),
        np.linspace(0, 1, 33),
    )
    lo = np.searchsorted(Q, rank, side="right") - 1
    fraction = (rank - Q[lo]) / (Q[lo + 1] - Q[lo])
    times = np.asarray(t["times"][b.tc])

    def get(ix, left):
        keys = cell(left, b.unit, b.period[ix, None])
        q = lo[ix]
        x = times[keys, q]
        target = (x + fraction[ix] * (times[keys, q + 1] - x)) * adjust(
            left, b.unit, b.inc
        )
        fade = np.clip((4 - left / b.unit) / 2, 0, 1)
        return (
            target
            * pace
            * np.where(b.j[ix, None] < 30, 1, late)
            * np.where(b.legal[ix, None] == 1, 1, 1 + (pressure - 1) * fade)
        )

    return get


if __name__ == "__main__":
    print(json.dumps(make_table(), separators=(",", ":")))
