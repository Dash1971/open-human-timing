# Do fast players stop to think in complex positions?

**Yes. Keep a fast player's ordinary pace, but let a difficult position take time.** Measure how often long thinks happen in the right situations. Treat clock expiries as a check on overall behavior. There is no quota for how often a bot should lose on time.

Among people in the two fastest groups after 15 timed turns, 100 of 629 subsequent high-uncertainty decisions took at least three times the usual time for that clock. On low-uncertainty decisions it was 33 of 2,417. These are completed decisions outside the 10% pressure zone. Maia uncertainty is a proxy for complexity, not a direct measurement of tactical difficulty.

## Is the difference consistent within a game?

We compared each player's own long-think frequency in positions with low, medium and high uncertainty. A player contributes one comparison per game phase containing moves in **all three** bands. The [phase definitions](PHASE.md#how-personality-changes) use board material and Maia 79M's pre-move probabilities. This comparison excludes forced replies, the first five timed moves per player, and moves starting below 10% after removing the last increment. Each qualifying player and phase gets equal weight.

| Sample | Low | Medium | High | High minus low in percentage points (95% interval) |
|---|---:|---:|---:|---:|
| October, 414 eligible games of 456 | 2.1% | 8.4% | 16.2% | +14.1 (12.2 to 16.1) |
| November, 396 of 440 | 2.4% | 8.0% | 16.4% | +14.0 (12.1 to 15.9) |
| November Bullet | 2.2% | 6.2% | 14.3% | +12.1 (8.4 to 16.1) |
| November Blitz | 2.2% | 8.3% | 16.9% | +14.7 (11.9 to 17.7) |
| November Rapid | 3.1% | 9.2% | 17.7% | +14.6 (11.2 to 18.3) |

The intervals resample whole games 2,000 times. The samples are from previous experiments and cover 11 controls. This is a repeated benchmark. Time left can still vary within each phase. [Paired results](results/long-paired.csv)

## Which change helped?

For the primary check we grouped **both** humans and simulations by observed time spent through move 16, including 15 timed turns per side. We used October's per-control quintile cutoffs for both populations. Starting with move 17, we counted long thinks on completed decisions outside time pressure. A move gets one vote here, unlike the paired analysis above. The replays use 25 ordered personality pairings and 16 draws per pairing on each of the 440 November games. Those repeats are not independent games.

**Long thinks on high-uncertainty moves by measured pace**

| Measured pace | Human | Previous 10% rule | Preserve fast players' long draws | Also limit slow players' long draws |
|---|---:|---:|---:|---:|
| Very Fast | 14.5% | 3.2% | 9.8% | 9.8% |
| Fast | 17.2% | 8.4% | 12.8% | 12.8% |
| Normal | 15.5% | 14.8% | 17.0% | 17.1% |
| Slow | 22.3% | 21.5% | 22.2% | 22.5% |
| Very Slow | 20.9% | 30.5% | 30.4% | 31.0% |

For the two fastest groups together, the simpler change raised high-uncertainty long thinks from **5.3% to 11.0%** against **15.9%** human. The low-uncertainty rate stayed close to 1.1% against 1.4% human. The rule leaves low-uncertainty moves alone, though earlier spending can change later clock paths and observed speed groups.

| High uncertainty, two fastest groups | Human | Previous | Fast only |
|---|---:|---:|---:|
| Bullet | 23/167 (13.8%) | 6.2% | 13.0% |
| Blitz | 59/321 (18.4%) | 5.1% | 10.7% |
| Rapid | 18/141 (12.8%) | 4.9% | 10.0% |

**Recommendation.** Retain `fast_only` as a research candidate. Limiting the two slow personalities' longest waits gave little additional benefit on this measure. Very Slow still takes too many long thinks. A duration cap can shorten a long wait while leaving it above the threshold.

Across all November lines, either side flagged in 21.44% of baseline replays, 21.49% with `fast_only` and 20.69% with `all_styles`. The configured Very Fast bot still flagged in only 0.05% of Bullet replays with `fast_only`. That leaves a large Bullet discrepancy even allowing for uncertainty about human speed. A replay ends with the recorded game and cannot measure every flag that would occur if play continued. The historical combined error is included for continuity only. It mixes several outcomes and uses the weaker five-turn proxy.

[Completed decision counts](results/long-turns.csv) · [Individual and game flags](results/long-flags.csv) · [Wider control mix](results/long-broad.csv) · [Previous scoring method](results/long-errors.csv)

The `observed15` rows use the measured groups above. The `configured` rows compare configured personalities against humans grouped by the first five timed moves, starting with the next move. In the flags file, `all` in the speed column counts either player flagging. Other rows measure only the named side's risk.

## Is it unusual for a fast player to flag?

It depends on the clock and how speed is measured. Here a **flag** means that player's own clock expired, even if the game ended in a draw. A disconnect claim does not count. All numbers in this section are human results.

### Pace in an earlier game

We grouped players by time spent on their first 15 timed moves in one game. Then we checked whether **that player** flagged in their next qualifying game on the same clock. Each cell contains 250 sampled player results. The follow-up game did not determine the speed group.

| Earlier pace | Bullet | Blitz | Rapid |
|---|---:|---:|---:|
| Very Fast | 47 (18.8%) | 17 (6.8%) | 2 (0.8%) |
| Fast | 47 (18.8%) | 23 (9.2%) | 6 (2.4%) |
| Normal | 62 (24.8%) | 26 (10.4%) | 13 (5.2%) |
| Slow | 65 (26.0%) | 25 (10.0%) | 13 (5.2%) |
| Very Slow | 75 (30.0%) | 31 (12.4%) | 20 (8.0%) |

This measures the predictive value of a **single** previous game. Different positions, opponents and circumstances can change the same player's pace. A player who reliably plays fast over dozens of games might have different results. The two fastest groups together give us 500 results per pool, with just eight flags in Rapid.

We used the same September, October and November rated standard archive prefixes as the clock studies. For each month, player and exact control we took the earliest two qualifying starts in timestamp order, discarding tied starts. We required an ordinary rated Bullet, Blitz or Rapid game in one of the 11 controls, both ratings 600–2600, no BOT title or custom start, normal or time-forfeit termination, both initial clocks at base and at least 12 recorded plies. The earlier game had to reach 32 plies. The second did not have to last that long. Short games outside those criteria are excluded.

Within each exact control we ranked prior time used, including increments in the calculation. We split into fifths with seeded tie breaking, then sampled 250 results without replacement per speed and pool (seed 733). We checked all 501 potential time forfeits on the sampled player's side with the public game export API. There were 472 clock expiries and 29 disconnect claims. A player may recur across months or controls, and two players can share a game. The short sampling windows favor people who play multiple games close together. The values are estimates for that population.

### Pace in the same game

The previous experiment used the first five timed moves. We checked how the result changes after 15, retaining the same October cutoffs procedure for each exact control and evaluating on November. These are the two fastest groups combined.

| Speed measured over | Bullet | Blitz | Rapid |
|---|---:|---:|---:|
| First 5 timed moves | 17/81 (21.0%) | 10/136 (7.4%) | 4/84 (4.8%) |
| First 15 timed moves | 20/114 (17.5%) | 6/146 (4.1%) | 0/76 (0%) |

The latter comparison selects games that reached 15 timed turns per side. It also selects people who have already conserved time in the very game being measured. Neither design identifies a permanent personality. A zero in 76 cases cannot establish that a player never flags.

[Earlier-game samples](results/long-prior.csv) · [Same-game counts including individual clocks](results/long-current.csv)

## What the simulator changes

We compare the existing 10% adaptive pressure policy to two alternatives. No settings were fitted against flag rates. Every variant uses identical recorded positions, Maia probabilities, personality pairings, random tickets and the previous [clock budgets](PHASE.md#what-stayed-fixed). Only the treatment of an already long timing draw changes.

A decision must meet **all** of these conditions to change.

- The first five timed moves per player are over.
- Maia 79M's unfiltered legal move probabilities have entropy of at least 2.1 before the move. A forced reply has entropy zero. This is a proxy for how many moves look plausible. It can miss a hard tactic or give a high score to an easy choice between equally good moves.
- At least 10% of the starting time remains after subtracting the last increment. Below that point the previous pressure policy applies unchanged.
- The ordinary Enhanced Lookup draw before personality adjustment is at least three times the clock's [typical move time](timing.py). The model already accounts for the position when drawing that duration. No separate chance of pausing is introduced.

For example, on 3+0 a typical move is 3.55 seconds, so the threshold is about 10.7 seconds. On 15+10 the threshold is 60.1 seconds. The simulation tests the unrounded draw. For comparison with humans, we count completed waits meeting this threshold using whole-second clock readings for both humans and simulations. A long draw need not produce a long completed wait because the existing clock budget can limit it.

| Variant | Treatment of an eligible draw |
|---|---|
| `baseline` | Apply the usual personality multiplier. |
| `fast_only` | Keep the full draw for Very Fast and Fast. Leave all other speeds alone. |
| `all_styles` | Same treatment for faster players. For Slow and Very Slow, spend the greater of the unscaled draw and the personality-adjusted threshold. This stops the slowdown from compounding indefinitely and keeps the requested time nondecreasing as the draw increases. |

On a later turn the clock may differ because of an earlier long think. That can change a subsequent draw or end the game early. These are clock replays of human lines, so they cannot show how players would change their moves or resign in response.

### Reproduction

Follow the [clock study instructions](GUARDS.md#reproduction) through the two `replay_features.py` calls, including its game-status check. Then run from the repository root in the same environment.

```sh
python -m research.pace_check "$T" --fetch
python -m research.long_thinks "$T"
python -m unittest discover -s tests
```

The first command looks up only public game statuses. Omit `--fetch` with a complete cache. Only aggregates are retained. No player names, game IDs or new model weights are published.
