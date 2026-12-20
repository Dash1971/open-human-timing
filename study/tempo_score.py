"""Paired full-game scoring on exactly the same decisions under each timing policy."""

import numpy as np

from study.bullet_eval import COST, moments, observed, replay
from study.score import w1
from study.tempo_fit import sampler

FIELDS = ["move", "spread", "clock", "low", "flags", "pace", "rhythm"]


def correlation(x, eligible):
    a = np.log(0.2 + x[2:][eligible])
    z = np.log(0.2 + x[:-2][eligible])
    return np.corrcoef(a, z)[0, 1]


def score(b, policy, guard=False, cost=COST):
    bill, expired = observed(b, policy, guard, cost)
    phase = moments(b, bill, expired)
    live = np.full(bill.shape, -1.0)

    def track(ix, left):
        target = policy(ix, left)
        live[ix] = np.maximum(
            cost + 0.05, np.minimum(target, left - 0.1) if guard else target
        )
        return target

    f, low, bank, check = replay(b, track, guard, cost)
    stop = f[b.id]
    live[(stop >= 0) & (b.j[:, None] >= stop)] = -1
    human = np.maximum(b.duration_s, 0)
    distances = []
    for k, z in check.items():
        if k > 26:
            continue
        h = np.array(
            [g["cs"][2 * k - 2 : 2 * k] for g in b.records if len(g["cs"]) >= 2 * k]
        )
        distances.append(w1(h, np.rint(z * 100)) / 100)
    keep = b.turns - b.flags >= 30
    h16 = np.array([g["cs"][30:32] for g in b.records if len(g["cs"]) >= 32]) / 100
    lim = b.base + 15 * b.inc
    hc = np.searchsorted(b.cut, lim - h16)
    zc = np.searchsorted(b.cut, lim - check[16])
    hf = b.flags[keep, None] & ((b.turns[keep, None] - 1) % 2 == np.arange(2))
    valid = (f[keep, None, :] < 0) | (f[keep, None, :] >= 30)
    zf = (f[keep, None, :] >= 30) & (
        f[keep, None, :] % 2 == np.arange(2)[None, :, None]
    )
    speeds = []
    for i in range(5):
        a = hc == i
        z = (zc == i) & valid
        speeds.append([a.sum(), hf[a].sum(), z.sum(), zf[z].sum()])
    gap = sum(abs(r / n - v / m) * n for n, r, m, v in speeds if n and m) / hc.size
    lag = []
    for i in range(3):
        use = (b.id[:-2] == b.id[2:]) & (b.phase[:-2] == i) & (b.phase[2:] == i)
        h = correlation(human, use & b.played[2:])
        y = correlation(live, use[:, None] & (live[2:] >= 0))
        lag.append((h, y))
    agg = np.array(
        [
            *phase.mean(axis=0)[:2] / b.unit,
            np.mean(distances) / b.duration,
            abs(low.mean() - b.human_low.mean()),
            abs((f >= 0).mean() - b.flags.mean()),
            gap,
            np.mean([abs(x - y) for x, y in lag]),
        ]
    )
    assert np.isfinite(agg).all()
    return agg, {
        "f": f,
        "low": low,
        "phase": phase,
        "move": bill,
        "expired": expired,
        "bank": bank,
        "check": check,
        "speeds": speeds,
        "lag": lag,
        "live": live,
        "clock": np.mean(distances),
    }


def cutoffs():
    from study.fit import games
    from study.reserve_eval import ORDER

    train = [
        g
        for extra in (False, True)
        for g in games("train", extra)
        if len(g["clocks"]) >= 32
    ]
    return {
        c: np.quantile(
            [
                g["base"] + 15 * g["inc"] - x
                for g in train
                if g["tc"] == c
                for x in g["clocks"][30:32]
            ],
            [0.2, 0.4, 0.6, 0.8],
        )
        for c in ORDER
    }


def compare(t, config, b):
    p = b.raw if config is None else sampler(b, t, config)
    v, d = score(b, p)
    return [
        v.mean(),
        *v,
        (d["f"] >= 0).mean(),
        d["low"].mean(),
        *[y for x, y in d["lag"]],
    ]
