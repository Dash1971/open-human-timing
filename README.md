# Open Human Timing

Give a chess bot a playing pace. An obvious recapture can come back quickly. A position with several plausible choices can take longer. The bot can be habitually fast or slow across time controls.

The sampler uses the legal move probabilities a chess model already produced. It draws a thinking time from a small table learned from human games, then subtracts time already spent computing. It never picks a move, starts a timer or runs another neural network.

## Tempo v3 · Research release

**[Human clocks · 3-page report](study/clocks.pdf)** · **[Model and results · 6-page report](study/tempo.pdf)** · **[Explore the data](study/tempo/README.md)** · **[Use the model](study/tempo/PORTS.md)** · **[Reproduce the study](study/tempo/METHODS.md)**

We measured **213,377 timed moves in 3,360 games**, plus a broader survey of 86,448 games. Tempo v3 uses an 86 KB table, five playing speeds and short stretches of faster or slower play. It reuses Maia’s legal move probabilities and allows genuine clock expiry. [Python](tempo.py) · [JavaScript](tempo.mjs) · [Dart](tempo.dart) · [Shared table](models/tempo.json)

On 1,023 held-out games, v3 reduced the seven-part error score **42.3%** versus uncapped v2. In 1+1 the game flag rate rose from 26.6% to 40.4%, against 49.0% observed. It still underpredicts 1+0 and 2+1 flags. Results come from replaying recorded moves with simulated clocks. Neither application has been changed.

Download [the human charts](study/clocks.html) and [model comparisons](study/tempo.html) as raw HTML to switch between all 11 controls offline.

## Earlier v2 study · Six months of human clocks

**[How humans spend their time](study/human.pdf)** · **[How the model compares](study/model.pdf)** · **[Data and reproduction](study/README.md)**

We studied 752,989 timed moves in 11,737 games. In the 1,219 games with detailed position analysis, either player flagged in 42.5% of Bullet games, 16.8% of Blitz games and 5.8% of Rapid games. These are samples with quotas for each control. In matched middlegames, humans took roughly two to three times as long when Maia saw several plausible choices.

The v2 73 KB table improved the combined score on 405 unseen games by **26.6%** against our previous research candidate. With the 100 ms clock reserve the improvement was **17.1%**. Move times and their variability came closer to human play. Bullet flags remain too rare, particularly with an increment. See [the individual results](study/results/test-controls.csv) before choosing a clock policy.

Use the shared [v2 table](models/rhythm.json) in [JavaScript](rhythm.mjs), [Dart](rhythm.dart) or [Python](rhythm.py). The [integration examples](study/README.md#use-the-model) cover the five speed settings and elapsed time. For interactive charts, download [the human study](study/human.html) and [the model study](study/model.html) using GitHub’s raw file download and open them locally. These files work offline.

## Letting the clock run out

[Five-page report](study/reserve.pdf) · [Interactive comparisons](study/reserve.html) · [All 11 controls and five personalities](study/reserve/) · [Data and methods](study/reserve/METHODS.md)

We compared a 100 ms reserve with genuine clock expiry in 1,118 human games. In 1+1, either player flagged in **44.1%** of human games, **0%** of protected replays and **24.9%** of uncapped replays. The earlier pressure trial raised that to **34.8%** but pushed the slowest starters above the human rate. The fastest starters rarely reached the final seconds. This is an offline study. The v2 wait helper protects the last 100 ms by default. Tempo v3 allows genuine expiry.

## Bullet under pressure

[Illustrated follow-up](study/bullet.pdf) · [Interactive charts](study/bullet.html) · [Results, code and data](study/bullet/)

A follow-up on 392 fresh games tests whether v2 moves too quickly under time pressure. In 1+1 the optional trial reduced the flag-rate gap by 9.9 percentage points on fixed lines. It improved the distribution of move times and changed error in their standard deviation by 1.5 ms. This comparison allows natural clock expiry. With a 100 ms reserve and fixed 95 ms processing, neither version flagged in 1+1. The study also follows 166 clock-loss positions beyond the original ending using Maia moves. All default settings are unchanged.

## Earlier experiments with v1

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

## Try a v1 personality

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

The tables use human clock observations from the [Lichess open database](https://database.lichess.org/) (CC0). Maia3 supplies position features during research. Ponder is an evaluation reference only. The [v3 data guide](study/tempo/METHODS.md) covers all three years. The [v2 sample](study/data/) includes clock records, moves for the detailed games and derived features. We omit player handles, game IDs and neural weights. See [sources and attribution](REPRODUCE.md#sources-and-attribution).
