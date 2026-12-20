"""Distinguish speed in a single game from speed in an earlier game."""

import collections
import csv
import hashlib
import json
import random
import re
import subprocess
import sys
from pathlib import Path

import numpy as np

from research.guard_replay import STYLES
from research.guard_score import POOLS, groups, observe
from research.human import CONTROLS, export
from research.replay import tier
from research.sample import HASHES


def elapsed(game, k):
    return [
        game["base"] + k * game["inc"] - x for x in game["clocks"][2 * k : 2 * k + 2]
    ]


def cutoffs(train, k):
    return {
        c: np.quantile(
            [
                x
                for g in train
                if g["tc"] == c and len(g["clocks"]) >= 2 * k + 2
                for x in elapsed(g, k)
            ],
            [0.2, 0.4, 0.6, 0.8],
        )
        for c in CONTROLS
    }


def current(root):
    train = observe(root, "calibration")
    games = observe(root, "validation")
    for k in (5, 15):
        cuts = cutoffs(train, k)
        for pool, mask in groups(games).items():
            counts = np.zeros((5, 2), int)
            for g in np.array(games)[mask]:
                if len(g["clocks"]) < 2 * k + 2:
                    continue
                for side, x in enumerate(elapsed(g, k)):
                    speed = np.searchsorted(cuts[g["tc"]], x, side="right")
                    counts[speed] += [
                        1,
                        int(g["flag"] and side == len(g["clocks"]) % 2),
                    ]
            for style, (n, lost) in zip(STYLES, counts, strict=True):
                yield [k, pool, style, n, lost, round(100 * lost / n, 4) if n else ""]


def pairs(root):
    sources = {
        **HASHES,
        "11": "fd03d80a49fe10f770d5001c1d2b983a33e3b8fc519ba6e633e8a3c45df19733",
    }
    for month, digest in sources.items():
        archive = root / f"{month}.zst"
        assert hashlib.sha256(archive.read_bytes()).hexdigest() == digest
        data = subprocess.run(
            ["zstd", "-dc", archive], capture_output=True, check=False
        )
        players = collections.defaultdict(list)
        for raw in data.stdout.decode(errors="replace").split('[Event "')[1:-1]:
            head, _, body = raw.partition("\n\n")
            if not re.match(r'Rated (Bullet|Blitz|Rapid) game"', head):
                continue
            h = dict(re.findall(r'\[(\w+) "([^"]*)"\]', head))
            tc = h.get("TimeControl")
            if (
                tc not in CONTROLS
                or h.get("Termination") not in ("Normal", "Time forfeit")
                or "FEN" in h
            ):
                continue
            if any(
                h.get(c + "Title") == "BOT"
                or not h.get(c + "Elo", "").isdigit()
                or not 600 <= int(h[c + "Elo"]) <= 2600
                for c in ("White", "Black")
            ):
                continue
            clocks = [
                int(a) * 3600 + int(b) * 60 + int(c)
                for a, b, c in re.findall(r"\[%clk (\d+):(\d+):(\d+)\]", body)
            ]
            base, inc = map(int, tc.split("+"))
            if len(clocks) < 12 or clocks[:2] != [base, base]:
                continue
            game = h["Site"].split("/")[-1]
            assert re.fullmatch(r"[A-Za-z0-9]{8}", game)
            for side, c in enumerate(("White", "Black")):
                spent = (
                    base + 15 * inc - clocks[30 + side] if len(clocks) >= 32 else None
                )
                check = h["Termination"] == "Time forfeit" and side == len(clocks) % 2
                players[(tc, h[c].casefold())].append(
                    (h["UTCDate"], h["UTCTime"], game, spent, check)
                )
        for (tc, _), games in players.items():
            if len(games) < 2:
                continue
            a, b = sorted(games)[:2]
            if a[3] is not None and a[:2] < b[:2]:
                yield tc, a[3], b[2] if b[4] else None


def selected(root):
    samples = collections.defaultdict(list)
    for tc, seconds, status in pairs(root):
        samples[tc].append((seconds, status))
    bins = collections.defaultdict(list)
    rng = random.Random(733)
    for tc, rows in sorted(samples.items()):
        # Random tie breaking only among identical whole-second paces.
        rng.shuffle(rows)
        pool = tier(*map(int, tc.split("+")))[0]
        for j, (_, key) in enumerate(sorted(rows, key=lambda r: r[0])):
            bins[pool, STYLES[5 * j // len(rows)]].append(key)
    for pool in POOLS:
        for style in STYLES:
            rows = bins[pool, style]
            yield pool, style, len(rows), rng.sample(rows, min(250, len(rows)))


def report(root):
    sample = list(selected(root))
    pending = {key for *_, row in sample for key in row if key}
    print(
        "Cases",
        [(p, s, n, len(row)) for p, s, n, row in sample],
        "status checks",
        len(pending),
        flush=True,
    )
    cache = root / "prior-status.json"
    if "--fetch" in sys.argv:
        export(pending, cache)

    status = json.loads(cache.read_text())
    assert pending <= status.keys()
    with open("results/long-prior.csv", "w", newline="") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow(
            ["pool", "speed", "eligible", "sampled", "flags", "disconnects", "flag_pct"]
        )
        for pool, style, n, row in sample:
            flags = sum(status.get(k) == "outoftime" for k in row)
            disconnects = sum(status.get(k) == "timeout" for k in row)
            out.writerow(
                [
                    pool,
                    style,
                    n,
                    len(row),
                    flags,
                    disconnects,
                    round(100 * flags / len(row), 4) if row else "",
                ]
            )
    with open("results/long-current.csv", "w", newline="") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow(["timed_moves", "group", "speed", "sides", "flags", "flag_pct"])
        out.writerows(current(root))


if __name__ == "__main__":
    report(Path(sys.argv[1]))
