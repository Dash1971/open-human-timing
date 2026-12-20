"""Evaluate by control, then average controls within pool and weight pools equally."""

import csv
import json
import sys
from itertools import product
from pathlib import Path

import numpy as np

from research.guard_replay import COST
from rhythm import STYLES
from study.fit import CONTROLS, LEVELS, OUT, PHASES, POOLS, fit, games
from study.replay import Batch

MODEL = Path("models/rhythm.json")
METRICS = ["turn_w1", "turn_sd_error", "clock_w1", "low_error", "flag_error"]


def save(name, header, rows):
    with (OUT / f"{name}.csv").open("w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(header.split())
        for row in rows:
            writer.writerow(
                [
                    round(float(x), 7) if isinstance(x, (np.floating, float)) else x
                    for x in row
                ]
            )


def samples(split):
    data = list(games(split))
    for i, tc in enumerate(CONTROLS):
        group = [g for g in data if g["tc"] == tc]
        if group:
            yield Batch(group, 7319 + i + 100 * int(split == "test"))


def w1(x, y):
    a, b = np.bincount(x.astype(int).ravel()), np.bincount(y.astype(int).ravel())
    n = max(len(a), len(b))
    return np.abs(
        np.cumsum(
            np.pad(a, (0, n - len(a))) / x.size - np.pad(b, (0, n - len(b))) / y.size
        )
    ).sum()


def stats(x):
    return [x.mean(), x.std(), *np.quantile(x, [0.1, 0.5, 0.9, 0.99])]


def evaluate(b, t, mode="model", cost=COST, detail=None):
    one, checks, low, flags = b.run(t, mode, cost)
    turns, spread, clocks = [], [], []
    unit = b.duration / 40
    actual = b.before + b.inc - b.after
    pool = POOLS[b.pool]
    prefix = [mode, pool, b.tc]
    for p, phase in enumerate(PHASES):
        mask = (b.phase == p) & b.valid
        if not mask.any():
            continue
        x, y = actual[mask], one[mask]
        turns.append(w1(x, y) / unit)
        spread.append(abs(x.std() - y.std()) / unit)
        if detail is not None:
            for level, name in enumerate([*LEVELS, "All"]):
                use = mask if name == "All" else mask & (b.level == level)
                if use.any():
                    detail["turns"].append(
                        [
                            *prefix,
                            phase,
                            name,
                            use.sum(),
                            *stats(actual[use]),
                            *stats(one[use]),
                        ]
                    )
    for k, paths in checks.items():
        if not paths.size:
            continue
        human = np.array(
            [
                g["clocks"][2 * k - 2 : 2 * k]
                for g in b.records
                if len(g["clocks"]) >= 2 * k
            ]
        )
        assert paths.shape[:2] == human.shape
        gap = abs(
            np.sort(paths.ravel()) - np.repeat(np.sort(human.ravel()), paths.shape[-1])
        ).mean()
        if k <= 26:
            clocks.append(gap / b.duration)
        if detail is not None:
            speeds = [paths[:, b.speeds == i] for i in range(5)]
            detail["clocks"].append(
                [
                    *prefix,
                    k,
                    human.size,
                    *stats(human),
                    *stats(paths),
                    gap,
                    *[a.mean() for a in speeds],
                ]
            )
    metrics = np.array(
        [
            np.mean(turns),
            np.mean(spread),
            np.mean(clocks),
            abs(low.mean() - b.human_low.mean()),
            abs(flags.mean() - b.flags.mean()),
        ]
    )
    assert np.isfinite(metrics).all()
    if detail is not None:
        detail["controls"].append(
            [
                *prefix,
                len(b.records),
                *metrics,
                metrics.mean(),
                b.human_low.mean(),
                low.mean(),
                b.flags.mean(),
                flags.mean(),
            ]
        )
        for g, h, a, q, u in zip(
            b.records,
            b.human_low,
            b.flags,
            low.mean(axis=1),
            flags.mean(axis=1),
            strict=True,
        ):
            detail["risk"].append([*prefix, g["month"], int(h), int(a), q, u])
    return metrics


def aggregate(groups):
    return np.array(
        [np.mean([v for k, v in groups if k == pool], axis=0) for pool in range(3)]
    )


def select():
    t = fit()
    dev = list(samples("dev"))
    options = []
    for early, late, pace, extra in product(
        [0.3, 0.6, 0.9], [0.1, 0.35, 0.6], [0.95, 1.0, 1.05], [1.0, 1.12]
    ):
        t["style"] = [early, late]
        t["pace"] = [pace] * 3
        t["lateNoIncrement"] = extra
        means = aggregate([(b.pool, evaluate(b, t)) for b in dev])
        options.append([early, late, pace, extra, *means.mean(axis=0), means.mean()])
    save(
        "selection",
        "early late pace late_no_increment " + " ".join(METRICS) + " score",
        options,
    )
    winner = min(options, key=lambda x: x[-1])
    print("Best", winner)
    t["style"] = winner[:2]
    t["pace"] = [winner[2]] * 3
    t["lateNoIncrement"] = winner[3]
    MODEL.write_text(json.dumps(t, separators=(",", ":")) + "\n")


def report(split):
    table = json.loads(MODEL.read_text())
    batches = list(samples(split))
    detail = {k: [] for k in ("controls", "turns", "clocks", "risk")}
    rows = []
    for mode, latency in (
        ("earlier", COST),
        ("clock", COST),
        ("model", COST),
        ("reserve", COST),
        ("500ms", 0.5),
        ("1000ms", 1.0),
    ):
        result = aggregate(
            [(b.pool, evaluate(b, table, mode, latency, detail)) for b in batches]
        )
        for label, x in zip(
            (*POOLS, "Equal"), [*result, result.mean(axis=0)], strict=True
        ):
            rows.append([mode, label, *x, x.mean()])
        print(split, mode, np.round(rows[-1][2:], 4))
    header = " ".join(METRICS) + " score"
    save(split + "-summary", "mode pool " + header, rows)
    stat = " ".join(
        f"{source}_{key}"
        for source in ("human", "bot")
        for key in ("mean", "sd", "p10", "p50", "p90", "p99")
    )
    for name, fields in (
        ("controls", "games " + header + " human_low bot_low human_flag bot_flag"),
        ("turns", "phase ambiguity n " + stat),
        ("clocks", "move sides " + stat + " gap " + " ".join(STYLES)),
        ("risk", "month human_low human_flag bot_low bot_flag"),
    ):
        save(split + "-" + name, "mode pool control " + fields, detail[name])


if __name__ == "__main__":
    if sys.argv[1] == "select":
        select()
    else:
        report(sys.argv[1])
