# Letting the clock run out

[Five-page report](../reserve.pdf) · [Interactive charts](../reserve.html) · [Reproduce the experiment](METHODS.md) · [Protocol](PLAN.md)

**Use genuine expiry as the research baseline for increment Bullet. Keep the change offline.** The comparison changes only the final clock cap on the existing v2 model. No timing model was refitted. The optional Bullet adjustments are a separate test. No changes were made to either app or the timing library.

## Games that ended with a flag

We replayed 1,118 human games, including 267 confirmed clock expiries and 13 disconnections. The 392 Bullet games were used in the earlier follow-up. The remaining 726 are new. Each line got 100 timing draws per policy, with four for every ordered pair of personalities. The human column is the actual game rate on those same lines. The earlier, broader [human benchmark](../../HUMAN.md) uses a different sample. All numbers in the last column are percentage points.

| Clock | Flags / games | Human | Broad estimate | Keep 100 ms | Allow expiry | Gap closed (95% interval) |
|---|---:|---:|---:|---:|---:|---:|
| 1+0 | 65 / 120 | 54.2% | 57.6% | 34.0% | 35.5% | 1.5 (1.2 to 1.8) |
| 1+1 | 67 / 152 | 44.1% | 49.6% | 0.0% | 24.9% | 24.9 (22.1 to 27.7) |
| 2+1 | 34 / 120 | 28.3% | 37.5% | 0.0% | 18.6% | 18.6 (15.5 to 21.8) |
| 3+0 | 16 / 96 | 16.7% | 25.7% | 16.7% | 17.4% | -0.7 (-0.9 to 0.9) |
| 3+2 | 22 / 96 | 22.9% | 20.5% | 0.0% | 10.6% | 10.6 (8.6 to 12.7) |
| 5+0 | 18 / 96 | 18.8% | 18.7% | 13.4% | 14.0% | 0.6 (-0.7 to 0.9) |
| 5+2 | 14 / 54 | 25.9% | 5.9% | 0.0% | 7.2% | 7.2 (5.2 to 9.4) |
| 5+3 | 14 / 96 | 14.6% | 16.1% | 0.0% | 11.1% | 11.1 (4.9 to 13.8) |
| 10+0 | 7 / 96 | 7.3% | 7.7% | 3.2% | 3.4% | 0.2 (-0.2 to 0.4) |
| 10+5 | 8 / 96 | 8.3% | 6.3% | 0.0% | 5.7% | 5.7 (0.8 to 7.2) |
| 15+10 | 2 / 96 | 2.1% | 3.9% | 0.0% | 6.4% | -2.2 (-6.9 to 4.4) |

Removing the reserve brought **9 of 11** point estimates closer to people. Seven have a paired 95% interval entirely above zero. The mean absolute gap across controls fell from **16.0 to 8.9 percentage points**. Against the broad estimates it fell from 16.6 to 9.3 points. The result is strongest on increment Bullet. The four controls without increment changed by 1.5 points or less.

**Where to be careful.** In 3+0 the difference is small. In 15+10 we overshot the human rate, with 256 of 610 simulated flags coming on a turn starting with at least 30 seconds left. Only two humans flagged in that sample. The original 120 games of 15+10 gave 4.2% human and 4.3% uncapped. In 5+2 the human estimates vary especially widely. The broad sample has only 17 games and the replication has 19. No universal rollout follows from these data.

A flag means that one side ran out of time. A disconnection alone does not count. We replayed through the final unfinished human decision, then stopped. [Paired estimates and confidence intervals](overview.csv) · [Individual game results](outcomes.csv) · [Replication on the original 1,219 games](development/overview.csv)

### Why a zero reserve can still save every move

With the 100 ms cap a one-second increment is enough to keep a player alive indefinitely at the reference cost. When a move takes too long the library cuts its delay. With no increment that player can start the following move with only 100 ms left, less than our 145 ms cost.

In exact arithmetic, clipping a long think to the available clock flags at equality. This gave the same first flag as removing the cap in every replay. But the current code examples round the **additional wait** down to whole milliseconds. That can bring a clipped move in just before the deadline. In 1+1 this gave **0%** flags with zero reserve and **24.9%** with an uncapped target. Real devices add timing jitter. Neither test assumes the server forces losses.

### Time use and variance

Ten controls met all three [timing tolerances](PLAN.md). **3+2 missed** because the error in standard deviation rose by 23.5 ms on observed human clocks. All eleven stayed within 10 ms on move distribution and 150 ms on checkpoint clocks.

In 1+1, uncapping added 3.1 ms of move distribution error, reduced spread error by 14.3 ms and added 65.8 ms of checkpoint clock error. Relative to the protected baseline, combining uncapped timing with the pressure trial improved move distribution by 24.0 ms and spread by 12.8 ms, while increasing checkpoint error by 123.0 ms.

Simulated paths can tell a different story because the players spend different amounts earlier and flags end games. The largest deterioration was 15+10, with 80 ms more distribution error and 112 ms more spread error. At 5+2 path spread error rose by 77 ms. These figures are separate from the observed-clock checks.

[Timing errors](metrics.csv) · [Opening, middlegame and endgame distributions](phases.csv) · [Slow-device stress test](latency.csv) · [Time left at the start of the losing turn](expiry.csv)

## Every personality

Each number is the chance that **this player** flags against an equal mix of all five opponents. The human reference is the chance that a randomly chosen side in that control flagged. Humans have no assigned personality.

| Clock | Human side | Very Fast | Fast | Normal | Slow | Very Slow |
|---|---:|---:|---:|---:|---:|---:|
| 1+0 | 27.1% | 3.5% | 6.6% | 13.0% | 24.6% | 41.1% |
| 1+1 | 22.0% | 1.4% | 2.9% | 6.4% | 16.9% | 34.6% |
| 2+1 | 14.2% | 1.0% | 2.1% | 4.9% | 11.8% | 26.8% |
| 3+0 | 8.3% | 1.3% | 2.9% | 6.0% | 11.7% | 21.6% |
| 3+2 | 11.5% | 0.3% | 0.8% | 2.7% | 6.3% | 16.3% |
| 5+0 | 9.4% | 0.8% | 1.9% | 4.7% | 8.7% | 19.0% |
| 5+2 | 13.0% | 0.2% | 0.4% | 1.6% | 4.4% | 11.5% |
| 5+3 | 7.3% | 0.5% | 1.6% | 2.9% | 6.3% | 16.4% |
| 10+0 | 3.6% | 0.1% | 0.2% | 0.6% | 1.8% | 5.9% |
| 10+5 | 4.2% | 0.1% | 0.3% | 1.0% | 2.9% | 10.0% |
| 15+10 | 1.0% | 0.1% | 0.1% | 1.2% | 3.2% | 11.2% |

[With and without the reserve](personalities.csv) · [All 25 pairings](matchups.csv) · [Facing the recorded human opponent](one-side.csv)

In 1+1, replacing just one player’s timing gave own flag rates of 1.5%, 3.6%, 7.7%, 19.3% and 38.2% from Very Fast through Very Slow. The human opponent kept their recorded decisions and clock. Outcomes in a live game can differ because the humans and bots choose new moves.

## The remaining 1+1 puzzle

The earlier [pressure trial](../bullet/) gives some decisions more time once the clock falls below six seconds. With natural expiry this moves the overall 1+1 rate from 24.9% to 34.8%, against 44.1% in human games. That average conceals a large difference between players.

We grouped both people and simulations by **time actually spent through move 16**. Everyone here reached that checkpoint. The first two percentage columns show who started any later turn with under five seconds. The last three show the chance that this side flagged later.

| Time spent | Humans under 5 s | v2 under 5 s | Human flags | v2 flags | With pressure trial |
|---|---:|---:|---:|---:|---:|
| Up to 20.2 s | 16.1% | 1.0% | 6/56 · 10.7% | 0.4% | 0.4% |
| Over 20.2 to 26 s | 25.5% | 2.9% | 6/51 · 11.8% | 0.9% | 1.7% |
| Over 26 to 35 s | 19.6% | 7.7% | 10/56 · 17.9% | 3.2% | 5.5% |
| Over 35 to 47 s | 42.2% | 23.6% | 22/64 · 34.4% | 11.5% | 18.6% |
| Over 47 s | 55.3% | 58.5% | 19/47 · 40.4% | 39.1% | 54.3% |

The fastest starters rarely reach the position where the extra delay can act. The slowest already track people reasonably well before that delay. These groups have few human observations and can mix several assigned personalities. [Counts and cutoffs for all controls](pace.csv)

### Could the missing moves explain it?

We extended each of the 267 human flags along one legal, sampled Maia line. The other endings remained fixed. This gives surviving bots more chances to flag. No resignations were simulated in the extensions.

| 1+1 policy | Fixed | +2 | +5 | +10 | +20 | +50 |
|---|---:|---:|---:|---:|---:|---:|
| No reserve | 24.9% | 26.2% | 27.8% | 30.2% | 32.7% | 34.5% |
| No reserve and pressure trial | 34.8% | 36.7% | 38.9% | 41.8% | 45.2% | 47.3% |

Even allowing 50 extra moves per side, the fastest starters flag in only 0.7% of cases with v2 and 1.2% with the trial. Longer play can make the overall game rate look close while missing the actual pace distribution. The useful question is how often humans change pace **before** their final seconds. [All continuation horizons](horizons.csv) · [Data and limitations](METHODS.md)
