"""Paired evaluation. All series share the observed human clock path."""

import csv
import json
import sys
from pathlib import Path

import numpy as np

from research.fit import read
from research.sample import EXTRA, TRAIN
from timing import RATIOS, VARIANTS, Lookup, scale

METHODS = ("current", *VARIANTS, "ponder")


def distribution_score(x, w, y):
    """Exact CRPS for a weighted discrete distribution, including ties."""
    idx = np.argsort(x)
    x, w = x[idx], w[idx]
    w = w / w.sum()
    return np.dot(w, np.abs(x - y) - x * (2 * w.cumsum() - 1 - w))


def scores(row, x, w, styles, elapsed):
    y = row["seconds"]
    mean = x @ w
    # The v4 draws already include the five styles. Score other forecasts
    # after mixing over the same population, not just one sampled delay.
    z = (styles[:, 0, None] * x).ravel()
    mass = (styles[:, 1, None] * w).ravel()
    tier = row["base"] + 40 * row["inc"]
    cap = 3 if tier < 180 else 4.5 if tier < 480 else 9
    limit = min(cap, (row["left"] - elapsed) * 0.05 - 0.25)
    z = elapsed + np.clip(np.minimum(z, cap) - elapsed, 0, max(0, limit))
    return [
        distribution_score(z, mass, y),
        z @ mass,
        abs(z @ mass - y),
        distribution_score(x, w, y),
        mean,
        abs(mean - y),
        (z >= 8) @ mass,
    ]


def forecast(model, row):
    seconds = np.asarray(RATIOS) * scale(model.knots, row["base"], row["inc"])
    seconds[0] = 0.15
    return seconds, np.array(model.weights(**row)) / 65535


def compare(rows, baseline, ponder):
    lookup = {v: Lookup.load("models/" + v + ".json") for v in VARIANTS}
    neutral = np.array([[1.0, 1.0]])
    styles = np.array(baseline["styles"])
    current = np.array(baseline["samples"])
    centers = np.array(ponder[0])
    assert len(rows) == len(ponder) - 1
    result = []
    for row, (game, ply, probs) in zip(rows, ponder[1:]):
        assert (game, ply) == (row["game"], row["ply"])
        tier = row["base"] + 40 * row["inc"]
        v4 = current[0 if tier < 180 else 1 if tier < 480 else 2]
        predictions = [
            scores(row, v4, np.full(len(v4), 1 / len(v4)), neutral, 0.095067)
        ]
        for m in lookup.values():
            predictions.append(scores(row, *forecast(m, row), styles, 0.095067))
        p = np.array(probs)
        predictions.append(scores(row, centers, p / p.sum(), styles, 0.135472))
        result.append(predictions)
    return np.array(result)


def intervals(rows, delta):
    """Paired whole-game bootstrap. Keep the number of games per control fixed."""
    rng = np.random.default_rng(330)
    gid = np.array([r["game"] for r in rows])
    counts = np.bincount(gid)
    sums = np.stack([np.bincount(gid, weights=x) for x in delta.T], axis=1)
    samples = np.zeros((3000, delta.shape[1]))
    size = np.zeros(3000)
    for c in sorted({r["tc"] for r in rows}):
        ids = np.unique([r["game"] for r in rows if r["tc"] == c])
        draw = rng.choice(ids, (3000, len(ids)))
        samples += sums[draw].sum(axis=1)
        size += counts[draw].sum(axis=1)
    return np.percentile(samples / size[:, None], [2.5, 97.5], axis=0)


def summarize(rows, results):
    sub = {
        "all": lambda r: True,
        "seen": lambda r: r["tc"] in TRAIN,
        "unseen": lambda r: r["tc"] in EXTRA,
        "bullet": lambda r: r["base"] + 40 * r["inc"] < 180,
        "blitz": lambda r: 180 <= r["base"] + 40 * r["inc"] < 480,
        "rapid": lambda r: r["base"] + 40 * r["inc"] >= 480,
        "forced": lambda r: r["legal"] == 1,
        "low_clock": lambda r: r["left"] < 5,
        "opening": lambda r: r["ply"] < 20,
        "middle": lambda r: 20 <= r["ply"] < 60,
        "late": lambda r: r["ply"] >= 60,
        "under1400": lambda r: r["rating"] < 1400,
        "1400-1799": lambda r: 1400 <= r["rating"] < 1800,
        "1800+": lambda r: r["rating"] >= 1800,
    }
    sub.update({tc: lambda r, c=tc: r["tc"] == c for tc in TRAIN + EXTRA})
    with open("results/comparison.csv", "w", newline="") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow(
            [
                "group",
                "games",
                "moves",
                "human_mean",
                "human_8s_share",
                "method",
                "crps",
                "mean",
                "mae",
                "raw_crps",
                "raw_mean",
                "raw_mae",
                "share_8s",
                "gain_pct",
                "saved_low",
                "saved_high",
            ]
        )
        for group, keep in sub.items():
            mask = np.array([keep(r) for r in rows])
            rr = [r for r in rows if keep(r)]
            games = len({r["game"] for r in rr})
            y = np.array([r["seconds"] for r in rr])
            res = results[mask]
            means = res.mean(axis=0)
            ci = intervals(rr, res[:, 0:1, 0] - res[:, :, 0])
            for j, m in enumerate(METHODS):
                vals = [*means[j], 100 * (1 - means[j, 0] / means[0, 0]), *ci[:, j]]
                out.writerow(
                    [
                        group,
                        games,
                        len(y),
                        round(y.mean(), 5),
                        round((y >= 8).mean(), 5),
                        m,
                        *[round(float(v), 6) for v in vals],
                    ]
                )
    # Paired differences specifically isolating model features.
    with open("results/paired.csv", "w", newline="") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow(["reference", "candidate", "score_saved", "low", "high"])
        for a, b in [
            ("clock", "enhanced"),
            ("context", "enhanced"),
            ("top", "entropy"),
            ("entropy", "enhanced"),
            ("enhanced", "ponder"),
        ]:
            diff = results[:, METHODS.index(a), 0] - results[:, METHODS.index(b), 0]
            out.writerow(
                [
                    a,
                    b,
                    *np.round([diff.mean(), *intervals(rows, diff[:, None])[:, 0]], 6),
                ]
            )


if __name__ == "__main__":
    root = Path(sys.argv[1])
    rows = read(root / "test.jsonl")
    res = compare(
        rows,
        json.loads((root / "baseline.json").read_text()),
        read(root / "ponder.jsonl"),
    )
    assert np.isfinite(res).all() and res[:, :, 0].min() >= -1e-8
    summarize(rows, res)
