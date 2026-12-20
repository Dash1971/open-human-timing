"""Measure public Lichess flags. PGN alone conflates two termination states."""

import collections
import csv
import hashlib
import json
import random
import re
import subprocess
import sys
import time
from pathlib import Path

from research.replay import tier
from research.sample import EXTRA, HASHES, TRAIN, games

CONTROLS = TRAIN + EXTRA
LIMIT = 180


def population(root):
    """Rated games matching the main controls. One entry per game, including repeat players."""
    groups = collections.defaultdict(dict)
    timing = {}
    for month, digest in HASHES.items():
        file = root / (month + ".zst")
        assert hashlib.sha256(file.read_bytes()).hexdigest() == digest
        data = subprocess.run(["zstd", "-dc", file], capture_output=True, check=False)
        for block in data.stdout.decode(errors="replace").split('[Event "')[1:-1]:
            head, _, body = block.partition("\n\n")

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
            clocks = re.findall(r"\[%clk (\d+):(\d+):(\d+)\]", body)
            if len(clocks) < 12:
                continue
            game = h["Site"].split("/")[-1]
            assert re.fullmatch(r"[A-Za-z0-9]{8}", game)
            times = [int(a) * 3600 + int(b) * 60 + int(c) for a, b, c in clocks]
            inc = int(tc.split("+")[1])
            # PGN has one clock per completed ply. In a flag the side
            # about to move last played two plies from the end.
            timing[game] = (times[-2] - inc, min(times[2:]) - inc)
            if re.match(r'Rated (Bullet|Blitz|Rapid) game"', head):
                groups[tc][game] = h["Termination"] == "Time forfeit"
    return groups, timing


def matched(root):
    out = collections.defaultdict(dict)
    used = set()

    def keep(h):
        out[h["TimeControl"]][h["Site"].split("/")[-1]] = (
            h["Termination"] == "Time forfeit"
        )

    list(games(root / "09.zst", "09", used))
    rows = list(games(root / "10.zst", "10", used, on_selected=keep))
    assert (
        hashlib.sha256(json.dumps(rows).encode()).hexdigest()
        == "f3d103a8942a8cc6142fd9532b34b4b5e92b57ef040472b20336f0124b2547cb"
    )
    return out


def select(groups, limit):
    rng = random.Random(330)
    sampled = {}
    for c in CONTROLS:
        ids = sorted(g for g, flag in groups[c].items() if flag)
        sampled[c] = rng.sample(ids, min(len(ids), limit))
    return sampled


def export(ids, cache):
    # Read-only export. Fetch sequentially and cache only the status.
    seen = json.loads(cache.read_text()) if cache.exists() else {}
    todo = sorted(set(ids) - seen.keys())
    for i in range(0, len(todo), 300):
        batch = todo[i : i + 300]
        if i:
            time.sleep(2)
        body = subprocess.run(
            [
                "curl",
                "-fsS",
                "--max-time",
                "150",
                "-H",
                "Content-Type: text/plain",
                "-H",
                "Accept: application/x-ndjson",
                "--data-binary",
                "@-",
                "https://lichess.org/api/games/export/_ids?moves=false&clocks=false&evals=false&opening=false",
            ],
            input=",".join(batch),
            capture_output=True,
            text=True,
            check=True,
        ).stdout
        for line in body.splitlines():
            if not line.strip():
                continue
            obj = json.loads(line)
            assert obj["id"] in batch
            assert obj["status"] in ("outoftime", "timeout")
            seen[obj["id"]] = obj["status"]
        cache.write_text(json.dumps(seen))
        print(
            "Audited",
            len(seen),
            "missing in batch",
            len(set(batch) - seen.keys()),
            flush=True,
        )
    assert set(ids) <= seen.keys()
    return seen


def summarize(groups, checks, status, timing):
    totals = collections.defaultdict(collections.Counter)
    for c, group in groups.items():
        audited = checks[c]
        flags = [g for g in audited if status[g] == "outoftime"]
        n = sum(group.values())
        weight = n / len(audited) if n else 0
        counts = collections.Counter(
            games=len(group),
            forfeits=n,
            audited=len(audited),
            confirmed=len(flags),
            flags=weight * len(flags),
            low_flags=weight * sum(timing[g][0] <= 5 for g in flags),
            long_final=weight
            * sum(timing[g][0] + int(c.split("+")[1]) >= 60 for g in flags),
            low_clock=sum(timing[g][1] <= 5 for g in group),
        )
        for label in (c, tier(*map(int, c.split("+")))[0], "all"):
            totals[label].update(counts)
    return totals


def main(root, fetch):
    wide, timing = population(root)
    exact = matched(root)
    checks = {"matched": select(exact, 456), "broad": select(wide, LIMIT)}
    ids = {i for group in checks.values() for sub in group.values() for i in sub}
    cache = root / "status.json"
    status = export(ids, cache) if fetch else json.loads(cache.read_text())
    assert set(ids) <= status.keys() and set(status.values()) <= {
        "timeout",
        "outoftime",
    }
    print(len(ids), "unique statuses")
    with open("results/human.csv", "w", newline="") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow(
            [
                "sample",
                "group",
                "games",
                "pgn_time_forfeits",
                "audited",
                "audited_outoftime",
                "flag_pct",
                "disconnect_pct",
                "flag_after_low_pct",
                "ever_low_pct",
                "flag_from_60s_pct",
            ]
        )
        for name, groups in [("broad", wide), ("matched", exact)]:
            sums = summarize(groups, checks[name], status, timing)
            for label in ("all", "bullet", "blitz", "rapid", *CONTROLS):
                x = sums[label]
                out.writerow(
                    [
                        name,
                        label,
                        x["games"],
                        x["forfeits"],
                        x["audited"],
                        x["confirmed"],
                        *[
                            round(100 * value / x["games"], 4)
                            for value in (
                                x["flags"],
                                x["forfeits"] - x["flags"],
                                x["low_flags"],
                                x["low_clock"],
                                x["long_final"],
                            )
                        ],
                    ]
                )


if __name__ == "__main__":
    main(Path(sys.argv[1]), sys.argv[2:] == ["--fetch"])
