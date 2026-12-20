# Tempo v3 · How chess players spend time

[Human clocks · illustrated report](../clocks.pdf) · [How the model compares · illustrated report](../tempo.pdf) · [Use the model](PORTS.md) · [Reproduce the study](METHODS.md)

For interactive charts, download [Human clocks](../clocks.html) and [Tempo v3](../tempo.html) using the raw download button. Open each file in a browser. Both work offline. Change the time control to see how the picture changes. The PDFs show 1+1 in the interactive examples.

## What we measured

Our [broad survey](../../HUMAN.md) estimates that either player ran out of time in **53.8% of Bullet, 21.8% of Blitz and 7.3% of Rapid** games. It covers 86,448 games in two short windows and uses a sampled audit to separate disconnections. Our separate [detailed sample](human.csv) deliberately includes more uncommon clocks. It contains **213,377 completed timed moves in 3,360 games**. We counted 783 clock expiries, including draws, and kept 63 disconnect claims separate.

* **Phase matters.** In the 2024 1+1 group the median was 1.08 seconds in the opening, 2.04 in the middlegame and 1.16 in the endgame. The slowest 1% of middlegame decisions took about 15.35 seconds or more. [All phases](human-phase.csv)
* **Choices matter.** Within similar middlegame situations in our earlier sample, players took 2.14× as long in Bullet, 2.67× in Blitz and 2.73× in Rapid when Maia’s probabilities were spread across several moves. This measures uncertainty about the move a person will play. It can miss tactical difficulty. [Matched comparisons](../results/human-matched.csv) · [Raw observations](human-choice.csv)
* **Pace matters, but “fast players rarely flag” is too broad.** In 1+1 only 1 of 25 very fast starters flagged, compared with 20 of 35 very slow starters. In 1+0, 9 of 33 very fast starters flagged. These are small groups defined by the opening clock in a particular game. [All groups and counts](validation/pace.csv)

## What the model changes

Tempo uses three sources of variation. A bot keeps one of five styles across games, draws a pace within that style for each game, and can temporarily speed up or slow down over five of its turns. A fresh draw for each move still allows an unusually long think. The position, game stage and remaining time shape the distribution. A deadline can expire naturally. There is no random instruction to forfeit.

We used 1,219 games for fitting and 1,118 for model selection. We [locked the model and comparison](https://github.com/Dash1971/open-human-timing/commit/fc4b3633aced4d9220c6bdbd0fade04e48caf1cf) before scoring 1,023 other games. Each method got 102,300 replays, four per ordered personality pairing per game. Each replay follows the recorded moves until a flag or the end of the available line.

| Error on held-out games ↓ | Uncapped v2 | Tempo v3 | Reduction |
|---|---:|---:|---:|
| Move-time distribution, in move budgets | 0.0650 | 0.0574 | 11.7% |
| Standard deviation, in move budgets | 0.0869 | 0.0541 | 37.7% |
| Remaining clock, fraction of total budget | 0.0234 | 0.0221 | 5.7% |
| Reaching five seconds, points | 7.68 | 5.49 | 28.5% |
| Games ending on the clock, points | 11.90 | 7.96 | 33.1% |
| Player flag rate by observed pace, points | 7.23 | 5.16 | 28.7% |
| Correlation between successive turns | 0.179 | 0.039 | 78.0% |
| **Mean of seven normalized errors** | **0.0889** | **0.0513** | **42.3%** |

All 11 controls improved on the combined measure. Only six improved on flag rates, six on move-time distribution and eight on spread. At 5+3 both distribution and spread worsened. The comparison gives Bullet, Blitz and Rapid equal weight. The percentage reduction describes this study’s error measure. Other scoring choices can give different reductions. [Scores by control](validation/scores.csv) · [Pool averages](validation/summary.csv)

### The Bullet result

| Game flag rate | Human | v2 with 100 ms reserve | Uncapped v2 | Earlier pressure trial | Tempo v3 |
|---|---:|---:|---:|---:|---:|
| 1+0 | 54.2% | 28.5% | 29.9% | 29.9% | 33.3% |
| 1+1 | 49.0% | 0.0% | 26.6% | 36.5% | 40.4% |
| 2+1 | 46.9% | 0.0% | 20.1% | 25.6% | 29.1% |

At 1+1 the absolute flag gap shrank by **13.8 percentage points** versus uncapped v2, with a paired 95% interval of 9.2 to 16.0 points. Through move 16 the spread of seconds spent was 13.35 seconds for humans, 14.82 for v2 and 13.14 for v3. But v3’s individual move distribution error increased by 3.0% at this control. [Uncertainty](validation/paired.csv) · [Pace distribution](speed.csv)

Tempo reaches five seconds less often than humans at 1+1. Yet if handed the human clock at every decision starting between two and five seconds, it predicts 36.71 missed deadlines across 273 such turns against 16 observed. Adding another blanket delay under pressure would amplify that local error. The earlier games also show [why ending the replay matters](horizon.csv). On 2025 1+1 lines, allowing five additional full moves after human flags raised the estimate from 38.9% to 43.9%, and fifty raised it to 55.3%. These continuations use hypothetical moves. We retain the original endpoint in the main test.

## Recommendation

Use **the complete v3 table with Maia probabilities and natural expiry** as the research candidate for Mute Chess and Mobile Maia. Removing the five-turn pace raised combined error from 0.0513 to 0.0750. Omitting uncertainty scored slightly better overall at 0.0500, but its [error by choice difficulty](difficulty.csv) was four times larger. We care about spending time in the right positions. [Component checks](sensitivity.csv)

The 86,297-byte table adds no neural inference. The three implementations agreed on 1,608 cases. A separate scalar replay checked the first flag on all 25 pairings of the longest line in each control. These are desktop measurements and simulated clock paths. Live bot decisions can change game length, and device latency can change expiry. The applications and their clock policies are unchanged.

[Source games and measurement details](METHODS.md) · [Python, JavaScript and Dart](PORTS.md) · [Earlier 23M Ponder comparison](../../REPORT.md)
