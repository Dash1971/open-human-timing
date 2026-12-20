"""Open Human Timing v1. Only the Python standard library is needed to play."""

import itertools
import json
import math
from bisect import bisect_right
from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType

# Seconds divided by the learned mean pace for this control. A zero-second
# clock difference in a whole-second PGN represents an interval, not a premove.
RATIOS = (
    0,
    0.04,
    0.08,
    0.125,
    0.18,
    0.25,
    0.35,
    0.5,
    0.7,
    0.9,
    1.15,
    1.5,
    2,
    2.7,
    3.6,
    5,
    7,
    10,
    15,
    24,
)
VARIANTS = ("clock", "context", "top", "entropy", "enhanced")


def uncertainty(probabilities):
    """Natural-log entropy of normalized *legal*, unfiltered move probabilities."""
    h = total = 0.0
    for p in probabilities:
        if not 0 <= p <= 1:
            raise ValueError("invalid probability")
        total += p
        if p:
            h -= p * math.log(p)
    if not math.isclose(total, 1, abs_tol=1e-5):
        raise ValueError("expected probabilities summing to one")
    return h


def scale(knots, base, inc):
    """Interpolate typical seconds per move for intermediate time controls."""
    x = base + 40 * inc
    for (lo, a), (hi, b) in itertools.pairwise(knots):
        if x <= hi:
            return a + (b - a) * max(0, x - lo) / (hi - lo)
    return knots[-1][1]


def path(
    variant,
    *,
    base,
    inc,
    left,
    ply,
    rating=None,
    entropy=None,
    top=None,
    legal=None,
    **_,
):
    """Deterministic lookup keys, from broadest to most specific."""
    if (
        not all(math.isfinite(x) for x in (base, inc, left, ply))
        or min(inc, left, ply) < 0
        or base <= 0
    ):
        raise ValueError("invalid clock or ply")
    if variant == "clock":
        yield f"c{base:g}+{inc:g}"
        return
    phase = bisect_right((10, 20, 50, 80), ply)
    pressure = bisect_right((0.08, 0.3, 0.65), left / (base + 40 * inc))
    key = f"p{phase}"
    yield key
    key += f"t{pressure}"
    yield key
    if variant != "context":
        if legal == 1:
            band = "f"
        elif variant == "top":
            if top is None:
                return
            if not 0 <= top <= 1:
                raise ValueError("top probability required")
            band = bisect_right((0.3, 0.5, 0.75, 0.93), top)
        else:
            if entropy is None:
                return
            if not math.isfinite(entropy) or entropy < -1e-5:
                raise ValueError("invalid entropy")
            band = bisect_right((0.35, 0.9, 1.5, 2.1), entropy)
        key += f"h{band}"
        yield key
    if variant in ("context", "enhanced") and rating is not None:
        yield key + f"r{bisect_right((1400, 1800), rating)}"


class Lookup:
    """Read-only lookup. Callers own the RNG, the clock and the choice of move."""

    def __init__(self, table):
        if table["version"] != 1 or table["variant"] not in VARIANTS:
            raise ValueError("unsupported table")
        self.variant = table["variant"]
        self.knots = table["knots"]
        self.rows = table["rows"]
        if (
            not self.knots
            or "" not in self.rows
            or any(
                len(w) != len(RATIOS) or min(w) < 0 or sum(w) != 65535
                for w in self.rows.values()
            )
        ):
            raise ValueError("invalid timing table")

    @classmethod
    def load(cls, filename):
        return cls(json.loads(Path(filename).read_text()))

    def weights(self, **state):
        row = self.rows[""]
        for key in path(self.variant, **state):
            row = self.rows.get(key, row)
        return row

    def sample(self, u, **state):
        """Draw an uncapped target in seconds, with timing-only uniform u in [0,1)."""
        if not 0 <= u < 1:
            raise ValueError("expected a uniform draw in [0,1)")
        ticket = int(u * 65535)
        for ratio, mass in zip(RATIOS, self.weights(**state)):
            ticket -= mass
            if ticket < 0:
                return (
                    ratio * scale(self.knots, state["base"], state["inc"])
                    if ratio
                    else 0.15
                )
        raise ValueError("invalid timing table")


def wait_seconds(target, *, base, inc, left, elapsed, style=1.0):
    """Mute v4 limits in seconds. 'left' is remaining time BEFORE computation."""
    if not all(
        math.isfinite(x) and x >= 0 for x in (target, base, inc, left, elapsed, style)
    ):
        raise ValueError("invalid time")
    estimate = base + 40 * inc
    cap = 3 if estimate < 180 else 4.5 if estimate < 480 else 9
    return max(
        0.0, min(min(cap, target * style) - elapsed, (left - elapsed) * 0.05 - 0.25)
    )


# Fixed for a bot across all clocks. Never multiply a sampled target twice.
SPEEDS = MappingProxyType(
    {"very-fast": 0.45, "fast": 0.70, "normal": 1.0, "slow": 1.30, "very-slow": 1.60}
)


@dataclass(frozen=True)
class BotTiming:
    """Persist config per bot. Snapshot it at game start, independently of Elo."""

    speed: str = "normal"
    enabled: bool = True

    def __post_init__(self):
        if not isinstance(self.speed, str) or self.speed not in SPEEDS:
            raise ValueError(f"speed must be one of {', '.join(SPEEDS)}")
        if not isinstance(self.enabled, bool):
            raise TypeError("humanTiming must be a boolean")

    @classmethod
    def from_config(cls, personality):
        """Read the timing fields of a Mute-style personality object."""
        return cls(
            personality.get("timingStyle", "normal"),
            personality.get("humanTiming", True),
        )

    def to_config(self):
        """Only the two timing fields. Merge them with any other personality settings."""
        return {"timingStyle": self.speed, "humanTiming": self.enabled}

    def wait(
        self,
        model,
        *,
        random,
        base,
        inc,
        left,
        elapsed,
        ply,
        rating,
        probabilities=None,
    ):
        """Return additional seconds to wait. Supply a separate timing RNG callable."""
        if not self.enabled or left - elapsed <= 5:
            return 0.0
        features = {}
        if probabilities is not None and model.variant in (
            "entropy",
            "enhanced",
            "top",
        ):
            h = uncertainty(probabilities)
            features = {
                "entropy": h,
                "legal": len(probabilities),
                "top": max(probabilities),
            }
        target = model.sample(
            random(), base=base, inc=inc, left=left, ply=ply, rating=rating, **features
        )
        return wait_seconds(
            target,
            base=base,
            inc=inc,
            left=left,
            elapsed=elapsed,
            style=SPEEDS[self.speed],
        )
