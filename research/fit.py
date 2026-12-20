"""Fit smoothed histograms of human clock differences. No Ponder labels."""

import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

from timing import RATIOS, VARIANTS, path, scale


def quantize(p):
    # Largest remainder keeps each row at exactly 65,535 tickets.
    z = p * 65535
    w = np.floor(z).astype(int)
    w[np.argsort(w - z, kind="stable")[: 65535 - w.sum()]] += 1
    return w.tolist()


def fit(records, variant):
    if variant not in VARIANTS:
        raise ValueError(variant)
    by_clock = defaultdict(list)
    for r in records:
        by_clock[r["base"] + 40 * r["inc"]].append(r["seconds"])
    knots = [[k, round(float(np.mean(by_clock[k])), 6)] for k in sorted(by_clock)]
    counts = defaultdict(lambda: np.zeros(len(RATIOS)))
    parents = {}
    for r in records:
        ratio = r["seconds"] / scale(knots, r["base"], r["inc"])
        idx = (
            min(range(len(RATIOS)), key=lambda i: abs(RATIOS[i] - ratio))
            if ratio
            else 0
        )
        prev = ""
        counts[prev][idx] += 1
        for key in path(variant, **r):
            parents[key] = prev
            counts[key][idx] += 1
            prev = key
    smoothed = {"": counts[""] / len(records)}
    rows = {"": quantize(smoothed[""])}
    # Process in insertion order. Every parent was seen before the child.
    for key, parent in parents.items():
        n = counts[key].sum()
        prior = smoothed[parent]
        weight = 32 if "t" in key or "r" in key else 12
        smoothed[key] = (counts[key] + weight * prior) / (n + weight)
        if n >= 8:
            rows[key] = quantize(smoothed[key])
    return {"version": 1, "variant": variant, "knots": knots, "rows": rows}


def read(file):
    return [json.loads(line) for line in Path(file).read_text().splitlines()]


def save(table):
    file = Path("models") / (table["variant"] + ".json")
    file.write_text(json.dumps(table, sort_keys=True, separators=(",", ":")) + "\n")


if __name__ == "__main__":
    for variant in VARIANTS:
        save(fit(read(sys.argv[1]), variant))
