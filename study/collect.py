"""Recreate the stripped public game sample. Run once per archive in month order."""

import csv
import hashlib
import io
import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

import chess.pgn

from research.human import export
from research.sample import EXTRA, TRAIN

CONTROLS = TRAIN + EXTRA


def collect(root, month, *, bullet=False, previous=None, record_ids=False, quotas=None):
    src = root / f"{month}.zst"
    assert src.stat().st_size == 16777216
    digest = hashlib.sha256(src.read_bytes()).hexdigest()
    print(month, digest, flush=True)
    checks = Path("study/data/archives.csv")
    if checks.exists() and not bullet:
        with checks.open() as f:
            assert dict(csv.reader(f))[month] == digest
    if not bullet and month != "01":
        previous = f"{int(month) - 1:02d}"
    used = (
        set((root / f"{previous}-players").read_text().splitlines())
        if previous
        else set()
    )
    limits = (
        {"60+0": 30, "60+1": 60, "120+1": 30}
        if bullet
        else dict.fromkeys(CONTROLS, 220)
    )
    if bullet and int(month[-2:]) % 3:
        limits = {"60+1": 24}
    if quotas is not None:
        limits = quotas
    ids = []
    data = subprocess.run(["zstd", "-dc", src], capture_output=True, check=False).stdout
    rows = []
    keys = []
    extra = []
    counts = Counter()
    for raw in data.decode(errors="replace").split('[Event "')[1:-1]:
        if not re.match('Rated (Bullet|Blitz|Rapid) game"', raw):
            continue
        head, _, body = raw.partition("\n\n")
        h = dict(re.findall(r'\[(\w+) "([^"]*)"\]', head))
        tc = h.get("TimeControl")
        if (
            tc not in limits
            or counts[tc] >= limits[tc]
            or "FEN" in h
            or h.get("Termination") not in ("Normal", "Time forfeit")
            or h.get("Result") == "*"
        ):
            continue
        colors = ("White", "Black")
        if any(
            h.get(c + "Title") == "BOT"
            or not h.get(c + "Elo", "").isdigit()
            or not 600 <= int(h[c + "Elo"]) <= 2600
            for c in colors
        ):
            continue
        players = {h[c].casefold() for c in colors}
        if len(players) != 2 or not players.isdisjoint(used):
            continue
        clocks = [
            3600 * int(a) + 60 * int(b) + int(c)
            for a, b, c in re.findall(r"\[%clk (\d+):(\d+):(\d+)\]", body)
        ]
        base, inc = map(int, tc.split("+"))
        if (
            len(clocks) < 12
            or clocks[:2] != [base, base]
            or any(not 0 <= x + inc - y <= x for x, y in zip(clocks, clocks[2:]))
        ):
            continue
        row = {
            "month": month,
            "tc": tc,
            "base": base,
            "inc": inc,
            "ratings": [int(h[c + "Elo"]) for c in colors],
            "clocks": clocks,
        }
        if bullet or counts[tc] < 20:
            parsed = chess.pgn.read_game(io.StringIO('[Event "' + raw))
            moves = [m.uci() for m in parsed.mainline_moves()]
            if (
                parsed.errors
                or len(moves) != len(clocks)
                or clocks != [n.clock() for n in parsed.mainline()]
            ):
                continue
            if bullet or record_ids:
                ids.append(h["Site"].split("/")[-1])
            keys.append(
                h["Site"].split("/")[-1] if h["Termination"] == "Time forfeit" else None
            )
            rows.append(row | {"moves": moves, "extra_turn": bool(keys[-1])})
        else:
            extra.append(row)
        used.update(players)
        counts[tc] += 1
    if bullet or record_ids:
        (root / f"{month}-ids.json").write_text(json.dumps(ids))
    print(month, counts, len(rows), len(extra), flush=True)
    (root / f"{month}-players").write_text("\n".join(sorted(used)))
    for suffix, content in (("", rows), ("-keys", keys), ("-extra", extra)):
        (root / f"{month}{suffix}.json").write_text(json.dumps(content))


def pack(root, through=6):
    keys = [
        json.loads((root / f"{month:02d}-keys.json").read_text())
        for month in range(1, through + 1)
    ]
    pending = {k for block in keys for k in block if k}
    status = export(pending, root / "audit.json")
    print(Counter(status[k] for k in pending))
    for split, months in (("train", (1, 2, 3)), ("dev", (4,)), ("test", (5, 6))):
        if max(months) > through:
            continue
        with (
            open(f"study/data/{split}.jsonl", "w") as out,
            open(f"study/data/{split}-clocks.jsonl", "w") as more,
        ):
            for m in months:
                month = f"{m:02d}"
                rows = json.loads((root / f"{month}.json").read_text())
                with (root / f"{month}-replay.jsonl").open() as f:
                    for i, (g, k, line) in enumerate(
                        zip(rows, keys[m - 1], f, strict=True)
                    ):
                        data = json.loads(line)
                        assert i == data["id"] and all(
                            g[q] == data[q] for q in ("base", "inc", "ratings")
                        )
                        g.pop("extra_turn")
                        g["ending"] = status[k] if k else "normal"
                        g["turns"] = [
                            [round(h, 5), n]
                            for h, n in data["turns"][
                                : len(g["moves"]) - 2 + int(g["ending"] == "outoftime")
                            ]
                        ]
                        assert len(g["turns"]) == len(g["moves"]) - 2 + int(
                            g["ending"] == "outoftime"
                        )
                        print(json.dumps(g, separators=(",", ":")), file=out)
                for row in json.loads((root / f"{month}-extra.json").read_text()):
                    print(json.dumps(row, separators=(",", ":")), file=more)


if __name__ == "__main__":
    root = Path(sys.argv[1])
    if sys.argv[2] == "pack":
        pack(root)
    else:
        collect(root, sys.argv[2])
