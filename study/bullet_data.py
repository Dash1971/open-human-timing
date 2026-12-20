"""Read the public game clock exports in batches. Publish no names or game IDs."""

import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path

from study.collect import collect
from study.fit import DATA, games

FRESH = [f"2025-{m:02}" for m in (3, 6, 9, 12, 1, 2, 4, 5, 7, 8, 10, 11)]
OLD = [f"{m:02}" for m in range(1, 7)]
TC = ["60+0", "60+1", "120+1"]
DIR = DATA.parent / "bullet"


def prepare(root, fresh):
    prev = None
    checks = {
        name: digest
        for digest, name in (
            line.split() for line in (DIR / "archives.sha256").read_text().splitlines()
        )
    }
    for m in FRESH if fresh else OLD:
        if fresh:
            src = root / (m + ".zst")
            assert hashlib.sha256(src.read_bytes()).hexdigest() == checks[src.name]
        collect(root, m, bullet=fresh, previous=prev, record_ids=True)
        prev = m


def load(root, m, what):
    return json.loads((root / f"{m}{what}.json").read_text())


def export(root, fresh, controls=TC, *, months=None):
    months = months or (FRESH if fresh else OLD)
    todo = [
        key
        for m in months
        for g, key in zip(load(root, m, ""), load(root, m, "-ids"), strict=True)
        if g["tc"] in controls
    ]
    audit = {}
    for i in range(0, len(todo), 200):
        if i:
            time.sleep(2)
        batch = todo[i : i + 200]
        out = subprocess.check_output(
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
                "https://lichess.org/api/games/export/_ids?moves=true&clocks=true&evals=false&opening=false",
            ],
            input=",".join(batch).encode(),
        )
        for line in out.splitlines():
            if not line.strip():
                continue
            g = json.loads(line)
            assert g["id"] in batch
            audit[g["id"]] = [g["status"], g["clocks"]]
        print("Public clock records", len(audit), flush=True)
    assert set(audit) == set(todo)
    (root / ("fresh.json" if fresh else "old.json")).write_text(json.dumps(audit))


def pack(root, fresh, controls=TC, dest=None, *, months=None):
    audit = load(root, "fresh" if fresh else "old", "")
    previous = iter(
        g for s in ["train", "dev", "test"] for g in games(s) if g["tc"] in controls
    )
    dest = dest or DIR / ("fresh.jsonl" if fresh else "calibration.jsonl")
    with dest.open("w") as out:
        for m in months or (FRESH if fresh else OLD):
            rows = load(root, m, "")
            if fresh:
                with (root / f"{m}-replay.jsonl").open() as f:
                    features = [json.loads(x) for x in f]
                assert len(features) == len(rows)
            for i, (r, key) in enumerate(zip(rows, load(root, m, "-ids"), strict=True)):
                if r["tc"] not in controls:
                    continue
                status, c = audit[key]
                # A terminal reading can follow the last completed move, including
                # a final zero on a flag. Keep one reading per completed ply.
                nplayed = len(r["moves"])
                assert len(c) in (nplayed, nplayed + 1)
                c = c[:nplayed]
                assert max(abs(a * 100 - b) for a, b in zip(r["clocks"], c)) <= 50
                forfeited = r.pop("extra_turn")
                ending = status if forfeited else "normal"
                assert ending in ("normal", "outoftime", "timeout")
                if fresh:
                    f = features[i]
                    assert i == f["id"] and all(
                        r[k] == f[k] for k in ("base", "inc", "ratings")
                    )
                    r["ending"] = ending
                    n = len(c) - 2 + int(ending == "outoftime")
                    r["turns"] = [[round(h, 5), count] for h, count in f["turns"][:n]]
                    assert len(r["turns"]) == n
                    row = r
                else:
                    g = next(previous)
                    assert g["ending"] == ending and all(r[k] == g[k] for k in r)
                    row = {"month": m, "tc": g["tc"]}
                row["cs"] = c
                print(json.dumps(row, separators=(",", ":")), file=out)
    if not fresh:
        assert next(previous, None) is None


if __name__ == "__main__":
    method, folder, split = sys.argv[1:]
    assert split in ("fresh", "calibration")
    {"prepare": prepare, "export": export, "pack": pack}[method](
        Path(folder), split == "fresh"
    )
