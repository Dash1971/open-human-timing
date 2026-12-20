# When should a bot's speed personality matter?

**Varying the multiplier helped on uncertain middlegame moves. It barely changed which players ran out of time.** The previous 10% pressure rule remains the reference. I would keep the phase and difficulty changes experimental.

The study tested 49 settings on October games and evaluated nine comparisons on 440 separate November games across 11 clocks. Every setting preserved the first five timed turns per side. All results below are offline replays.

## What changed on difficult moves?

October selected a light adjustment in all four families. At maximum effect the multiplier moves a quarter of the way toward 1.15. For example, Very Fast changes from 0.45 to 0.625 and Very Slow changes from 1.60 to 1.4875 in the combined model's high-uncertainty middlegames.

**Mean seconds per completed middlegame turn**, across the November mix of clocks. The first five timed turns are excluded. Uncertainty is measured from Maia's legal move probabilities.

| Uncertainty | Humans | Previous 10% rule | Uniform change | Phase + difficulty |
|---|---:|---:|---:|---:|
| Low | 4.62 | 5.16 | 5.39 | 5.23 |
| Medium | 9.39 | 9.02 | 9.43 | 9.27 |
| High | 13.83 | 12.18 | 12.80 | 12.74 |

The combined rule gained time on high-uncertainty decisions with less extra delay on obvious ones than the uniform change. Both slightly worsened the low-uncertainty average versus the previous rule. In high-uncertainty endgames, the previous 8.25 seconds was already above the human 7.75. The combined rule increased it to 8.71. Only 227 human turns contributed to that endgame comparison.

## All five personalities

The first three numeric columns are seconds per high-uncertainty middlegame turn. The final three are the chance that the named side flagged across the whole game. The combined rule here is `both_fit`. The human columns use groups based on early pace. These groups are imperfect proxies, and their mix of clocks and positions varies.

| Style | Human seconds | Previous | Combined | Human flags | Previous | Combined |
|---|---:|---:|---:|---:|---:|---:|
| Very Fast | 14.36 | 4.93 | 7.06 | 8.27% | 0.00% | 0.01% |
| Fast | 14.07 | 8.35 | 9.85 | 11.90% | 0.33% | 0.60% |
| Normal | 13.18 | 12.72 | 13.19 | 12.76% | 4.45% | 4.98% |
| Slow | 11.37 | 16.35 | 15.91 | 13.69% | 16.20% | 15.48% |
| Very Slow | 15.93 | 19.37 | 18.24 | 15.81% | 32.63% | 29.78% |

**Each configured style's own flag rate with the combined rule**

| Style | Bullet | Blitz | Rapid |
|---|---:|---:|---:|
| Very Fast | 0.04% | 0% | 0% |
| Fast | 2.08% | 0.07% | 0.01% |
| Normal | 14.16% | 2.33% | 0.24% |
| Slow | 34.78% | 11.48% | 2.85% |
| Very Slow | 56.16% | 26.28% | 9.26% |

The configured Slow and Very Slow bots account for 89.0% of simulated flags, down from 91.1%, on 40% of the seats. When we ignore labels and classify **both** populations by their actual opening speed, the two slowest groups account for 88.2% of simulated flags versus 50.4% human. Their seat shares are 53.0% and 43.5%, respectively. The previous model gave 88.4%. A fast opening is still much more predictive of safety on the clock for a bot.

## Which approach performed best?

Lower error is better. `Matched` measures pace, reaching five seconds and flagging on the same lines. `Wider` uses three event rates weighted by the larger reference's mix of controls. `Style` compares individual flags by speed. The last column averages these three errors.

| October-selected approach | Matched | Wider | Style | Mean |
|---|---:|---:|---:|---:|
| Previous 10% rule | **0.0678** | 0.0498 | 0.1010 | 0.0729 |
| Uniform after opening | 0.0750 | **0.0473** | **0.0882** | **0.0702** |
| Phase only | 0.0742 | 0.0485 | 0.0888 | 0.0705 |
| Difficulty only | 0.0705 | 0.0479 | 0.0929 | 0.0704 |
| Phase + difficulty | 0.0703 | 0.0485 | 0.0933 | 0.0707 |

The uniform change had the lowest mean by a small margin. Phase added little over difficulty alone. The combined rule improved matched error over the uniform change by 0.0047 (paired 95% interval 0.0017 to 0.0082). Compared with the previous 10% rule, the reduction was −0.0024 (−0.0073 to +0.0006), so there is no clear overall gain on the matched benchmark.

In the separate strong-adjustment test, a 75% shift toward Normal reduced the flag rate with phase and difficulty to **15.62%**. A uniform shift cut it to **11.79%**. Humans flagged in **25.68%** of these games and the previous model in **21.44%**. Reducing stylistic differences too far makes time losses scarce.

### Game-level checks

A game is counted once if either player flags. Each entry shows **human / previous 10% rule / combined**.

| Pool | November flags | Wider flags | Wider reached ≤5 s | Wider flagged after ≤5 s |
|---|---:|---:|---:|---:|
| Bullet | 47.5 / 43.8 / 42.9% | 53.8 / 45.5 / 44.8% | 60.2 / 56.5 / 57.5% | 50.2 / 39.9 / 39.9% |
| Blitz | 21.5 / 17.5 / 16.1% | 21.8 / 19.5 / 18.2% | 24.0 / 26.5 / 25.9% | 17.4 / 15.7 / 14.8% |
| Rapid | 10.8 / 5.7 / 4.9% | 7.3 / 8.6 / 7.7% | 5.6 / 10.4 / 9.3% | 4.6 / 7.5 / 6.8% |

On **15+10**, the combined rule raised mean turn time from 20.04 to 20.59 seconds against 21.19 human. Its flag rate fell from 3.14% to 2.52% against 8.33% in 48 matched games and 3.92% in the larger reference. Across all November clocks a sustained 500 ms processing cost increased combined flags from 20.34% to 22.42%.

**Next question.** Do humans who play fast usually make a few exceptionally long decisions, even when they spend little time on most moves? Comparing long-think frequencies by early speed and uncertainty would test that hypothesis before changing the sampler. A multiplier applied to every move still ties opening speed closely to flag risk.

## How to read the study

### What stayed fixed

We replayed the same 456 October games for calibration and 440 November games for evaluation as the [adaptive pressure experiment](PRESSURE.md). September supplied the Enhanced Lookup timing table. Players do not repeat across these three sets. November has been used for previous experiments, so it is a repeat benchmark. No new live games were played.

Each original line gets all 25 ordered speed pairings with 16 timing sequences each. The models see the same positions and random draws. Different clock paths can reach different time-pressure bands or end a game early. Trial counts come from repeated draws on those original games. They do not create more independent games.

All five styles keep their configured multipliers of 0.45, 0.70, 1.00, 1.30 and 1.60 on the first five **timed** turns per side. The first move for each side is free. We assert that those opening clocks and any early flags match across variants. No setting changes the chess moves or the Maia model.

We froze the previous `adaptive_fit` clock settings in every run. Below 10% of starting time after subtracting the most recent increment, the existing acceleration acts on the adjusted target. Its endpoint uses 40% of the original draw in Bullet and 25% in Blitz and Rapid, with the same increment handling. The soft budgets remain 50% in Bullet and 75% in Blitz and Rapid, with a nominal 100 ms reserve and half of any excess retained. Processing costs 95.067 ms per turn plus 50 ms for submission. A separate stress pass raises processing to 500 ms.

### How personality changes

After the opening the multiplier moves partway toward a common value. For example, a 75% shift toward 1.00 changes Very Fast from 0.45 to 0.8625 and Very Slow from 1.60 to 1.15. The multiplier still applies to a sampled duration specific to the position and clock.

| Strategy | Fraction of the shift applied after the opening |
|---|---|
| `baseline` | Zero. This reproduces the previous adaptive clock experiment. |
| `flat` | The same shift on every move. This checks whether simply narrowing the speed differences is sufficient. |
| `phase` | The full shift in the middlegame and half in the endgame. |
| `difficulty` | 20%, 60% or 100% for low, medium or high uncertainty. |
| `both` | Multiply the phase and difficulty fractions. The strongest effect is in high-uncertainty middlegames. |

**Phase.** After the first five timed moves per side, we count remaining material on the board before each move. A queen counts as four units, a rook two, and each minor piece one. Eight units or fewer across both sides counts as an endgame. This is a practical approximation. Some early positions will still be opening theory.

**Difficulty.** Use the entropy of Maia 79M's legal move probabilities with eight-position history, evaluated for the mover and opponent ratings. Low is below 0.9, medium is 0.9 to below 2.1, and high is at least 2.1, in natural logarithm units. These thresholds come from Enhanced Lookup. High uncertainty means that model probability is spread across moves. A difficult tactic can look obvious to the model, and several easy moves can look equally good. We never use a future move, game outcome or Stockfish score to compute these inputs.

### Selection and uncertainty

The four direct tests all shift 75% of the way toward 1.00 at maximum effect. Separately, the `_fit` versions use [October's grid](results/phase-grid.csv) to select from 25%, 50%, 75% or 100% strength and targets of 1.00, 1.15 or 1.30 for each family. The last two let everyone take more time, including Normal. We use one setting per family across all five styles and all clocks. With a 100% shift, styles coincide where the full shift applies.

The three equally weighted errors follow the [previous scoring rule](PRESSURE.md#choosing-the-settings). We average Bullet, Blitz and Rapid equally for selection. Lower is better.

1. **Matched games.** Compare mean seconds per completed timed turn (relative error), reaching five seconds or less before increment, and either player flagging (absolute rate gaps). Score each exact time control first and weight by game count within each pool.
2. **Wider human reference.** Compare reaching five seconds, flagging, and flagging immediately after a move that left at most five seconds before increment. Weight each control by its share of the [86,448-game reference](HUMAN.md). This is a different mix of clocks, using the same simulated lines. The reference includes some of the calibration games.
3. **Individual flag rates.** Compare each configured style's own flag rate against humans grouped by early pace. For each exact clock, use October quintiles of the player's first five timed turns. Ties move into the slower group. This is a rough proxy for personality.

The [opening-speed check](results/phase-opening.csv) separately applies the same cutoffs to both humans and bots, ignoring the bot labels. Both players must finish the five timed turns. We round simulated opening clocks to whole seconds to approximate PGN precision. Band 1 is fastest. A group's share of all flags and the chance that one of its players flags have different denominators.

The [paired 95% intervals](results/phase-paired.csv) resample 2,000 sets of whole November games within exact controls and hold the October choices fixed. Positive values favor the comparison. These intervals cover the matched-game error only. The wider reference and the speed proxies carry additional uncertainty.

A flag counts when the move arrives too late, before increment. Human clock expiries exclude disconnect claims. As in the previous experiment, a genuine human flag allows one last unplayed decision for a possible simulated flag. It never enters the completed-move averages. The fixed game lines cannot capture changing moves under pressure or continuing beyond a human resignation.

### Evidence and reproduction

- [All 11 controls and processing stress](results/phase-games.csv) · [All five personalities](results/phase-styles.csv) · [Larger human benchmark](results/phase-broad.csv)
- [Time per move by phase, uncertainty and speed](results/phase-pace.csv) · [Error breakdown](results/phase-errors.csv)

The pace table counts completed moves, so timeouts can change which positions contribute. `source_games` counts distinct lines and `turns` includes repeated simulations. A blank average means no completed moves.

Use the [clock experiment setup](GUARDS.md#reproduction) through sample preparation and both `replay_features.py` calls. From the repository root run

```sh
python -m research.phase "$T"
python -m unittest discover -s tests
```

Only aggregate output is retained. The runtime and model files are unchanged.
