# Why fast bots spend too long in the 1+1 opening

**A fresh 1+1 clock starts in the wrong part of the timing table.** For the Fast personality, changing only the lookup through move 10 closed 81% of the November deficit at move 16. Very Fast closed 78%. This is an offline diagnosis. The 1+1 candidate still uses the original lookup.

The [ordinary middlegame experiment](BULLET_MIDDLE.md) now defaults to the 50% reduction in the fast-player discount for 1+0 and 2+1 only. That applies on eligible moves 17–36. The earlier five-way comparison remains reproducible. The complexity-based long thinks and 10% time-pressure rule stay in place.

## What happens on move two

The opening lookup divides the current clock by the starting time plus 40 increments. The highest band starts at 65%. Each player's first move is free in these games.

| Control | Actual clock | Estimated total | Starting fraction | Lookup band |
|---|---:|---:|---:|---|
| 1+0 | 60 s | 60 s | 100% | Highest |
| 1+1 | 60 s | 100 s | 60% | Next lower |
| 2+1 | 120 s | 160 s | 75% | Highest |

A 1+1 player needs 65 seconds to enter the highest band. Even instant replies only get them to 63 seconds before move five. Slow early draws then make it harder to reach 65 later. The separate 10% rule speeds play up when the bank runs low. It does not select these rows.

1+1 was held out of training. For moves 2–5, the lower row (`p0t2`) had **14 observations**, all from other clocks, and no finer rows by position uncertainty or rating. Its highest-band counterpart (`p0t3`) had **1,900** observations. For moves 6–10 the corresponding counts were 176 and 1,966. The fit smooths the rows against their phase average and scales durations to each control. A 271-second think in 15+10 influenced the sparse row, but it does not translate directly to a 271-second wait in Bullet.

## How much difference does that make?

Mean seconds left **after move 16**, including the increment. The fast groups compare each personality with humans in its own speed band. Normal vs everyone checks whether the problem also appears without selecting fast openings.

| Month and group | Human sides | Human | Original | Omit 271 s example | Full band through 5 | Through 10 | Through 16 |
|---|---:|---:|---:|---:|---:|---:|---:|
| October · Fast | 8 | 51.88 | 36.91 | 38.98 | 42.65 | 48.27 | 52.03 |
| October · Very Fast | 8 | 58.88 | 49.22 | 50.49 | 52.81 | 56.49 | 59.13 |
| November · Fast | 13 | 51.85 | 38.76 | 40.59 | 44.32 | 49.34 | 53.51 |
| November · Very Fast | 7 | 59.86 | 49.39 | 50.85 | 53.51 | 57.56 | 60.29 |
| November · Normal vs everyone | 46 | 42.93 | 23.10 | 24.67 | 29.79 | 37.16 | 42.78 |

The earlier pooled November comparison used both fast groups together. On those same 20 sides the original Fast replay again had 38.31 seconds left against 54.65 for humans.

At **identical human positions and clocks** on moves 2–5 in November, humans in the Fast band spent 0.98 seconds per move. The Fast model expected 2.20 seconds, falling to 0.90 with the highest band. Very Fast went from 1.54 to 0.62 against 0.68 human. This difference appears before the complexity exception can apply and before the middlegame discount changes.

**Next experiment.** Test measuring opening clock fullness against the time available at the start, with a separate check for players who actually spent a lot of their clock. A blanket override through move 16 treats even 30 seconds as full. By move 26 that version already leaves November Fast bots with 35.99 seconds against 30.64 for humans on 11 sides. Use fresh games before picking a rule.

## Method and evidence

- Reconstructed the September fit from 11,518 selected positions and verified the four parent rows and scale against the saved model. The single-observation test removed only that contribution to `p0t2`, keeping the phase prior, scale and other rows fixed.
- Used 24 Lichess 1+1 games per month. Both players reached move 16 in 21 October and 23 November games. October cutoffs classify less than 20 seconds spent through move 16 as Very Fast and 20 to under 28 as Fast. These describe a single opening. Selecting by the clock being measured favors fast human examples and does not establish a persistent personality.
- The three lookup tests substitute the highest band only for the 30–under-65 second band through the indicated move. Actual clocks, increments, model scale, position features, random draws, speed multipliers and clock protections are unchanged. The pace comparison integrates the full distribution on the human clock. The clock comparison uses the [paired replay method](BULLET_MIDDLE.md) with 80 paths per side and personality. Replays use fixed moves. Repeated draws do not increase the number of human games.
- Follow the [Bullet setup](BULLET_MIDDLE.md#evidence) through feature extraction, then run `python -m research.one_plus "$T"` and `python -m unittest discover -s tests`.

[Training counts](results/bullet-opening-support.csv) · [Same-clock pace](results/bullet-opening-pace.csv) · [Remaining clocks](results/bullet-opening-clocks.csv) · [Experiment](research/one_plus.py)
