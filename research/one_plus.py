"""Diagnose opening clock usage in 1+1. Offline probes only."""

import sys
from collections import Counter, defaultdict
from copy import copy
from pathlib import Path

import numpy as np

from research.bullet import lines, same_clock, write
from research.bullet_middle import replay
from research.fit import fit
from research.guard_replay import STYLES
from research.guard_score import observe
from research.pace_check import cutoffs, elapsed
from research.phase import contexts
from research.sample import games
from timing import Lookup, path


class OpeningProbe:
    """Substitute the full-clock distribution for one band. Never credit time."""

    def __init__(self, model, through):
        self.model = model
        self.knots = model.knots
        self.through = through

    def weights(self, **state):
        if (
            (state["base"], state["inc"]) == (60, 1)
            and 2 <= state["ply"] < 2 * self.through
            and 30 <= state["left"] < 65
        ):
            state["left"] = 65
        return self.model.weights(**state)


def training(root, model):
    records = []
    support = defaultdict(list)
    for g in games(root / "09.zst", "09", set()):
        for ply in g["selected"]:
            left = g["clocks"][ply - 2]
            if left <= 0:
                continue
            r = {
                "base": g["base"],
                "inc": g["inc"],
                "left": left,
                "ply": ply,
                "seconds": left + g["inc"] - g["clocks"][ply],
            }
            records.append(r)
            key = list(path("context", **r))[1]
            support[key].append(r)
    table = fit(records, "context")
    assert len(records) == 11518 and table["knots"] == model.knots
    rows = []
    for key in ("p0t2", "p0t3", "p1t2", "p1t3"):
        assert table["rows"][key] == model.rows[key]
        counts = Counter(f"{r['base']}+{r['inc']}" for r in support[key])
        for tc, n in sorted(counts.items()):
            rows.append([key, tc, n])
    write("opening-support", "row control positions", rows)

    # Hold the scale and parent prior fixed. Reroute just this observation
    # within p0, then take only the recomputed p0t2 row from that fit.
    assert [k for k in model.rows if k.startswith("p0t2")] == ["p0t2"]
    longest = max(support["p0t2"], key=lambda r: r["seconds"])
    assert longest["seconds"] == 271 and longest["base"] == 900
    longest["left"] = 0
    diagnostic = copy(model)
    diagnostic.rows = model.rows | {"p0t2": fit(records, "context")["rows"]["p0t2"]}
    return diagnostic


def study(root, split, probes, cuts):
    clocks, pace = defaultdict(list), defaultdict(list)
    for game, line in lines(root, split):
        if game["tc"] != "60+1" or len(game["clocks"]) < 32:
            continue
        labels = contexts(game, line)
        for name, model in probes.items():
            _, _, styles, history, _, _ = replay(
                model, line, labels, split == "validation"
            )
            for side, spent in enumerate(elapsed(game, 15)):
                c = game["clocks"][side::2]
                banks = np.stack(history[side])[:, 0]
                assert len(banks) == len(c) - 1
                surviving = np.logical_and.accumulate(banks > 0, axis=0)
                band = np.searchsorted(cuts, spent, side="right")
                groups = [("all", 2)]
                if band < 2:
                    groups.extend([("pooled", 0), ("pooled", 1), ("same-speed", band)])
                for k in (5, 10, 16, 26):
                    if k <= len(c):
                        left = np.where(surviving[k - 2], banks[k - 2] + 1, 0)
                        for group, style in groups:
                            clocks[group, STYLES[style], k, name].append(
                                (c[k - 1], left[styles[side] == style].mean())
                            )
                for n in range(1, 16):
                    j = 2 * n + side
                    expected = same_clock(model, line, j, labels[j], c[n])[:, 5]
                    window = "2-5" if n < 5 else "6-10" if n < 10 else "11-16"
                    for group, style in groups:
                        pace[group, STYLES[style], window, name].append(
                            (c[n] + 1 - c[n + 1], expected[style])
                        )
    return clocks, pace


def report(root):
    model = Lookup.load("models/enhanced.json")
    probes = {"baseline": model, "omit-271": training(root, model)}
    for end in (5, 10, 16):
        probes[f"full-{end}"] = OpeningProbe(model, end)
    cuts = cutoffs(observe(root, "calibration"), 15)["60+1"]
    print("1+1 opening cutoffs", cuts)
    tables = [[], []]
    for split in ("calibration", "validation"):
        for data, rows in zip(study(root, split, probes, cuts), tables, strict=True):
            for key, values in sorted(data.items()):
                rows.append(
                    [split, *key, len(values), *np.round(np.mean(values, axis=0), 5)]
                )
    for table, measure, count, rows in (
        ("clocks", "move", "sides", tables[0]),
        ("pace", "moves", "turns", tables[1]),
    ):
        write(
            "opening-" + table,
            f"split humans speed {measure} probe {count} human_s bot_s",
            rows,
        )


if __name__ == "__main__":
    report(Path(sys.argv[1]))
