# How often do humans flag?

**The simulated bots protect their clocks much more aggressively than the humans they are meant to resemble.** The difference survives removal of the per-move ceiling. For calibration, measure how often players reach time pressure as well as how often a clock expires.

## Same games, different clocks

We checked the original result of every time forfeit in the [456-game replay sample](REPLAY.md). A flag means either player's clock expired. A game counts once, including a clock expiry that ended in a draw. The comparison uses 95.067 ms of processing plus a 50 ms submission allowance on every turn.

| Pool | Human flags | Human flag rate | Human games reaching ≤5 s | Simulated flags | Simulated games reaching ≤5 s |
|---|---:|---:|---:|---:|---:|
| Bullet | 60 / 120 | 50.0% | 55.83% | 0% | 0.37% |
| Blitz | 49 / 216 | 22.7% | 22.69% | 0% | 0% |
| Rapid | 6 / 120 | 5.0% | 1.67% | 0% | 0% |
| Total | 115 / 456 | 25.2% | 25.88% | 0% | 0.097% |

The last two columns are unchanged to the precision shown across all five ceiling choices, averaging all five speed styles. The low-clock metric uses completed moves before adding the increment, excluding both free opening moves. Human clocks are rounded to whole seconds. A human can flag on the next turn even if their last completed move left more than five seconds.

The simulation plays through the last recorded move. It cannot recover the unplayed final decision from a human time loss. Comparing clocks during completed moves helps separate that limitation from the very conservative timing policy. In 1+0 alone, 33 of 48 human games reached five seconds, compared with **0.92%** of the replays. The remaining-clock rule alone prevents enough spending to reproduce those human clock paths.

## Larger human reference

These are game-level estimates from 86,448 public rated games. The game mix matters. At 1+0, a 57.6% chance of **either** player flagging does not imply a 57.6% chance of a particular bot losing on time. A bot-vs-human comparison should track the side that flags and account for opponent pace.

| Control | Games | Clock expired | Expired after a low clock | Reached ≤5 s on a completed move |
|---|---:|---:|---:|---:|
| 1+0 | 25,193 | 57.6% | 55.1% | 64.3% |
| 1+1 | 670 | 49.6% | 40.2% | 56.1% |
| 2+1 | 5,848 | 37.5% | 30.3% | 42.7% |
| 3+0 | 17,362 | 25.7% | 22.3% | 27.7% |
| 3+2 | 7,979 | 20.5% | 15.1% | 28.0% |
| 5+0 | 11,278 | 18.7% | 14.2% | 17.3% |
| 5+3 | 4,262 | 16.1% | 10.2% | 19.2% |
| 10+0 | 11,309 | 7.7% | 5.2% | 5.6% |
| 10+5 | 1,944 | 6.3% | 2.1% | 6.0% |
| 15+10 | 586 | 3.9% | 0.3% | 2.7% |

“Expired after a low clock” counts games where the flagging player's previous completed move left five seconds or less before increment. All percentages use all games in the row as denominator. The [CSV](results/human.csv) includes 17 games at 5+2, too few for a useful individual benchmark. The larger sample weights by game, so its overall 31.2% heavily reflects 1+0. Results vary with time control, player strength, game length and sampling window.

At **15+10**, the 48 PGN time forfeits split into **23 clock expiries and 25 disconnect claims**. Of the 23 expiries, only two followed a move with ≤5 seconds before increment, while seven began the last turn with at least a minute left. A clock can run out while someone is away or thinking. The status alone cannot establish why. Deliberately making a bot idle to match the aggregate would be misleading.

## Interpretation

1. Keep the processing stress tests separate. Losing because a server is slow is different from choosing to spend time in a difficult position.
2. Match the distribution of remaining time, the fraction reaching time pressure and the frequency of genuine flags per control. Keep each bot’s speed preference. Avoid choosing a game to lose or sleeping past a deadline to hit a quota.
3. The [first ceiling trial](REPLAY.md) held the 5% rule fixed. The [clock budget experiment](GUARDS.md) varies that rule and the low-clock reserve on recorded lines with a separate month for validation. Playing through to real terminal positions or clock expiry remains an open test. The published sampler is unchanged.

## Evidence and reproduction

The [Lichess PGN exporter](https://github.com/lichess-org/lila/blob/master/modules/game/src/main/PgnDump.scala) combines two statuses in `Time forfeit`. The [game finisher](https://github.com/lichess-org/lila/blob/master/modules/round/src/main/Finisher.scala) uses `outoftime` for clock expiry and `timeout` for disconnect claims. We distinguish them using [game export by ID](https://github.com/lichess-org/api/blob/master/doc/specs/tags/games/api-games-export-_ids.yaml). The 126 time forfeits in the matched sample resolved to 115 clock expiries and 11 disconnect claims. An expiry recorded as a normal draw after a draw offer would fall outside this definition.

The larger sample uses the first 16 MiB of each [September and October 2026 Lichess rated standard archive](https://database.lichess.org/), about 40 minutes of starts per month. We selected ordinary rated games in the 11 controls with both ratings between 600 and 2600, no BOT title or custom start, at least 12 clocked plies and a normal or time-forfeit termination. Players may repeat. The matched sample retains its [original selection](REPORT.md), including some Swiss games at 5+2.

For each control we audited a seeded random sample of up to 180 PGN time forfeits. The estimate is the fraction of games tagged as time forfeits multiplied by the fraction of audited forfeits classed as clock expiry. We weighted those estimates by game count within each pool. Of 28,544 broad time forfeits we checked 1,669. All 48 at 15+10 were checked. Across both samples the audit covered 1,775 distinct public game IDs. The samples overlap. This is a bounded reference, not a population-wide estimate.

To reproduce, use the two pinned archive prefixes and Python environment in [Reproduce](REPRODUCE.md). Run `python -m research.human "$T" --fetch`. The script requests public status data in sequential batches of at most 300 with no login, storing only ID-to-status mappings in temporary scratch. Subsequent runs can omit `--fetch`. The repository contains aggregate results only.
