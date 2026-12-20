# Bullet under pressure

[Illustrated report](../bullet.pdf) · [Interactive report](../bullet.html) · [Frozen plan](PLAN.md) · [Original study](../README.md)

**The strongest result is in 1+1.** A small delay adjustment near zero roughly halved the gap in flag rates on previously unused games. It improved the distribution of move times. The absolute error in their standard deviation rose by 1.5 ms. These results allow a sampled think to exceed the time left. With the normal 100 ms reserve, neither version flagged in 1+1 or 2+1 at our reference device cost.

## One game, one chance to lose on time

We played out the same recorded moves under 100 timing draws per game. Every pair of speed styles met four times. Neither player saw the other's future clock, the recorded ending or the game length. We counted the first flag by either side. Move times include 95.067 ms of processing and 50 ms for submission as a minimum.

| Control | Human flags | Original v2 | Trial | Reduction in absolute gap, percentage points (95% interval) |
|---|---:|---:|---:|---:|
| 1+0 | 65/120 · 54.2% | 35.5% | 36.7% | 1.2 (1.0 to 1.5) |
| 1+1 | 67/152 · 44.1% | 24.9% | 34.8% | 9.9 (8.6 to 11.1) |
| 2+1 | 34/120 · 28.3% | 18.6% | 23.5% | 4.9 (−1.6 to 5.7) |

[Paired estimates](paired.csv) use 10,000 bootstrap resamples of entire games, keeping the original and trial outcomes together. The 39,200 replays per setting represent 392 independent records. The interval for the residual 1+1 gap is −17.7 to −1.0 percentage points (trial minus human). There is still a gap. The 2+1 result is uncertain and the 1+0 change is small.

## Where the missing flags went

The v2 table learned from completed moves. If a player runs out of time, we know that their planned action took at least as long as they had left. There is no completed duration for the table to learn. Very quick replies become overrepresented near zero. This is one plausible cause, alongside whole-second rounding and the model's broad clock bands.

To distinguish fast replies from a failure to reach pressure, we gave the sampler each player's actual clock and position, including the unplayed final turn in a verified clock loss. We counted how often the sampled time would have reached or exceeded that clock. One turn can contribute a fraction of an expected expiry across draws.

| 1+1 time before decision | Decisions | Recorded expiries | Expected v2 | Expected trial |
|---|---:|---:|---:|---:|
| Under 2 s | 75 | 30 | 12.73 | 29.45 |
| 2 to under 3 s | 118 | 8 | 6.41 | 16.36 |
| 3 to under 5 s | 257 | 18 | 3.66 | 6.73 |
| 5 to under 8 s | 429 | 6 | 3.83 | 3.91 |
| 8 s or more | 8,340 | 5 | 11.10 | 11.10 |

The aggregate 67.55 expected versus 67 actual conceals opposite errors. **This is an expected count over human opportunities, never a game flag rate.** In 1+0, expected expiries under five seconds overshot from 55.38 to 71.95 against 61 actual. We would leave 1+0 alone. In 2+1, the corresponding figures were 10.70 and 16.94 against 26 actual. See [clock bands](pressure.csv).

In 1+1, 52.6% of human games reached five seconds before increment on a completed move. Both simulated versions reached it in 38.6%. The trial changes what happens once the player gets close to zero. It does little to change who reaches that point. In 1+1 it corrects the time spent on low and medium uncertainty decisions more accurately than on high uncertainty decisions. See [uncertainty groups](by-uncertainty.csv) and [speed styles](styles.csv).

## Are the distributions still right?

We measured completion times using the centisecond export. Subtract the new post-move reading from the previous same-side reading plus increment. We clipped small negative differences (as low as −0.04 s) at zero. We include the full set of positions with clocks, then compare completed human moves with sampled moves that beat the corresponding human clock. A sampled flag is counted in the risk analysis. We never count its entire duration as a completed move.

| Control | Move distribution error, ms | SD error, ms | Clock distribution error, s |
|---|---:|---:|---:|
| 1+0 | 167.5 → 168.6 | 149.0 → 149.5 | 1.685 → 1.686 |
| 1+1 | 195.7 → 168.5 | 110.9 → 112.4 | 2.298 → 2.355 |
| 2+1 | 243.5 → 230.9 | 282.3 → 285.2 | 4.217 → 4.233 |

Move distribution distance is Wasserstein-1 to the nearest centisecond, averaged over the three phases. Spread error is the absolute difference between population standard deviations, also phase averaged. Clock distance averages moves 10, 16 and 26. As before, a hypothetical clock comparison carries each expired side at zero. Actual game outcomes stop at the first expiry. The engineering tolerances in the [plan](PLAN.md) were 10 ms, 10 ms and 150 ms of deterioration respectively. All three controls met these tolerances on the point estimates. This does not imply every component improved.

In 1+1, 2,000 paired game resamples put the change in timing distribution error at −35.9 to −13.1 ms, and the change in spread error at −5.7 to +5.7 ms. These intervals describe sampling uncertainty conditional on the fitted model and fixed timing draws. [Intervals](timing-intervals.csv) · [Phase means and spreads](phases.csv) · [Checkpoint clocks](checkpoints.csv) · [Original rounded metric](whole-seconds.csv)

The older whole-second measure clips samples to the available clock on observed completed turns. It excludes turns starting at a rounded zero, converts errors to fractions of the nominal budgets and uses PGN clock readings. The centisecond analysis above uses a different population and unit. Compare rows within the same method.

## The missing continuation

A human flag ends the record. If a simulated player survived that turn, the fixed replay leaves the clock running in principle but offers no more decisions. This affects comparisons even when a model tracks risk on the real positions well. A simple illustration uses only the observed human chance of flagging at each decision number. Summed across all turns at risk, it gives the human number by construction. Applied as independent probabilities up to each game's observed length, stopping at the first flag, it gives only 31.2% in 1+1. This illustration ignores position and clock state and does not quantify the actual bias.

As a second sensitivity check we sampled moves using Maia 79M from each of the 166 fresh clock losses, keeping both original ratings and the last eight positions. Each line has one continuation shared by all timing draws and both models. The first generated move is the decision that the human never completed. Additional moves are counted after that decision. The simulation stops at a board ending, threefold repetition, fifty moves without pawn move or capture, or at most 50 extra moves per side. Other games retain their recorded endings. We checked that all moves are legal and every fixed-line result is unchanged up to its original endpoint.

| Control | Human | Fixed | +2 moves | +5 | +10 | +20 | +50 |
|---|---:|---:|---:|---:|---:|---:|---:|
| 1+0 | 54.2% | 36.7% | 39.8% | 43.5% | 48.8% | 54.8% | 56.8% |
| 1+1 | 44.1% | 34.8% | 36.7% | 38.9% | 41.8% | 45.2% | 47.3% |
| 2+1 | 28.3% | 23.5% | 24.5% | 26.0% | 28.1% | 31.3% | 33.3% |

The table shows the trial across all games, with horizons in additional moves per side. At +50 the original v2 rates were 55.9%, 34.5% and 26.4% respectively. In 1+0 the original policy was already close at longer horizons. The largest 1+1 benefit comes from accounting for time spent near zero. The simulated result can pass the human rate when bots play on far enough.

[Results by horizon](continuation.csv) · [Generated lines and position features](continuations.jsonl)

No human resignation model, latency jitter or clock-dependent move selection is included. A continuation can run far longer than real players would tolerate. It is a sensitivity check on the comparison, not a new estimate of the true flag rate. We did not choose any horizon to calibrate a timing rule.

## Research use

The original v2 defaults are unchanged. Each trial only transforms a previously sampled target. Use `bullet_trial(seconds, base=60, inc=1, left=3, ply=70, legal=18)` in [Python](../../rhythm.py), `bulletTrial(seconds, turn)` in [JavaScript](../../rhythm.mjs) or `bulletTrial(seconds, base: 60, inc: 1, left: 3, ply: 70, legal: 18)` in [Dart](../../rhythm.dart) before calling the existing wait helper. Inputs are in seconds with the same conventions as the [v2 examples](../README.md#use-the-model). The correction uses arithmetic only and requires no new model pass. It is optional. Calling the helper for all three clocks exercises all three trials.

The wait helper still reserves 100 ms and subtracts processing and submission. In the unguarded research simulation, the clock charge is the greater of target or processing plus submission. It can exceed the time available. Under the reserve, the charge is the greater of the unavoidable processing and submission time or the target capped at time left minus 100 ms. A positive increment larger than this fixed unavoidable cost guarantees survival after a timely move. Deliberately slowing processing for more losses would distort normal moves. Neither app changed. [Latency and reserve checks](summary.csv) · [Game-level pairs](games.csv)

## Reproduce

Use Python 3.12, NumPy 2.5.5 and chess 1.11.2 as in the [main instructions](../README.md#reproduce-from-the-published-data). Start at the repository root. The checked-in data include the complete inputs needed for offline evaluation.

```sh
shasum -a 256 -c study/bullet/SHA256SUMS
python -c 'from study.bullet_eval import search; search()'
python -m study.bullet_results
python -m study.bullet_extra
python -m study.report
python -m unittest discover -s tests
node study/ports.mjs
dart study/ports.dart
git diff --exit-code -- study/bullet study/bullet.html
```

The optional PDF export uses `node study/print.cjs bullet` with Chrome and Playwright. [Calibration data](calibration.jsonl) add ordered centisecond readings to the prior study’s detailed games, filtered to Bullet in train, development and test order. [Fresh data](fresh.jsonl) add `cs` to the [same schema](../README.md#how-to-read-the-sample). [Continuation records](continuations.jsonl) use the zero-based fresh row, UCI suffix, subsequent entropy/legal counts and stop reason. The earlier flag position is already in the fresh data. All clock and feature records are stripped of handles and game IDs. Public games can still be recognized from their moves.

The [grid](grid.csv) records the 2026 development trials, including alternatives rejected for suppressing fast replies or overshooting the risk at the same clock. The [frozen plan](PLAN.md) and parameters precede scoring the 2025 games. No further choices were fitted to those games.

### Optional source audit

Use the same zstd, pinned adapter, verified 79M weights and ONNX Runtime as in the [original extraction](../README.md#re-extract-from-scratch). In a private temporary directory with `ADAPTER` and `T/79m.onnx` set up, fetch the 16 MiB prefixes of January–June 2026 as in that procedure. Then run the following from the checkout.

```sh
for m in 01 02 03 04 05 06 07 08 09 10 11 12; do
  curl -fLsS --range 0-16777215 --max-filesize 16777216 \
    "https://database.lichess.org/standard/lichess_db_standard_rated_2025-$m.pgn.zst" \
    -o "$T/2025-$m.zst"
done
for split in calibration fresh; do
  python -m study.bullet_data prepare "$T" "$split"
  python -m study.bullet_data export "$T" "$split"
done
for m in 01 02 03 04 05 06 07 08 09 10 11 12; do
  PYTHONPATH="$ADAPTER" python research/replay_features.py "$T" "$T/79m.onnx" "2025-$m"
done
python -m study.bullet_data pack "$T" calibration
python -m study.bullet_data pack "$T" fresh
PYTHONPATH="$ADAPTER:research" python study/continue_bullet.py "$T/79m.onnx"
```

[Public Lichess data](https://database.lichess.org/) are CC0. The collection reads the public game exports in sequential batches, keeps only clocks and status in temporary audit records, discards any terminal clock entry beyond the last move and checks every completed reading against the PGN within half a second. The fresh games have unique player names within the sample. Accounts may recur across years. Neither identity nor the eventual outcome enters the sampler. Different inference hardware can change entropy decimals or sampled continuations. The released JSONL files fix the observations for exact replication. Discard temporary files after the audit.
