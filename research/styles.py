"""Isolate timing style and repeated-position history effects on the same decisions."""

import csv
import json
import sys
from pathlib import Path

import numpy as np

from research.fit import read
from research.sample import EXTRA, TRAIN
from research.score import forecast, scores
from timing import SPEEDS, Lookup, wait_seconds


def evaluate(root):
    normal = read(root / "test.jsonl")
    repeated = read(root / "repeated.jsonl")
    baseline = json.loads((root / "baseline.json").read_text())
    assert list(SPEEDS.values()) == [s[0] for s in baseline["styles"]]
    mix = np.array(baseline["styles"])
    model = Lookup.load("models/enhanced.json")
    rows = []
    elapsed = 0.095067
    for a, b in zip(normal, repeated, strict=True):
        assert (a["game"], a["ply"]) == (b["game"], b["ply"])
        x, p = forecast(model, a)
        times = []
        delays = []
        for style in SPEEDS.values():
            t = [
                elapsed
                + wait_seconds(
                    s,
                    base=a["base"],
                    inc=a["inc"],
                    left=a["left"],
                    elapsed=elapsed,
                    style=style,
                )
                for s in x
            ]
            times.append(p @ t)
            delays.append(np.array(t))
        assert min(np.diff(times)) > -1e-8
        full = scores(a, x, p, mix, elapsed)[0]
        repeat = scores(b, *forecast(model, b), mix, elapsed)[0]
        rows.append(
            [
                *times,
                full,
                repeat,
                p @ (delays[-1] == delays[0]),
                p @ (delays[-1] == delays[-2]),
            ]
        )
    rows = np.array(rows)
    with open("results/styles.csv", "w", newline="") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow(
            [
                "control",
                "moves",
                *SPEEDS,
                "history_crps",
                "repeated_crps",
                "all_tied",
                "slowest_two_tied",
            ]
        )
        for c in (*TRAIN, *EXTRA, "all"):
            sub = rows[[c == "all" or r["tc"] == c for r in normal]]
            out.writerow([c, len(sub), *np.round(sub.mean(axis=0), 5)])


if __name__ == "__main__":
    evaluate(Path(sys.argv[1]))
