"""Supplementary checks after evaluation. Does the speed mix match other players?"""

import csv
from collections import defaultdict

import numpy as np

from study.fit import CONTROLS, OUT, games
from study.score import save, stats


def check():
    other = defaultdict(list)
    for g in games("test", True):
        if len(g["clocks"]) >= 32:
            other[g["tc"]].extend(g["clocks"][30:32])
    rows = []
    with (OUT / "test-clocks.csv").open() as f:
        for r in csv.DictReader(f):
            x = other[r["control"]]
            if r["move"] != "16" or r["mode"] != "model" or not x:
                continue
            row = [r["pool"], r["control"], len(x), *stats(np.asarray(x))]
            for src in ("human", "bot"):
                row.extend(
                    float(r[src + "_" + k])
                    for k in ("mean", "sd", "p10", "p50", "p90", "p99")
                )
            rows.append(row)
    fields = " ".join(
        src + "_" + k
        for src in ("other", "human", "bot")
        for k in ("mean", "sd", "p10", "p50", "p90", "p99")
    )
    save("speed-check", "pool control additional_sides " + fields, rows)
    # Resample whole games, keeping paired human / model outcomes together.
    rng = np.random.default_rng(90234)
    paired = defaultdict(list)
    with (OUT / "test-risk.csv").open() as f:
        for r in csv.DictReader(f):
            if r["mode"] == "model":
                paired[r["control"]].append(
                    float(r["bot_flag"]) - float(r["human_flag"])
                )
    intervals = []
    for tc in CONTROLS:
        d = np.array(paired[tc])
        assert d.size
        mean = rng.choice(d, (10000, len(d))).mean(axis=1)
        intervals.append([tc, len(d), d.mean(), *np.quantile(mean, [0.025, 0.975])])
    save("flag-check", "control n model_minus_human lo hi", intervals)


if __name__ == "__main__":
    check()
