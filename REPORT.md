# How much timing realism can a lookup table buy?

**Recommendation** — Trial the 9.6 kB entropy table first if the host already has legal move probabilities. Keep the 26 kB Enhanced Lookup as the reference. Its rating split bought only 0.0015 seconds of additional score improvement, with an interval spanning zero. Both support the same five speed settings. If extracting probabilities complicates integration, the context table alone delivers a 16.8% improvement.

The largest gain came from learning a typical pace for each control. Position information helps further. A second neural network still performed best in this test.

## Timing accuracy

We predicted a distribution of think times before each move and compared it to the recorded clock difference. The continuous ranked probability score (CRPS) measures error in seconds. Lower is better. It rewards assigning probability near the observed duration and penalizes a forecast that spreads probability too widely. A 17.7% lower score does **not** mean games finish 17.7% faster.

| Forecast | CRPS | Reduction vs v4 | Mean seconds | Moves ≥8 s |
|---|---:|---:|---:|---:|
| Human observations | — | — | 6.99 | 25.1% |
| Mute v4 | 5.515 | — | 1.41 | 0.2% |
| Clock only | 4.685 | 15.0% | 3.06 | 11.3% |
| Phase, pressure, rating | 4.586 | 16.8% | 3.10 | 11.9% |
| Phase, pressure, highest probability | 4.544 | 17.6% | 3.12 | 12.0% |
| Phase, pressure, entropy | 4.542 | 17.6% | 3.11 | 11.9% |
| Enhanced Lookup, adding rating to entropy | **4.540** | **17.7%** | **3.11** | **11.9%** |
| 23M Ponder | 4.454 | 19.2% | 3.37 | 13.4% |

The ratio of score improvements is (5.515006 − 4.540147) / (5.515006 − 4.454497) = **91.9%**. All candidates used the same timing-style population and delay rules. The large remaining gap in mean times reflects how strongly those rules compress long thinks.

| Pool | Moves | Mute v4 | Enhanced | Ponder | Enhanced gain | 95% interval for score saved vs v4 |
|---|---:|---:|---:|---:|---:|---:|
| Bullet | 1,198 | 1.784 | 1.552 | 1.474 | 13.0% | 0.198–0.266 s |
| Blitz | 2,160 | 4.609 | 3.929 | 3.819 | 14.7% | 0.625–0.735 s |
| Rapid | 1,200 | 10.872 | 8.623 | 8.574 | 20.7% | 2.023–2.479 s |
| All controls | 4,558 | 5.515 | 4.540 | 4.454 | 17.7% | 0.907–1.044 s |
| Unseen controls only | 720 | 6.218 | 5.057 | 4.969 | 18.7% | 0.940–1.374 s |

[Full breakdown](results/comparison.csv) · [Paired model comparisons](results/paired.csv)

- Enhanced improved on v4 in all 11 controls. The smallest gain was 5.6% at 1+0. At 15+10, humans averaged 17.69 seconds, v4 averaged 1.99, Enhanced 6.78 and Ponder 7.51.
- Adding position information to the context model saved 0.046 s of CRPS (95% interval 0.037–0.055). Ponder saved a further 0.086 s vs Enhanced (0.068–0.103). Entropy and top probability were too close to distinguish here.
- Only 31 positions had one legal move. Their improvement over v4 was inconclusive. On all 43 decisions below five seconds, v4 and Enhanced imposed zero additional wait.
- [Repeating the current board eight times](results/styles.csv) instead of using actual history changed Enhanced CRPS from 4.540 to 4.544. That comparison only concerns time prediction. It says nothing about changes to playing strength.

## What a speed setting does

Each bot keeps one speed label across controls. There is still randomness from move to move. We multiply one sampled target by the style factor, then apply the cap and subtract elapsed time. [All five mean times](results/styles.csv) were strictly ordered within each tested control.

When we hold the position and random draw fixed, the limits produce **identical times for all five styles on 23.4%** of draws. Slow and Very Slow coincide on **54.6%**, rising to **71.7% in 15+10**. These are probability-weighted ties after applying the limits. Keeping the limits protects the clock but compresses the slow end. A style is a tendency, never a guaranteed delay.

### Do humans maintain a pace?

An exploratory check used 411 held-out player sides with at least 31 moves on the eight familiar controls. Within each control we grouped players by how fast they played moves 2–16, using quintile boundaries learned in training. Each figure below is the median ratio of a player’s average think time to the training median for that control and segment.

| Opening pace | Players | Moves 2–16 | Moves 17–31 |
|---|---:|---:|---:|
| Very fast | 98 | 0.52× | 0.91× |
| Fast | 72 | 0.79× | 0.97× |
| Middle | 76 | 1.01× | 1.02× |
| Slow | 71 | 1.31× | 1.07× |
| Very slow | 94 | 1.86× | 1.01× |

The groups converge, especially at the slow end. This could reflect opening familiarity, clock pressure, game selection and regression to the mean. [This check](results/human-pace.csv) uses one game per player. It cannot establish a stable personal trait across games or controls. The multipliers remain Mute’s existing design choices.

## How it works

1. Estimate control duration as initial seconds + 40 × increment. Fit a mean pace at each observed duration. Interpolate between adjacent means and clamp at the outer knots. Only the clock-only variant has separate exact-control histogram rows.
2. Divide observed seconds by that control’s pace. Bin to the nearest of 20 fixed ratios and learn the distribution. The first bin plays back at 0.15 s because whole-second clocks cannot resolve instantaneous moves.
3. In Enhanced Lookup, try increasingly specific rows for ply, clock pressure, uncertainty and rating. Ply boundaries are 10, 20, 50 and 80. Pressure is remaining time divided by estimated duration, split at 8%, 30% and 65%. Entropy is −Σ p ln p over legal moves, split at 0.35, 0.9, 1.5 and 2.1, with a separate one-legal-move category. Rating boundaries are 1400 and 1800. The top-only experiment uses 30%, 50%, 75% and 93%.
4. Smooth toward the parent using 12 observations for phase or exact control and 32 for deeper rows. Omit rows below eight samples. Each retained histogram has 65,535 integer tickets. Draw once from the most specific available row and convert back to seconds.
5. Apply the saved speed, then the [Mute v4 limits](https://github.com/Dash1971/mute-chess/blob/d74d4c48ec879e4a9761132ffddafa4f2b044f88/lila-adapter/policy.mjs#L109-L152). Cap at 3 seconds below 180 estimated seconds, 4.5 below 480 and 9 otherwise. Additional wait is at most 5% of the remaining clock after computation minus 250 ms, floored at zero.

## Cost

[CPU measurements](results/cpu.json) used Python 3.14.4 on an Intel Core i5-4308U running Linux. After one warm-up, each method processed 80 blocks of 1,024 synthetic normalized vectors with 1–64 legal moves. Measured work includes feature computation, sampling, style and clock checks. It excludes generating probabilities, inference, interprocess communication and intentional waiting.

| Method | Rows | JSON bytes | Mean CPU per call | 95th percentile of block mean wall times |
|---|---:|---:|---:|---:|
| Clock | 9 | 1,017 | 5.95 µs | 5.98 µs |
| Entropy | 98 | 9,639 | 12.96 µs | 13.08 µs |
| Enhanced | 266 | 26,018 | 13.46 µs | 13.56 µs |

The [earlier paired worker trial](https://github.com/Dash1971/mute-chess/issues/330#issuecomment-7876966098) measured an additional 65.5 ms CPU for separate Ponder inference. That was a different benchmark. The lookup figures are marginal sampler costs from existing probabilities. A host that only exposes the selected move must first compute or export the feature inside the worker.

## Evaluation details and limits

- Two bounded [Lichess rated standard](https://database.lichess.org/) archive prefixes. September 2026 supplied 144 games per training control, 1,152 games and 11,518 decisions. October supplied 48 games per familiar control plus 24 per new control, 456 games and 4,558 decisions. Familiar clocks were 1+0, 2+1, 3+0, 3+2, 5+0, 5+3, 10+0 and 15+10. New clocks were 1+1, 5+2 and 10+5. CSV control keys express base time in seconds.
- Take eligible games in file order without reusing players. Exclude tournament headers, BOT titles, custom starts, ratings outside 600–2600, incomplete or inconsistent clocks and games under 12 plies. Accept normal and time-forfeit finishes. Seeded sampling picks ten decisions per game after each player’s free first move. Skip clocks already rounded to zero. Observed seconds equal the previous same-side clock plus increment minus the new clock. Recorded clocks cannot distinguish premoves from other fast moves.
- Both models use the pre-move position and players’ actual ratings. Use eight side-normalized positions with earliest padding. The 79M move policy gives legal probabilities before sampling adjustments. Ponder receives initial, increment and remaining time divided by 100, with the outcome channel zeroed. Its 30-bin expected time was checked against the model output on every position. The lookup learns solely from human clock differences.
- Score the full distribution using CRPS = E|X − y| − ½E|X − X′| for independent draws from the forecast. The baseline compresses 65,536 seeded v4 draws per tier into 1,024 equally weighted bin means. Mix candidates over the same 4,968 timing-enabled bot profiles. Apply fixed worker elapsed times from the earlier trial, 95.067 ms for v4 and lookup and 135.472 ms with Ponder. The CSV’s raw columns precede this projection. The native v4 sampler already includes style and caps, so its raw columns are not unbounded.
- Weight each sampled move equally. Intervals use 3,000 paired whole-game bootstrap replicates stratified by exact control. They condition on the fitted table and sample structure. Multiple subgroup comparisons are exploratory.
- Each decision uses the recorded human clock path. This cannot measure cumulative flag risk, real server load, player satisfaction or the timing policy on maiachess.com. Before adoption, replay full games with each bot spending its own clock, then validate on a fresh month and a realistic mix of controls. No live policy changes were made.
