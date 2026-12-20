"""Rebuild the four-way, single-position comparison with observed clocks."""

import csv
import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np

from study.tempo_fit import MODEL, ROOT, P, Z, sampler
from tempo import ambiguity, phase, stage

POOLS = ["bullet", "blitz", "rapid"]


def crps(times, observed):
    n = times.shape[1]
    ordered = np.sort(times, axis=1)
    return np.mean(
        np.abs(ordered - observed[:, None])
        - ordered * ((2 * np.arange(n) + 1) / n - 1),
        axis=1,
    )


def forecast(rows, tc, rng, table):
    n = 10000
    base, inc = map(int, tc.split("+"))
    for i in range(0, len(rows), 24):
        batch = rows[i : i + 24]

        def col(key, dtype=int, batch=batch):
            return np.array([r[key] for r in batch], dtype=dtype)

        ply = col("ply")
        legal = col("legal")
        ph = np.array(list(map(phase, ply, col("material"))))
        period = np.where(ph == 2, 5, list(map(stage, ply)))
        level = np.array(list(map(ambiguity, col("entropy", float), legal)))
        s = len(batch)
        turn, game, block = (rng.random((s, n)) for _ in range(3))
        noise = tuple(
            np.interp(u, P, Z) for u in ((game + np.arange(n) % 5) / 5, block, turn)
        )
        b = SimpleNamespace(
            tc=tc,
            inc=inc,
            unit=(base + 40 * inc) / 40,
            j=ply - 2,
            phase=ph,
            period=period,
            level=level,
            legal=legal,
            noise=noise,
        )
        times = sampler(b, table, table["rules"][tc])(
            np.arange(s), col("left", float)[:, None]
        )
        yield from zip(times.mean(axis=1), crps(times, col("observed", float)))


def main():
    with (ROOT / "positions.csv").open() as f:
        rows = list(csv.DictReader(f))
    with Path("results/comparison.csv").open() as f:
        old = {(r["group"], r["method"]): r for r in csv.DictReader(f)}
    mobile = np.array(json.loads((ROOT / "mobile.json").read_text()))
    table = json.loads(MODEL.read_text())
    rng = np.random.default_rng(8055)
    controls = sorted(
        {r["control"] for r in rows}, key=lambda t: tuple(map(int, t.split("+")))
    )
    for tc in controls:
        base, inc = map(int, tc.split("+"))
        tier = int(base + 40 * inc >= 180) + int(base + 40 * inc >= 480)
        batch = [r for r in rows if r["control"] == tc]
        observed = np.array([float(r["observed"]) for r in batch])
        errors = crps(mobile[tier : tier + 1], observed)
        for r, (mean, error), m in zip(
            batch, forecast(batch, tc, rng, table), errors, strict=True
        ):
            r.update(
                pool=POOLS[tier],
                tempo=mean,
                tempo_crps=error,
                mobile=mobile[tier].mean(),
                mobile_crps=m,
            )

    with (ROOT / "comparison.csv").open("w") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow(
            [
                "control",
                "games",
                "positions",
                "human",
                "tempo",
                "ponder",
                "mute",
                "mobile",
                "tempo_crps",
                "ponder_crps",
                "mute_crps",
                "mobile_crps",
            ]
        )
        for key in ["all", *POOLS, *controls]:
            group = [r for r in rows if key in ("all", r["control"], r["pool"])]

            def avg(k, group=group):
                return round(np.mean([float(r[k]) for r in group]), 6)

            a, b = old[key, "current"], old[key, "ponder"]
            assert len(group) == int(a["moves"]) == int(b["moves"])
            assert len({r["game"] for r in group}) == int(a["games"])
            assert abs(avg("observed") - float(a["human_mean"])) < 0.00001
            out.writerow(
                [
                    key,
                    a["games"],
                    len(group),
                    avg("observed"),
                    avg("tempo"),
                    b["raw_mean"],
                    a["raw_mean"],
                    avg("mobile"),
                    avg("tempo_crps"),
                    b["raw_crps"],
                    a["raw_crps"],
                    avg("mobile_crps"),
                ]
            )


if __name__ == "__main__":
    main()
