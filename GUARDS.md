# How much of the clock should a bot be allowed to spend?

**Relaxing the 5% limit helps, but the averages hide a problem with the personalities.** In the primary test, the two slowest styles accounted for 92.1% of simulated time losses, despite taking only 40% of the seats. I would keep the runtime unchanged and test how players speed up as their clocks run down.

## Results on unseen games

The first comparison uses the same 440 November games for human and simulated clocks. Each cell shows **human / simulated**. A game counts once if either player flags. The current 5% rule produced zero flags at the reference processing speed, even with per-move ceilings removed.

| Pool | Selected soft rule | Seconds per move | Reached ≤5 s | Flagged |
|---|---|---:|---:|---:|
| Bullet | 20% budget, keep half the excess | 2.52 / 2.59 | 55.0% / 53.1% | 47.5% / 46.0% |
| Blitz | 20% budget, keep half the excess | 5.64 / 5.44 | 20.0% / 20.4% | 21.5% / 20.5% |
| Rapid | 10% budget, keep a quarter of the excess | 13.89 / 12.65 | 9.2% / 2.2% | 10.8% / 1.8% |

All three rules remove the per-move ceiling and use a nominal 100 ms reserve. In the pooled sample, average move time went from 3.18 to 6.90 seconds against a human 7.03 seconds. The combined error score fell from 0.3372 to 0.0773, a 77.1% reduction. The paired 95% interval for the absolute reduction was 0.228 to 0.278. That score describes these three metrics only.

Keeping a hard budget with a positive reserve produced 9.5% flags overall. Removing both limits and the reserve produced 35.8%. The primary soft rules produced 22.4% against 25.7% human. Excluding the final unplayed decision reduces that simulated rate by 0.24 percentage points.

### Cross-check against the larger human sample

The [86,448-game reference](HUMAN.md) has many more 1+0 and 10+0 games. For a second, exploratory calibration, we used October replays to minimize the mean absolute gap on the three event rates below, weighting exact controls by their share of the reference pool. We then applied the selected rules to November lines with the same weights. We did this after inspecting the primary result, so a fresh sample would be needed to confirm it. The human rates are estimates and some of the underlying games overlap with October.

| Pool | Selected soft rule | Reached ≤5 s | Flagged | Flagged after ≤5 s |
|---|---|---:|---:|---:|
| Bullet | 75% budget, keep 10% of excess | 60.2% / 61.9% | 53.8% / 50.5% | 50.2% / 50.1% |
| Blitz | 20% budget, keep half the excess | 24.0% / 22.4% | 21.8% / 21.6% | 17.4% / 17.7% |
| Rapid | 20% budget, keep half the excess | 5.6% / 9.5% | 7.3% / 11.1% | 4.6% / 8.3% |

The last column counts all games where the flagging player's previous completed move left at most five seconds before increment, divided by all games. [Both fits at the same clock mix](results/guard-broad.csv) show why Rapid needs more evidence. The primary fit undershoots the larger reference at 3.6% flags. The second overshoots it at 11.1%. With the second fit, **10+0** gives 12.7% against 7.7% human, while **15+10** gives 4.4% against 3.9%. At 15+10 only 48 distinct lines underlie the simulation. At 1+1 even the primary fit gives 54.2% against just 29.2% in the matched 24 games.

### Who actually runs out of time?

These are each style's **own** flag rates in November, playing every opponent style equally often, with the primary rules. For comparison the average human side flagged in 23.75% of Bullet, 10.75% of Blitz and 5.42% of Rapid games in this sample.

| Style | Bullet | Blitz | Rapid |
|---|---:|---:|---:|
| Very Fast | 0% | 0% | 0% |
| Fast | 0.88% | 0.02% | 0% |
| Normal | 12.01% | 1.96% | 0.03% |
| Slow | 38.50% | 14.22% | 0.85% |
| Very Slow | 63.63% | 35.14% | 3.52% |

The [individual comparisons](results/guard-styles.csv) also include a rough human speed proxy. For each exact control, we split players by October quintiles of mean time on their first five timed turns, then used the same cutoffs in November. Ties move up a band. These small groups describe early play only. For example, even the slowest opening group flagged on just 14 of 59 Bullet sides. There is no verified human personality label.

Two checks help interpret the differences.

- [Halving the distance of every speed multiplier from 1](results/guard-spread.csv) kept the same ordering. Under the larger-sample rules, Very Slow's own Bullet flags fell from 67.5% to 48.1%, but the overall Blitz flag rate on the November mix fell from 20.5% to 10.2%. Narrowing the gaps alone loses much of the aggregate fit.
- [Raising processing to 500 ms every turn](results/guard-stress.csv) increased the primary game flag rates to 50.5%, 21.8% and 2.2% respectively. Bullet is particularly sensitive to latency. Delays from the server should be measured separately from chosen think time.

The next offline test should let all five styles accelerate under pressure, then compare actual played games with the same human controls. A fixed multiplier for every move makes Very Slow spend too much even in time trouble. No rule here chooses a loser or inserts a delay to hit a flag quota.

## The experiment

The [first replay](REPLAY.md) found that removing the per-move ceiling alone barely changed time pressure. The [human reference](HUMAN.md) showed frequent genuine flags, particularly at faster controls. Here we vary the fraction of the remaining clock available for waiting and measure all three outcomes together.

| Benchmark | Definition |
|---|---|
| Pace | Average seconds per completed timed move, including processing and submission. |
| Time trouble | Fraction of games where either side reached five seconds or less on a completed move, before adding the increment. |
| Flags | Fraction of games where either clock expired before the move arrived. Human results use Lichess `outoftime` and exclude disconnect claims coded `timeout`. |

### What changes

A single Enhanced Lookup sample sets the desired duration. The bot’s saved style scales it once, then any per-move ceiling applies. Subtract processing time to get the desired additional wait, floored at zero. With times in seconds the clock budget is

```text
budget = max(0, fraction × (clock at turn start − processing) − reserve)
hard wait = min(desired wait, budget)
soft wait = hard wait + retained share × (desired wait − hard wait)
```

- **48 hard rules** combine 5, 10, 20, 35, 50, 75, 90 or 100% of remaining time with 250, 100 or zero milliseconds of reserve. Each runs with the 3 / 4.5 / 9-second Bullet / Blitz / Rapid ceilings and again without them. Zero reserve can exhaust the submission allowance.
- **18 soft rules** remove the per-move ceiling, set the reserve to 100 ms and test 5, 10, 20, 35, 50 or 75%. They retain 10, 25 or 50% of any excess. For example, with a two-second budget and a six-second desired wait, retaining 25% yields three seconds. This is a way to allow occasional overruns when a move draws a long think. The reserve no longer guarantees a minimum clock balance.
- **The same five styles** apply across every control. Very Fast, Fast, Normal, Slow and Very Slow scale the target by 0.45, 0.70, 1.00, 1.30 and 1.60. Each plays all five opponents in each color. We keep a common clock policy across personalities in a given pool to preserve the differences between them.

### What stays fixed

The timing histograms were fit on September games. October’s 456 games select the rules. November’s 440 games test those choices without refitting. No player appears twice within or across the three samples. Both evaluation sets include 48 games per main control, 24 each at 1+1 and 10+5, and 24 in October or eight in November at the less common 5+2. See the [input filters](REPRODUCE.md). These are limited chronological samples.

We replay the recorded moves and recompute 79M legal policy uncertainty with eight-position history. The bot uses only its simulated clock. Each side starts with the full initial time after its free first move. Deduct 95.067 ms processing, the calculated wait and an assumed 50 ms submission cost. A clock at or below zero ends the game immediately, before increment. Otherwise credit the increment to the mover and continue. The [stress pass](results/guard-stress.csv) substitutes 500 ms processing on every move. These constants approximate worker conditions and do not model latency variation, compensation or live queues.

On human clock expiries we also evaluate the next player’s unplayed decision from the final board. Only a simulated flag counts on this extra turn. It contributes no completed move to pace or time trouble. The outcome label determines the length of the replay, never the sampled think time. Subtract `final_only_pct` from `flag_pct` to exclude this opportunity. The recorded lines still stop early when a human resigns or flags. Neither player's chess decisions adapt to the simulated time. This limits how well a replay predicts a live game's length and result.

Each game gets 25 ordered speed pairings and 16 random sequences per pairing. Each comparison uses the same timing draws across rules. The main grid therefore covers **23,654,400 clock replays of 896 distinct games**. Repeated draws reduce sampling noise and do not increase the number of independent games.

### How the settings are selected

For each exact control, compute the mean of three errors. Use absolute relative error in mean seconds, absolute difference in time-trouble fractions and absolute difference in flag fractions. A 10% relative pace error counts as much as a ten-percentage-point error in either event rate. Weight controls within each pool by game count, then give the three pools equal weight for the overall score. Lower is better. The weights are an experimental choice.

For each family pick the smallest October score, then evaluate in November. Ties follow grid order. The uncertainty intervals are paired 95% percentile intervals on score saved versus current guards, using 2,000 whole-game bootstrap samples stratified by exact control. They condition on the October selections.

| Strategy in the CSV | Selection |
|---|---|
| `current` | Current ceilings, 5%, 250 ms. All comparisons use Enhanced Lookup, including this baseline. |
| `open5` | Remove only the ceilings. |
| `fixed_caps` | Tune a hard rule for each pool with current ceilings and a positive reserve. |
| `shared` | One hard rule for all pools with a positive reserve. |
| `candidate` | Best score per pool across the hard and soft rules with a positive nominal reserve. This is the primary comparison. |
| `broad` | Separate fit to three event rates in the wider reference, also requiring a positive nominal reserve. |
| `protected` | A hard rule per pool with a positive reserve. |
| `soft` | A soft rule per pool. |
| `unrestricted` | A hard rule per pool allowing zero reserve. |
| `no_budget` | Uncapped, 100%, zero reserve. A request longer than the remaining time flags. |

Names such as `open-35-100` mean no per-move ceiling, 35% of the clock and 100 ms reserve. `cap` keeps the ceiling. `soft-20-100-25` keeps 25% of the excess beyond the 20% budget with a 100 ms reserve.

[Full calibration grid](results/guard-grid.csv) · [Held-out and calibration results](results/guard-check.csv) · [Individual speed comparisons](results/guard-styles.csv) · [Stress results](results/guard-stress.csv)

### Reproduction

Prepare the [Python environment, September and October archive prefixes, Mute encoder and 79M weights](REPRODUCE.md). Use a fresh scratch directory. No Ponder model is required.

```sh
curl -fLsS --range 0-16777215 --max-filesize 16777216 \
  https://database.lichess.org/standard/lichess_db_standard_rated_2026-11.pgn.zst -o "$T/11.zst"
python -m research.guard_sample "$T" --fetch
for split in calibration validation; do
  PYTHONPATH="$ADAPTER" python research/replay_features.py "$T" "$T/79m.onnx" "$split"
  python -m research.guard_replay "$T" "$split"
done
python -m research.guard_score "$T" --stress
python -m unittest discover -s tests
```

The sample step checks all three archive hashes and both sample hashes, then looks up only public time-forfeit statuses via the [Lichess game export API](https://github.com/lichess-org/api/blob/master/doc/specs/tags/games/api-games-export-_ids.yaml). The first run checked 243 IDs. Reuse a complete status cache by omitting `--fetch`. The repository contains aggregate results only. Discard scratch files after checking output.
