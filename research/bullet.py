"""Trace the frozen fast_only policy on November Bullet games, offline."""

import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

from research.guard_replay import COST, STYLES, charge, simulate
from research.guard_score import observe
from research.long_thinks import BANDS, VARIANTS, targets
from research.pace_check import cutoffs, elapsed
from research.phase import clock_policy, contexts
from research.pressure import pressure_target
from research.replay import SUBMIT, tier
from timing import RATIOS, SPEEDS, Lookup, scale

FAST = VARIANTS.index("fast_only")
CONTROLS = ("60+0", "60+1", "120+1")


def sample(root, split="validation"):
    return [
        (i, g)
        for i, g in enumerate(observe(root, split))
        if tier(g["base"], g["inc"])[0] == "bullet"
    ]


def lines(root, split="validation"):
    stem = "bullet" if split == "validation" else "bullet-calibration"
    with (root / (stem + "-replay.jsonl")).open() as f:
        for i, ((original, game), row) in enumerate(
            zip(sample(root, split), f, strict=True)
        ):
            line = json.loads(row)
            assert i == line["id"] and all(
                line[k] == game[k] for k in ("ratings", "base", "inc")
            )
            # Preserve the original random stream even on a Bullet-only extraction.
            line.update(id=original, flag=game["flag"])
            if game["extra_turn"] and not game["flag"]:
                line["turns"].pop()
            yield game, line


def bill(clock, target, policy):
    r = policy.budget
    assert not r.capped
    return charge(clock, target, np.inf, r.fraction, r.reserve, COST, r.excess)


def trace(model, line, labels):
    """The simulator advances clocks even after the other player flags.
    Keep these for a separate fixed-line diagnostic, stopping at one's own flag.
    """
    base, inc = line["base"], line["inc"]
    policy = clock_policy(line)
    typical = scale(model.knots, base, inc)
    banks, styles, completed = [], {}, []

    def adjust(j, clock, raw, target):
        chosen = targets(labels[j], clock - inc, base, raw, target, typical)
        final = pressure_target(
            clock, raw, chosen, base, inc, policy.start, policy.floor
        )
        banks.append(clock[FAST] - bill(clock[FAST], final[FAST], policy))
        return final

    def record(j, clock, spent, live, speed):
        styles[j % 2] = speed
        completed.append(live[FAST].copy())

    summary, flags = simulate(
        model,
        line,
        [735, 1, line["id"]],
        [policy.budget] * len(VARIANTS),
        adjust=adjust,
        record=record,
        return_flags=True,
    )
    return np.stack(banks), np.stack(completed), styles, flags[:, FAST], summary[FAST]


def histogram(model, line, j, left):
    base, inc = line["base"], line["inc"]
    h, legal = line["turns"][j]
    typical = scale(model.knots, base, inc)
    weights = (
        np.array(
            model.weights(
                base=base,
                inc=inc,
                left=left,
                ply=j + 2,
                entropy=h,
                legal=legal,
                rating=line["ratings"][j % 2],
            )
        )
        / 65535
    )
    draws = np.array(RATIOS) * typical
    draws[0] = 0.15
    return draws, weights


def same_clock(model, line, j, label, left):
    """All histogram outcomes at the actual human pre-move clock, with no new draw."""
    base, inc = line["base"], line["inc"]
    typical = scale(model.knots, base, inc)
    policy = clock_policy(line)
    draws, weights = histogram(model, line, j, left)
    raw = np.broadcast_to(draws, (len(VARIANTS), 3, len(draws)))
    styled = raw * np.array(list(SPEEDS.values())[:3])[None, :, None]
    chosen = targets(label, left - inc, base, raw, styled, typical)[FAST]
    final = pressure_target(left, draws, chosen, base, inc, policy.start, policy.floor)
    due = bill(left, final, policy)
    # End at expiry on an overrun. Include the effect of processing and submission.
    actual = np.minimum(left, due)
    return np.column_stack(
        [
            a @ weights
            for a in (
                raw[FAST],
                raw[FAST] - styled[FAST],
                chosen - styled[FAST],
                chosen - final,
                np.maximum(final, COST) + SUBMIT - due,
                actual,
                (actual >= 3 * typical).astype(float),
            )
        ]
    )


def stages(j):
    move = j // 2 + 2
    return (
        "02-06"
        if move <= 6
        else "07-16"
        if move <= 16
        else "17-26"
        if move <= 26
        else "27-36"
        if move <= 36
        else "37-46"
        if move <= 46
        else "47+"
    )


def write(name, header, rows):
    with open(f"results/bullet-{name}.csv", "w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(header.split())
        writer.writerows(rows)


def report(root):
    model = Lookup.load("models/enhanced.json")
    cuts = cutoffs(observe(root, "calibration"), 15)
    outcomes = defaultdict(lambda: np.zeros(7, int))
    clocks = defaultdict(list)
    usage = defaultdict(list)
    middle = defaultdict(dict)
    checks = []
    for game, line in lines(root):
        labels = contexts(game, line)
        banks, live, styles, flags, summary = trace(model, line, labels)
        checks.append(summary)
        base, inc, tc = game["base"], game["inc"], game["tc"]
        assert tc in CONTROLS
        cutoff = cuts[tc]
        assert len(live) == len(game["clocks"]) - 2
        for side in (0, 1):
            after = banks[side::2]
            fixed = np.logical_and.accumulate(after > 0, axis=0)
            own_flag = ~fixed[-1]
            assert np.all(~flags[side] | own_flag)
            c = np.array(game["clocks"][side::2])
            actual = after[: len(c) - 1]
            reached = live[side::2]
            pressure = ((actual < base * 0.10) & reached).any(axis=0)
            low = ((actual <= 5) & reached).any(axis=0)
            own_pressure = ((actual < base * 0.10) & fixed[: len(actual)]).any(axis=0)
            own_low = ((actual <= 5) & fixed[: len(actual)]).any(axis=0)
            lost = game["flag"] and len(game["clocks"]) % 2 == side
            measured = len(game["clocks"]) >= 32
            fast_human = measured and elapsed(game, 15)[side] < cutoff[1]
            masks = {STYLES[k]: styles[side] == k for k in range(3)}
            if fast_human:
                masks.update({"paired-" + name: mask for name, mask in masks.items()})
            if measured:
                observed = base + 15 * inc - np.rint(after[14] + inc)
                masks["observed-fast"] = live[29] & (observed < cutoff[1])
            for style, mask in masks.items():
                outcomes[tc, style] += [
                    mask.sum(),
                    pressure[mask].sum(),
                    low[mask].sum(),
                    flags[side, mask].sum(),
                    own_flag[mask].sum(),
                    own_pressure[mask].sum(),
                    own_low[mask].sum(),
                ]
            if not fast_human:
                continue
            outcomes[tc, "human-fast"] += [
                1,
                ((c[1:] - inc) < base * 0.1).any(),
                ((c[1:] - inc) <= 5).any(),
                lost,
                lost,
                ((c[1:] - inc) < base * 0.1).any(),
                ((c[1:] - inc) <= 5).any(),
            ]
            # Pair each human side with all three fixed bot speeds on its own line.
            for k in [5, 15, 25, 35, 45, 55, -1]:
                if k == -1 and not lost or k >= len(c):
                    continue
                idx = len(c) - 1 if k == -1 else k
                remaining = np.where(fixed[idx - 1], after[idx - 1] + inc, 0)
                clocks[tc, "before-flag" if k == -1 else str(k + 1)].append(
                    [c[idx], *[remaining[styles[side] == i].mean() for i in range(3)]]
                )
            for n, left in enumerate(c[:-1]):
                if left <= 0:
                    continue  # a zero in a rounded PGN has no usable pre-move clock
                j = 2 * n + side
                duration = left + inc - c[n + 1]
                values = same_clock(model, line, j, labels[j], left)
                row = np.column_stack([np.full(3, duration), values])
                usage[tc, "stage", stages(j)].append(row)
                if 30 <= j < 70:
                    # Resample whole games. Both colors and all their turns stay together.
                    total = middle[tc].setdefault(line["id"], np.zeros(5))
                    total += [1, duration, *values[:, 5]]
                if j >= 30 and left - inc >= base * 0.1:
                    usage[tc, "uncertainty", BANDS[(labels[j] - 1) % 3]].append(row)
                if left - inc < base * 0.1:
                    usage[tc, "pressure", "below10"].append(row)
    # Match the published November game and own-flag results after subsetting.
    with open("results/long-flags.csv") as f:
        prior = [
            float(r["flag_pct"])
            for r in csv.DictReader(f)
            if r["pool"] == "bullet" and r["strategy"] == "fast_only"
        ]
    np.testing.assert_allclose(
        100 * np.mean(checks, axis=0)[:, 3], prior, atol=0.000051, rtol=0
    )
    paired = []
    rng = np.random.default_rng(735)
    for tc, games in sorted(middle.items()):
        sample = np.stack(list(games.values()))
        n, h, *means = sample.sum(axis=0)
        draws = sample[rng.integers(len(sample), size=(2000, len(sample)))].sum(axis=1)
        for k, bot in enumerate(means):
            gap = (draws[:, 1] - draws[:, k + 2]) / draws[:, 0]
            paired.append(
                [
                    tc,
                    STYLES[k],
                    len(sample),
                    int(n),
                    *np.round(
                        [
                            h / n,
                            bot / n,
                            (h - bot) / n,
                            *np.quantile(gap, [0.025, 0.975]),
                        ],
                        4,
                    ),
                ]
            )
    write(
        "middle",
        "clock speed games turns human_s charged_s gap_s lower95 upper95",
        paired,
    )
    write(
        "outcomes",
        "clock cohort sides reached_pressure reached_5s flags fixed_line_flags fixed_line_pressure fixed_line_5s",
        ([tc, name, *counts] for (tc, name), counts in sorted(outcomes.items())),
    )
    write(
        "clocks",
        "clock after_move human_sides human_s very_fast_s fast_s normal_s",
        (
            [tc, k, len(rows), *np.round(np.mean(rows, axis=0), 4)]
            for (tc, k), rows in sorted(clocks.items())
        ),
    )
    write(
        "usage",
        "clock view segment speed turns human_s raw_s style_cut_s restored_s pressure_cut_s budget_cut_s charged_s long_fraction",
        (
            [tc, view, segment, style, len(rows), *np.round(values, 6)]
            for (tc, view, segment), rows in sorted(usage.items())
            for style, values in zip(STYLES[:3], np.mean(rows, axis=0), strict=True)
        ),
    )


if __name__ == "__main__":
    root = Path(sys.argv[1])
    if sys.argv[2:] == ["--prepare"]:
        (root / "bullet.json").write_text(json.dumps([g for _, g in sample(root)]))
    else:
        report(root)
