"""Select frozen October and new November lines without reusing participants."""

import hashlib
import json
import sys
from pathlib import Path

from research.human import export
from research.sample import games


def prepare(root, fetch):
    used = set()
    list(games(root / "09.zst", "09", used))
    pending = set()
    for month, split in [("10", "calibration"), ("11", "validation")]:
        ids = []

        def record(h, ids=ids):
            ids.append(
                h["Site"].split("/")[-1] if h["Termination"] == "Time forfeit" else None
            )

        rows = list(
            games(
                root / (month + ".zst"),
                month,
                used,
                on_selected=record,
            )
        )
        digest = hashlib.sha256(json.dumps(rows).encode()).hexdigest()
        print(split, digest, flush=True)
        if month == "10":
            assert (
                digest
                == "f3d103a8942a8cc6142fd9532b34b4b5e92b57ef040472b20336f0124b2547cb"
            )
        else:
            assert (
                digest
                == "105af2b5e664237013efd78e8663a89bd37572ca79cc7286829b5116643b678a"
            )
        for g, key in zip(rows, ids, strict=True):
            g["extra_turn"] = bool(key)
            if key:
                pending.add(key)
        (root / (split + ".json")).write_text(json.dumps(rows))
        (root / (split + "-ids.json")).write_text(json.dumps(ids))
    cache = root / "status.json"
    status = export(pending, cache) if fetch else json.loads(cache.read_text())
    assert pending <= status.keys()


if __name__ == "__main__":
    prepare(Path(sys.argv[1]), sys.argv[2:] == ["--fetch"])
