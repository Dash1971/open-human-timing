"""Do faster openings predict faster middlegames within a time control?"""

import csv
import json
import sys
from pathlib import Path

import numpy as np

from research.sample import TRAIN
from timing import SPEEDS


def segments(games, control):
    for g in games:
        if g["tc"] != control:
            continue
        for side in (0, 1):
            clocks = g["clocks"][side::2]
            if len(clocks) >= 31:
                # Player's own moves 2-16 and 17-31, excluding free first move.
                yield [(clocks[i] - clocks[i + 15]) / 15 + g["inc"] for i in (0, 15)]


def evaluate(root):
    train, test = [
        json.loads((root / (s + ".json")).read_text()) for s in ("train", "test")
    ]
    grouped = [[] for _ in SPEEDS]
    with open("results/human-pace.csv", "w", newline="") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow(
            ["control", "early_group", "players", "early_ratio", "later_ratio"]
        )

        def emit(c, i, values):
            if len(values):
                out.writerow(
                    [
                        c,
                        list(SPEEDS)[i],
                        len(values),
                        *np.round(np.median(values, axis=0), 4),
                    ]
                )

        for c in TRAIN:
            ref = np.array(list(segments(train, c)))
            cuts = np.quantile(ref[:, 0], [0.2, 0.4, 0.6, 0.8])
            hold = np.array(list(segments(test, c)))
            bins = np.searchsorted(cuts, hold[:, 0], side="right")
            for i in range(5):
                values = hold[bins == i] / np.median(ref, axis=0)
                emit(c, i, values)
                grouped[i].extend(values)
        for i, values in enumerate(grouped):
            emit("all", i, values)


if __name__ == "__main__":
    evaluate(Path(sys.argv[1]))
