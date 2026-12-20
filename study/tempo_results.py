"""Human measurements, held-out paired comparisons and sensitivity estimates."""

import csv
import json
import sys
from collections import defaultdict

import numpy as np

from rhythm import STYLES
from study.bullet_eval import CHOSEN, COST, candidate, replay
from study.bullet_results import paired
from study.fit import LEVELS, PHASES, POOLS
from study.reserve_eval import own, phase_error
from study.tempo_fit import MODEL, ROOT, batches, sampler
from study.tempo_score import FIELDS, cutoffs, score


def save(path, header, rows):
    with path.open("w") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(header.split())
        for row in rows:
            assert len(row) == len(header.split()), (path, row)
            assert all(isinstance(v, str) or np.isfinite(v) for v in row)
            w.writerow(
                [
                    round(float(v), 7) if isinstance(v, (float, np.floating)) else v
                    for v in row
                ]
            )


def stats(y):
    return [y.mean(), y.std(), *np.quantile(y, [0.1, 0.5, 0.9, 0.99])]


def summary(lst):
    pools = [np.mean([v for i, v in lst if i == p], axis=0) for p in range(3)]
    return [*pools, np.mean(pools, axis=0)]


def human():
    # All descriptive records are kept separate from model selection.
    rows, phases, choices = [], [], []
    for label in ["development", "fresh", "test"]:
        for b in batches(label):
            y = np.maximum(b.duration_s, 0)
            prefix = [label, POOLS[b.pool], b.tc]
            rows.append(
                [
                    *prefix,
                    len(b.flags),
                    b.played.sum(),
                    b.flags.sum(),
                    sum(x["ending"] == "timeout" for x in b.records),
                    b.human_low.sum(),
                ]
            )
            for i, phase in enumerate(PHASES):
                ok = (b.phase == i) & b.played
                phases.append([*prefix, phase, ok.sum(), *stats(y[ok])])
                for k, level in enumerate(LEVELS):
                    use = ok & (b.level == k)
                    if use.any():
                        choices.append(
                            [*prefix, phase, level, use.sum(), *stats(y[use])]
                        )
    save(
        ROOT / "human.csv",
        "sample pool control games moves flags disconnects low",
        rows,
    )
    save(
        ROOT / "human-phase.csv",
        "sample pool control phase n mean sd p10 p50 p90 p99",
        phases,
    )
    save(
        ROOT / "human-choice.csv",
        "sample pool control phase choice n mean sd p10 p50 p90 p99",
        choices,
    )


def validate(sample):
    table = json.loads(MODEL.read_text())
    cuts = cutoffs()
    out = defaultdict(list)
    all_scores = defaultdict(list)
    for b in batches(sample, 4):
        b.cut = cuts[b.tc]
        game_rates = {}
        y = np.maximum(0, b.duration_s)
        print(b.tc, len(b.flags), flush=True)
        policies = {
            "protected": (b.raw, True),
            "v2": (b.raw, False),
            "pressure": (
                candidate(b, CHOSEN[b.tc]) if b.tc in ("60+1", "120+1") else b.raw,
                False,
            ),
            "v3": (sampler(b, table, table["rules"][b.tc]), False),
        }
        for label, (fn, guard) in policies.items():
            errors, r = score(b, fn, guard)
            all_scores[label].append((b.pool, errors))
            f = r["f"]
            rate = (f >= 0).mean(axis=1)
            game_rates[label] = rate
            key = [b.tc, label]
            out["scores"].append(
                [
                    *key,
                    POOLS[b.pool],
                    len(f),
                    *errors,
                    errors.mean(),
                    b.flags.mean(),
                    rate.mean(),
                    b.human_low.mean(),
                    r["low"].mean(),
                    r["clock"],
                ]
            )
            for i, p in enumerate(PHASES):
                ok = b.phase == i
                h = y[ok & b.played]
                z = r["live"][ok]
                z = z[z >= 0]
                turn = r["move"][ok[:, None] & ~r["expired"]]
                out["phases"].append(
                    [
                        *key,
                        p,
                        len(h),
                        *stats(h),
                        *stats(turn),
                        *stats(z),
                        *r["lag"][i],
                        *phase_error(h, z),
                    ]
                )
                for j, name in enumerate(LEVELS):
                    use = ok & (b.level == j)
                    use_h = use & b.played
                    use_z = use[:, None] & ~r["expired"]
                    if use_h.any() and use_z.any():
                        out["choices"].append(
                            [
                                *key,
                                p,
                                name,
                                use_h.sum(),
                                *stats(y[use_h]),
                                *stats(r["move"][use_z]),
                            ]
                        )
            for i, s in enumerate(STYLES):
                out["styles"].append(
                    [
                        *key,
                        s,
                        b.flags.mean() / 2,
                        own(b, f, i),
                        own(b, f, i, True),
                        *[r["check"][k][:, b.speeds == i].mean() for k in [10, 16, 26]],
                    ]
                )
                a, h, z, w = r["speeds"][i]
                out["pace"].append(
                    [*key, s, a, h, z, w, h / a if a else "", w / z if z else ""]
                )
                for j, t in enumerate(STYLES):
                    x = f[:, (b.speeds[0] == i) & (b.speeds[1] == j)]
                    out["pairs"].append(
                        [
                            *key,
                            s,
                            t,
                            x.size,
                            ((x >= 0) & (x % 2 == 0)).sum(),
                            ((x >= 0) & (x % 2 == 1)).sum(),
                        ]
                    )
            if label in ("v2", "v3"):
                for cost in [0.0, COST, 0.5, 1.0]:
                    end = f if cost == COST else replay(b, fn, False, cost)[0]
                    out["latency"].append(
                        [
                            *key,
                            cost,
                            (end >= 0).mean(),
                            *[own(b, end, i) for i in range(5)],
                        ]
                    )
                for j, (lo, hi) in enumerate(
                    [(0, 2), (2, 5), (5, 10), (10, 30), (30, np.inf)]
                ):
                    h = b.left.ravel()
                    inside = (h >= lo) & (h < hi)
                    banks = r["bank"]
                    out["pressure"].append(
                        [
                            *key,
                            lo,
                            inside.sum(),
                            b.actual[inside].sum(),
                            r["expired"][inside].sum() / f.shape[1],
                            ((f >= 0) & (banks >= lo) & (banks < hi)).sum()
                            / f.shape[1],
                        ]
                    )
        for old in ["protected", "v2", "pressure"]:
            out["paired"].append(
                [old, *paired(b, game_rates[old], game_rates["v3"])[:-1]]
            )
        for i, h in enumerate(b.flags):
            out["games"].append([b.tc, i, int(h), *[v[i] for v in game_rates.values()]])
    for name, lst in all_scores.items():
        for namepool, row in zip((*POOLS, "Equal"), summary(lst), strict=True):
            out["summary"].append([name, namepool, *row, row.mean()])
    fields = " ".join(FIELDS)
    stats_head = " ".join(
        f"{k}_{x}"
        for k in ("human", "sample")
        for x in ("mean", "sd", "p10", "p50", "p90", "p99")
    )
    headers = {
        "scores": f"control model pool games {fields} score human simulated human_low simulated_low clock_s",
        "summary": f"model pool {fields} score",
        "games": "control record human protected v2 pressure v3",
        "phases": "control model phase moves "
        + stats_head
        + " live_mean live_sd live_p10 live_p50 live_p90 live_p99 human_r model_r path_w1 path_spread",
        "choices": "control model phase choice moves " + stats_head,
        "styles": "control model style human_side own opponent clock10 clock16 clock26",
        "pairs": "control model white black games white_flags black_flags",
        "pace": "control model speed human_sides human_flags simulated_sides simulated_flags human simulated",
        "latency": "control model processing flags " + " ".join(STYLES),
        "pressure": "control model lower_seconds decisions human_flags predicted_at_human_bank simulated_flags",
        "paired": "reference control games human old new gain lo hi residual_lo residual_hi",
    }
    dest = ROOT / ("validation" if sample == "test" else "tuning")
    dest.mkdir(exist_ok=True)
    for k, head in headers.items():
        save(dest / (k + ".csv"), head, out[k])


if __name__ == "__main__":
    if sys.argv[1] == "human":
        human()
    else:
        validate(sys.argv[1])
