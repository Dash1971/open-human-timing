# Tempo v1 · How long would a human think?

[Interactive report](https://mobilemaia.org/research/tempo/) · [Report PDF](https://github.com/Dash1971/open-human-timing/blob/a46bbb13553588ed773b95ad7753d95ec8152a51/study/tempo.pdf) · [Human clocks PDF](https://github.com/Dash1971/open-human-timing/blob/a46bbb13553588ed773b95ad7753d95ec8152a51/study/clocks.pdf) · [Use the model](https://github.com/Dash1971/open-human-timing/blob/a46bbb13553588ed773b95ad7753d95ec8152a51/study/tempo/PORTS.md) · [Reproduce the study](https://github.com/Dash1971/open-human-timing/blob/a46bbb13553588ed773b95ad7753d95ec8152a51/study/tempo/METHODS.md)

## 1. The goal

Predict when a player would move quickly, pause or get into time trouble. Use the move probabilities available during ordinary play so that timing needs no additional neural inference.

## 2. The approach

The [human sample](https://github.com/Dash1971/open-human-timing/blob/a46bbb13553588ed773b95ad7753d95ec8152a51/study/tempo/human.csv) contains 213,377 completed timed moves from 3,360 games. We fitted on 1,219 games, tuned on 1,118 and evaluated on 1,023. The [broader survey](https://github.com/Dash1971/open-human-timing/blob/a46bbb13553588ed773b95ad7753d95ec8152a51/HUMAN.md) covers 86,448 games in two windows. It estimates that either player ran out of time in 53.8% of Bullet, 21.8% of Blitz and 7.3% of Rapid games.

- [Game stage](https://github.com/Dash1971/open-human-timing/blob/a46bbb13553588ed773b95ad7753d95ec8152a51/study/tempo/human-phase.csv) matters. In the 2024 evaluation, median human time in 1+1 was 1.08 seconds in the opening, 2.04 in the middlegame and 1.16 in the endgame.
- [Plausible choices](https://github.com/Dash1971/open-human-timing/blob/a46bbb13553588ed773b95ad7753d95ec8152a51/study/tempo/difficulty.csv) matter. In the 1+1 middlegames we studied, people spent 2.14 seconds on average when Maia favoured a narrow set of moves and 3.87 seconds when its predictions were more spread out.
- [Player pace](https://github.com/Dash1971/open-human-timing/blob/a46bbb13553588ed773b95ad7753d95ec8152a51/study/tempo/validation/pace.csv) matters. Tempo uses a persistent speed setting, a game-specific pace, temporary changes every five turns and a fresh draw on each turn.

The [86,297-byte table](https://github.com/Dash1971/open-human-timing/blob/a46bbb13553588ed773b95ad7753d95ec8152a51/models/tempo.json) uses clock, game stage and uncertainty to translate these draws into seconds. [Three implementations](https://github.com/Dash1971/open-human-timing/blob/a46bbb13553588ed773b95ad7753d95ec8152a51/study/tempo/PORTS.md) agreed on 1,608 test cases.

## 3. The results

[4,558 positions from 456 games](https://github.com/Dash1971/open-human-timing/blob/a46bbb13553588ed773b95ad7753d95ec8152a51/study/tempo/positions.csv) · [Four-way comparison](https://github.com/Dash1971/open-human-timing/blob/a46bbb13553588ed773b95ad7753d95ec8152a51/study/tempo/comparison.csv) · [Methods and assumptions](https://github.com/Dash1971/open-human-timing/blob/a46bbb13553588ed773b95ad7753d95ec8152a51/study/tempo/METHODS.md#four-way-comparison)

| Mean seconds per move | Human | Tempo v1 | Maia Ponder | Mute random | Mobile Maia random |
|---|---:|---:|---:|---:|---:|
| Bullet | 2.51 | 2.56 | 2.85 | 0.98 | 0.99 |
| Blitz | 6.04 | 5.97 | 6.30 | 1.48 | 1.48 |
| Rapid | 13.18 | 13.85 | 15.41 | 2.00 | 1.99 |
| All positions | 6.99 | 7.15 | 7.79 | 1.49 | 1.49 |

The mean measures overall pace. CRPS measures how well the predicted distribution fits the actual time at each position. Lower scores are better. Across all sampled positions Maia Ponder scored 3.12 seconds, Tempo 3.42 seconds, Mute’s random delays 5.45 seconds and Mobile Maia’s random delays 5.51 seconds.

## 4. Future research

In a separate [whole-game replay](https://github.com/Dash1971/open-human-timing/blob/a46bbb13553588ed773b95ad7753d95ec8152a51/study/tempo/validation/scores.csv), human and simulated flag rates differed most visibly in Bullet. In 1+0 they were 54.2% and 33.3%, in 1+1 they were 49.0% and 40.4%, and in 2+1 they were 46.9% and 29.1%. The original game endpoints limit what we can infer. [Longer hypothetical lines](https://github.com/Dash1971/open-human-timing/blob/a46bbb13553588ed773b95ad7753d95ec8152a51/study/tempo/horizon.csv) illustrate that sensitivity.

We need to study how players enter time trouble, recognise difficulty in seemingly obvious positions and measure full-game behaviour on phones. We’re aiming for Mobile Maia 2.9.

[Original experiment and results](https://github.com/Dash1971/open-human-timing/blob/9bb7f53942698111895c42f270e9d4acad87835f/REPORT.md)
