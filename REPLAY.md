# Relaxing the per-move ceiling

**Try relaxing the ceiling in games with increment first. Keep the current ceilings for games without increment.** In every comparison the remaining-clock rule stayed on. Across all tested controls with increment, no simulated game timed out, even at one second of processing per move. Without increment, slow bots could run out of time on long lines, especially when processing slowed.

With the reference 95 ms of processing and a 50 ms submission allowance, **zero of 1,536,000 replays timed out**. That result was predictable from the rule and the lengths of the lines. Even spending the maximum permitted wait on every turn leaves at least 2.67 seconds on the primary lines and just over 0.05 seconds on the longest 3+0 stress line. On longer games or under different latency this bound changes.

[Follow-up on human flag rates](HUMAN.md) found that the fixed remaining-clock rule kept bots out of time trouble far more often than humans. Treat zero flags as a calibration gap.

## What changed

Across the 456 primary games, the mean human turn took **6.60 seconds**. This uses every timed move, so longer games count more than in the [first experiment](REPORT.md). Comparing ceilings on the same Enhanced Lookup sampler gives the following results.

| Ceiling choice | Mean turn at reference speed | Mean absolute difference from human clocks | Timeouts at 500 ms | Timeouts at 1 s |
|---|---:|---:|---:|---:|
| Current | 3.13 s | 68.85 s | 0.225% | 1.911% |
| Remove only with increment | 4.59 s | 55.42 s | 0.225% | 1.911% |
| Remove everywhere | 4.95 s | 54.26 s | 0.244% | 2.179% |

The middle row is an exploratory combination of the exact-control results, selected after inspecting the data. It uses the current row at zero increment and the no-ceiling row otherwise, weighting means by timed moves and flag rates by games. It captures about 92% of the reduction in clock error from removing every ceiling. The two slower processing cases are stress tests. Each column uses the same processing assumption for every ceiling.

- **Bullet** — 1+0 averaged 0.96 s with or without the ceiling. The improvement came mostly from 2+1, which went from 1.93 to 2.33 s. At 500 ms, 1+0 accounted for 657 of the 657 timeouts under current ceilings.
- **Blitz** — removing the ceiling took 5+3 from 3.23 to 5.77 s. At 500 ms it also added 51 flags in the 3+0 sample, 49 for Very Slow and two for Slow.
- **Rapid** — 15+10 moved from 6.60 to 14.94 s against 18.30 s for humans. With only the clock rule, 17.66% of turns lasted at least 30 seconds, close to 18.38% for humans. A 27-second compromise averaged 12.95 s and eliminated those long waits.

## Speed personalities

Mean seconds per move at the reference processing cost. The last column averages the share of turns lasting at least 30 seconds across all five styles. Both clocks use the same style in a given replay.

| Control | Ceiling | Very fast | Fast | Normal | Slow | Very slow | ≥30 s |
|---|---|---:|---:|---:|---:|---:|---:|
| 15+10 | current | 4.99 | 6.09 | 6.87 | 7.39 | 7.69 | 0.00% |
| 15+10 | 1.5× | 5.93 | 7.60 | 8.95 | 9.88 | 10.51 | 0.00% |
| 15+10 | 2× | 6.47 | 8.66 | 10.72 | 12.41 | 13.45 | 0.00% |
| 15+10 | 3× | 7.05 | 10.21 | 13.69 | 16.09 | 17.72 | 0.00% |
| 15+10 | none | 7.49 | 11.78 | 16.13 | 18.80 | 20.53 | 17.66% |
| 10+0 | current | 3.04 | 4.14 | 5.14 | 5.88 | 6.41 | 0.00% |
| 10+0 | 1.5× | 3.28 | 4.71 | 6.19 | 7.36 | 8.21 | 0.00% |
| 10+0 | 2× | 3.38 | 5.03 | 6.81 | 8.22 | 9.22 | 0.00% |
| 10+0 | 3× | 3.46 | 5.27 | 7.26 | 8.76 | 9.81 | 0.00% |
| 10+0 | none | 3.46 | 5.28 | 7.27 | 8.78 | 9.83 | 0.00% |

## Primary games

At reference speed no personality flagged under any ceiling. The last two columns show what happens with sustained slower processing. The percentage reaching five seconds includes either player, even if they then receive an increment.

| Pool | Ceiling | Mean turn at 95 ms | Reached ≤5 s at 95 ms | Timeout at 500 ms | Timeout at 1 s |
|---|---|---:|---:|---:|---:|
| Bullet | current | 1.46 s | 0.37% | 0.86% | 6.70% |
| Bullet | 1.5× | 1.59 s | 0.37% | 0.86% | 6.79% |
| Bullet | 2× | 1.62 s | 0.37% | 0.86% | 6.79% |
| Bullet | 3× | 1.62 s | 0.37% | 0.86% | 6.79% |
| Bullet | none | 1.62 s | 0.37% | 0.86% | 6.79% |
| Blitz | current | 2.72 s | 0.00% | 0.00% | 0.31% |
| Blitz | 1.5× | 3.35 s | 0.00% | 0.02% | 0.70% |
| Blitz | 2× | 3.69 s | 0.00% | 0.04% | 0.80% |
| Blitz | 3× | 3.91 s | 0.00% | 0.04% | 0.83% |
| Blitz | none | 3.92 s | 0.00% | 0.04% | 0.83% |
| Rapid | current | 5.71 s | 0.00% | 0.00% | 0.00% |
| Rapid | 1.5× | 7.20 s | 0.00% | 0.00% | 0.00% |
| Rapid | 2× | 8.34 s | 0.00% | 0.00% | 0.00% |
| Rapid | 3× | 9.67 s | 0.00% | 0.00% | 0.00% |
| Rapid | none | 10.44 s | 0.00% | 0.00% | 0.00% |

## Long games without increment

These are deliberately selected extreme cases. Bullet here is 1+0 only, Blitz is 3+0 and 5+0, and Rapid is 10+0 only. The high absolute Bullet flag rate under slow processing persists even with the current ceiling.

| Pool | Ceiling | Mean turn at 95 ms | Reached ≤5 s at 95 ms | Timeout at 500 ms | Timeout at 1 s |
|---|---|---:|---:|---:|---:|
| Bullet | current | 0.62 s | 65.05% | 94.11% | 100.00% |
| Bullet | 1.5× | 0.62 s | 65.05% | 94.11% | 100.00% |
| Bullet | 2× | 0.62 s | 65.05% | 94.11% | 100.00% |
| Bullet | 3× | 0.62 s | 65.05% | 94.11% | 100.00% |
| Bullet | none | 0.62 s | 65.05% | 94.11% | 100.00% |
| Blitz | current | 1.90 s | 6.77% | 20.83% | 36.34% |
| Blitz | 1.5× | 1.99 s | 10.23% | 28.74% | 54.40% |
| Blitz | 2× | 2.02 s | 10.74% | 34.19% | 59.47% |
| Blitz | 3× | 2.04 s | 10.90% | 37.70% | 61.91% |
| Blitz | none | 2.04 s | 10.90% | 37.77% | 62.12% |
| Rapid | current | 4.10 s | 0.00% | 0.00% | 0.44% |
| Rapid | 1.5× | 4.38 s | 0.00% | 0.05% | 11.15% |
| Rapid | 2× | 4.48 s | 0.00% | 1.41% | 23.75% |
| Rapid | 3× | 4.53 s | 0.00% | 2.94% | 30.39% |
| Rapid | none | 4.53 s | 0.00% | 3.02% | 30.68% |

At 500 ms processing, Very Slow on the six long 10+0 lines went from 0% flags at 9 seconds to 0.26% at 13.5 seconds, 6.77% at 18 seconds and 13.54% with the ceiling removed. Each rate is based on 768 timing replays of just six chess games. This is why the stronger result on 15+10 should not be applied to all Rapid games.

## Design

The experiment changes only the per-move ceiling on [Enhanced Lookup](REPORT.md). It holds the move list, ratings, timing draws, speed multipliers and remaining-clock protection fixed across comparisons. “Current” means the current **ceilings** applied to Enhanced Lookup. Mute’s live timing sampler is different.

| Ceiling | Bullet | Blitz | Rapid |
|---|---:|---:|---:|
| Current | 3 s | 4.5 s | 9 s |
| 1.5× | 4.5 s | 6.75 s | 13.5 s |
| 2× | 6 s | 9 s | 18 s |
| 3× | 9 s | 13.5 s | 27 s |
| None | Clock rule only | Clock rule only | Clock rule only |

The clock rule limits extra waiting to 5% of the time left after processing, less 250 ms, with a floor of zero. Processing and submission still use the clock. At the reference speed a 1+0 player can wait at most 2.745 s on the first timed turn. Processing plus that wait is under 3 s, so raising the ceiling cannot change a single turn of that control.

### What was simulated

- **Primary sample** — the [same 456 held-out October games](REPRODUCE.md), now using all 29,906 timed plies. Bullet covers 1+0, 1+1 and 2+1. Blitz covers 3+0, 3+2, 5+0, 5+2 and 5+3. Rapid covers 10+0, 10+5 and 15+10.
- **Long games** — six additional long lines per control at 1+0, 3+0, 5+0 and 10+0. These 24 games span 171–240 plies including the first moves. They add 4,717 timed plies. We searched the same October prefix longest first, excluding players from both training and primary samples. They deliberately overrepresent time pressure.
- **Paired comparisons** — both players have the same speed setting, from Very Fast through Very Slow, with independent turn draws. Each recorded line gets 128 timing sequences. Each sequence runs under all five speeds, five ceilings and three processing costs. The 4,608,000 rollouts share just 480 distinct games. A timeout rate is the fraction of rollouts in which either side flags first. Each speed has equal weight.
- **Clock accounting** — both clocks start at the configured base after the two free first moves. Before each turn, use the eight-position 79M legal policy to measure uncertainty and the simulated player’s own remaining time to pick a histogram. Apply the personality factor once, cap the target, subtract processing time and apply the remaining-clock rule. Charge processing, waiting and a fixed 50 ms submission allowance to the moving side. Stop at zero before crediting the increment. Otherwise add the increment only to that side and carry both clocks forward.
- **Latency** — the reference processing cost is 95.067 ms, the mean from the [earlier 79M worker trial](https://github.com/Dash1971/mute-chess/issues/330#issuecomment-7876966098). The 50 ms allowance is an assumption. The other scenarios impose 500 ms or 1 second of processing **on every turn** to expose sensitivity to sustained delays. No lag compensation is assumed.
- **Limits** — these are clock replays of actual games. The chess moves stay fixed even when a player is short of time. The simulation ends at the last recorded move or the first simulated flag. It excludes any unrecorded final think in a source time loss. It cannot predict live flag rates, network stalls or how different Maia moves would change game length.

### Reading the data

[Full CSV](results/replay.csv) reports each sample by pool, exact control and personality. Base times in control keys use seconds. `new_flags` and `avoided_flags` are paired counts relative to current caps. `lines_with_flags` counts distinct games with any flag across the 128 runs. `under5_pct` and `under10pct_pct` count games reaching five seconds or less and 10% or less of the starting clock respectively, before adding the increment. Flags count as zero time left. Turn times and 8- and 30-second shares cover completed timed moves. `clock_mae_s` measures mean absolute distance from the human clock after each completed move including increment. Recorded clocks enter only that diagnostic.

### Reproduce

Follow [the input and encoder instructions](REPRODUCE.md) through fetching the adapter and 79M weights. No Ponder checkpoint or fitting step is required. Then run from the repository root.

```sh
python -m research.sample "$T" --long
for split in test long; do
  PYTHONPATH="$ADAPTER" python research/replay_features.py "$T" "$T/79m.onnx" "$split"
done
python -m research.replay "$T"
python -m unittest discover -s tests
```

The long sample SHA-256 is `e0ceb6487ebf9034db12d0216f86f390734ea296b338a0dfc73ca6b8b9023012`. The batched extractor checks a position every 20 games against single-board inference. Tests cross-check the clock simulation against the unmodified runtime and verify flags before increment, separate clocks and independence from the recorded clock path.
