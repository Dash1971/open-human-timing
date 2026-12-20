"""Print a bot's profile and expected pace. No model download or chess engine."""

import argparse
import json
from pathlib import Path
from random import Random
from statistics import mean

from timing import SPEEDS, BotTiming, Lookup


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--speed", choices=SPEEDS, default="normal")
    args = parser.parse_args()
    bot = BotTiming(speed=args.speed)
    model = Lookup.load(Path(__file__).parent / "models/enhanced.json")
    print(json.dumps(bot.to_config()))
    print("Mean seconds at ply 34 with 60% of starting time left, rating 1600")
    print("Control   Clear favourite   Several choices")
    for minutes, inc in [(1, 0), (3, 0), (5, 3), (10, 0), (15, 10)]:
        means = []
        for probs in ([0.98, 0.01, 0.01], [0.3, 0.25, 0.2, 0.15, 0.1]):
            rng = Random(330)
            elapsed = 0.095
            means.append(
                elapsed
                + mean(
                    bot.wait(
                        model,
                        random=rng.random,
                        base=minutes * 60,
                        inc=inc,
                        left=minutes * 36,
                        elapsed=elapsed,
                        ply=34,
                        rating=1600,
                        probabilities=probs,
                    )
                    for _ in range(2000)
                )
            )
        print(f"{minutes:2d}+{inc:<2d} {means[0]:18.2f} {means[1]:17.2f}")


if __name__ == "__main__":
    main()
