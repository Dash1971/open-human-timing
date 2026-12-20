"""Sensitivity to censoring and to variation between games, without refitting."""

import json
from copy import copy

import chess
import numpy as np

from rhythm import ambiguity, phase, stage
from study.bullet_eval import BASE, CHOSEN, DIR, candidate, groups, observed, replay
from study.bullet_results import save


def extend(b, suffixes):
    # Append only legal post-record positions. The decision at the human
    # flag is already in b, so preserve the entire original random stream.
    x = copy(b)
    rng = np.random.default_rng(271828)
    rows = []
    for i, g in enumerate(b.records):
        if not b.flags[i]:
            assert i not in suffixes
            continue
        extra = suffixes[i]
        board = chess.Board()
        for m in g["moves"]:
            board.push_uci(m)
        board.push_uci(extra["suffix"][0])
        for (h, n), m in zip(extra["turns"], extra["suffix"][1:], strict=True):
            assert board.legal_moves.count() == n
            ply = board.ply()
            material = (
                (board.bishops | board.knights).bit_count()
                + 2 * board.rooks.bit_count()
                + 4 * board.queens.bit_count()
            )
            rows.append(
                [i, ply - 2, n, stage(ply), phase(ply, material), ambiguity(h, n)]
            )
            board.push_uci(m)
        assert (
            (extra["stop"] == "limit" and len(extra["suffix"]) == 101)
            or board.is_game_over()
            or board.is_repetition(3)
            or board.is_fifty_moves()
        )
    for key, v in zip(
        ("id", "j", "legal", "stage", "phase", "level"), np.asarray(rows).T, strict=True
    ):
        setattr(x, key, np.concatenate((getattr(b, key), v)))
    x.played = np.ones(len(x.j), dtype=bool)
    x.step = [np.flatnonzero(x.j == j) for j in range(max(x.j) + 1)]
    x.draws = np.vstack((b.draws, rng.random((len(rows), b.draws.shape[1]))))
    # Explicitly update only the target function. The checkpoint cohort
    # stays at the observed line lengths and is not used for this test.
    from study.bullet_eval import TABLE

    x.raw = x.targets(TABLE)
    return x


def continuations():
    records = [json.loads(s) for s in (DIR / "fresh.jsonl").read_text().splitlines()]
    extra = {
        r["index"]: r
        for r in map(json.loads, (DIR / "continuations.jsonl").read_text().splitlines())
    }
    assert set(extra) == {
        i for i, g in enumerate(records) if g["ending"] == "outoftime"
    }
    out = []
    for b in groups("fresh"):
        idx = [i for i, r in enumerate(records) if r["tc"] == b.tc]
        assert b.records == [records[i] for i in idx]
        x = extend(b, {j: extra[i] for j, i in enumerate(idx) if i in extra})
        for name, config in [("v2", BASE), ("trial", CHOSEN[b.tc])]:
            for guard in [False, True]:
                f = replay(x, candidate(x, config), guard)[0]
                fixed = replay(b, candidate(b, config), guard)[0]
                assert np.array_equal(np.where(f < b.turns[:, None], f, -1), fixed)
                for moves in [0, 2, 5, 10, 20, 50]:
                    flag = (f >= 0) & (f < b.turns[:, None] + moves * 2)
                    out.append(
                        [
                            b.tc,
                            name,
                            int(guard),
                            moves,
                            b.flags.mean(),
                            flag.mean(),
                            np.mean(flag[b.flags]),
                            np.mean(flag[~b.flags]),
                        ]
                    )
    save(
        "continuation",
        "control policy guard extra_moves human_flag bot_flag on_flagged_lines on_other_lines",
        out,
    )


def histograms(value, ids, n, width):
    bins = np.rint(value * 100).astype(int)
    hist = np.bincount(ids * width + bins, minlength=n * width).reshape(n, width)
    stats = np.stack(
        [
            np.bincount(ids, weights=w, minlength=n)
            for w in (np.ones_like(value), value, value**2)
        ],
        axis=1,
    )
    return hist.astype(float), stats


def bootstrap():
    out = []
    for b in groups("fresh"):
        n = len(b.records)
        weights = (
            np.random.default_rng(77120)
            .multinomial(n, np.full(n, 1 / n), size=2000)
            .astype(float)
        )
        weights = np.vstack((np.ones(n), weights))
        samples = [observed(b, candidate(b, c)) for c in [BASE, CHOSEN[b.tc]]]
        change = np.zeros((len(weights), 2))
        for phaseid in range(3):
            mask = b.phase == phaseid
            actual = mask & b.played
            sets = [(np.maximum(b.duration_s[actual], 0), b.id[actual])]
            for t, lost in samples:
                valid = mask[:, None] & ~lost
                sets.append((t[valid], np.broadcast_to(b.id[:, None], t.shape)[valid]))
            width = 2 + int(100 * max(x.max() for x, _ in sets))
            inputs = [histograms(x, i, n, width) for x, i in sets]
            for a in range(0, len(weights), 80):
                w = weights[a : a + 80]

                def distribution(hist, stats, w=w):
                    count, tot, sq = (w @ stats).T
                    return np.cumsum(w @ hist, axis=1) / count[:, None], np.sqrt(
                        np.maximum(0, sq / count - (tot / count) ** 2)
                    )

                ref, sd = distribution(*inputs[0])
                for sign, pair in zip([-1, 1], inputs[1:]):
                    c, s = distribution(*pair)
                    change[a : a + 80] += (
                        sign
                        * np.column_stack((abs(c - ref).sum(axis=1) / 100, abs(s - sd)))
                        / 3
                    )
        for name, v in zip(["w1", "sd_error"], change.T):
            out.append([b.tc, name, v[0], *np.quantile(v[1:], [0.025, 0.975])])
    save("timing-intervals", "control metric trial_minus_v2 lo hi", out)


if __name__ == "__main__":
    bootstrap()
    continuations()
