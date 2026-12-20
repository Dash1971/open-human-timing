"""Independent time windows for the locked v3 evaluation."""

import hashlib
import sys
from pathlib import Path

from study.bullet_data import export, pack
from study.collect import CONTROLS, collect

MONTHS = [f"2024-{i:02}" for i in range(1, 13)]
OUT = Path("study/tempo")


def take(root, month):
    i = MONTHS.index(month)
    limits = dict.fromkeys(CONTROLS, 8)
    limits["60+1"] = 18
    limits["300+2"] = 220
    collect(
        root, month, bullet=True, previous=MONTHS[i - 1] if i else None, quotas=limits
    )


if __name__ == "__main__":
    root, task = Path(sys.argv[1]), sys.argv[2]
    if task in MONTHS:
        take(root, task)
    elif task == "audit":
        checks = "".join(
            f"{hashlib.sha256((root / (m + '.zst')).read_bytes()).hexdigest()}  {m}.zst\n"
            for m in MONTHS
        )
        path = OUT / "archives.sha256"
        if path.exists():
            assert path.read_text() == checks
        else:
            path.write_text(checks)
        export(root, True, CONTROLS, months=MONTHS)
    elif task == "pack":
        pack(root, True, CONTROLS, OUT / "evaluation.jsonl", months=MONTHS)
    else:
        raise ValueError(task)
