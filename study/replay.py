"""Paired counterfactual clock paths. Only the one-turn score uses human clocks."""

from itertools import product

import numpy as np

from research.guard_replay import COST, charge
from research.pressure import pressure_target
from rhythm import ambiguity, phase, stage
from study.fit import pool, positions
from timing import RATIOS, SPEEDS, Lookup, scale


def inv(u, idx, cdf, edges):
    # Binary search within the selected row without copying each row per draw.
    where = np.searchsorted(
        cdf.ravel(), idx * 2 + np.minimum(u, 1 - 1e-12), side="right"
    )
    i = where % cdf.shape[1]
    lo = np.where(i == 0, 0, cdf.ravel()[where - 1] - idx * 2)
    hi = cdf.ravel()[where] - idx * 2
    return edges[i] + (edges[i + 1] - edges[i]) * (u - lo) / (hi - lo)


def offset(table):
    return np.asarray(table) + 2 * np.arange(len(table))[:, None]


def choices(clock, base, inc, j):
    ratio = np.where(j < 30, (clock - (j // 2) * inc) / base, clock / (base + 40 * inc))
    return np.where(
        clock <= inc + 1,
        0,
        np.where(
            clock <= inc + 5,
            1,
            2 + np.searchsorted([0.08, 0.3, 0.65], ratio, side="right"),
        ),
    )


class Batch:
    def __init__(self, records, seed, repeats=2):
        self.records = records
        self.tc = records[0]["tc"]
        self.base, self.inc = map(int, self.tc.split("+"))
        self.pool = pool(records[0])
        self.duration = self.base + 40 * self.inc
        self.speeds = np.repeat(list(product(range(5), repeat=2)), repeats, axis=0).T
        info = []
        self.turns = []
        self.flags = []
        for k, g in enumerate(records):
            assert g["tc"] == self.tc
            self.turns.append(len(g["turns"]))
            self.flags.append(g["ending"] == "outoftime")
            for ply, m, h, n in positions(g):
                a = g["clocks"][ply - 2]
                b = g["clocks"][ply] if ply < len(g["clocks"]) else -1
                info.append(
                    (
                        k,
                        ply - 2,
                        a,
                        b,
                        stage(ply),
                        phase(ply, m),
                        ambiguity(h, n),
                        h,
                        n,
                        g["ratings"][ply % 2],
                    )
                )
        x = np.array(info)
        self.h = x[:, 7].copy()
        (
            self.id,
            self.j,
            self.before,
            self.after,
            self.stage,
            self.phase,
            self.level,
            _,
            self.legal,
            self.rating,
        ) = x.astype(int).T
        self.valid = (self.before > 0) & (self.after >= 0)
        self.turns = np.array(self.turns)
        self.flags = np.array(self.flags)
        self.step = [np.flatnonzero(self.j == j) for j in range(max(self.turns))]
        self.draws = np.random.default_rng(seed).random(
            (len(info), self.speeds.shape[1])
        )
        self.before_bank = self.before[:, None].astype(float)
        self.human_low = np.array(
            [min(g["clocks"][2:]) - self.inc <= 5 for g in records]
        )

    def targets(self, t, clock_only=False):
        z = self.speeds[self.j % 2] * 0.5 - 1
        u = self.draws + z * np.asarray(t["style"])[
            (self.j >= 30).astype(int), None
        ] * self.draws * (1 - self.draws)
        if not clock_only:
            u = inv(
                u,
                (self.phase * 5 + self.level)[:, None],
                offset(t["position"]),
                np.array(t["ranks"]),
            )
        clock = offset(t["clock"][self.tc])
        edges = np.array(t["edges"])
        factor = (
            t["pace"][self.pool]
            * np.where(
                (self.j >= 30) & (self.inc == 0), t.get("lateNoIncrement", 1.0), 1.0
            )[:, None]
        )

        def get(ix, left):
            group = choices(left, self.base, self.inc, self.j[ix, None])
            return (
                inv(u[ix], self.stage[ix, None] * 6 + group, clock, edges) * factor[ix]
            )

        return get

    def earlier(self):
        model = Lookup.load("models/enhanced.json")
        typical = scale(model.knots, self.base, self.inc)
        rows = []
        for i, j in enumerate(self.j):
            rows.append(
                [
                    np.cumsum(
                        model.weights(
                            base=self.base,
                            inc=self.inc,
                            left=f * self.duration,
                            ply=int(j) + 2,
                            legal=self.legal[i],
                            rating=self.rating[i],
                            entropy=self.h[i],
                        )
                    )
                    / 65535
                    for f in (0.04, 0.2, 0.5, 0.9)
                ]
            )
        cdf = offset(np.array(rows).reshape(-1, len(RATIOS)))
        speeds = np.array(list(SPEEDS.values()))[self.speeds[self.j % 2]]
        raw_values = np.array(RATIOS) * typical
        raw_values[0] = 0.15

        def get(ix, left):
            j = self.j[ix, None]
            fraction = np.where(
                j < 30, (left - j // 2 * self.inc) / self.base, left / self.duration
            )
            group = np.searchsorted([0.08, 0.30, 0.65], fraction, side="right")
            indices = ix[:, None] * 4 + group
            bins = np.searchsorted(
                cdf.ravel(), indices * 2 + self.draws[ix], side="right"
            ) % len(RATIOS)
            raw = raw_values[bins]
            styled = raw * speeds[ix]
            bank = left - self.inc
            safe = bank >= self.base * 0.1
            high = (j >= 10) & (self.level[ix, None] == 3)
            chosen = np.where(
                safe & high & (raw >= 3 * typical), np.maximum(styled, raw), styled
            )
            if self.tc in ("60+0", "120+1"):
                mid = (
                    (j >= 30)
                    & (j < 70)
                    & (self.phase[ix, None] == 1)
                    & (self.legal[ix, None] > 1)
                    & ~high
                )
                chosen += np.where(mid & safe, 0.5 * np.maximum(raw - styled, 0), 0)
            return pressure_target(
                left,
                raw,
                chosen,
                self.base,
                self.inc,
                0.1,
                0.4 if self.pool == 0 else 0.25,
            )

        return get

    def run(self, t, mode="model", cost=COST):
        old = mode == "earlier"
        target = self.earlier() if old else self.targets(t, mode == "clock")

        def paid(ix, left):
            value = target(ix, left)
            if old:
                return charge(
                    left,
                    value,
                    np.inf,
                    0.5 if self.pool == 0 else 0.75,
                    0.10,
                    cost,
                    0.5,
                )
            if mode == "reserve":
                value = np.minimum(value, left - 0.10)
            return np.maximum(value, cost + 0.05)

        actual = self.before_bank
        one = np.maximum(
            0,
            np.rint(actual)
            - np.rint(np.maximum(0, actual - paid(np.arange(len(self.j)), actual))),
        )
        clocks = np.full((len(self.records), 2, self.draws.shape[1]), float(self.base))
        flags = np.zeros_like(clocks[:, 0], dtype=bool)
        low = flags.copy()
        checkpoints = {}
        for j, ix in enumerate(self.step):
            ids = self.id[ix]
            left = clocks[ids, j % 2]
            remaining = left - paid(ix, left)
            flags[ids] |= remaining <= 0
            done = self.after[ix, None] >= 0
            low[ids] |= done & ~flags[ids] & (remaining <= 5)
            clocks[ids, j % 2] = np.where(remaining > 0, remaining + self.inc, 0)
            if j in (17, 29, 49, 69):
                k = (j + 3) // 2
                keep = self.turns - self.flags >= 2 * k - 2
                checkpoints[k] = clocks[keep].copy()
        return one, checkpoints, low, flags
