"""Paired Bullet pressure checks using public centisecond readings."""

import json

import numpy as np

from study.bullet_data import DIR, TC, games
from study.replay import Batch
from study.score import MODEL

TABLE = json.loads(MODEL.read_text())
COST = 0.095067


def records(split):
    source = (g for s in ["train", "dev", "test"] for g in games(s) if g["tc"] in TC)
    with (DIR / (split + ".jsonl")).open() as f:
        for row in map(json.loads, f):
            if split == "calibration":
                g = next(source)
                assert (g["month"], g["tc"]) == (row["month"], row["tc"])
                row = g | row
            yield row


class Pressure(Batch):
    def __init__(self, rows, seed=112358, repeats=4):
        super().__init__(rows, seed, repeats)
        self.left = np.array([rows[i]["cs"][j] / 100 for i, j in zip(self.id, self.j)])[
            :, None
        ]
        self.duration_s = np.array(
            [
                (rows[i]["cs"][j] - rows[i]["cs"][j + 2]) / 100 + self.inc
                if a >= 0
                else -1
                for i, j, a in zip(self.id, self.j, self.after)
            ]
        )
        self.actual = self.after < 0
        self.played = ~self.actual
        self.raw = self.targets(TABLE)
        self.ix = np.arange(len(self.j))
        self.human_low = np.array(
            [min(g["cs"][2:]) / 100 - self.inc <= 5 for g in rows]
        )

    def diagnose(self):
        v = np.maximum(COST + 0.05, self.raw(self.ix, self.left))
        print(
            self.tc,
            len(self.records),
            "negative",
            np.sum(self.duration_s[self.played] < 0),
        )
        for low, high in [(0, 1), (1, 2), (2, 3), (3, 5), (5, 10), (10, 20), (20, 200)]:
            bank = self.left[:, 0]
            mask = (bank >= low) & (bank < high)
            x = mask & self.played
            if not x.any():
                continue
            complete = v[x][v[x] < self.left[x]]
            print(
                low,
                high,
                "n",
                mask.sum(),
                "actual, predicted flags",
                self.actual[mask].sum(),
                round((v[mask] >= self.left[mask]).mean(axis=1).sum(), 2),
                "avg,std observed / predicted",
                np.round(
                    [
                        self.duration_s[x].mean(),
                        self.duration_s[x].std(),
                        complete.mean(),
                        complete.std(),
                    ],
                    3,
                ),
            )


def groups(split):
    rows = list(records(split))
    for i, c in enumerate(TC):
        yield Pressure(
            [r for r in rows if r["tc"] == c], 112358 + i + 10 * int(split == "fresh")
        )


# Pressure corrections leave untested controls and forced replies alone.
def adjustment(t, left, legal, ply, kind, amount, limit):
    if not amount:
        return t
    active = (legal > 1) & (ply >= 32) & (left > 0)
    ramp = np.clip((limit - left) / 2, 0, 1)
    if kind == "ramp":
        return t + active * ramp * amount * np.minimum(1.0, t / 0.4)
    base = {
        "scale": t,
        "shift": 1.0,
        "short": np.minimum(t, 1.0),
        "tail": np.maximum(t - 0.7, 0.0),
    }[kind]
    return t + active * ramp * amount * base


def candidate(b, config):
    def get(ix, left):
        return adjustment(
            b.raw(ix, left), left, b.legal[ix, None], b.j[ix, None] + 2, *config
        )

    return get


def observed(b, policy, guard=False, cost=COST):
    target = policy(b.ix, b.left)
    if guard:
        target = np.minimum(target, b.left - 0.1)
    bill = np.maximum(cost + 0.05, target)
    return bill, bill >= b.left


def replay(b, policy, guard=False, cost=COST):
    clocks = np.full((len(b.records), 2, b.speeds.shape[1]), float(b.base))
    finish = np.full_like(clocks[:, 0], -1, dtype=int)
    low = np.zeros_like(finish, dtype=bool)
    last = np.zeros_like(finish, dtype=float)
    checkpoints = {}
    for j, ix in enumerate(b.step):
        ids = b.id[ix]
        left = clocks[ids, j % 2]
        t = policy(ix, left)
        if guard:
            t = np.minimum(t, left - 0.10)
        remaining = left - np.maximum(cost + 0.05, t)
        live = finish[ids] < 0
        lost = live & (remaining <= 0)
        last[ids] = np.where(lost, left, last[ids])
        finish[ids] = np.where(lost, j, finish[ids])
        low[ids] |= b.played[ix, None] & live & (remaining > 0) & (remaining <= 5)
        clocks[ids, j % 2] = np.where(remaining > 0, remaining + b.inc, 0)
        if j in (17, 29, 49, 69):
            k = (j + 3) // 2
            keep = b.turns - b.flags >= 2 * k - 2
            if keep.any():
                checkpoints[k] = clocks[keep].copy()
    return finish, low, last, checkpoints


def moments(b, bill, expired):
    from study.score import w1

    vals = []
    for p in range(3):
        use = b.phase == p
        h = np.maximum(0, b.duration_s[use & b.played])
        y = bill[use[:, None] & ~expired]
        vals.append(
            [
                w1(np.rint(h * 100), np.rint(y * 100)) / 100,
                abs(h.std() - y.std()),
                h.mean(),
                y.mean(),
                h.std(),
                y.std(),
            ]
        )
    return np.asarray(vals)


def measure(b, config, guard=False, cost=COST):
    from study.score import w1

    policy = candidate(b, config)
    bill, expired = observed(b, policy, guard, cost)
    f, low, last, checks = replay(b, policy, guard, cost)
    flag = f >= 0
    turns = moments(b, bill, expired)
    distances = []
    for k, v in checks.items():
        h = np.array(
            [r["cs"][2 * k - 2 : 2 * k] for r in b.records if len(r["cs"]) >= 2 * k]
        )
        if k <= 26:
            distances.append(w1(h, np.rint(v * 100)) / 100)
    close = b.left[:, 0] < 5
    n = len(f)
    actual = b.flags
    summary = [
        actual.mean(),
        flag.mean(),
        b.human_low.mean(),
        low.mean(),
        b.actual[close].sum() / n,
        expired[close].mean(axis=1).sum() / n,
        expired.mean(axis=1).sum() / n,
        *turns.mean(axis=0)[:2],
        np.mean(distances),
    ]
    return summary, (turns, f, low, last, checks, bill, expired)


BASE = ("scale", 0, 5)


def search():
    import csv

    with (DIR / "grid.csv").open("w") as out:
        w = csv.writer(out, lineterminator="\n")
        w.writerow(
            [
                "control",
                "rule",
                "value",
                "limit",
                "human_flag",
                "bot_flag",
                "human_low",
                "bot_low",
                "human_under5",
                "expected_under5",
                "expected_total",
                "w1",
                "sd_error",
                "clock_w1",
            ]
        )
        for b in groups("calibration"):
            configs = [BASE] + [
                (kind, v, lim)
                for kind in ["scale", "shift", "short", "tail"]
                for v in (0.15, 0.3, 0.45, 0.6)
                for lim in (5, 8)
            ]
            configs += (
                [("short", 0.3, 3), ("scale", 0.3, 3)]
                if not b.inc
                else [("ramp", v, lim) for v in (0.3, 0.45, 0.6) for lim in (5, 6, 8)]
            )
            for c in configs:
                summary, _ = measure(b, c)
                w.writerow([b.tc, *c, *np.round(summary, 6)])
                out.flush()


CHOSEN = {
    "60+0": ("scale", 0.30, 3),
    "60+1": ("ramp", 0.60, 6),
    "120+1": ("ramp", 0.30, 8),
}
