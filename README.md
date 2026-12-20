# Open Human Timing

Give a chess bot a playing pace. An obvious recapture can come back quickly. A position with several plausible choices can take longer. The bot can be habitually fast or slow across time controls.

The sampler uses the legal move probabilities a chess model already produced. It draws a thinking time from a small table learned from human games, then subtracts time already spent computing. It never picks a move, starts a timer or runs another neural network.

**First offline trial** · 4,558 decisions in 456 held-out games · 11 time controls

| Timing policy | Reduction in timing distribution error vs Mute v4 |
|---|---:|
| Clock lookup | 15.0% |
| Enhanced Lookup | **17.7%** |
| Separate Maia3 23M Ponder model | 19.2% |

Enhanced Lookup captured **92% of Ponder’s measured gain** with a **26,018-byte** table and **13.5 µs** of CPU per call on a reference laptop processor, starting from normalized probabilities. The comparison keeps Mute’s clock limits. Rapid bots still move considerably faster than the human sample.

[Read the experiment and limitations](REPORT.md) · [Reproduce the run](REPRODUCE.md) · [Browse results](results/) · [Original Mute timing discussion](https://github.com/Dash1971/mute-chess/issues/330)

[Full-game clock simulations](REPLAY.md) compare five per-move ceilings across all five personalities, including long games and slow processing. [Download the results](results/replay.csv).

[How often do humans flag?](HUMAN.md) compares those replays with their original outcomes and a larger sample of 86,448 rated games.

[Relaxing the 5% clock rule](GUARDS.md) tests 66 budgets across five personalities. A soft limit brings average play closer to human timing, but the two slowest personalities account for most flags. This is an offline experiment. The runtime still uses 5%.

[Adaptive time pressure](PRESSURE.md) tests whether the five personalities should speed up as their clocks run down. Starting late helps the slowest bots, though the overall timing fit remains close to the simpler fixed alternative.

[Personality by phase and difficulty](PHASE.md) keeps the 10% pressure rule and tests how much speed should vary after the opening. Fast bots took longer over uncertain middlegame moves, but the slowest bots still accounted for most flags.

[Long thinks and fast players](LONG_THINKS.md) checks when fast humans stop to think, how often they flag in a later game, and what happens if fast bots keep long waits on complex decisions.

[Bullet clock comparison](BULLET.md) follows fast humans and bots on the same lines and measures where they spend different amounts of time in 1+0, 1+1 and 2+1.

[Bullet middlegame timing](BULLET_MIDDLE.md) tests smaller speed discounts on ordinary decisions and explains why 1+1 needs separate treatment.

[1+1 opening clocks](ONE_PLUS.md) traces the early time loss to the timing table and tests how much of the gap it explains.

[Opening clock fullness](FULLNESS.md) tests counting actual time spent in 360 fresh Bullet games and checks the impact on later play and flags.

## Try a personality

Python 3.10+ and the standard library are enough for the demo and runtime. Run these from the repository root.

```sh
python3 demo.py --speed very-fast
python3 demo.py --speed normal
python3 demo.py --speed very-slow
python3 -m unittest discover -s tests
```

Set the speed **once per bot**, independently of rating, move choice and time control. Merge these two fields into its saved personality and load that personality at the start of a game.

```json
{"humanTiming": true, "timingStyle": "fast"}
```

| Setting | Value | Target multiplier | 1+0 | 5+3 | 10+0 |
|---|---|---:|---:|---:|---:|
| Very fast | `very-fast` | 0.45× | 0.53 s | 2.42 s | 3.18 s |
| Fast | `fast` | 0.70× | 0.70 s | 2.89 s | 4.29 s |
| Normal | `normal` | 1.00× | 0.86 s | 3.23 s | 5.22 s |
| Slow | `slow` | 1.30× | 0.98 s | 3.42 s | 5.89 s |
| Very slow | `very-slow` | 1.60× | 1.08 s | 3.57 s | 6.37 s |

These are [expected total seconds per decision](results/styles.csv) on the same held-out positions. Individual moves vary. The multiplier applies before clock protection, so a very slow bot can still move immediately in time trouble. Missing settings default to enabled and normal. Set `humanTiming` to `false` to skip artificial waiting altogether.

## Use it in a game

```python
from random import Random
from timing import BotTiming, Lookup

table = Lookup.load("models/enhanced.json")  # load once
bot = BotTiming.from_config({"humanTiming": True, "timingStyle": "fast"})
profile_fields = bot.to_config()  # merge into your own bot profile
timing_rng = Random(330)  # reproducible demo, separate from move selection

wait = bot.wait(
    table,
    random=timing_rng.random,
    base=300, inc=3, left=180, elapsed=0.095,
    ply=34, rating=1600, probabilities=[0.55, 0.30, 0.15],
)
print(f"Wait another {wait:.3f} seconds")
```

- All clocks are in seconds. `left` is the moving side’s clock at turn start. `elapsed` includes queueing and inference since then. `ply` counts half-moves already played.
- Supply one normalized probability per legal move before temperature or top-p filtering. Missing probabilities in Enhanced Lookup fall back to phase and clock pressure. Use `models/context.json` if you never have probabilities.
- Schedule only the returned delay. Recheck the turn and clock before submitting. Keep the timing RNG independent of move sampling and avoid applying a second speed multiplier.
- The host owns persistence, cancellation, first-move rules and submission. This repository is an offline research implementation. It does not change Mute Chess or Mobile Maia.

## Source and license

[Runtime](timing.py) · [Fitting and evaluation](research/) · [Tests](tests/) · [AGPL-3.0-only](LICENSE)

The tables use human clock observations from the [Lichess open database](https://database.lichess.org/) (CC0). Maia3 supplies position features during research. Ponder is an evaluation reference only. No neural weights, player handles or game records are included. See [sources and attribution](REPRODUCE.md#sources-and-attribution).
