"""Isolate the clock cap. All games and positions remain offline."""

import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

from rhythm import STYLES
from study.bullet_data import DIR, TC
from study.bullet_eval import (
    BASE,
    CHOSEN,
    COST,
    Pressure,
    candidate,
    measure,
    records,
    replay,
)
from study.bullet_extra import extend
from study.bullet_results import paired
from study.fit import CONTROLS, PHASES, games
from study.reserve_data import OUT
from study.score import w1

ORDER = sorted(CONTROLS, key=lambda c: tuple(map(int, c.split("+"))))
HEAD = {
    "expiry": "control policy mode min_seconds max_exclusive human_flags simulated_flags simulations human_games",
    "one-side": "control policy mode style sides bot_expiry human_opponent_expiry recorded_side_expiry",
    "overview": "control policy games flags disconnects human protected natural gain gain_lo gain_hi gap_lo gap_hi broad natural_floor_ms clipped_floor_ms",
    "metrics": "control policy mode human_low simulated_low human_expiries_lt5 expected_lt5 expected_all w1 sd_error clock_w1 path_w1 path_sd_error floor_expiry target_expiry",
    "phases": "control policy mode phase human_moves live_moves human_mean human_sd live_mean live_sd w1 sd_error observed_mean observed_sd",
    "personalities": "control policy mode style human_side own_flag opponent_flag own10 own50 mean_clock16 w1 sd_error",
    "pace": "control policy mode pace lower_seconds upper_seconds human_sides human_flags human_rate simulated_sides simulated_flags simulated_rate human_reached_under5 simulated_reached_under5 simulated_rate50",
    "matchups": "control policy mode white black games white_flags black_flags",
    "latency": "control policy mode processing style human_side side_flag cost_expiry",
    "horizons": "control policy mode extra_moves human game_rate",
    "outcomes": "control policy record human protected natural extended10 extended50",
}


def lines(path):
    return list(map(json.loads, path.read_text().splitlines()))


def load(sample):
    if sample == "fresh":
        for folder in [DIR, OUT]:
            rows = lines(folder / "fresh.jsonl")
            extra = {r["index"]: r for r in lines(folder / "continuations.jsonl")}
            assert set(extra) == {
                i for i, g in enumerate(rows) if g["ending"] == "outoftime"
            }
            for i, g in enumerate(rows):
                yield g, extra.get(i)
    else:
        for g in records("calibration"):
            yield g, None
        other = (
            g
            for split in ("train", "dev", "test")
            for g in games(split)
            if g["tc"] not in TC
        )
        for g, c in zip(other, lines(OUT / "clocks.jsonl"), strict=True):
            assert all(g[k] == c[k] for k in ("tc", "month"))
            yield g | c, None


def own(b, finish, style, other=False, mask=None):
    lost = finish >= 0
    if mask is not None:
        lost = lost & mask
    by = finish % 2 if not other else 1 - finish % 2
    return sum(
        np.sum(lost & (by == side) & (b.speeds[side] == style)) for side in range(2)
    ) / (len(finish) * np.sum(b.speeds == style))


def phase_error(h, y):
    return w1(np.rint(h * 100), np.rint(y * 100)) / 100, abs(h.std() - y.std())


def compare_moves(b, config, guard, f, bill, expired, turns, out, key):
    # Independent rollout with an observer for completed moves up to the first flag.
    desired = candidate(b, config)
    live = np.full_like(bill, -1.0)
    pressure = np.zeros((len(f), 2, f.shape[1]), dtype=bool)

    def trace(ix, left):
        target = desired(ix, left)
        t = np.minimum(target, left - 0.1) if guard else target
        debit = np.maximum(COST + 0.05, t)
        j = b.j[ix, None]
        stop = f[b.id[ix]]
        if j[0, 0] >= 30:
            pressure[b.id[ix], j[0, 0] % 2] |= ((stop < 0) | (j <= stop)) & (left < 5)
        live[ix] = np.where((stop < 0) | (j < stop), debit, -1.0)
        return target

    assert np.array_equal(replay(b, trace, guard)[0], f)
    assert (live >= 0).sum() == np.where(f >= 0, f, b.turns[:, None]).sum()
    per_style = [[] for _ in STYLES]
    paths = []
    for i, phase in enumerate(PHASES):
        mask = b.phase == i
        h = np.maximum(b.duration_s[mask & b.played], 0)
        y = live[mask]
        y = y[y >= 0]
        paths.append(phase_error(h, y))
        out["phases"].append(
            [
                *key,
                phase,
                len(h),
                len(y),
                h.mean(),
                h.std(),
                y.mean(),
                y.std(),
                *turns[i, :2],
                *turns[i, 3::2],
            ]
        )
        for k in range(5):
            sample = bill[mask[:, None] & ~expired & (b.speeds[b.j % 2] == k)]
            per_style[k].append(phase_error(h, sample))
    return np.mean(paths, axis=0), np.mean(per_style, axis=1), pressure


def pace(b, cut, checks, f, out, key, pressure, extended):
    # Checkpoint after both sides have completed 16 moves.
    keep = b.turns - b.flags >= 30
    h = np.array([g["cs"][30:32] for g in b.records if len(g["cs"]) >= 32]) / 100
    budget = b.base + 15 * b.inc
    hc = np.searchsorted(cut, budget - h)
    yc = np.searchsorted(cut, budget - checks[16])
    flag = b.flags[keep, None] & ((b.turns[keep, None] - 1) % 2 == np.arange(2))
    eligible = (f[keep, None, :] < 0) | (f[keep, None, :] >= 30)
    loss = (f[keep, None, :] >= 30) & (
        f[keep, None, :] % 2 == np.arange(2)[None, :, None]
    )
    assert (hc >= 0).sum() == keep.sum() * 2
    assert loss.sum() == np.sum(f[keep] >= 30)
    human_low = np.zeros((len(f), 2), dtype=bool)
    near = (b.j >= 30) & (b.left[:, 0] < 5)
    human_low[b.id[near], b.j[near] % 2] = True
    if extended is not None:
        after = extended[keep, None, :]
        later = (after >= 30) & (after % 2 == np.arange(2)[None, :, None])
    for i, name in enumerate(STYLES):
        a = hc == i
        z = (yc == i) & eligible
        out["pace"].append(
            [
                *key,
                name,
                cut[i - 1] if i else 0,
                cut[i] if i < 4 else "",
                a.sum(),
                flag[a].sum(),
                flag[a].mean() if a.any() else "",
                z.sum(),
                loss[z].sum(),
                loss[z].mean() if z.any() else "",
                human_low[keep][a].sum(),
                pressure[keep][z].sum(),
                later[z].mean() if extended is not None and z.any() else "",
            ]
        )


def floor_policy(policy, clip):
    def sample(ix, left):
        t = policy(ix, left)
        # Round only the additional wait down to a whole millisecond.
        if clip:
            t = np.minimum(t, left)
        cost = COST + 0.05
        return cost + np.floor(np.maximum(0, t - cost) * 1000) / 1000

    return sample


def one_side(b, policy, guard, out, mode):
    # Use the original opponent's actions through the end of the record.
    # The two banks are independent. A placeholder for the other side
    # cannot expire on these lines, even at the minimum debit.
    assert (b.turns.max() + 1) // 2 * (COST + 0.05) < b.base
    totals = np.zeros((5, 4), dtype=np.int64)
    for side in range(2):

        def solo(ix, left, side=side):
            return policy(ix, left) if b.j[ix[0]] % 2 == side else 0.0

        end = replay(b, solo, guard)[0]
        assert np.all((end < 0) | (end % 2 == side))
        recorded = b.flags & ((b.turns - 1) % 2 == side)
        opponent = b.flags & ~recorded
        for i in range(5):
            losses = end[:, b.speeds[side] == i] >= 0
            totals[i] += [
                losses.size,
                losses.sum(),
                (opponent[:, None] & ~losses).sum(),
                recorded.sum() * losses.shape[1],
            ]
    for style, (n, a, z, h) in zip(STYLES, totals, strict=True):
        out["one-side"].append([*mode, style, n, a / n, z / n, h / n])


def run(b, extra, cut, broad, out, name, config):
    key = [b.tc, name]
    policy = candidate(b, config)
    x = extend(b, extra) if extra and any(r["turns"] for r in extra.values()) else b
    original = []
    for guard in (True, False):
        mode = key + ["protected" if guard else "natural"]
        stats, (turns, f, _, last, checks, bill, expired) = measure(b, config, guard)
        original.append((f >= 0).mean(axis=1))
        if not guard:
            clipped = replay(b, lambda ix, left: np.minimum(left, policy(ix, left)))[0]
            assert np.array_equal(f, clipped)
        full = replay(x, candidate(x, config), guard)[0] if x is not b else f

        def horizon(k, full=full):
            return np.where(full < b.turns[:, None] + 2 * k, full, -1)

        assert np.array_equal(horizon(0), f)
        for k in [0, 2, 5, 10, 20, 50] if extra is not None else [0]:
            out["horizons"].append([*mode, k, b.flags.mean(), (horizon(k) >= 0).mean()])
        path, style, pressure = compare_moves(
            b, config, guard, f, bill, expired, turns, out, mode
        )
        floor = ((f >= 0) & (last <= COST + 0.05)).mean()
        assert not guard or floor == (f >= 0).mean()
        out["metrics"].append(
            [*mode, *stats[2:], *path, floor, (f >= 0).mean() - floor]
        )
        pace(
            b, cut, checks, f, out, mode, pressure, full if extra is not None else None
        )
        one_side(b, policy, guard, out, mode)
        for lo, hi in [(0, 2), (2, 5), (5, 10), (10, 30), (30, 60), (60, np.inf)]:
            h = b.left[b.actual]
            out["expiry"].append(
                [
                    *mode,
                    lo,
                    hi if np.isfinite(hi) else "",
                    ((h >= lo) & (h < hi)).sum(),
                    ((f >= 0) & (last >= lo) & (last < hi)).sum(),
                    f.size,
                    len(f),
                ]
            )
        for i, s in enumerate(STYLES):
            ext = (
                [own(b, horizon(k), i) for k in (10, 50)]
                if extra is not None
                else ["", ""]
            )
            out["personalities"].append(
                [
                    *mode,
                    s,
                    b.flags.mean() / 2,
                    own(b, f, i),
                    own(b, f, i, True),
                    *ext,
                    checks[16][:, b.speeds == i].mean(),
                    *style[i],
                ]
            )
            for j, opp in enumerate(STYLES):
                sub = f[:, (b.speeds[0] == i) & (b.speeds[1] == j)]
                out["matchups"].append(
                    [
                        *mode,
                        s,
                        opp,
                        sub.size,
                        *[np.sum((sub >= 0) & (sub % 2 == side)) for side in range(2)],
                    ]
                )
        assert np.isclose(sum(own(b, f, i) for i in range(5)) * 2 / 5, (f >= 0).mean())
        for cost in [COST, 0.5, 1.0]:
            end, _, bank, _ = (
                replay(b, policy, guard, cost)
                if cost != COST
                else (f, None, last, None)
            )
            for i, s in enumerate(STYLES):
                out["latency"].append(
                    [
                        *mode,
                        cost,
                        s,
                        b.flags.mean() / 2,
                        own(b, end, i),
                        own(b, end, i, mask=bank <= cost + 0.05),
                    ]
                )
    pair = paired(b, *original)
    ms = [(replay(b, floor_policy(policy, v))[0] >= 0).mean() for v in (False, True)]
    out["overview"].append(
        [
            *key,
            len(f),
            b.flags.sum(),
            sum(g["ending"] == "timeout" for g in b.records),
            *pair[2:-1],
            broad,
            *ms,
        ]
    )
    for i in range(len(f)):
        ext = (
            [(horizon(k)[i] >= 0).mean() for k in (10, 50)]
            if extra is not None
            else ["", ""]
        )
        out["outcomes"].append(
            [*key, i, int(b.flags[i]), original[0][i], original[1][i], *ext]
        )


def main(sample):
    data = list(load(sample))
    fresh = sample == "fresh"
    assert fresh or sample == "development"
    train = [
        g
        for more in (False, True)
        for g in games("train", more)
        if len(g["clocks"]) >= 32
    ]
    with Path("results/human.csv").open() as stream:
        broad = {
            r["group"]: float(r["flag_pct"]) / 100
            for r in csv.DictReader(stream)
            if r["sample"] == "broad"
        }
    out = defaultdict(list)
    for index, c in enumerate(ORDER):
        rows = [g for g, e in data if g["tc"] == c]
        extra = (
            {i: e for i, e in enumerate(e for g, e in data if g["tc"] == c) if e}
            if fresh
            else None
        )
        b = Pressure(rows, 112358 + index + 10 * int(fresh))
        assert all(len(g["moves"]) == len(g["cs"]) == len(g["clocks"]) for g in rows)
        assert np.all(b.left > 0) and np.sum(b.actual) == b.flags.sum()
        times = [
            b.base + 15 * b.inc - z
            for g in train
            if g["tc"] == c
            for z in g["clocks"][30:32]
        ]
        cut = np.quantile(times, [0.2, 0.4, 0.6, 0.8])
        run(b, extra, cut, broad[c], out, "v2", BASE)
        if c in TC[1:]:
            run(b, extra, cut, broad[c], out, "pressure", CHOSEN[c])
        print(c, len(rows), b.flags.sum(), flush=True)
    dest = OUT if fresh else OUT / "development"
    dest.mkdir(exist_ok=True)
    for k, fields in HEAD.items():
        with (dest / (k + ".csv")).open("w") as f:
            writer = csv.writer(f, lineterminator="\n")
            writer.writerow(fields.split())
            for row in out[k]:
                assert len(row) == len(fields.split())
                assert all(isinstance(v, str) or np.isfinite(v) for v in row)
                writer.writerow(
                    [
                        round(float(v), 7) if isinstance(v, (np.floating, float)) else v
                        for v in row
                    ]
                )


if __name__ == "__main__":
    main(sys.argv[1])
