# How much of the starting clock has actually been spent?

**Keep the rule through move 16 as an opening research candidate.** It improved opening clock estimates in 1+1 and 2+1 in both months. Every simulated clock and result in 1+0 stayed identical. Full-game flag rates moved further from humans on both increment controls, especially 1+1. I would leave the runtime unchanged.

## Seconds left after move 16

All five personalities weighted equally, with increment included. Each row uses the same human lines across all three variants.

| Control | Human sides | Human | Original | Through 10 | Through 16 | Change in MAE through 16 (95% interval) |
|---|---:|---:|---:|---:|---:|---:|
| 1+0 | 232 | 40.78 | 38.94 | 38.94 | 38.94 | 0.00 |
| 1+1 | 210 | 39.53 | 25.66 | 36.77 | 39.58 | −6.26 (−8.10 to −4.36) |
| 2+1 | 216 | 86.31 | 77.77 | 79.55 | 82.15 | −1.13 (−1.77 to −0.50) |

In 1+1 the new rule through move 16 reduced mean absolute error by 6.33 seconds in July and 6.18 in August. The average hides variation. The error per side still averaged 11.58 seconds. Stopping at move 10 gave a slightly closer overall distribution at move 16 (3.74 seconds vs 3.85), but larger errors on individual games. In 2+1 the distribution gap fell from 9.80 to 5.60 seconds through move 16. On move 36, neither increment control showed clear evidence of improved MAE.

### 1+1 by opening speed

| Group | Human sides | Human | Original | Through 10 | Through 16 |
|---|---:|---:|---:|---:|---:|
| Very Fast | 29 | 59.14 | 49.16 | 57.09 | 59.77 |
| Fast | 41 | 51.59 | 38.13 | 49.20 | 52.63 |
| Normal | 38 | 44.61 | 22.98 | 36.66 | 39.64 |
| Slow | 50 | 36.48 | 12.14 | 24.50 | 26.96 |
| Very Slow | 52 | 18.33 | 6.20 | 16.21 | 18.74 |

On moves 2–5 at the human positions and clocks, 1+1 humans averaged 1.25 seconds per turn. The original model expected 3.14 and the new rule 1.19. On moves 11–16 the corresponding times were 3.29, 3.87 and 3.35. When players had already spent over 35% of the starting allowance, the new rule still allowed longer thinks on moves 11–16 (3.77 seconds against 3.96 human, 656 turns).

## What happens later?

Percentage of games where either side flagged, using all 120 games per control.

| Control | Human | Original | Through 10 | Through 16 |
|---|---:|---:|---:|---:|
| 1+0 | 56.7% | 50.4% | 50.4% | 50.4% |
| 1+1 | 49.2% | 45.7% | 32.7% | 30.1% |
| 2+1 | 33.3% | 30.5% | 28.5% | 26.5% |

In 1+1, reaching five seconds or less moved closer to the human rate (64.8% → 52.7% against 57.5%). Actual simulated flags dropped much further. The human flag rate varied between July (58.3%) and August (40.0%). Both months were above the new simulation.

An exploratory [follow-up on moves 17–26](results/bullet-fullness-followup.csv) evaluates the same positions with the same human clocks in each opening-speed group. Both experiments have returned to the original lookup by this point. In 1+1, Very Fast spent 1.86 seconds per move against 2.90 human, and Fast spent 2.71 against 3.50. Slow and Very Slow went the other way, spending 4.72 and 4.44 against 3.18 and 2.66. These comparisons use completed turns and cannot establish the cause of individual flags.

The next experiment should check whether reducing the influence of opening speed during ordinary 1+1 middlegame decisions narrows this spread. Preserve the complex-position waits and evaluate flag rates separately. The earlier sample suggested avoiding that change in 1+1 when bots had already overspent in the opening.

## The opening rule

On each turn, subtract increments already earned from the current clock and divide by the starting time. Clamp the fraction to 0–100%. This is equivalent to subtracting the time actually used from the starting allowance. For example, before move 10 in 1+1 a player with 60 seconds showing has earned eight increments and spent eight seconds. The lookup sees 52/60, or 87%. A player with 46 seconds showing has spent 22 seconds, so the lookup sees 38/60, or 63%. That falls below the 65% threshold for the highest band.

The fraction only selects a timing distribution. The actual clock still pays for computation, waiting and submission and receives every earned increment. The earlier [1+1 diagnosis](ONE_PLUS.md) tested forcing a particular row. This experiment lets the lookup change rows as a player spends time.

We tested the existing lookup (`through=0`) and the new rule through moves 10 and 16 inclusive. On the next move the lookup resumes dividing remaining time by base plus 40 increments. All three use the same Enhanced Lookup table, duration scale, move sequence, random draws, five personalities, 10% time-pressure rule and complexity-based long thinks. The 50% reduction in the fast-player discount remains on ordinary 1+0 and 2+1 moves 17–36. All changes are confined to offline research.

## Method

- **Fresh human games.** From the July and August 2026 Lichess rated archives, take the first 60 eligible games per control per month. Exclude tournament games, BOT accounts, custom positions, ratings outside 600–2600, unusable clocks and lines shorter than 12 plies. Exclude anyone in the 2,048 September–November training and replay games. Each of the 720 new players appears once. These are bounded samples from earlier months, so the results do not establish how the entire player population behaves.
- **Replays.** Each of the 360 games has 25 personality pairings × 16 draws per policy, giving 144,000 paired simulations per policy. All positions use the recorded moves and Maia 79M features. Simulations cannot predict changes in move choice, resignation or game length. Human clocks are recorded to whole seconds.
- **Clock checkpoints.** Require both humans to have completed the checkpoint. Measure each side independently, continuing after an opposing simulated flag and recording zero after its own expiry. The primary comparison uses everyone at move 16 with equal weight per bot personality. The speed breakdown uses October cutoffs for seconds spent through move 16, restricting to games that reached that move. These describe the observed opening, not a stable trait. The model never sees the human speed group.
- **Error.** The distribution gap is the average distance between sorted human and simulated clocks, weighting each human side equally. Mean absolute error (MAE) compares each human clock with the average simulated clock for that side. Negative MAE changes mean improvement. The 95% intervals resample whole games 2,000 times with both sides and all variants kept together. Repeated bot draws are not independent human observations.
- **Same-clock pace.** On each completed turn, evaluate all possible sampled waits for each personality at the actual human clock. The opening column uses the new rule throughout moves 2–16. The first move is free. Rows grouped by time spent distinguish players who have used more than 35% of their starting allowance.
- **Risk.** Stop at the first flag. Low means either side reached five seconds or less before an increment on a completed move. Of 171 PGN time forfeits, the Lichess export confirmed 167 clock expiries. Only those add a final unplayed decision. Personality columns give percentage points of all simulated games lost on time by each style and sum to the overall flag rate before rounding.

[Clock checkpoints and intervals](results/bullet-fullness-clocks.csv) · [Pace at human clocks](results/bullet-fullness-pace.csv) · [Low clocks and flags](results/bullet-fullness-risk.csv) · [Research code](research/fullness.py)

## Reproduce

Use the [research Python environment, adapter and 79M weights](REPRODUCE.md). With an empty scratch directory `$T`, run from the repository root. Preparation checks the archive and sample hashes and uses the public Lichess export for time-forfeit status. Only aggregates belong in Git.

```sh
for m in 07 08 09 10 11; do
  curl -fLsS --range 0-16777215 --max-filesize 16777216 \
    "https://database.lichess.org/standard/lichess_db_standard_rated_2026-$m.pgn.zst" \
    -o "$T/$m.zst"
done
python -m research.fullness "$T" --prepare
PYTHONPATH="$ADAPTER" python research/replay_features.py "$T" "$T/79m.onnx" fresh
python -m research.fullness "$T"
python -m unittest discover -s tests
```
