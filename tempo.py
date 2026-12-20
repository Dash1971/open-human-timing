"""Open Human Timing · Tempo v1. No dependency outside the standard library."""

import json
import math
from bisect import bisect_right
from pathlib import Path

from rhythm import STYLES, ambiguity, phase, stage


def segment(x, thresholds):
    i = min(len(thresholds) - 2, max(0, bisect_right(thresholds, x) - 1))
    return i, min(
        1.0, max(0.0, (x - thresholds[i]) / (thresholds[i + 1] - thresholds[i]))
    )


def mix(row, i, w):
    return row[i] + w * (row[i + 1] - row[i])


class Tempo:
    def __init__(self, table):
        if table["version"] != 3:
            raise ValueError("unsupported table schema")
        self.table = table
        self.controls = [tuple(map(int, key.split("+"))) for key in table["rules"]]

    @classmethod
    def load(cls, path):
        return cls(json.loads(Path(path).read_text()))

    def target(
        self,
        *,
        base,
        inc,
        left,
        ply,
        material,
        legal,
        u,
        game,
        block,
        style="normal",
        entropy=None,
    ):
        """Seconds until receipt. Draw game once per side, block every five timed moves, u every turn."""
        if (
            not all(
                math.isfinite(v) and v >= 0
                for v in [base, inc, left, material, game, block, u]
            )
            or base <= 0
            or max(game, block, u) >= 1
            or not isinstance(ply, int)
            or ply < 0
            or not isinstance(legal, int)
            or legal < 1
            or style not in STYLES
            or (entropy is not None and (entropy < 0 or not math.isfinite(entropy)))
        ):
            raise ValueError("invalid turn")
        if ply < 2 or left == 0:
            return 0.0
        t = self.table
        duration = base + 40 * inc
        ref = min(
            self.controls,
            key=lambda c: (
                abs(math.log(duration / (c[0] + 40 * c[1])))
                + 0.35 * ((inc == 0) != (c[1] == 0))
            ),
        )
        key = f"{ref[0]}+{ref[1]}"
        pars = t["rules"][key]
        p = phase(ply, material)
        a, d = pars[int(p > 0)], pars[2 + p]

        def normal(x):
            i, w = segment(x, t["probs"])
            return (i + w) * 0.04 - 4

        z = (
            a * normal((STYLES.index(style) + game) / 5)
            + d * normal(block)
            + math.sqrt(1 - a * a - d * d) * normal(u)
        )
        x = min(199.999999999, max(0.0, (z + 4) * 25))
        q = mix(t["probs"], int(x), x - int(x))
        curve = t["position"][p * 5 + ambiguity(entropy, legal)]
        i = bisect_right(curve, q)
        lo = curve[i - 1] if i else 0.0
        rank = (i + (q - lo) / (curve[i] - lo)) / 32
        unit = duration / 40
        k = bisect_right([2 * unit, 5 * unit, 13 * unit], left)
        row = t["times"][key][4 * (5 if p == 2 else stage(ply)) + k]
        scale = unit * min(1.0, (left + 3.5 * inc + 0.25 * unit) / (12 * unit)) ** 0.55
        fade = min(1.0, max(0.0, (4 - left / unit) / 2)) if legal > 1 else 0.0
        return (
            mix(row, *segment(rank, t["quantiles"]))
            * scale
            * pars[5]
            * (pars[7] if ply >= 32 else 1)
            * (1 + (pars[6] - 1) * fade)
        )


def delay(target, elapsed, submit=0.05):
    """Extra seconds to wait. The game clock can expire before the move is sent."""
    if not all(math.isfinite(x) and x >= 0 for x in (target, elapsed, submit)):
        raise ValueError("invalid duration")
    return max(0.0, target - elapsed - submit)
