# Should the bots speed up in time trouble?

**Starting at 30% of the clock overcorrects. Starting at 10% helps the slowest styles, but still leaves most flags concentrated among them.** The simpler fixed multiplier with a soft budget remains a useful research baseline. The runtime keeps its existing clock protections.

## What happened on the 440 November games?

We first kept the previous budgets and changed only the response to pressure. The share of games ending on time fell from 22.36% to 4.74%. Humans flagged in 25.68%. Enhanced Lookup already accounts for the clock, so a second strong acceleration can make time losses far too rare.

We then used October to choose both a budget and a pressure response per pool. The table shows the chance of **either player** flagging. The two rightmost columns use the same selection criteria. The fixed comparison allows the budget to change without adding acceleration.

| Pool | Human | Previous primary | Add 30% onset only | Refit fixed | Refit adaptive |
|---|---:|---:|---:|---:|---:|
| Bullet | 47.50% | 46.00% | 12.20% | 46.00% | 43.77% |
| Blitz | 21.50% | 20.53% | 3.10% | 20.53% | 17.49% |
| Rapid | 10.83% | 1.76% | 0.01% | 7.61% | 5.70% |

The fixed fit selected a 20% soft budget in all three pools. The adaptive fit allowed more time before accelerating. It selected a 50% soft budget in Bullet and 75% in Blitz and Rapid, retaining half the excess in each. All three adaptive fits begin speeding up below **10%**. The emergency target is 40% of the raw draw in Bullet and 25% elsewhere, subject to the increment adjustment below.

| Pool | Seconds per move, human / adaptive | Games reaching ≤5 s, human / adaptive | Adaptive flags at 500 ms processing |
|---|---:|---:|---:|
| Bullet | 2.52 / 2.62 | 55.0% / 58.0% | 48.6% |
| Blitz | 5.64 / 5.45 | 20.0% / 25.9% | 18.6% |
| Rapid | 13.89 / 13.67 | 9.2% / 7.5% | 6.0% |

The matched-game error was **0.0670 fixed versus 0.0678 adaptive**. The paired 95% interval for the reduction was −0.0090 to +0.0054. Neither has a clear advantage on this measure. The adaptive fit reduced the individual-style error in each pool, with little change to the combined Blitz score. In Rapid the change of budget alone explains much of the improvement over the previous primary rule.

At **15+10**, adaptive turns took 20.04 seconds against 21.19 human. Flags were 3.14% versus 8.33% in these 48 games. The larger human reference estimates 3.92% for 15+10. Only nine games in the entire November Rapid pool supplied any completed turn after that player fell to five seconds or less before increment.

## How much did the five personalities change?

Here the percentages measure the chance that **the named bot itself** flags against the equal mix of opponents. Each cell shows refit fixed → refit adaptive. The first column measures adaptive opening pace across all controls.

| Style | First five timed turns, seconds per move | Bullet | Blitz | Rapid |
|---|---:|---:|---:|---:|
| Very Fast | 1.82 | 0 → 0% | 0 → 0% | 0 → 0% |
| Fast | 2.80 | 0.88 → 1.16% | 0.02 → 0.03% | 0 → 0% |
| Normal | 3.99 | 12.01 → 12.97% | 1.96 → 1.88% | 0.03 → 0.20% |
| Slow | 5.27 | 38.50 → 35.94% | 14.22 → 12.18% | 4.04 → 3.16% |
| Very Slow | 6.55 | 63.63 → 59.35% | 35.14 → 29.63% | 14.70 → 10.90% |

Slow and Very Slow occupy 40% of the seats and account for **91.1%** of adaptive flags, down from 92.5% with the refit fixed budget. The original primary fit was 92.1%.

We also hid the configured labels and grouped both humans and bots by the time they actually spent on their first five timed turns. The two slowest opening groups accounted for 50.4% of human flags and 88.4% of adaptive flags. They occupied 43.5% and 53.0% of the respective seats. The fastest opening group flagged on 8.3% of human sides versus 0.5% of adaptive sides. The gap persists even when both sets are classified in the same way.

**Next experiment.** Keep a distinct opening pace, then test a weaker personality effect through the middlegame. A bot that habitually moves very fast rarely reaches the threshold where an emergency adjustment can matter. It should still be able to invest time in difficult decisions. Check that idea on fresh games before considering any change to live timing.

## Cross-check against the 86,448-game reference

Each cell is **human / refit adaptive**. This comparison weights the same simulated November lines by the larger sample's mix of exact controls. It is a different mix from the first table.

| Pool | Reached ≤5 s | Flagged | Flagged after ≤5 s |
|---|---:|---:|---:|
| Bullet | 60.2% / 56.5% | 53.8% / 45.5% | 50.2% / 39.9% |
| Blitz | 24.0% / 26.5% | 21.8% / 19.5% | 17.4% / 15.7% |
| Rapid | 5.6% / 10.4% | 7.3% / 8.6% | 4.6% / 7.5% |

The previous settings tuned to this larger reference produced 50.5%, 21.6% and 11.1% flags respectively. Adaptive timing moved Rapid closer on flags while making Bullet and Blitz less accurate. Rapid still reaches time trouble more often than humans.

## How the experiment works

### One change at a time

The [previous replay](GUARDS.md) kept each style multiplier fixed while the lookup table already used four clock bands. Here the same table still supplies one draw per move. The experiment adds a continuous adjustment **after** multiplying that draw by the bot's usual speed and **before** applying the soft clock budget.

The direct test starts accelerating below 30% of the initial clock. Use the time left before the most recent increment, floored at zero. At the threshold the target is unchanged. At zero it falls to a quarter of the original unscaled draw or one increment, whichever is larger. The adjustment can only shorten a target. Interpolate linearly between those points.

For example, in 1+0, a four-second draw produces a Very Slow target of 6.4 seconds. At 18 seconds remaining it stays at 6.4. At nine seconds the adjusted target is 3.7. Very Fast goes from 1.8 to 1.4 on the same draw. The soft budget can shorten either target further. The increment is never credited in advance. Processing and submission still cost time, and a late move still flags.

### Choosing the settings

| Label | What it measures |
|---|---|
| `previous` and `pressure` | Previous primary budgets, without and with the direct adjustment. |
| `previous_broad` and `pressure_broad` | Same test on the previous budgets selected against the 86,448-game reference. |
| `fixed_fit` and `adaptive_fit` | Best fixed and adaptive alternatives selected separately in October using the same scoring rule. |

We tried five combinations of budget and retained excess (10/25, 20/50, 75/10, 50/50 and 75/50, in percent). Each uses 100 ms of nominal reserve with no per-move ceiling. These are soft limits. A long think can use the reserve. For each budget we tried fixed speed and all six combinations of 10%, 30% or 60% onset with 25% or 40% of the unscaled draw at maximum pressure. For example, `soft-20-100-50/30/25` denotes a 20% budget, 100 ms reserve, half the excess retained, 30% onset and 25% endpoint.

For each pool, the [October selection score](results/pressure-grid.csv) gives equal weight to three average absolute errors. Lower is better.

1. **Matched games.** Relative error in seconds per completed timed move, plus absolute gaps in the fractions reaching five seconds and flagging, averaged by exact control and weighted by game count.
2. **Larger reference.** Gaps in the fractions reaching five seconds, flagging and flagging immediately after a low clock. Each exact control receives its share of the [86,448-game human sample](HUMAN.md). That sample includes some October calibration games.
3. **Individual styles.** Gap in each side's own flag rate against the corresponding human early-speed group, averaged equally over five groups. These are approximate labels. Each human's mean time on their first five timed turns is compared with October quintiles for that exact clock. Ties enter the higher band. This is a noisy measure of early pace, not a persistent playing profile.

As a separate diagnostic, [observed opening speed](results/pressure-opening.csv) ignores the configured personalities. It applies the same October cutoffs to both humans and simulated sides. Simulated clocks are rounded to whole seconds after the fifth timed turn to approximate PGN precision. Games must reach this point for both players. Band 1 is fastest. This check never enters selection.

The same five personality multipliers apply across all pools. Every style meets every opponent style in both colors, with 16 timing sequences for each of the 25 ordered pairings. The same random draws are used for all policies on each line. There are 456 October games for selection and 440 separate November games for comparison. The November sample was also used in the previous report. It is independent of October but is a repeat benchmark. No new games were played live.

### Reading the evidence

- [Game results and 500 ms stress test](results/pressure-check.csv) include all 11 exact controls. [Individual results](results/pressure-styles.csv) count only the named side. A game can have at most one flag. With five equally represented speeds, the mean individual flag rate is half the game rate.
- [Time on completed moves](results/pressure-pace.csv) covers the first five timed turns per side, turns starting below 10% of base time after subtracting increment, and turns after the player's previous move left at most five seconds before increment. These groups can overlap. The count of contributing original games matters more than the number of simulated turns. A different policy changes which positions reach each group. Human clocks have one-second precision.
- [Weighted human comparisons](results/pressure-broad.csv) apply the larger sample's mix of time controls to the November replays. The last column uses all games as its denominator. [Validation errors](results/pressure-errors.csv) report all three parts of the selection score separately.
- [Paired intervals](results/pressure-paired.csv) apply to the matched-game error alone. Positive values favor the new setting. The 95% ranges resample whole November games 2,000 times within each control. They hold the October choices fixed.

As in the [previous study](GUARDS.md), the first move per side is free. Each timed turn incurs 95.067 ms of processing and 50 ms of submission cost, with a separate run at 500 ms of processing. Disconnect claims are excluded from flags. On a genuine human clock expiry the replay also tests the unplayed last turn for a possible flag. It never counts as a completed move. Replaying fixed lines cannot capture a player changing moves, resigning earlier or playing on beyond the recorded game.

### Reproduce

Follow [the clock study setup](GUARDS.md#reproduction) through sample preparation and both `replay_features.py` invocations. The old simulation arrays are unnecessary. From the repository root run

```sh
python -m research.pressure "$T"
python -m unittest discover -s tests
```

Only aggregate results are published. No model or runtime changes are required.
