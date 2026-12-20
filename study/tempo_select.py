"""Finite development comparison. Keep common rules across neighboring controls."""

import csv
import json
from collections import defaultdict

import numpy as np

from study.tempo_fit import MODEL, ROOT, batches, make_table
from study.tempo_score import FIELDS, compare, cutoffs


def group(b):
    if b.pool == 0:
        return "one-minute" if b.base == 60 else "two-minute"
    return ("blitz" if b.pool == 1 else "rapid") + (
        "-increment" if b.inc else "-sudden"
    )


# persistent style, temporary block, scale, pressure and later pace
HABITS = [
    (0.40, 0.15, 0.50, 0.38, 0.58),
    (0.33, 0.09, 0.54, 0.42, 0.60),
    (0.47, 0.19, 0.45, 0.37, 0.55),
    (0.38, 0.12, 0.51, 0.48, 0.68),
    (0.32, 0.06, 0.57, 0.51, 0.69),
]
BUDGETS = [
    (1.0, 1.0, 1.0),
    (0.97, 1.0, 1.0),
    (0.94, 0.84, 1.0),
    (1.0, 1.1, 1.04),
    (1.0, 1.20, 1.08),
    (1.0, 1.35, 1.12),
    (1.0, 1.25, 1.16),
    (1.0, 1.45, 1.05),
    (1.04, 1, 1.02),
    (1.0, 1.23, 1.23),
    (1.0, 1.13, 1.01),
    (0.98, 0.80, 1.04),
]


def select():
    t = make_table()
    cuts = cutoffs()
    with open("results/human.csv") as src:
        reference = {
            r["group"]: (float(r["flag_pct"]) / 100, min(1.0, int(r["games"]) / 180))
            for r in csv.DictReader(src)
            if r["sample"] == "broad"
        }
    scores = defaultdict(lambda: defaultdict(list))
    mapping = {}
    with (ROOT / "selection.csv").open("w") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(
            [
                "control",
                "group",
                "pattern",
                "budget",
                "criterion",
                "score",
                *FIELDS,
                "flags_sim",
                "low_sim",
                "open_corr",
                "mid_corr",
                "end_corr",
            ]
        )
        for b in batches("fresh"):
            b.cut = cuts[b.tc]
            g = group(b)
            mapping[b.tc] = g
            for i, h in enumerate(HABITS):
                for j, c in enumerate(BUDGETS):
                    v = compare(t, h + c, b)
                    # A second flag reference reduces dependence on small control samples.
                    probability, weight = reference[b.tc]
                    # Give move distribution and variance three shares each.
                    objective = (
                        7 * v[0] + 2 * (v[1] + v[2]) + weight * abs(probability - v[8])
                    ) / (11 + weight)
                    scores[g][i, j].append(objective)
                    w.writerow([b.tc, g, i, j, round(objective, 7), *np.round(v, 7)])
            print(b.tc, flush=True)
    best = {}
    for g, d in scores.items():
        i, j = min(d, key=lambda k: np.mean(d[k]))
        best[g] = HABITS[i] + BUDGETS[j]
        print(g, i, j, best[g], np.mean(d[i, j]))
    t["rules"] = {tc: best[g] for tc, g in mapping.items()}
    MODEL.write_text(json.dumps(t, separators=(",", ":")) + "\n")


if __name__ == "__main__":
    select()
