# Why fast bots rarely flag in Bullet

**Fast starters often slow down during the game. The experimental bots keep discounting most of their thinking time.** The clearest gaps were on 1+0 and 2+1. The 1+1 opening went the other way. We kept [complexity-based long thinks](LONG_THINKS.md) and [10% pressure](PRESSURE.md) unchanged throughout. This is offline research.

## Who is fast?

In the earlier [follow-up game study](LONG_THINKS.md#pace-in-an-earlier-game), the two fastest human groups flagged in 94 of 500 subsequent Bullet player results (18.8%). That is a different comparison from a fixed personality. In this study, we measured both players' actual pace through move 16 in each November replay and used the same per-clock cutoffs for humans and bots. The two fastest groups combined used less than 17 seconds in 1+0, 28 seconds in 1+1 or 47 seconds in 2+1 after accounting for increments.

| Clock | Fast humans flagging | Bots selected by observed fast pace | Configured Fast | Configured Very Fast |
|---|---:|---:|---:|---:|
| 1+0 | 12/50 (24%) | 4.12% | 2.54% | 0.03% |
| 1+1 | 1/20 (5%) | 0.03% | 1.98% | 0.21% |
| 2+1 | 7/44 (15.9%) | 1.20% | 0.27% | 0% |

These are **individual** clock expiries. The observed groups include only games reaching move 16 for both sides. The configured columns include all starting lines and opponents. Across the original Bullet mix we reproduced the previous 1.5208% Fast and 0.0521% Very Fast result. No adjustment was fitted to those figures.

## How their clocks diverge

For each fast human we replayed the same side and moves with each configured personality. These are mean seconds left after increment. Each cell gives **human / Fast / Very Fast**. Later checkpoints contain fewer games, so changes between columns also reflect which lines lasted that long.

| Clock | Move 6 | Move 16 | Move 26 | Move 36 | Move 46 |
|---|---:|---:|---:|---:|---:|
| 1+0 | 58 / 57 / 58 | 48 / 46 / 51 | 30 / 32 / 42 | 17 / 20 / 35 | 9 / 12 / 29 |
| 1+1 | 61 / 54 / 58 | 55 / 38 / 50 | 37 / 22 / 42 | 36 / 18 / 40 | — |
| 2+1 | 119 / 118 / 120 | 100 / 99 / 112 | 62 / 72 / 100 | 36 / 51 / 92 | 27 / 44 / 93 |

In the 12 cases where a fast 1+0 player flagged, their last clock before the failed move averaged **1.4 seconds**. On those exact lines Fast averaged **16.6** and Very Fast **31.7**. In the seven 2+1 cases the figures were **3.9, 43.6 and 91.6 seconds**. These are selected losses, not typical positions. [All checkpoints and sample sizes](results/bullet-clocks.csv)

## Is the difference already present at the same clock?

For each completed human turn we gave the model the human's recorded starting clock, position, move number and ratings. We averaged the full timing histogram after all clock rules and processing costs. This measures the expected time spent on that single decision independently of earlier bot spending.

**Mean seconds per turn in 1+0**

| Moves | Human | Fast | Very Fast |
|---|---:|---:|---:|
| 2–6 | 0.41 | 0.57 | 0.39 |
| 7–16 | 0.96 | 1.09 | 0.74 |
| 17–26 | 1.91 | 1.40 | 0.95 |
| 27–36 | 1.65 | 1.23 | 0.82 |
| 37–46 | 0.94 | 0.85 | 0.58 |
| 47 onward | 0.59 | 0.52 | 0.37 |

**Moves 17–36 across controls**, after the speed classification window. The last column is the mean human time minus expected Fast time, with a 95% interval from 2,000 resamples of whole source games within each control. The intervals describe uncertainty in this sample. They exclude model fitting uncertainty and the choice of move range.

| Clock | Games / turns | Human | Fast | Very Fast | Normal | Fast time saving per turn |
|---|---:|---:|---:|---:|---:|---:|
| 1+0 | 31 / 828 | 1.81 | 1.33 | 0.90 | 1.84 | 0.48 s (0.32 to 0.65) |
| 1+1 | 12 / 297 | 2.63 | 2.43 | 1.65 | 3.34 | 0.21 s (−0.17 to 0.73) |
| 2+1 | 34 / 761 | 4.49 | 3.54 | 2.38 | 4.92 | 0.95 s (0.58 to 1.32) |

### Where the seconds go

- **The personality factor is large.** In 1+0 on moves 17–26 the raw timing model asks for 1.89 seconds on average, close to the human 1.91. Fast takes 30% off (0.57 s) and Very Fast takes 55% off (1.04 s). The complex-position exception restores 0.026 and 0.048 seconds per turn respectively, averaged over all these moves. Processing, submission and the clock budget also affect the final wait.
- **Most of the gap accumulates on ordinary decisions.** From move 17 onward, outside pressure, we summed human minus expected Fast seconds separately by Maia uncertainty. Low and medium uncertainty together account for 90% of the net gap in 1+0 and 84% in 2+1. The high-uncertainty long-think exception applies to relatively few turns. Uncertainty measures how widely Maia distributes probability, an imperfect proxy for difficulty.
- **The emergency rule contributes late.** The explicit 10% acceleration removes only 0.001 seconds from Fast per turn on 1+0 moves 17–26. Below the threshold it removes 0.079 seconds per turn. The underlying lookup itself also responds to time left and game phase. In 2+1 below pressure, expected Fast spending averages 1.01 seconds against the one-second increment. Humans spent 1.78. A fast bot can maintain its clock for many moves at that pace.
- **1+1 needs separate treatment.** Fast averaged 2.26 seconds on moves 2–6 versus 0.81 for fast humans. This control uses an interpolated pace between 1+0 and 2+1 and was outside the timing table's training controls. Only one of 20 fast humans flagged. The data do not establish the reason for that opening discrepancy.

[Expected spending by stage, pressure and uncertainty](results/bullet-usage.csv) · [Intervals](results/bullet-middle.csv)

## What if the opponent flags first?

These percentages use just the sides played by the 114 fast humans. We measured each Fast bot twice, first ending the game at either flag and then following its own clock to the end of the recorded line even if its opponent had already flagged. The second calculation is a diagnostic. It cannot predict what would have happened in a continuing game.

| Clock | Human reached ≤5 s | Fast reached ≤5 s | Fast reached ≤5 s ignoring opponent flag | Fast flagged | Fast flagged ignoring opponent flag |
|---|---:|---:|---:|---:|---:|
| 1+0 | 46% | 11.6% | 21.7% | 3.9% | 8.0% |
| 1+1 | 5% | 17.3% | 22.3% | 2.0% | 2.4% |
| 2+1 | 29.5% | 2.1% | 2.7% | 0.28% | 0.31% |

A slower opponent ending the game first matters most on 1+0. Even with this effect removed, the bot rarely reaches time trouble on 2+1. Compare the paired flag columns here with 24%, 5% and 15.9% for the humans. [Counts and denominators](results/bullet-outcomes.csv)

**Next experiment.** Keep the opening personalities, complex long thinks and 10% rule. Test a smaller speed discount on routine middlegame decisions for fast Bullet players, separating 1+1. Judge it on move times and the spread of remaining clocks at common checkpoints. Use flag rates as a secondary check. None of these observations calls for an artificial delay to force a timeout.

## Method and reproduction

- We used the 120 November Bullet games from the [clock study](GUARDS.md), including 48 at 1+0, 24 at 1+1 and 48 at 2+1. Each has the same 25 ordered personality pairings and 16 timing sequences, for 48,000 simulated games. Replays of the same moves are dependent. Human speed is a within-game classification using the October quintiles. Some apparent slowing after a quick opening can reflect selection and regression to the mean.
- The first turn on each side is free. We compare clocks after 15 paid turns using rounded bot clocks for the speed classification. Low-clock counts use the completed clock before increment. Human clocks have whole-second precision. In the same-clock analysis a displayed zero cannot provide a usable starting clock and is skipped. The expected debit includes 95.067 ms processing and 50 ms submission, stopping at expiry. The duration column for humans uses completed moves only. No failed final turn enters the spending averages.
- Checkpoint clocks follow each side independently, holding that side at zero after its own expiry. Only recorded lines reaching the checkpoint count. The clock table above omits checkpoints with fewer than five human sides. A confirmed human clock expiry supplies one extra unplayed decision for the simulation. A disconnect does not. No moves are extrapolated beyond the recorded game. Real games could continue, end earlier, or change course under pressure.
- In the outcomes CSV, `paired-*` replays the same sides as `human-fast`, with 80 timing paths per side and named personality. `observed-fast` combines all personalities that actually met the fast threshold. The usage CSV reports seconds per eligible completed human turn. `long_fraction` is the probability of a debit reaching three times the usual duration, including any expiry at or above that duration.

Follow the [clock setup](GUARDS.md#reproduction) through `research.guard_sample` in a fresh scratch directory, then extract only the Bullet positions and run the diagnostic.

```sh
python -m research.bullet "$T" --prepare
PYTHONPATH="$ADAPTER" python research/replay_features.py "$T" "$T/79m.onnx" bullet
python -m research.bullet "$T"
python -m unittest discover -s tests
```

The subset keeps the original November game indices for the timing seeds. The script verifies the previous Bullet game and five individual flag rates before writing aggregates. No production, model or runtime files change.
