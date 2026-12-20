# How much should fast personalities affect ordinary Bullet moves?

**Keep the 50% reduction as a research candidate for 1+0 and 2+1. Leave 1+1 alone.** Halving the speed discount raises the Fast multiplier from 0.70 to 0.85 and Very Fast from 0.45 to 0.725 on eligible decisions only. This improved time use on both months' 1+0 and 2+1 lines. Very Fast still leaves too much time, especially in 2+1.

This is a judgment across multiple measures. The change with the closest total time can make the bot spend longer on medium-uncertainty positions than on the difficult ones. The comparison by uncertainty was added after viewing the first results. It is an exploratory check.

## Ordinary decisions at identical clocks

Mean seconds per eligible decision in November, with both bot styles evaluated at exactly the clocks and positions of the two fastest human groups. Each reduction column shows **Very Fast / Fast**.

| Clock | Eligible turns | Human | Unchanged | 25% | 50% | 75% | 100% |
|---|---:|---:|---:|---:|---:|---:|---:|
| 1+0 | 613 | 1.86 | 0.85 / 1.29 | 1.09 / 1.42 | 1.33 / 1.55 | 1.58 / 1.69 | 1.82 / 1.82 |
| 2+1 | 422 | 4.52 | 2.28 / 3.51 | 2.95 / 3.87 | 3.63 / 4.24 | 4.30 / 4.61 | 4.97 / 4.97 |
| 1+1 | 175 | 2.91 | 1.51 / 2.31 | 1.95 / 2.55 | 2.39 / 2.79 | 2.83 / 3.03 | 3.26 / 3.26 |

Across **all** decisions on moves 17–36, including unchanged ones, Fast went from 1.33 to 1.52 seconds in 1+0 (humans 1.81) and from 3.54 to 3.95 seconds in 2+1 (humans 4.49). Very Fast went from 0.90 to 1.26 and from 2.38 to 3.13 seconds respectively. The October results point the same way. On 1+0 the Fast average rose from 1.39 to 1.57 against 1.78 human, and on 2+1 it rose from 3.50 to 3.99 against 4.08.

## Remaining time after move 36

These are full replays with each bot spending its own time. November means in seconds, including increment. Arrows compare unchanged to 50% reduction. Only sides that played through that checkpoint contribute.

| Clock | Human sides | Human | Very Fast | Fast | Very Fast distribution gap | Fast distribution gap |
|---|---:|---:|---:|---:|---:|---:|
| 1+0 | 26 | 16.9 | 35.0 → 27.5 | 19.8 → 16.2 | 18.1 → 10.6 | 3.0 → 2.0 |
| 2+1 | 28 | 35.6 | 92.3 → 77.7 | 50.6 → 44.0 | 56.7 → 42.0 | 15.0 → 8.5 |
| 1+1 | 5 | 36.4 | 40.2 → 33.9 | 17.5 → 15.5 | 7.0 → 7.5 | 18.9 → 20.9 |

For 1+0 and 2+1, the move 36 distribution gaps also fell in October. Restricting November comparisons to the corresponding human speed group instead of pooling the two gives the same direction of improvement at move 36. There are only 7 to 19 human sides per group there.

### Why keep 1+1 separate?

In November, at move 16 Fast already had 38.3 seconds left against 54.7 for the pooled fast humans. The opening was frozen. At move 26, on 17 human sides, Fast fell from 21.8 to 19.0 seconds against 36.6 human. October Fast also moved further away at that checkpoint. Very Fast results were mixed. A better single-move average cannot compensate for already spending too much early. The 1+1 clock was outside the timing table's training controls. Inspect its opening pace separately before choosing a change.

### Why stop at 50%?

A 75% reduction made Very Fast spend **1.86 seconds on medium uncertainty vs 1.70 on high** at 1+0, and **5.04 vs 4.79** at 2+1 in November. This reversal appeared on both clocks in October too. At 50% the corresponding November pairs were 1.57 vs 1.70 and 4.25 vs 4.79. Humans averaged 2.11 vs 3.02 and 5.35 vs 7.93. The high-uncertainty sample is small (50 and 59 November decisions). The averages describe different positions, not a guarantee about individual moves.

Removing the discount entirely gives close ordinary-move times for 1+0. It also erases the distinction between the fast styles on eligible moves and increases this reversal. The 50% setting was the strongest tested common reduction that preserved the direction of both uncertainty comparisons across both months for both fast styles.

## Flags as a secondary check

On the same fast human sides in November, Fast flagged in 3.93% → 6.58% of 1+0 replays (humans 12/50) and 0.28% → 0.43% of 2+1 replays (humans 7/44). Very Fast went from 0.03% → 0.65% and 0% → 0.03% respectively. The 1+1 sample had one human expiry in 20 sides. Fast rose from 2.00% to 2.56%, and Very Fast from 0.25% to 0.31%. A large discrepancy remains on 1+0 and 2+1. No delays were added to hit a target flag rate.

## Experiment design

The baseline is [the previous Bullet experiment](BULLET.md) with `fast_only` complex long thinks. The two sources were 120 October and 120 November Lichess games, each month split into 48 at 1+0, 24 at 1+1 and 48 at 2+1. The two months have separate players. October provided the speed cutoffs and a first comparison. November is a repeat benchmark used in the earlier investigation. These are exploratory comparisons.

Each game runs through the same 25 ordered speed pairings and 16 random sequences per pairing under five settings. That gives 480,000 game replays on 240 recorded source lines. Repeated draws do not supply additional human games. The experiment is offline. No engine, runtime or live site behavior changed.

### Eligibility

- Preserve all opening timing through move 16, including the first free move for each side. The replay checks identical clocks and game survival throughout this window.
- Apply the change on moves 17 through 36 inclusive, with more than one legal move, [middlegame material](PHASE.md#how-personality-changes) and legal move entropy below 2.1. Low and medium uncertainty are our proxy for ordinary decisions. Endgames and moves after 36 keep their existing behavior.
- At least 10% of starting time must remain after subtracting the previous increment. Below this, the old acceleration applies unchanged. Keep the 50% soft budget, 100 ms nominal reserve, half excess, 95.067 ms processing cost and 50 ms submission cost.
- At high uncertainty the earlier [long-think rule](LONG_THINKS.md) still preserves the full unscaled draw for fast players if the draw is at least three times typical and the clock permits. Later clock paths may differ, so the same rule can still produce different waits.
- Reduce only the discount below the unscaled draw. Normal, Slow and Very Slow keep their timing rules. They can encounter different results if a faster opponent now flags first.

| Reduction in personality influence | Very Fast multiplier | Fast multiplier |
|---|---:|---:|
| 0% | 0.4500 | 0.7000 |
| 25% | 0.5875 | 0.7750 |
| 50% | 0.7250 | 0.8500 |
| 75% | 0.8625 | 0.9250 |
| 100% | 1.0000 | 1.0000 |

### What we measured

**Humans.** As before, compare players who spent less than the October 40th percentile for their exact clock over the first 15 timed turns. Both sides must finish move 16. The pooled group includes the two fastest fifths. A separate comparison matches each bot style only to its corresponding human fifth. Whole-second ties go to the slower group. These are observations of early pace in one game. The sample is especially small for 1+1.

**Pace.** For each completed human move from 17 to 36 with a positive recorded starting clock, integrate the entire timing histogram at that same position, rating and clock. This isolates the change in move time. The `all` rows cover the whole window including unchanged decisions. The `ordinary` rows restrict it to eligible moves. Speed-named rows restrict the human comparison to one opening-speed band.

**Remaining time.** Separately replay both clocks from the start. At each checkpoint, use only human sides that reached that move. Give each side 80 bot paths per personality, continuing along the recorded line if the opponent flags first and counting zero after the bot's own expiry. Average the absolute gap between the two sorted samples after giving each human clock equal weight to its 80 bot paths. This measures the distance between distributions in seconds, including differences in spread. Lower is closer.

**Clock trouble and flags.** Stop at the first expiry. A low clock means reaching five seconds or less before the increment on a completed move. Speed-named rows replay each configured personality on the fast human sides. `observed-fast` applies the same opening-time cutoff to humans and all simulated personalities using rounded clocks. A final unplayed decision is included only for a confirmed clock expiry. The replays cannot tell us what moves players would have chosen under different pressure or how a game would have continued after the recorded line.

### Evidence

[All move times](results/bullet-discount-pace.csv) · [Clock distributions](results/bullet-discount-clocks.csv) · [Low clocks and flag counts](results/bullet-discount-risk.csv)

Follow the [clock study setup](GUARDS.md#reproduction) through `research.guard_sample`, then run from the repository root.

```sh
python -m research.bullet "$T" --prepare
python -m research.bullet_middle "$T" --prepare
for split in bullet-calibration bullet; do
  PYTHONPATH="$ADAPTER" python research/replay_features.py "$T" "$T/79m.onnx" "$split"
done
python -m research.bullet_middle "$T"
python -m unittest discover -s tests
```
