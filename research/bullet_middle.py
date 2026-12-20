"""Reduce the fast-player discount on ordinary Bullet decisions, offline only."""

import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

from research.bullet import CONTROLS, bill, histogram, lines, sample, write
from research.guard_replay import STYLES, simulate
from research.guard_score import observe
from research.long_thinks import BANDS
from research.pace_check import cutoffs, elapsed
from research.phase import clock_policy, contexts
from research.pressure import pressure_target
from timing import SPEEDS, Lookup, scale

REDUCTIONS = (0, 25, 50, 75, 100)


def ordinary(j, label, legal):
    return 30 <= j < 70 and label in (1, 2) and legal > 1


def candidate_reduction(line):
    return 50 if (line["base"], line["inc"]) in ((60, 0), (120, 1)) else 0


def adjust(line, j, label, left, raw, styled, typical, reductions=REDUCTIONS):
    """One row per reduction. Only fast players have a discount."""
    base, inc = line["base"], line["inc"]
    policy = clock_policy(line)
    bank = left - inc
    safe = bank >= base * policy.start
    if label in (3, 6):
        # Unchanged fast_only long-think exception, including endgames.
        chosen = np.where(safe & (raw >= 3 * typical), np.maximum(styled, raw), styled)
    elif ordinary(j, label, line["turns"][j][1]):
        shift = np.asarray(reductions).reshape((-1,) + (1,) * (styled.ndim - 1)) / 100
        chosen = styled + np.where(safe, shift * np.maximum(0, raw - styled), 0)
    else:
        chosen = styled
    return pressure_target(left, raw, chosen, base, inc, policy.start, policy.floor)


def replay(model, line, labels, validation, reductions=None, *, opening_through=0):
    if reductions is None:
        reductions = (candidate_reduction(line),)
    policy = clock_policy(line)
    typical = scale(model.knots, line["base"], line["inc"])
    clocks, styles, low = {}, {}, {}
    live16 = []

    def target(j, clock, raw, styled):
        return adjust(line, j, labels[j], clock, raw, styled, typical, reductions)

    def record(j, clock, spent, live, speed):
        side = j % 2
        styles[side] = speed
        after = clock - spent
        if side not in low:
            low[side] = np.zeros_like(live)
        low[side] |= live & (after <= 5)
        if j < 30:
            assert (after == after[:1]).all() and (live == live[:1]).all()
        if j == 29:
            live16.append(live[0].copy())
        clocks.setdefault(side, []).append(after)

    summary, flags = simulate(
        model,
        line,
        [735, int(validation), line["id"]],
        [policy.budget] * len(reductions),
        adjust=target,
        record=record,
        return_flags=True,
        opening_through=opening_through,
    )
    return summary, flags, styles, clocks, live16, low


def pace(model, line, labels, side, c):
    """Expected seconds at human clocks on completed moves. No game outcome inputs."""
    base, inc = line["base"], line["inc"]
    typical = scale(model.knots, base, inc)
    policy = clock_policy(line)
    factors = np.array(list(SPEEDS.values())[:2])[None, :, None]
    for n in range(15, min(35, len(c) - 1)):
        left = c[n]
        if left <= 0:
            continue
        j = 2 * n + side
        draws, weights = histogram(model, line, j, left)
        raw = np.broadcast_to(draws, (len(REDUCTIONS), 2, len(draws)))
        post = adjust(line, j, labels[j], left, raw, raw * factors, typical)
        expected = np.minimum(left, bill(left, post, policy)) @ weights
        band = None
        if (
            labels[j] in (1, 2, 3)
            and line["turns"][j][1] > 1
            and left - inc >= base * policy.start
        ):
            band = BANDS[labels[j] - 1]
        yield band, left + inc - c[n + 1], expected


def describe_clocks(rows):
    """Compare the full remaining-clock distributions at equal weight per line."""
    human = np.array([h for h, _ in rows])
    bot = np.concatenate([b for _, b in rows], axis=1)
    reference = np.repeat(np.sort(human), rows[0][1].shape[1])
    distance = abs(np.sort(bot, axis=1) - reference).mean(axis=1)
    for pct, draws, gap in zip(REDUCTIONS, bot, distance, strict=True):
        yield [
            pct,
            len(rows),
            *np.round([human.mean(), draws.mean(), human.std(), draws.std(), gap], 4),
        ]


def study(root, split, model, cuts):
    clocks = defaultdict(list)
    usage = defaultdict(list)
    outcomes = defaultdict(lambda: np.zeros((len(REDUCTIONS), 3), int))
    human = defaultdict(lambda: np.zeros(3, int))
    for game, line in lines(root, split):
        tc = game["tc"]
        assert tc in CONTROLS
        base, inc = game["base"], game["inc"]
        labels = contexts(game, line)
        _, flags, styles, history, live16, low = replay(
            model, line, labels, split == "validation", REDUCTIONS
        )
        if not live16:
            continue
        cutoff = cuts[tc][1]
        for side in (0, 1):
            c = np.asarray(game["clocks"][side::2])
            banks = np.stack(history[side])
            assert len(banks) == len(c) - 1
            survived = np.logical_and.accumulate(banks > 0, axis=0)
            observed = live16[0] & (
                base + 15 * inc - np.rint(banks[14, 0] + inc) < cutoff
            )
            masks = {"observed-fast": observed}
            band = np.searchsorted(cuts[tc], elapsed(game, 15)[side], side="right")
            if band < 2:
                lost = game["flag"] and len(game["clocks"]) % 2 == side
                human[tc] += [1, ((c[1:] - inc) <= 5).any(), lost]
                for k in (16, 26, 36, 46):
                    if k <= len(c):
                        left = np.where(survived[k - 2], banks[k - 2] + inc, 0)
                        for i in range(2):
                            row = (c[k - 1], left[:, styles[side] == i])
                            clocks[tc, "pooled", STYLES[i], k].append(row)
                            if i == band:
                                clocks[tc, "same-speed", STYLES[i], k].append(row)
                for complexity, duration, expected in pace(
                    model, line, labels, side, c
                ):
                    usage[tc, "all"].append((duration, expected))
                    usage[tc, STYLES[band]].append((duration, expected))
                    if complexity:
                        usage[tc, complexity].append((duration, expected))
                    if complexity in ("low", "medium"):
                        usage[tc, "ordinary"].append((duration, expected))
                masks.update({STYLES[i]: styles[side] == i for i in range(2)})
            for cohort, mask in masks.items():
                outcomes[tc, cohort][:, 0] += mask.sum()
                outcomes[tc, cohort][:, 1] += low[side][:, mask].sum(axis=1)
                outcomes[tc, cohort][:, 2] += flags[side][:, mask].sum(axis=1)
    return clocks, usage, outcomes, human


def report(root):
    model = Lookup.load("models/enhanced.json")
    cuts = cutoffs(observe(root, "calibration"), 15)
    checkpoint, turns, risk = [], [], []
    for split in ("calibration", "validation"):
        clocks, usage, outcomes, human = study(root, split, model, cuts)
        for key, rows in sorted(clocks.items()):
            checkpoint.extend([split, *key, *r] for r in describe_clocks(rows))
        for (tc, view), rows in sorted(usage.items()):
            mean = np.mean([h for h, _ in rows])
            for pct, values in zip(
                REDUCTIONS, np.mean([b for _, b in rows], axis=0), strict=True
            ):
                turns.append(
                    [split, tc, view, pct, len(rows), *np.round([mean, *values], 5)]
                )
        for (tc, group), values in sorted(outcomes.items()):
            for pct, bot in zip(REDUCTIONS, values, strict=True):
                risk.append([split, tc, group, pct, *human[tc], *bot])
    write(
        "discount-clocks",
        "split clock humans speed move reduction_pct human_sides human_s bot_s human_sd bot_sd distribution_gap_s",
        checkpoint,
    )
    write(
        "discount-pace",
        "split clock moves reduction_pct turns human_s very_fast_s fast_s",
        turns,
    )
    write(
        "discount-risk",
        "split clock cohort reduction_pct human_sides human_low human_flags bot_sides bot_low bot_flags",
        risk,
    )


if __name__ == "__main__":
    root = Path(sys.argv[1])
    if sys.argv[2:] == ["--prepare"]:
        (root / "bullet-calibration.json").write_text(
            json.dumps([g for _, g in sample(root, "calibration")])
        )
    else:
        report(root)
