"""Extract clocked positions from two bounded Lichess PGN prefixes."""

import collections
import hashlib
import io
import json
import random
import re
import subprocess
import sys
from pathlib import Path

import chess.pgn

HASHES = {
    "09": "5d1f99b2d9278d265c2fa39eeea7e26b57e1cdb96da997bf83518eded105743c",
    "10": "d94605f2c029181cfb44a2f6680de65fa24eb09f90ef3cc124802935432824e9",
}
TRAIN = ("60+0", "120+1", "180+0", "180+2", "300+0", "300+3", "600+0", "900+10")
EXTRA = ("60+1", "300+2", "600+5")
FRESH_BULLET = {
    "07": "ee4fff08e9e88cbcc0e650487310d1e70910c103d26b9cfa572bb1a41a50300f",
    "08": "e35e203625af153d8a1a1b6ea9de5c33d94aa6ce5682350a8a8fc361676bcb96",
}


def games(path, month, used, *, long_games=False, on_selected=None):
    digest = (
        "fd03d80a49fe10f770d5001c1d2b983a33e3b8fc519ba6e633e8a3c45df19733"
        if month == "11"
        else (HASHES | FRESH_BULLET)[month]
    )
    assert hashlib.sha256(path.read_bytes()).hexdigest() == digest
    # The last zstd frame is deliberately truncated. Discard the last partial game.
    data = subprocess.run(["zstd", "-dc", path], capture_output=True, check=False)
    blocks = data.stdout.decode(errors="replace").split('[Event "')[1:-1]
    counts = collections.Counter()
    controls = TRAIN if month == "09" else TRAIN + EXTRA
    quota = {c: (144 if month == "09" else 24 if c in EXTRA else 48) for c in controls}
    if month == "11":
        quota["300+2"] = 8
    if month in FRESH_BULLET:
        controls = ("60+0", "60+1", "120+1")
        quota = dict.fromkeys(controls, 60)
    if long_games:
        controls = ("60+0", "180+0", "300+0", "600+0")
        quota = dict.fromkeys(controls, 6)
        # Stress cohort only. Review longest complete game records first.
        blocks.sort(key=lambda raw: raw.count("%clk"), reverse=True)
    rng = random.Random(330 + int(month))
    for raw in blocks:
        if counts == quota:
            break
        head = raw.split("\n\n")[0]
        if month in FRESH_BULLET and not head.startswith('Rated Bullet game"'):
            continue
        if long_games and raw.count("%clk") < 160:
            break
        if "tournament" in head.lower() or 'Title "BOT"' in head or 'FEN "' in head:
            continue
        match = re.search(r'\[TimeControl "([^"]+)"\]', head)
        if not match or match[1] not in controls or counts[match[1]] >= quota[match[1]]:
            continue
        tc = match[1]
        g = chess.pgn.read_game(io.StringIO('[Event "' + raw))
        h = g.headers
        if (
            g.errors
            or h.get("Termination") not in ("Normal", "Time forfeit")
            or h["Result"] == "*"
        ):
            continue
        players = [h[c].casefold() for c in ("White", "Black")]
        if any(p in used for p in players):
            continue
        ratings = [h.get(c + "Elo", "") for c in ("White", "Black")]
        if not all(r.isdigit() and 600 <= int(r) <= 2600 for r in ratings):
            continue
        base, inc = map(int, tc.split("+"))
        clocks = [n.clock() for n in g.mainline()]
        if len(clocks) < 12 or None in clocks or clocks[:2] != [base, base]:
            continue
        if any(not 0 <= a + inc - b <= a for a, b in zip(clocks, clocks[2:])):
            continue
        counts[tc] += 1
        used.update(players)
        if on_selected is not None:
            on_selected(h)
        yield {
            "tc": tc,
            "base": base,
            "inc": inc,
            "ratings": list(map(int, ratings)),
            "moves": [m.uci() for m in g.mainline_moves()],
            "clocks": clocks,
            "selected": sorted(rng.sample(range(2, len(clocks)), 10)),
        }
    print(month, counts)
    assert counts == quota


if __name__ == "__main__":
    root = Path(sys.argv[1])
    used = set()
    for month, split in (("09", "train"), ("10", "test")):
        rows = list(games(root / (month + ".zst"), month, used))
        payload = json.dumps(rows).encode()
        print(split, hashlib.sha256(payload).hexdigest())
        (root / (split + ".json")).write_bytes(payload)
    if sys.argv[2:] == ["--long"]:
        rows = list(games(root / "10.zst", "10", used, long_games=True))
        payload = json.dumps(rows).encode()
        print("long", hashlib.sha256(payload).hexdigest())
        (root / "long.json").write_bytes(payload)
