"""Offline test of retaining long lookup draws only on uncertain decisions."""

import csv
import sys
from pathlib import Path

import numpy as np

from research.guard_replay import STYLES, load_lines, simulate
from research.guard_score import POOLS, groups, human_sides, human_stats, observe
from research.pace_check import cutoffs, elapsed
from research.phase import clock_policy, contexts, errors
from research.pressure import broad_rates, human_bands, pressure_target, reference
from timing import Lookup, scale

BANDS = ("low", "medium", "high")
VARIANTS = ("baseline", "fast_only", "all_styles")


def targets(label, bank, start, raw, target, typical):
    """Keep the lookup's own long draws. No extra roll or added delay."""
    if label not in (3, 6):
        return target
    eligible = (bank >= start * 0.10) & (raw >= 3 * typical)
    # Protect long draws for fast players. Also test limiting the slowdown
    # on long draws without reversing the order of sampled durations.
    result = target.copy()
    result[1] = np.where(eligible[1], np.maximum(target[1], raw[1]), target[1])
    boundary = target[2] * (3 * typical / np.maximum(raw[2], 3 * typical))
    result[2] = np.where(eligible[2], np.maximum(raw[2], boundary), target[2])
    return result


def human_counts(game, labels, speeds, typical):
    """Completed decisions outside pressure by speed and uncertainty."""
    counts = np.zeros((5, 3, 2), dtype=int)
    inc, clocks = game["inc"], game["clocks"]
    for j, after in enumerate(clocks[2:]):
        if not labels[j] or clocks[j] - inc < 0.1 * game["base"]:
            continue
        spent = clocks[j] + inc - after
        counts[speeds[j % 2], (labels[j] - 1) % 3] += (1, spent >= 3 * typical)
    return counts


def paired_rates(game, line, labels, typical):
    """Equal weight per player and phase within a game. Drop forced replies."""
    cells = np.zeros((2, 2, 3, 2), dtype=int)
    clocks, inc = game["clocks"], game["inc"]
    for j, after in enumerate(clocks[2:]):
        if (
            not labels[j]
            or clocks[j] - inc < 0.10 * game["base"]
            or line["turns"][j][1] == 1
        ):
            continue
        phase, band = divmod(labels[j] - 1, 3)
        cells[j % 2, phase, band] += (1, clocks[j] + inc - after >= 3 * typical)
    eligible = cells[(cells[:, :, :, 0] > 0).all(axis=2)]
    return eligible[:, :, 1] / eligible[:, :, 0]


def compare_humans(root, split, model):
    games = observe(root, split)
    by_game = []
    for game, line in zip(games, load_lines(root, split), strict=True):
        typical = scale(model.knots, game["base"], game["inc"])
        paired = paired_rates(game, line, contexts(game, line), typical)
        by_game.append([len(paired), *paired.sum(axis=0)])
    rng = np.random.default_rng(735)
    for pool, mask in groups(games).items():
        if "+" in pool:
            continue
        sample = np.asarray(by_game)[mask]
        n, *totals = sample.sum(axis=0)
        rates = 100 * np.asarray(totals) / n
        # The two sides and both phases stay together in every bootstrap draw.
        boot = sample[rng.integers(len(sample), size=(2000, len(sample)))].sum(axis=1)
        diff = 100 * (boot[:, 3] - boot[:, 1]) / boot[:, 0]
        yield [
            split,
            pool,
            int((sample[:, 0] > 0).sum()),
            int(n),
            *np.round(
                [*rates, rates[2] - rates[0], *np.quantile(diff, [0.025, 0.975])], 4
            ),
        ]


def run_line(model, line, labels, typical, cuts):
    policy = clock_policy(line)
    base, inc = line["base"], line["inc"]
    n = len(VARIANTS)
    counts = np.zeros((2, n, 5, 3, 2), dtype=int)
    measured = {}

    def adjust(j, clock, raw, target):
        x = targets(labels[j], clock - inc, base, raw, target, typical)
        return pressure_target(clock, raw, x, base, inc, policy.start, policy.floor)

    def record(j, clock, spent, live, styles):
        if not labels[j]:
            return
        band = (labels[j] - 1) % 3
        # Simulate the whole-second PGN observations for the diagnostic only.
        before = np.rint(clock)
        duration = before + inc - np.rint(clock - spent + inc)
        mask = live & (before - inc >= 0.10 * base)
        if j in (28, 29):
            used = base + 15 * inc - np.rint(clock - spent + inc)
            measured[j % 2] = np.searchsorted(cuts, used, side="right")
        # From move 17, also compare by observed pace over the first
        # 15 timed turns. No personality labels enter that comparison.
        for view, speed in enumerate([styles] if j < 30 else [styles, measured[j % 2]]):
            bins = np.arange(n)[:, None] * 5 + speed
            for k, selected in enumerate((mask, mask & (duration >= 3 * typical))):
                counts[view, :, :, band, k] += np.bincount(
                    bins[selected], minlength=n * 5
                ).reshape(n, 5)

    stats = simulate(
        model,
        line,
        [735, 1, line["id"]],
        [policy.budget] * n,
        adjust=adjust,
        record=record,
    )
    return stats, counts


def save(name, header, rows):
    with open(f"results/long-{name}.csv", "w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(header.split())
        writer.writerows(rows)


def report(root):
    model = Lookup.load("models/enhanced.json")
    save(
        "paired",
        "split pool games player_phases low_pct medium_pct high_pct difference_pp lower95 upper95",
        (
            row
            for split in ("calibration", "validation")
            for row in compare_humans(root, split, model)
        ),
    )
    calibration = observe(root, "calibration")
    games = observe(root, "validation")
    masks = groups(games)
    ref = reference()
    sides = human_sides(games, calibration)
    cuts = cutoffs(calibration, 15)
    outcomes, counts = [], []
    for i, (game, line) in enumerate(
        zip(games, load_lines(root, "validation"), strict=True)
    ):
        labels = contexts(game, line)
        typical = scale(model.knots, game["base"], game["inc"])
        human = human_counts(game, labels, sides[i, :, 6].astype(int), typical)
        thresholds = cuts[game["tc"]]
        later = np.zeros_like(human)
        if len(game["clocks"]) >= 32:
            speeds = np.searchsorted(thresholds, elapsed(game, 15), side="right")
            later = human_counts(game, [0] * 30 + labels[30:], speeds, typical)
        stats, sims = run_line(model, line, labels, typical, thresholds)
        outcomes.append(stats)
        counts.append(np.concatenate([np.stack([human, later])[:, None], sims], axis=1))
    data = np.stack(outcomes)
    counts = np.stack(counts)
    decisions, flags, wider = [], [], []
    human_stats_array = np.array(list(map(human_stats, games)))
    for pool in ("all", *POOLS):
        mask = masks[pool]
        bands = human_bands(sides, mask)
        for i, name in enumerate(("human", *VARIANTS)):
            for s, style in enumerate(("all", *STYLES)):
                for view, kind in enumerate(("configured", "observed15")):
                    rows = counts[mask, view, i]
                    t = rows.sum(axis=1) if not s else rows[:, s - 1]
                    for band, group in enumerate(BANDS):
                        sample = t[:, band]
                        n, long = sample.sum(axis=0)
                        decisions.append(
                            [
                                kind,
                                pool,
                                name,
                                style,
                                group,
                                int((sample[:, 0] > 0).sum()),
                                n,
                                long,
                                round(100 * long / n, 4) if n else "",
                            ]
                        )
                if i:
                    # Match the phase report's column order at rounding ties.
                    rate = data[mask, i - 1, s].mean(axis=0)[3]
                else:
                    rate = (bands[s - 1] if s else human_stats_array[mask])[:, 3].mean()
                flags.append([pool, name, style, round(100 * rate, 4)])
        if pool in POOLS:
            _, rates = broad_rates(data, masks, pool, ref)
            wider.append(
                [
                    pool,
                    "human",
                    *[
                        ref[pool][k]
                        for k in ("ever_low_pct", "flag_pct", "flag_after_low_pct")
                    ],
                ]
            )
            for name, values in zip(VARIANTS, rates, strict=True):
                wider.append([pool, name, *np.round(100 * values, 4)])
    save(
        "turns",
        "view pool strategy speed uncertainty source_games turns long_turns long_pct",
        decisions,
    )
    save("flags", "pool strategy speed flag_pct", flags)
    save("broad", "pool strategy ever_low_pct flag_pct flag_after_low_pct", wider)
    save(
        "errors",
        "pool strategy matched_error broad_error style_error mean_error",
        (
            [pool, name, *np.round(row, 7)]
            for pool, values in errors(games, sides, data).items()
            for name, row in zip(VARIANTS, values, strict=True)
        ),
    )


if __name__ == "__main__":
    report(Path(sys.argv[1]))
