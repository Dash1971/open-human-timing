"""Additional checks after unblinding. No refitting or selection."""

import json
from copy import copy

import numpy as np

from study.bullet_eval import replay
from study.bullet_extra import extend
from study.reserve_eval import load
from study.tempo_fit import MODEL, ROOT, batches, sampler
from study.tempo_results import save, stats, summary
from study.tempo_score import FIELDS, cutoffs, score


def main():
    t = json.loads(MODEL.read_text())
    cuts = cutoffs()
    difficulty, timeline = [], []
    raw, pace, horizon = [], [], []
    names = ["v2", "independent", "no-block", "no-entropy", "guarded-v3", "v3"]
    by_name = {n: [] for n in names}
    for b in batches("test", 4):
        b.cut = cuts[b.tc]
        pars = t["rules"][b.tc]
        blind = copy(b)
        blind.level = np.where(b.legal == 1, 0, 4)
        functions = [
            b.raw,
            sampler(b, t, [0] * 5 + pars[5:]),
            sampler(b, t, pars[:2] + [0] * 3 + pars[5:]),
            sampler(blind, t, pars),
            sampler(b, t, pars),
            sampler(b, t, pars),
        ]
        keep = b.turns - b.flags >= 30
        spent = b.base + 15 * b.inc
        real = (
            spent
            - np.array([g["cs"][30:32] for g in b.records if len(g["cs"]) >= 32]) / 100
        )
        pace.append([b.tc, "human", real.size, *stats(real)])
        for name, fn in zip(names, functions, strict=True):
            v, r = score(b, fn, name == "guarded-v3")
            if name in ("v2", "v3"):
                # Include only players still making moves in each five-move window.
                for start in range(1, 51, 5):
                    move = b.j // 2 + 2
                    ix = (move >= start) & (move < start + 5)
                    h = np.maximum(0, b.duration_s[ix & b.played])
                    z = r["live"][ix]
                    z = z[z >= 0]
                    if len(h) and len(z):
                        timeline.append(
                            [
                                b.tc,
                                name,
                                max(2, start),
                                start + 4,
                                h.size,
                                z.size,
                                *stats(h),
                                *stats(z),
                            ]
                        )
            if name in ["v2", "v3", "no-entropy"]:
                for level, key in [(1, "Low"), (2, "Medium"), (3, "High")]:
                    ix = (b.phase == 1) & (b.level == level)
                    human = np.maximum(0, b.duration_s[ix & b.played])
                    sampled = r["move"][ix[:, None] & ~r["expired"]]
                    difficulty.append(
                        [b.tc, name, key, len(human), *stats(human), *stats(sampled)]
                    )
            raw.append([b.tc, name, *v, v.mean()])
            by_name[name].append((b.pool, v))
            f = r["f"][keep]
            z = (spent - r["check"][16]).transpose(0, 2, 1)[(f < 0) | (f >= 30)]
            pace.append([b.tc, name, z.size, *stats(z)])
    save(
        ROOT / "timeline.csv",
        "control model first last human_n model_n human_mean human_sd human_p10 human_p50 human_p90 human_p99 model_mean model_sd model_p10 model_p50 model_p90 model_p99",
        timeline,
    )
    for name, groups in by_name.items():
        v = summary(groups)[-1]
        raw.append(["Equal", name, *v, v.mean()])
    save(ROOT / "sensitivity.csv", "control model " + " ".join(FIELDS) + " score", raw)
    save(ROOT / "speed.csv", "control model sides mean sd p10 p50 p90 p99", pace)
    save(
        ROOT / "difficulty.csv",
        "control model choice moves human_mean human_sd human_p10 human_p50 human_p90 human_p99 model_mean model_sd model_p10 model_p50 model_p90 model_p99",
        difficulty,
    )
    # Only the 2025 set has precomputed Maia continuations.
    source = list(load("fresh"))
    for b in batches("fresh", 4):
        extra = {
            i: e for i, e in enumerate(e for g, e in source if g["tc"] == b.tc) if e
        }
        x = extend(b, extra) if any(e["turns"] for e in extra.values()) else b
        x.period = np.where(x.phase == 2, 5, x.stage)
        rules = t["rules"][b.tc]
        for name in ["v2", "v3"]:
            base = replay(b, b.raw if name == "v2" else sampler(b, t, rules))[0]
            full = replay(x, x.raw if name == "v2" else sampler(x, t, rules))[0]
            assert np.array_equal(base, np.where(full < b.turns[:, None], full, -1))
            for k in [0, 2, 5, 10, 20, 50]:
                rate = ((full >= 0) & (full < b.turns[:, None] + 2 * k)).mean()
                horizon.append([b.tc, name, k, len(extra), b.flags.mean(), rate])
    save(
        ROOT / "horizon.csv",
        "control model extra_moves endings human simulated",
        horizon,
    )


if __name__ == "__main__":
    main()
