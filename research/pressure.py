"""Offline clock experiment. Keep styles at full time, compress them in a scramble."""

import csv
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from research.guard_replay import COST, REPEATS, STYLES, Rule, load_lines, simulate
from research.guard_score import (
    POOLS,
    early_cuts,
    formatted,
    groups,
    human_sides,
    human_stats,
    interval,
    metrics,
    observe,
    scores,
)
from research.replay import tier
from timing import Lookup


@dataclass(frozen=True)
class Policy:
    budget: Rule
    start: float = 0.0
    floor: float = 0.0

    @property
    def name(self):
        return f"{self.budget.name}/{round(100 * self.start)}/{round(100 * self.floor)}"


# Include both sets of previously published choices and two more generous
# alternatives. No hard cap or change to the 100 ms nominal reserve.
RAPID = Rule(False, 0.10, 0.10, 0.25)
USUAL = Rule(False, 0.20, 0.10, 0.50)
BULLET = Rule(False, 0.75, 0.10, 0.10)
BUDGETS = (
    RAPID,
    USUAL,
    BULLET,
    Rule(False, 0.50, 0.10, 0.50),
    Rule(False, 0.75, 0.10, 0.50),
)
GRID = tuple(Policy(b) for b in BUDGETS) + tuple(
    Policy(b, start, floor)
    for b in BUDGETS
    for start in (0.10, 0.30, 0.60)
    for floor in (0.25, 0.40)
)


def pressure_target(clock, raw, target, base, inc, start, floor):
    """Interpolate only the part above the emergency target. Never add time."""
    # The previous increment is already on the clock. No credit for the next.
    bank = np.maximum(0.0, clock - inc)
    urgency = np.where(
        start > 0, np.maximum(0, 1 - bank / (base * np.where(start > 0, start, 1))), 0
    )
    emergency = np.maximum(inc, floor * raw)
    return target - urgency * np.maximum(0, target - emergency)


def replay(
    model,
    game,
    policies,
    validation,
    cost=COST,
    record=None,
    return_flags=False,
    *,
    modulate=None,
):
    start = np.array([p.start for p in policies])[:, None]
    floor = np.array([p.floor for p in policies])[:, None]

    def adjust(j, clock, raw, target):
        if modulate is not None:
            target = modulate(j, raw, target)
        return pressure_target(
            clock, raw, target, game["base"], game["inc"], start, floor
        )

    return simulate(
        model,
        game,
        [735, int(validation), game["id"]],
        [p.budget for p in policies],
        cost=cost,
        adjust=adjust,
        record=record,
        return_flags=return_flags,
    )


def reference():
    with open("results/human.csv") as f:
        return {r["group"]: r for r in csv.DictReader(f) if r["sample"] == "broad"}


def broad_rates(grid, masks, pool, ref):
    controls = [c for c, m in masks.items() if "+" in c and (m & masks[pool]).any()]
    w = [int(ref[c]["games"]) for c in controls]
    assert sum(w) == int(ref[pool]["games"])
    keys = ("ever_low_pct", "flag_pct", "flag_after_low_pct")
    targets = np.array([[float(ref[c][k]) / 100 for k in keys] for c in controls])
    estimates = np.array(
        [grid[masks[c], :, 0].mean(axis=0)[:, [2, 3, 5]] for c in controls]
    )
    error = np.average(
        abs(estimates - targets[:, None]).mean(axis=2), weights=w, axis=0
    )
    return error, np.average(estimates, weights=w, axis=0)


def human_bands(sides, mask):
    pool = sides[mask]
    return [pool[pool[:, :, 6] == i, :6] for i in range(len(STYLES))]


def pick(pool, cost):
    """Calibrate one setting per pool, shared by all five styles."""

    def best(adaptive):
        return min(
            (p for p in GRID if bool(p.start) == adaptive),
            key=lambda p: cost[GRID.index(p)],
        )

    old = RAPID if pool == "rapid" else USUAL
    wide = BULLET if pool == "bullet" else USUAL
    return {
        "previous": Policy(old),
        "pressure": Policy(old, 0.30, 0.25),
        "previous_broad": Policy(wide),
        "pressure_broad": Policy(wide, 0.30, 0.25),
        "fixed_fit": best(False),
        "adaptive_fit": best(True),
    }


def calibrate(root, model, games, ref):
    grid = np.stack(
        [replay(model, g, GRID, False) for g in load_lines(root, "calibration")]
    )
    masks = groups(games)
    human = np.array(list(map(human_stats, games)))
    matched = scores(grid, human, games)
    sides = human_sides(games, games)
    choices = {}
    with open("results/pressure-grid.csv", "w", newline="") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow(
            [
                "pool",
                "rule/start/floor",
                "matched_error",
                "broad_error",
                "style_error",
                "mean_error",
                "selected",
            ]
        )
        for pool in POOLS:
            mask = masks[pool]
            human_flags = np.array(
                [band[:, 3].mean() for band in human_bands(sides, mask)]
            )
            style = abs(grid[mask, :, 1:, 3].mean(axis=0) - human_flags).mean(axis=1)
            broad, _ = broad_rates(grid, masks, pool, ref)
            cost = (matched[pool] + broad + style) / 3
            choices[pool] = pick(pool, cost)
            for i, p in enumerate(GRID):
                selected = next(
                    (
                        name
                        for name, r in choices[pool].items()
                        if name.endswith("_fit") and p == r
                    ),
                    "",
                )
                out.writerow(
                    [
                        pool,
                        p.name,
                        *np.round([matched[pool][i], broad[i], style[i], cost[i]], 6),
                        selected,
                    ]
                )
    return choices


PHASES = ("first_five", "bank_under_10pct", "previous_at_most_5s")


def phases(j, clock, base, inc):
    bank = clock - inc
    return (j < 10, bank < base * 0.1, (j >= 2) & (bank <= 5))


def human_pace(games, sides):
    totals = np.zeros((len(games), 5, len(PHASES), 2))
    for i, g in enumerate(games):
        for j, (before, after) in enumerate(zip(g["clocks"], g["clocks"][2:])):
            band = int(sides[i, j % 2, 6])
            for k, eligible in enumerate(phases(j, before, g["base"], g["inc"])):
                if eligible:
                    totals[i, band, k] += [1, before + g["inc"] - after]
    return totals


def recorder(totals, g, opening=None):
    def record(j, clock, spent, live, styles):
        if opening is not None and j in (8, 9):
            # Clock displayed after the fifth timed turn on each side.
            # Only include games where both sides completed all five.
            opening[j % 2] = np.rint(clock - spent + g["inc"])
            if j == 9:
                opening[:, ~live] = np.nan
        # Bincount over policy and the moving player's speed only. Dead paths
        # and the final unplayed decision never enter either sum.
        labels = (np.arange(len(totals))[:, None] * 5 + styles).ravel()
        for k, mask in enumerate(phases(j, clock, g["base"], g["inc"])):
            selected = live & mask
            if selected.any():
                totals[:, :, k, 0] += np.bincount(
                    labels, weights=selected.ravel(), minlength=5 * len(totals)
                ).reshape(-1, 5)
                totals[:, :, k, 1] += np.bincount(
                    labels,
                    weights=(selected * spent).ravel(),
                    minlength=5 * len(totals),
                ).reshape(-1, 5)

    return record


def opening_counts(opening, flags, g, cuts):
    times = (g["base"] - opening) / 5 + g["inc"]
    band = np.searchsorted(cuts, times, side="right")
    return np.stack(
        [
            np.stack(
                [
                    ((band == i) & np.isfinite(times)).sum(axis=(0, 2)),
                    ((band == i) & np.isfinite(times) & flags).sum(axis=(0, 2)),
                ],
                axis=-1,
            )
            for i in range(5)
        ],
        axis=1,
    )


def validate(root, model, choices, cost, cuts=None):
    data = []
    pace = []
    counts = []
    for g in load_lines(root, "validation"):
        pool = tier(g["base"], g["inc"])[0]
        policies = list(choices[pool].values())
        totals = np.zeros((len(policies), 5, len(PHASES), 2))
        if cuts is None:
            data.append(replay(model, g, policies, True, cost))
        else:
            opening = np.full((2, len(policies), 25 * REPEATS), np.nan)
            result, flags = replay(
                model, g, policies, True, cost, recorder(totals, g, opening), True
            )
            data.append(result)
            counts.append(
                opening_counts(opening, flags, g, cuts[f"{g['base']}+{g['inc']}"])
            )
        pace.append(totals)
    return np.stack(data), np.stack(pace), np.asarray(counts)


def opening_report(masks, sides, names, counts):
    rows = []
    for group in ("all", *POOLS):
        m = masks[group]
        human = np.array([[len(b), b[:, 3].sum()] for b in human_bands(sides, m)])
        for label, values in [
            ("human", human),
            *zip(names, counts[m].sum(axis=0), strict=True),
        ]:
            total, flags = values.sum(axis=0)
            for i, (n, lost) in enumerate(values):
                rows.append(
                    [
                        group,
                        label,
                        i + 1,
                        int(n),
                        int(lost),
                        round(100 * n / total, 4),
                        round(100 * lost / n, 4) if n else "",
                        round(100 * lost / flags, 4) if flags else "",
                    ]
                )
    write(
        "opening",
        "group strategy early_band sides flags seat_pct own_flag_pct share_of_flags_pct",
        rows,
    )


def write(name, header, rows):
    with open("results/pressure-" + name + ".csv", "w", newline="") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow(header.split())
        out.writerows(rows)


def report(root):
    model = Lookup.load("models/enhanced.json")
    ref = reference()
    calibration = observe(root, "calibration")
    choices = calibrate(root, model, calibration, ref)
    names = list(choices["bullet"])
    print("October choices", choices, flush=True)
    games = observe(root, "validation")
    masks = groups(games)
    human = np.array(list(map(human_stats, games)))
    sides = human_sides(games, calibration)
    human_times = human_pace(games, sides)
    data, pace, counts = validate(root, model, choices, COST, early_cuts(calibration))
    opening_report(masks, sides, names, counts)
    stress, _, _ = validate(root, model, choices, 0.5)
    matched = scores(data, human, games)
    checks = []
    for label, m in masks.items():
        checks.append(
            [
                label,
                m.sum(),
                "human",
                "",
                *formatted(metrics(human[m].mean(axis=0))),
                "",
                "",
            ]
        )
        for i, name in enumerate(names):
            rule_names = {choices[p][name].name for p in POOLS if (m & masks[p]).any()}
            rule = next(iter(rule_names)) if len(rule_names) == 1 else "by-pool"
            checks.append(
                [
                    label,
                    m.sum(),
                    name,
                    rule,
                    *formatted(metrics(data[m, i, 0].mean(axis=0))),
                    *np.round(100 * stress[m, i, 0, 2:4].mean(axis=0), 4),
                ]
            )
    write(
        "check",
        "group games strategy rule/start/floor turn_s low_pct flag_pct final_only_pct flag_after_low_pct stress_low_pct stress_flag_pct",
        checks,
    )

    style_rows, pace_rows, wide_rows, errors = [], [], [], []
    for pool in POOLS:
        mask = masks[pool]
        bands = human_bands(sides, mask)
        observed = np.array([b[:, 3].mean() for b in bands])
        gap = abs(data[mask, :, 1:, 3].mean(axis=0) - observed).mean(axis=1)
        broad, rates = broad_rates(data, masks, pool, ref)
        wide_rows.append(
            [
                pool,
                "human",
                *[
                    ref[pool][k]
                    for k in ("ever_low_pct", "flag_pct", "flag_after_low_pct")
                ],
            ]
        )
        for i, name in enumerate(names):
            wide_rows.append([pool, name, *np.round(100 * rates[i], 4)])
            values = [matched[pool][i], broad[i], gap[i]]
            errors.append([pool, name, *np.round([*values, np.mean(values)], 6)])
    for group in ("all", *POOLS):
        m = masks[group]
        for j, band in enumerate(human_bands(sides, m)):
            style_rows.append(
                [
                    group,
                    "human_early",
                    STYLES[j],
                    len(band),
                    *formatted(metrics(band.mean(axis=0))),
                ]
            )
            for i, name in enumerate(names):
                style_rows.append(
                    [
                        group,
                        name,
                        STYLES[j],
                        2 * m.sum(),
                        *formatted(metrics(data[m, i, j + 1].mean(axis=0))),
                    ]
                )
        for name, times in [
            ("human_early", human_times[m]),
            *((n, pace[m, i]) for i, n in enumerate(names)),
        ]:
            for j, style in enumerate(["all", *STYLES]):
                part = times.sum(axis=1) if j == 0 else times[:, j - 1]
                for k, phase in enumerate(PHASES):
                    count, seconds = part[:, k].sum(axis=0)
                    pace_rows.append(
                        [
                            group,
                            name,
                            style,
                            phase,
                            int((part[:, k, 0] > 0).sum()),
                            int(count),
                            round(seconds / count, 4) if count else "",
                        ]
                    )
    write(
        "styles",
        "group strategy speed source_sides turn_s own_low_pct own_flag_pct final_only_pct own_flag_after_low_pct",
        style_rows,
    )
    write(
        "pace",
        "group strategy speed phase contributing_games completed_turns seconds_per_turn",
        pace_rows,
    )
    write("broad", "group strategy ever_low_pct flag_pct flag_after_low_pct", wide_rows)
    write(
        "errors",
        "group strategy matched_error broad_error style_error mean_error",
        errors,
    )

    rows = []
    for a, b in [
        ("previous", "pressure"),
        ("previous_broad", "pressure_broad"),
        ("fixed_fit", "adaptive_fit"),
        ("previous", "adaptive_fit"),
    ]:
        i, j = names.index(a), names.index(b)
        bounds = interval(data[:, i, 0], data[:, j, 0], human, games)
        for key, ci in bounds.items():
            rows.append(
                [
                    key,
                    a,
                    b,
                    *np.round(
                        [
                            matched[key][i],
                            matched[key][j],
                            matched[key][i] - matched[key][j],
                            *ci,
                        ],
                        6,
                    ),
                ]
            )
    write(
        "paired",
        "group reference comparison matched_before matched_after reduction lower95 upper95",
        rows,
    )


if __name__ == "__main__":
    report(Path(sys.argv[1]))
