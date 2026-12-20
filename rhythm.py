"""Open Human Timing v2. Seconds throughout. Standard library only."""

import json
import math
from bisect import bisect_right
from pathlib import Path

STYLES = ("very-fast", "fast", "normal", "slow", "very-slow")


def stage(ply):
    return bisect_right((10, 20, 32, 50), ply)


def phase(ply, material):
    # Both armies, Q=4, R=2, minor=1. Before the move.
    return 0 if ply < 20 else 2 if material <= 8 else 1


def ambiguity(entropy, legal):
    if legal == 1:
        return 0
    if entropy is None:
        return 4
    if not math.isfinite(entropy) or entropy < 0:
        raise ValueError("expected nonnegative legal-move entropy")
    return 1 + bisect_right((0.9, 2.1), entropy)


def band(left, base, inc, ply):
    if left <= inc + 1:
        return 0
    if left <= inc + 5:
        return 1
    fraction = (
        (left - (ply // 2 - 1) * inc) / base if ply < 32 else left / (base + 40 * inc)
    )
    return 2 + bisect_right((0.08, 0.30, 0.65), fraction)


def inverse(u, cdf, edges):
    """Piecewise linear inverse, skipping zero-mass bins."""
    i = min(len(cdf) - 1, bisect_right(cdf, u))
    low = cdf[i - 1] if i else 0
    return edges[i] + (edges[i + 1] - edges[i]) * (u - low) / (cdf[i] - low)


class Rhythm:
    def __init__(self, table):
        if table["version"] != 2:
            raise ValueError("expected table v2")
        self.table = table

    @classmethod
    def load(cls, file):
        return cls(json.loads(Path(file).read_text()))

    def target(
        self, u, *, base, inc, left, ply, material, legal, entropy=None, style="normal"
    ):
        """Total intended seconds to receipt. The caller owns the timer and deadline."""
        if not all(math.isfinite(x) for x in (base, inc, left, u, material)) or not (
            base > 0
            and inc >= 0
            and left >= 0
            and 0 <= u < 1
            and isinstance(ply, int)
            and ply >= 0
            and isinstance(legal, int)
            and legal >= 1
            and material >= 0
            and style in STYLES
        ):
            raise ValueError("invalid timing input")
        if ply < 2 or left == 0:
            return 0.0
        t = self.table
        duration = base + 40 * inc
        # Prefer the nearest control with the same increment regime.
        ref = min(
            t["controls"],
            key=lambda x: (
                abs(math.log(duration / (x[0] + 40 * x[1])))
                + 0.35 * ((inc == 0) != (x[1] == 0))
            ),
        )
        ratio = duration / (ref[0] + 40 * ref[1])
        p = phase(ply, material)
        h = ambiguity(entropy, legal)
        group = band(left, base, inc, ply)
        row = t["clock"][ref[2]][stage(ply) * 6 + group]
        speed = (STYLES.index(style) - 2) * 0.5
        u += t["style"][int(ply >= 32)] * speed * u * (1 - u)
        u = inverse(min(u, 1 - 1e-12), t["position"][p * 5 + h], t["ranks"])
        factor = t["lateNoIncrement"] if ply >= 32 and inc == 0 else 1
        return (
            inverse(min(u, 1 - 1e-12), row, t["edges"])
            * ratio
            * t["pace"][ref[3]]
            * factor
        )


def wait(target, left, elapsed, submit=0.05, reserve=0.1):
    """Additional sleep only. Respect a stricter host deadline if present."""
    if any(
        not math.isfinite(v) or v < 0 for v in (target, left, elapsed, submit, reserve)
    ):
        raise ValueError("invalid clock or cost")
    return max(0.0, min(target, left - reserve) - elapsed - submit)


def bullet_trial(seconds, *, base, inc, left, ply, legal):
    """Optional study correction for an existing valid v2 target, before wait()."""
    if ply < 32 or legal <= 1 or left <= 0:
        return seconds
    if base == 60 and inc == 0:
        limit, extra = 3, 0.30 * seconds
    elif inc == 1 and base in (60, 120):
        limit, amount = (6, 0.60) if base == 60 else (8, 0.30)
        extra = amount * min(1.0, seconds / 0.4)
    else:
        return seconds
    return seconds + min(1.0, max(0.0, (limit - left) / 2)) * extra
