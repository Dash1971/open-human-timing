"""Choose a budget on October, then report it unchanged on November."""

import csv
import json
import sys
from pathlib import Path

import numpy as np

from research.guard_replay import (
    BASELINE,
    GRID,
    STYLES,
    UNCAPPED,
    Rule,
    load_lines,
    run,
    simulate,
)
from research.replay import tier
from timing import Lookup

POOLS = ("bullet", "blitz", "rapid")


def observe(root, split):
    games = json.loads((root / (split + ".json")).read_text())
    ids = json.loads((root / (split + "-ids.json")).read_text())
    status = json.loads((root / "status.json").read_text())
    for game, key in zip(games, ids, strict=True):
        game["flag"] = bool(key and status[key] == "outoftime")
    return games


def human_stats(game):
    """Completed plies, time, trouble, flag, final opportunity, flag after trouble."""
    clocks = np.asarray(game["clocks"])
    times = clocks[:-2] + game["inc"] - clocks[2:]
    return [
        len(times),
        times.sum(),
        (clocks[2:] - game["inc"] <= 5).any(),
        game["flag"],
        0.0,
        game["flag"] and clocks[-2] - game["inc"] <= 5,
    ]


def metrics(x):
    # x holds sums across games or trajectories per original game.
    return np.concatenate([(x[..., 1] / x[..., 0])[..., None], x[..., 2:]], axis=-1)


def loss(observed, predicted):
    """Average relative error in pace and absolute errors of the two event rates."""
    err = abs(predicted[..., :3] - observed[:3])
    err[..., 0] /= observed[0]
    return err.mean(axis=-1)


def groups(games):
    pools = np.array([tier(g["base"], g["inc"])[0] for g in games])
    controls = np.array([g["tc"] for g in games])
    return {
        "all": np.ones(len(games), bool),
        **{p: pools == p for p in POOLS},
        **{c: controls == c for c in sorted(set(controls))},
    }


def scores(x, y, games):
    # Fit by exact clock. Weight each by number of games within its pool.
    masks = groups(games)
    costs = np.zeros((len(games), x.shape[1]))
    for label, m in masks.items():
        if "+" in label:
            costs[m] = loss(
                metrics(y[m].mean(axis=0)), metrics(x[m, :, 0].mean(axis=0))
            )
    pools = {label: costs[masks[label]].mean(axis=0) for label in POOLS}
    return {"all": np.mean(list(pools.values()), axis=0), **pools}


def choose(costs):
    def winner(key, accept):
        return min(
            (r for r in GRID if accept(r)), key=lambda r: costs[key][GRID.index(r)]
        )

    shared = winner("all", lambda r: r.reserve > 0 and not r.excess)
    return {
        p: {
            "current": BASELINE,
            "open5": UNCAPPED,
            "fixed_caps": winner(p, lambda r: r.capped and r.reserve > 0),
            "shared": shared,
            "candidate": winner(p, lambda r: r.reserve > 0),
            "protected": winner(p, lambda r: r.reserve > 0 and not r.excess),
            "soft": winner(p, lambda r: r.excess > 0),
            "unrestricted": winner(p, lambda r: not r.excess),
            "no_budget": Rule(False, 1.0, 0.0),
        }
        for p in POOLS
    }


def select_rows(x, games, choice, name):
    idx = [GRID.index(choice[tier(g["base"], g["inc"])[0]][name]) for g in games]
    return x[np.arange(len(games)), idx]


def interval(a, b, y, games):
    # Compare the change in loss on each fixed selection. Resample paired
    # whole games within each clock. Timing draws never act as extra games.
    rng = np.random.default_rng(735)
    masks = groups(games)
    reps = 2000
    diffs = {pool: np.zeros(reps) for pool in POOLS}
    for c, m in masks.items():
        if "+" not in c:
            continue
        pool = next(p for p in POOLS if (m & masks[p]).any())
        draws = rng.choice(np.flatnonzero(m), size=(reps, m.sum()))
        obs = metrics(y[draws].mean(axis=1))

        def errors(predictions, draws=draws, obs=obs):
            e = abs(metrics(predictions[draws].mean(axis=1))[:, :3] - obs[:, :3])
            e[:, 0] /= obs[:, 0]
            return e.mean(axis=1)

        diffs[pool] += (errors(a) - errors(b)) * m.sum() / masks[pool].sum()
    diffs["all"] = np.mean(list(diffs.values()), axis=0)
    return {k: np.percentile(v, [2.5, 97.5]) for k, v in diffs.items()}


def formatted(stats):
    return [round(stats[0], 4), *[round(v * 100, 4) for v in stats[1:]]]


def early(g, side):
    c = g["clocks"][side::2]
    return (c[0] - c[5]) / 5 + g["inc"]


def early_cuts(calibration):
    # Early speed is a descriptive proxy only. Use each player's own five
    # completed turns after the free first turn, within the same exact clock.
    controls = {g["tc"] for g in calibration}
    return {
        tc: np.quantile(
            [early(g, s) for g in calibration if g["tc"] == tc for s in (0, 1)],
            [0.2, 0.4, 0.6, 0.8],
        )
        for tc in controls
    }


def human_sides(games, calibration):
    cuts = early_cuts(calibration)
    sides = np.zeros((len(games), 2, 7))
    for i, g in enumerate(games):
        for side in (0, 1):
            clocks = np.array(g["clocks"][side::2])
            band = np.searchsorted(cuts[g["tc"]], early(g, side), side="right")
            turns = len(clocks) - 1
            timed_out = g["flag"] and side == len(g["clocks"]) % 2
            sides[i, side] = [
                turns,
                clocks[0] + turns * g["inc"] - clocks[-1],
                min(clocks[1:]) - g["inc"] <= 5,
                timed_out,
                0,
                timed_out and clocks[-1] - g["inc"] <= 5,
                band,
            ]
    return sides


def personalities(root, choice, calibration):
    with open("results/guard-styles.csv", "w", newline="") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow(
            [
                "split",
                "group",
                "speed",
                "strategy",
                "source_sides",
                "turn_s",
                "low_pct",
                "own_flag_pct",
                "final_only_pct",
                "flag_after_low_pct",
            ]
        )
        for split in ("calibration", "validation"):
            games = observe(root, split)
            sides = human_sides(games, calibration)
            grid = np.load(root / (split + ".npy"))
            strategies = {
                name: select_rows(grid, games, choice, name)
                for name in (
                    "current",
                    "open5",
                    "candidate",
                    "broad",
                    "protected",
                    "soft",
                    "unrestricted",
                    "no_budget",
                )
            }
            for label, m in groups(games).items():
                if "+" in label:
                    continue
                pool = sides[m]
                for i, style in enumerate(STYLES):
                    human = pool[pool[:, :, 6] == i, :6]
                    if len(human):
                        out.writerow(
                            [
                                split,
                                label,
                                style,
                                "human_early",
                                len(human),
                                *formatted(metrics(human.mean(axis=0))),
                            ]
                        )
                    for name, selected in strategies.items():
                        out.writerow(
                            [
                                split,
                                label,
                                style,
                                name,
                                2 * int(m.sum()),
                                *formatted(metrics(selected[m, i + 1].mean(axis=0))),
                            ]
                        )


def stress(root, choice):
    games = observe(root, "validation")
    # Re-use the same draws with a slower processor. Never tune on this pass.
    names = (
        "current",
        "candidate",
        "broad",
        "protected",
        "soft",
        "unrestricted",
        "no_budget",
    )
    rules = list(dict.fromkeys(choice[p][name] for p in POOLS for name in names))
    data = run(root, "validation", rules=rules, cost=0.5)
    with open("results/guard-stress.csv", "w", newline="") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow(
            [
                "group",
                "strategy",
                "rule",
                "turn_s",
                "low_pct",
                "flag_pct",
                "final_only_pct",
                "flag_after_low_pct",
            ]
        )
        for label, m in groups(games).items():
            if label == "all":
                continue
            pool = tier(
                games[np.flatnonzero(m)[0]]["base"], games[np.flatnonzero(m)[0]]["inc"]
            )[0]
            for name in names:
                rule = choice[pool][name]
                out.writerow(
                    [
                        label,
                        name,
                        rule.name,
                        *formatted(metrics(data[m, rules.index(rule), 0].mean(axis=0))),
                    ]
                )


def broad_comparison(root, games, grid, choice):
    """Fit three event rates to the larger reference, matching its mix of clocks."""
    with open("results/human.csv") as f:
        ref = {r["group"]: r for r in csv.DictReader(f) if r["sample"] == "broad"}
    rates = ["ever_low_pct", "flag_pct", "flag_after_low_pct"]
    masks = groups(games)
    validation = observe(root, "validation")
    checks = groups(validation)
    replay = np.load(root / "validation.npy")
    with open("results/guard-broad.csv", "w", newline="") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow(["pool", "strategy", "rule", *rates])
        for p in POOLS:
            controls = [
                c for c, m in masks.items() if "+" in c and (m & masks[p]).any()
            ]
            weights = np.array([int(ref[c]["games"]) for c in controls])
            assert weights.sum() == int(ref[p]["games"])
            truth = np.array([[float(ref[c][r]) for r in rates] for c in controls])

            def estimates(a, filters, controls=controls):
                return (
                    np.array(
                        [
                            a[filters[c], :, 0].mean(axis=0)[:, [2, 3, 5]]
                            for c in controls
                        ]
                    )
                    * 100
                )

            error = abs(estimates(grid, masks) - truth[:, None]).mean(axis=-1)
            cost = np.average(error, weights=weights, axis=0)
            choice[p]["broad"] = min(
                (r for r in GRID if r.reserve > 0), key=lambda r: cost[GRID.index(r)]
            )
            held = np.average(estimates(replay, checks), weights=weights, axis=0)
            out.writerow([p, "human", "", *[ref[p][r] for r in rates]])
            for name in ("current", "candidate", "broad"):
                rule = choice[p][name]
                out.writerow([p, name, rule.name, *np.round(held[GRID.index(rule)], 4)])


def personality_sensitivity(root, choice):
    """One exploratory comparison with smaller differences between speeds."""
    model = Lookup.load("models/enhanced.json")
    games = observe(root, "validation")
    masks = groups(games)
    names = ("candidate", "broad")
    old = np.load(root / "validation.npy")
    half = []
    for g in load_lines(root, "validation"):
        p = tier(g["base"], g["inc"])[0]
        rules = [choice[p][name] for name in names]
        half.append(simulate(model, g, [735, 1, g["id"]], rules, spread=0.5))
    with open("results/guard-spread.csv", "w", newline="") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow(
            [
                "group",
                "strategy",
                "spread",
                "speed",
                "turn_s",
                "low_pct",
                "flag_pct",
                "final_only_pct",
                "flag_after_low_pct",
            ]
        )
        for i, name in enumerate(names):
            for spread, a in [
                (1, select_rows(old, games, choice, name)),
                (0.5, np.stack(half)[:, i]),
            ]:
                for p in POOLS:
                    for speed, row in zip(
                        ["game", *STYLES],
                        metrics(a[masks[p]].mean(axis=0)),
                        strict=True,
                    ):
                        out.writerow([p, name, spread, speed, *formatted(row)])


def report(root):
    games = observe(root, "calibration")
    y = np.array(list(map(human_stats, games)))
    x = np.load(root / "calibration.npy")
    costs = scores(x, y, games)
    choice = choose(costs)
    broad_comparison(root, games, x, choice)
    names = list(choice["bullet"])
    with open("results/guard-grid.csv", "w", newline="") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow(
            [
                "group",
                "rule",
                "loss",
                "turn_s",
                "low_pct",
                "flag_pct",
                "final_only_pct",
                "flag_after_low_pct",
            ]
        )
        for key, cost in costs.items():
            rows = x[groups(games)[key], :, 0].mean(axis=0)
            for rule, value, m in zip(GRID, cost, metrics(rows), strict=True):
                out.writerow([key, rule.name, round(value, 6), *formatted(m)])
    with open("results/guard-check.csv", "w", newline="") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow(
            [
                "split",
                "group",
                "games",
                "strategy",
                "rule",
                "turn_s",
                "low_pct",
                "flag_pct",
                "final_only_pct",
                "flag_after_low_pct",
                "loss",
                "saved_low",
                "saved_high",
            ]
        )
        for split in ("calibration", "validation"):
            g = observe(root, split)
            obs = np.array(list(map(human_stats, g)))
            grid = np.load(root / (split + ".npy"))
            masks = groups(g)
            for label, mask in masks.items():
                out.writerow(
                    [
                        split,
                        label,
                        mask.sum(),
                        "human",
                        "",
                        *formatted(metrics(obs[mask].mean(axis=0))),
                        "",
                        "",
                        "",
                    ]
                )
            base = select_rows(grid, g, choice, "current")[:, 0]
            for name in names:
                selected = select_rows(grid, g, choice, name)
                errors = scores(selected[:, None], obs, g)
                ci = (
                    interval(base, selected[:, 0], obs, g)
                    if split == "validation"
                    else {}
                )
                for label, mask in masks.items():
                    rule_names = {
                        choice[p][name].name for p in POOLS if (mask & masks[p]).any()
                    }
                    rule = next(iter(rule_names)) if len(rule_names) == 1 else "by-pool"
                    est = metrics(selected[mask, 0].mean(axis=0))
                    val = (
                        errors[label][0]
                        if label in errors
                        else loss(metrics(obs[mask].mean(axis=0)), est)
                    )
                    bounds = list(np.round(ci[label], 6)) if label in ci else ["", ""]
                    out.writerow(
                        [
                            split,
                            label,
                            mask.sum(),
                            name,
                            rule,
                            *formatted(est),
                            round(val, 6),
                            *bounds,
                        ]
                    )
    personalities(root, choice, games)
    return choice


if __name__ == "__main__":
    root = Path(sys.argv[1])
    choice = report(root)
    if "--stress" in sys.argv:
        stress(root, choice)
        personality_sensitivity(root, choice)
