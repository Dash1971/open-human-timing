"""Replay opening clock fullness on fresh, player-disjoint Bullet lines."""

import hashlib
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

from research.bullet import CONTROLS, bill, histogram, write
from research.bullet_middle import adjust, candidate_reduction, replay
from research.guard_replay import STYLES, load_lines, lookup_fraction
from research.human import export
from research.pace_check import cutoffs, elapsed
from research.phase import clock_policy, contexts
from research.sample import FRESH_BULLET, games
from timing import SPEEDS, Lookup, scale

ENDS = (0, 10, 16)
SAMPLE = "3ae81bcb42de55033435a7e8b5a80b2b06045aa79266838ffec9e45908c74778"


def prepare(root):
    used = set()
    for month in ("09", "10", "11"):
        previous = list(games(root / f"{month}.zst", month, used))
        if month == "10":
            cuts = cutoffs(previous, 15)
            frozen = {tc: cuts[tc].tolist() for tc in CONTROLS}
            print("October cutoffs", frozen, flush=True)
            (root / "cuts.json").write_text(json.dumps(frozen))
    assert len(used) == 2 * (1152 + 456 + 440)
    ids, sample = [], []

    def record(h):
        ids.append(
            h["Site"].split("/")[-1] if h["Termination"] == "Time forfeit" else None
        )

    for month in FRESH_BULLET:
        for g in games(root / f"{month}.zst", month, used, on_selected=record):
            g.update(month=month, extra_turn=bool(ids[-1]))
            sample.append(g)
    assert len(sample) == len(ids) == 360 and len(used) == 2 * (2048 + 360)
    payload = json.dumps(sample).encode()
    assert hashlib.sha256(payload).hexdigest() == SAMPLE
    (root / "fresh.json").write_bytes(payload)
    (root / "fresh-ids.json").write_text(json.dumps(ids))
    export({key for key in ids if key}, root / "status.json")


def compare(rows):
    """Equal weight per human side, paired uncertainty by game."""
    game_ids, humans, draws = zip(*rows, strict=True)
    human = np.array(humans)
    bot = np.stack(draws)  # side, policy, repeat
    ordered = np.sort(bot.transpose(1, 0, 2).reshape(len(ENDS), -1))
    gap = abs(ordered - np.repeat(np.sort(human), bot.shape[-1])).mean(axis=1)
    # Absolute error of each position sequence's mean clock, not individual draws.
    error = abs(bot.mean(axis=2) - human[:, None])
    games, index = np.unique(game_ids, return_inverse=True)
    rng = np.random.default_rng(4521)
    weights = rng.multinomial(
        len(games), np.full(len(games), 1 / len(games)), size=2000
    )[:, index]
    change = weights @ (error - error[:, :1]) / weights.sum(axis=1, keepdims=True)
    intervals = np.quantile(change, [0.025, 0.975], axis=0)
    for i, end in enumerate(ENDS):
        yield [
            end,
            len(rows),
            *np.round(
                [
                    human.mean(),
                    bot[:, i].mean(),
                    gap[i],
                    error[:, i].mean(),
                    (error[:, i] - error[:, 0]).mean(),
                    *intervals[:, i],
                ],
                4,
            ),
        ]


def same_clock(model, game, line, labels, pace, followup, cuts):
    """At a human clock, integrate every duration for the five personalities."""
    base, inc = line["base"], line["inc"]
    typical = scale(model.knots, base, inc)
    factors = np.array(list(SPEEDS.values()))[:, None]
    clocks = game["clocks"]
    for j, left in enumerate(clocks[: min(50, len(clocks) - 2)]):
        if left <= 0:
            continue
        window = "02-05" if j < 8 else "06-10" if j < 18 else "11-16"
        fraction = lookup_fraction(left, base, inc, j, 16)
        # The synthetic clock selects a histogram only. Bill the actual clock.
        draws, old = histogram(model, line, j, left)
        _, new = histogram(model, line, j, fraction * (base + 40 * inc))
        raw = np.broadcast_to(draws, (5, len(draws)))
        target = adjust(
            line,
            j,
            labels[j],
            left,
            raw[None],
            (raw * factors)[None],
            typical,
            (candidate_reduction(line),),
        )[0]
        due = np.minimum(left, bill(left, target, clock_policy(line)))
        if j >= 30:
            band = np.searchsorted(
                cuts[game["tc"]], elapsed(game, 15)[j % 2], side="right"
            )
            followup[game["tc"], STYLES[band]].append(
                (left + inc - clocks[j + 2], due[band] @ old)
            )
            continue
        due = due.mean(axis=0)
        if not inc:
            np.testing.assert_array_equal(new, old)
        values = (left + inc - clocks[j + 2], due @ old, due @ new)
        for group in (
            "all",
            "spent-over-35pct" if fraction < 0.65 else "spent-at-most-35pct",
        ):
            pace[game["tc"], window, group].append(values)


def report(root):
    payload = (root / "fresh.json").read_bytes()
    assert hashlib.sha256(payload).hexdigest() == SAMPLE
    cuts = json.loads((root / "cuts.json").read_text())
    model = Lookup.load("models/enhanced.json")
    clocks, outcomes, pace = defaultdict(list), defaultdict(list), defaultdict(list)
    followup = defaultdict(list)
    for game, line in zip(json.loads(payload), load_lines(root, "fresh"), strict=True):
        labels = contexts(game, line)
        same_clock(model, game, line, labels, pace, followup, cuts)
        tc = game["tc"]
        line["id"] += 10000  # don't reuse the previous sample's random streams
        trials = [
            replay(model, line, labels, True, opening_through=end) for end in ENDS
        ]
        # Each personality occupies 2/5 seats per game on average. Its
        # per-side flag probability times 2/5 is its share of all games lost.
        risk = np.stack(
            [np.r_[t[0][0, 0, 2:4], t[0][0, 1:, 3] * 2 / len(STYLES)] for t in trials]
        )
        np.testing.assert_allclose(risk[:, 2:].sum(axis=1), risk[:, 1])
        if not game["inc"]:
            for t in trials[1:]:
                np.testing.assert_array_equal(t[0], trials[0][0])
                np.testing.assert_array_equal(t[1], trials[0][1])
        low = min(game["clocks"][2:]) - game["inc"] <= 5
        months = (game["month"], "both")
        for month in months:
            outcomes[tc, month].append(np.r_[low, line["flag"], risk.ravel()])
        for side in (0, 1):
            c = game["clocks"][side::2]
            banks = np.stack([np.stack(t[3][side])[:, 0] for t in trials], axis=1)
            assert len(banks) == len(c) - 1
            if not game["inc"]:
                assert (banks == banks[:, :1]).all()
            remaining = np.where(
                np.logical_and.accumulate(banks > 0, axis=0), banks + line["inc"], 0
            )
            if len(game["clocks"]) >= 32:
                band = np.searchsorted(cuts[tc], elapsed(game, 15)[side], side="right")
                mask = trials[0][2][side] == band
            for k in (5, 10, 16, 26, 36):
                if len(game["clocks"]) < 2 * k:
                    continue
                row = (line["id"], c[k - 1])
                for month in months:
                    clocks[tc, month, "all", k].append((*row, remaining[k - 2]))
                if len(game["clocks"]) >= 32:
                    clocks[tc, "both", STYLES[band], k].append(
                        (*row, remaining[k - 2][:, mask])
                    )
    write(
        "fullness-followup",
        "control speed turns_17_26 human_s bot_s",
        [
            [*key, len(values), *np.round(np.mean(values, axis=0), 4)]
            for key, values in sorted(followup.items())
        ],
    )
    write(
        "fullness-pace",
        "control moves group turns human_s baseline_s opening_s",
        [
            [*key, len(values), *np.round(np.mean(values, axis=0), 4)]
            for key, values in sorted(pace.items())
        ],
    )
    write(
        "fullness-clocks",
        "control month group move through sides human_s bot_s distribution_gap_s mae_s mae_change_s ci_low_s ci_high_s",
        [[*key, *r] for key, rows in sorted(clocks.items()) for r in compare(rows)],
    )
    risk_rows = []
    for key, rows in sorted(outcomes.items()):
        means = np.mean(rows, axis=0) * 100
        for end, values in zip(ENDS, means[2:].reshape(len(ENDS), -1), strict=True):
            risk_rows.append(
                [*key, end, len(rows), *np.round([*means[:2], *values], 4)]
            )
    write(
        "fullness-risk",
        "control month through games human_low_pct human_flag_pct bot_low_pct bot_flag_pct "
        + " ".join(f"{s}_flag_pp" for s in STYLES),
        risk_rows,
    )


if __name__ == "__main__":
    (prepare if sys.argv[2:] == ["--prepare"] else report)(Path(sys.argv[1]))
