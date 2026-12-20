"""Isolate personality effects with all previously fitted 10% clock rules frozen."""

import csv
import sys
from dataclasses import dataclass
from itertools import product
from pathlib import Path

import chess
import numpy as np

from research.guard_replay import COST, REPEATS, STYLES, Rule, load_lines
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
from research.pressure import (
    Policy,
    broad_rates,
    human_bands,
    opening_counts,
    reference,
    replay,
)
from research.replay import tier
from timing import Lookup

CONTEXTS = (
    "opening",
    "middle_low",
    "middle_medium",
    "middle_high",
    "end_low",
    "end_medium",
    "end_high",
)
FAMILIES = ("flat", "phase", "difficulty", "both")


@dataclass(frozen=True)
class Variant:
    family: str
    strength: float
    anchor: float

    def pull(self, context):
        """Fraction of the distance from the configured multiplier to the anchor."""
        if context == 0:
            return 0.0
        x = self.strength
        if self.family in ("phase", "both") and context >= 4:
            x *= 0.5
        if self.family in ("difficulty", "both"):
            x *= (0.2, 0.6, 1.0)[(context - 1) % 3]
        return x


BASELINE = Variant("baseline", 0.0, 1.0)
GRID = [BASELINE] + [
    Variant(*args)
    for args in product(FAMILIES, (0.25, 0.50, 0.75, 1.0), (1.0, 1.15, 1.30))
]


def context(j, board, entropy):
    if j < 10:  # five timed turns per side
        return 0
    # Conventional material weights. Count both colors before the move.
    units = (
        (board.knights | board.bishops).bit_count()
        + 2 * board.rooks.bit_count()
        + 4 * board.queens.bit_count()
    )
    return (4 if units <= 8 else 1) + int(entropy >= 0.9) + int(entropy >= 2.1)


def contexts(game, line):
    board = chess.Board()
    for move in game["moves"][:2]:
        board.push_uci(move)
    result = []
    assert len(line["turns"]) == len(game["moves"]) - 2 + int(line["flag"])
    for j, (h, legal) in enumerate(line["turns"]):
        assert board.legal_moves.count() == legal
        result.append(context(j, board, h))
        if j + 2 < len(game["moves"]):
            board.push_uci(game["moves"][j + 2])
    return result


def clock_policy(game):
    # Freeze PRESSURE.md's adaptive_fit, including the reserve and excess share.
    bullet = tier(game["base"], game["inc"])[0] == "bullet"
    return Policy(
        Rule(False, 0.50 if bullet else 0.75, 0.10, 0.50),
        0.10,
        0.40 if bullet else 0.25,
    )


def play(model, line, labels, variants, validation, cost=COST, record=None):
    weights = np.array([[v.pull(k) for v in variants] for k in range(len(CONTEXTS))])
    anchors = np.array([v.anchor for v in variants])[:, None]

    def modulate(j, raw, target):
        # Identical opening draws. The existing acceleration then acts on this
        # target using the same unscaled draw and each side's own clock.
        return target + weights[labels[j], :, None] * (anchors * raw - target)

    return replay(
        model,
        line,
        [clock_policy(line)] * len(variants),
        validation,
        cost,
        record,
        return_flags=record is not None,
        modulate=modulate,
    )


def errors(games, sides, data):
    """Same three errors as the adaptive clock experiment, by pool and overall."""
    masks = groups(games)
    matched = scores(data, np.array(list(map(human_stats, games))), games)
    ref = reference()
    out = {}
    for pool in POOLS:
        m = masks[pool]
        target = np.array([b[:, 3].mean() for b in human_bands(sides, m)])
        styles = abs(data[m, :, 1:, 3].mean(axis=0) - target).mean(axis=1)
        broad, _ = broad_rates(data, masks, pool, ref)
        parts = np.column_stack([matched[pool], broad, styles])
        out[pool] = np.column_stack([parts, parts.mean(axis=1)])
    out["all"] = np.mean(list(out.values()), axis=0)
    return out


def select(cost):
    # One personality rule for all clocks. Compare like-for-like strengths
    # first, then compare each family's best October setting.
    chosen = {"baseline": BASELINE}
    for f in FAMILIES:
        chosen[f] = Variant(f, 0.75, 1.0)
    for f in FAMILIES:
        eligible = [i for i, v in enumerate(GRID) if v.family == f]
        chosen[f + "_fit"] = GRID[min(eligible, key=lambda i: cost[i])]
    return chosen


def write(name, header, rows):
    with open("results/phase-" + name + ".csv", "w", newline="") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow(header.split())
        out.writerows(rows)


def calibrate(root, model, games):
    data = np.stack(
        [
            play(model, line, contexts(game, line), GRID, False)
            for game, line in zip(games, load_lines(root, "calibration"), strict=True)
        ]
    )
    loss = errors(games, human_sides(games, games), data)
    chosen = select(loss["all"][:, -1])
    write(
        "grid",
        "group family strength anchor matched_error broad_error style_error mean_error selected",
        (
            [
                pool,
                v.family,
                v.strength,
                v.anchor,
                *np.round(err, 7),
                ",".join(name for name, r in chosen.items() if v == r),
            ]
            for pool, values in loss.items()
            for v, err in zip(GRID, values, strict=True)
        ),
    )
    print("October choices", chosen, flush=True)
    return chosen


def validate(root, model, games, sides, cuts, variants):
    data, stress, observed = [], [], []
    # Original games, human plus policies, styles, contexts, turns and seconds.
    n = len(variants)
    pace = np.zeros((len(games), n + 1, 5, len(CONTEXTS), 2))
    for i, (game, line) in enumerate(
        zip(games, load_lines(root, "validation"), strict=True)
    ):
        labels = contexts(game, line)
        clocks = game["clocks"]
        for j, after in enumerate(clocks[2:]):
            band = int(sides[i, j % 2, 6])
            pace[i, 0, band, labels[j]] += [1, clocks[j] + game["inc"] - after]
        opening = np.full((2, n, 25 * REPEATS), np.nan)

        def record(
            j,
            clock,
            spent,
            live,
            styles,
            labels=labels,
            i=i,
            opening=opening,
            inc=game["inc"],
        ):
            if j in (8, 9):
                opening[j % 2] = np.rint(clock - spent + inc)
                if j == 9:
                    opening[:, ~live] = np.nan
            bins = (np.arange(n)[:, None] * 5 + styles).ravel()
            for k, amount in enumerate((live, spent * live)):
                pace[i, 1:, :, labels[j], k] += np.bincount(
                    bins, weights=amount.ravel(), minlength=5 * n
                ).reshape(n, 5)

        result, flags = play(model, line, labels, variants, True, record=record)
        assert np.array_equal(
            opening, np.broadcast_to(opening[:, :1], opening.shape), equal_nan=True
        )
        data.append(result)
        observed.append(opening_counts(opening, flags, game, cuts[game["tc"]]))
        stress.append(play(model, line, labels, variants, True, cost=0.5))
    return np.stack(data), np.stack(stress), np.stack(observed), pace


def pace_rows(masks, pace, names):
    for group in ("all", *POOLS):
        for v, name in enumerate(["human_early", *names]):
            times = pace[masks[group], v]
            for j, speed in enumerate(["all", *STYLES]):
                by_speed = times.sum(axis=1) if j == 0 else times[:, j - 1]
                for k, context_name in enumerate(CONTEXTS):
                    sample = by_speed[:, k]
                    n, t = sample.sum(axis=0)
                    yield [
                        group,
                        name,
                        speed,
                        context_name,
                        int((sample[:, 0] > 0).sum()),
                        int(n),
                        round(t / n, 4) if n else "",
                    ]


def report(root):
    model = Lookup.load("models/enhanced.json")
    calibration = observe(root, "calibration")
    choices = calibrate(root, model, calibration)
    names = list(choices)
    games = observe(root, "validation")
    masks = groups(games)
    human = np.array(list(map(human_stats, games)))
    sides = human_sides(games, calibration)
    data, stress, observed, pace = validate(
        root, model, games, sides, early_cuts(calibration), list(choices.values())
    )
    write(
        "pace",
        "group strategy speed context source_games turns turn_s",
        pace_rows(masks, pace, names),
    )
    checks, styles, opening, wide = [], [], [], []
    ref = reference()
    for label, m in masks.items():
        checks.append(
            [
                label,
                m.sum(),
                "human",
                *formatted(metrics(human[m].mean(axis=0))),
                "",
                "",
            ]
        )
        for i, name in enumerate(names):
            checks.append(
                [
                    label,
                    m.sum(),
                    name,
                    *formatted(metrics(data[m, i, 0].mean(axis=0))),
                    *np.round(100 * stress[m, i, 0, 2:4].mean(axis=0), 4),
                ]
            )
        if "+" in label:
            continue
        bands = human_bands(sides, m)
        for j, speed in enumerate(STYLES):
            b = bands[j]
            styles.append(
                [
                    label,
                    "human_early",
                    speed,
                    len(b),
                    *formatted(metrics(b.mean(axis=0))),
                ]
            )
            for i, name in enumerate(names):
                styles.append(
                    [
                        label,
                        name,
                        speed,
                        2 * m.sum(),
                        *formatted(metrics(data[m, i, j + 1].mean(axis=0))),
                    ]
                )
        counts = np.array([[len(b), b[:, 3].sum()] for b in bands])
        for key, values in [
            ("human", counts),
            *zip(names, observed[m].sum(axis=0), strict=True),
        ]:
            total, flags = values.sum(axis=0)
            for i, (n, lost) in enumerate(values):
                opening.append(
                    [
                        label,
                        key,
                        i + 1,
                        int(n),
                        int(lost),
                        round(100 * n / total, 4),
                        round(100 * lost / n, 4) if n else "",
                        round(100 * lost / flags, 4) if flags else "",
                    ]
                )
        if label in POOLS:
            _, rates = broad_rates(data, masks, label, ref)
            wide.append(
                [
                    label,
                    "human",
                    *[
                        ref[label][k]
                        for k in ("ever_low_pct", "flag_pct", "flag_after_low_pct")
                    ],
                ]
            )
            for name, rate in zip(names, rates, strict=True):
                wide.append([label, name, *np.round(100 * rate, 4)])
    write(
        "games",
        "group games strategy turn_s low_pct flag_pct final_only_pct flag_after_low_pct stress_low_pct stress_flag_pct",
        checks,
    )
    write(
        "styles",
        "group strategy speed source_sides turn_s own_low_pct own_flag_pct final_only_pct own_flag_after_low_pct",
        styles,
    )
    write(
        "opening",
        "group strategy early_band sides flags seat_pct own_flag_pct share_of_flags_pct",
        opening,
    )
    write("broad", "group strategy ever_low_pct flag_pct flag_after_low_pct", wide)
    loss = errors(games, sides, data)
    write(
        "errors",
        "group strategy strength anchor matched_error broad_error style_error mean_error",
        (
            [
                pool,
                name,
                choices[name].strength,
                choices[name].anchor,
                *np.round(err, 7),
            ]
            for pool, values in loss.items()
            for name, err in zip(names, values, strict=True)
        ),
    )
    paired = []
    for a, b in [
        *((0, k) for k in range(1, len(names))),
        (names.index("flat_fit"), names.index("both_fit")),
    ]:
        for group, ci in interval(data[:, a, 0], data[:, b, 0], human, games).items():
            paired.append(
                [
                    group,
                    names[a],
                    names[b],
                    *np.round([loss[group][a, 0] - loss[group][b, 0], *ci], 7),
                ]
            )
    write(
        "paired",
        "group reference comparison matched_error_reduction lower95 upper95",
        paired,
    )


if __name__ == "__main__":
    report(Path(sys.argv[1]))
