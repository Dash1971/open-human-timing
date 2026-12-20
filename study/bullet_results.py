"""Frozen paired checks, including a human-only stopping-time illustration."""

import csv

import numpy as np

from rhythm import STYLES
from study.bullet_eval import BASE, CHOSEN, COST, DIR, TABLE, candidate, groups, measure
from study.fit import PHASES
from study.score import evaluate, w1


def save(name, header, rows):
    with (DIR / (name + ".csv")).open("w") as out:
        w = csv.writer(out, lineterminator="\n")
        w.writerow(header.split())
        for row in rows:
            w.writerow(
                [
                    round(float(x), 7) if isinstance(x, (np.floating, float)) else x
                    for x in row
                ]
            )


def exposure(b):
    # Fit a toy hazard for the decision number only. On human risk sets
    # it sums to the human number of flags by construction. Stopping at
    # each recorded endpoint and at the first simulated flag changes that.
    n = np.bincount(b.j)
    events = np.bincount(b.j[b.actual], minlength=len(n))
    prob = events / n
    assert np.isclose((prob * n).sum(), b.flags.sum())
    return (1 - np.cumprod(1 - prob)[b.turns - 1]).mean()


def paired(b, a, z):
    # One pair of model rates per game. Never resample individual draws.
    h = b.flags.astype(float)
    draws = np.random.default_rng(67224).integers(len(h), size=(10000, len(h)))

    def means(arr):
        return arr[draws].mean(axis=1)

    H, A, Z = map(means, (h, a, z))
    gain = abs(h.mean() - a.mean()) - abs(h.mean() - z.mean())
    return [
        b.tc,
        len(h),
        h.mean(),
        a.mean(),
        z.mean(),
        gain,
        *np.quantile(abs(H - A) - abs(H - Z), [0.025, 0.975]),
        *np.quantile(Z - H, [0.025, 0.975]),
        exposure(b),
    ]


def whole_seconds(b, config):
    # Original one-turn score and checkpoint convention on these games.
    from copy import copy

    v = copy(b)
    v.human_low = np.array([min(r["clocks"][2:]) - b.inc <= 5 for r in v.records])
    v.targets = lambda *args: candidate(b, config)
    return evaluate(v, TABLE)


def report():
    summary, phases, styles, pressure, risks, ci, legacy, positions, clocks = (
        [],
        [],
        [],
        [],
        [],
        [],
        [],
        [],
        [],
    )
    for split in ["calibration", "fresh"]:
        for b in groups(split):
            rates = []
            for label, config in [("v2", BASE), ("trial", CHOSEN[b.tc])]:
                key = [split, b.tc, label]
                for cost, guard in [
                    (COST, False),
                    (COST, True),
                    (0.5, False),
                    (1.0, False),
                    (0.5, True),
                    (1.0, True),
                ]:
                    s, detail = measure(b, config, guard, cost)
                    summary.append([*key, len(b.records), cost, int(guard), *s])
                    if guard or cost != COST:
                        continue
                    turns, f, low, last, checks, bill, expired = detail
                    rates.append((f >= 0).mean(axis=1))
                    for k, values in checks.items():
                        h = (
                            np.array(
                                [
                                    g["cs"][k * 2 - 2 : k * 2]
                                    for g in b.records
                                    if len(g["cs"]) >= 2 * k
                                ]
                            )
                            / 100
                        )
                        clocks.append(
                            [
                                *key,
                                k,
                                h.size,
                                h.mean(),
                                values.mean(),
                                h.std(),
                                values.std(),
                                w1(np.rint(h * 100), np.rint(values * 100)) / 100,
                            ]
                        )
                    for p, phase in enumerate(PHASES):
                        phases.append([*key, phase, *turns[p]])
                    for i, style in enumerate(STYLES):
                        # Each player appears as both colors against each opponent.
                        own = b.speeds == i
                        flag_rate = sum(
                            ((f >= 0) & (f % 2 == side) & own[side]).sum()
                            for side in (0, 1)
                        ) / (len(f) * own.sum())
                        styles.append(
                            [
                                *key,
                                style,
                                flag_rate,
                                checks[16][:, own].mean(),
                                checks[26][:, own].mean(),
                            ]
                        )
                    for lo, hi in [
                        (0, 1),
                        (1, 2),
                        (2, 3),
                        (3, 5),
                        (5, 8),
                        (8, 300),
                        (0, 5),
                        (0, 8),
                        (0, 300),
                    ]:
                        mask = (b.left[:, 0] >= lo) & (b.left[:, 0] < hi)
                        if not mask.any():
                            continue
                        h = np.maximum(0, b.duration_s[mask & b.played])
                        y = bill[mask[:, None] & ~expired]
                        pressure.append(
                            [
                                *key,
                                lo,
                                hi,
                                mask.sum(),
                                b.actual[mask].sum(),
                                expired[mask].mean(axis=1).sum(),
                                h.mean(),
                                y.mean(),
                                h.std(),
                                y.std(),
                                w1(np.rint(h * 100), np.rint(y * 100)) / 100,
                            ]
                        )
                    for lvl, name in enumerate(["forced", "low", "medium", "high"]):
                        mask = (b.level == lvl) & (b.left[:, 0] < 8) & (b.j >= 30)
                        if not mask.any():
                            continue
                        h = np.maximum(0, b.duration_s[mask & b.played])
                        y = bill[mask[:, None] & ~expired]
                        if h.size and y.size:
                            positions.append(
                                [*key, name, mask.sum(), h.mean(), y.mean()]
                            )
                    for i, r in enumerate(b.records):
                        risks.append(
                            [
                                *key,
                                i,
                                r["month"],
                                int(b.flags[i]),
                                rates[-1][i],
                                low[i].mean(),
                                ((f[i] >= 0) & (last[i] < 5)).mean(),
                            ]
                        )
                    legacy.append([*key, *whole_seconds(b, config)])
            ci.append([split, *paired(b, *rates)])
    key = "split control policy "
    save(
        "summary",
        key
        + "games processing guard human_flag bot_flag human_low bot_low human_under5 expected_under5 expected_total w1 sd_error clock_w1",
        summary,
    )
    save(
        "phases", key + "phase w1 sd_error human_mean bot_mean human_sd bot_sd", phases
    )
    save("styles", key + "style side_flag_rate mean_at16 mean_at26", styles)
    save(
        "pressure",
        key
        + "from_s below_s decisions human_flags expected_flags human_mean bot_mean human_sd bot_sd w1",
        pressure,
    )
    save("by-uncertainty", key + "uncertainty decisions human_mean bot_mean", positions)
    save("games", key + "row month human_flag bot_flag bot_low bot_flag_below5", risks)
    save(
        "paired",
        "split control n human v2 trial gain gain_lo gain_hi gap_lo gap_hi human_hazard_replay",
        ci,
    )
    save(
        "whole-seconds", key + "turn_w1 sd_error clock_w1 low_error flag_error", legacy
    )
    save(
        "checkpoints", key + "move sides human_mean bot_mean human_sd bot_sd w1", clocks
    )


def cases():
    import json
    from itertools import product

    from rhythm import bullet_trial

    rows = []
    for (base, inc), left, ply, legal, t in product(
        [(60, 0), (60, 1), (120, 1), (180, 1), (60, 2)],
        [0, 1, 2, 3, 4, 5, 5.99, 6, 7, 8, 9],
        [31, 32],
        [1, 24],
        [0.05, 0.40, 1.2],
    ):
        args = {
            "seconds": t,
            "base": base,
            "inc": inc,
            "left": left,
            "ply": ply,
            "legal": legal,
        }
        rows.append([args, bullet_trial(**args)])
    (DIR / "cases.json").write_text(json.dumps(rows, separators=(",", ":")) + "\n")


if __name__ == "__main__":
    report()
    cases()
