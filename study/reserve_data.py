"""Clock audit for the original split and independent non-Bullet replication."""

import sys
from pathlib import Path

from study.bullet_data import FRESH, TC, export, pack, prepare
from study.collect import CONTROLS, collect

OTHER = [c for c in CONTROLS if c not in TC]
OUT = Path("study/reserve")

if __name__ == "__main__":
    root, action = Path(sys.argv[1]), sys.argv[2]
    if action == "original":
        prepare(root, False)
    elif action == "old-clocks":
        export(root, False, OTHER)
        pack(root, False, OTHER, OUT / "clocks.jsonl")
    elif action == "fresh":
        prepare(root, True)
        used = FRESH[-1]
        limits = dict.fromkeys(OTHER, 8)
        limits["300+2"] = 220
        for month in FRESH:
            collect(root, month, bullet=True, previous=used, quotas=limits)
            used = month
        export(root, True, OTHER)
    elif action == "pack":
        pack(root, True, OTHER, OUT / "fresh.jsonl")
    else:
        raise ValueError(action)
