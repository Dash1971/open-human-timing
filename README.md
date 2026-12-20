# Open Human Timing · Tempo v1

**[Read the illustrated report on Mobile Maia](https://mobilemaia.org/research/tempo/)** · [Four-page PDF](https://github.com/Dash1971/open-human-timing/blob/a46bbb13553588ed773b95ad7753d95ec8152a51/study/tempo.pdf) · [Interactive HTML for offline use](https://github.com/Dash1971/open-human-timing/blob/a46bbb13553588ed773b95ad7753d95ec8152a51/study/tempo.html) · [Data and methods](https://github.com/Dash1971/open-human-timing/blob/a46bbb13553588ed773b95ad7753d95ec8152a51/study/tempo/METHODS.md)

[Download the complete Tempo v1 source and data](https://github.com/Dash1971/open-human-timing/archive/a46bbb13553588ed773b95ad7753d95ec8152a51.zip) · [Browse the research snapshot](https://github.com/Dash1971/open-human-timing/tree/a46bbb13553588ed773b95ad7753d95ec8152a51)

## 1. Predict how long a person would think

An obvious reply can take less than a second. Several plausible moves can keep a player thinking even when the clock is low. Tempo v1 estimates a distribution of thinking times using the chess model’s existing move probabilities. The timing step requires no extra neural inference.

## 2. Learn from human clocks

We measured 213,377 completed timed moves in 3,360 rated Lichess games across eleven time controls. An 86 KB table combines clock and game stage with uncertainty about the move. A player can keep one of five speeds while changing pace within a game. Each turn can still produce an unusually long think.

[How people use the clock](https://github.com/Dash1971/open-human-timing/blob/a46bbb13553588ed773b95ad7753d95ec8152a51/study/clocks.pdf) · [Python, JavaScript and Dart examples](https://github.com/Dash1971/open-human-timing/blob/a46bbb13553588ed773b95ad7753d95ec8152a51/study/tempo/PORTS.md) · [Model table](https://github.com/Dash1971/open-human-timing/blob/a46bbb13553588ed773b95ad7753d95ec8152a51/models/tempo.json)

## 3. Compare the predictions

In 4,558 positions from 456 games, people spent **6.99 seconds** on average. Tempo came closest to that average. Maia Ponder predicted the range of thinking times more accurately for individual positions. Lower forecast error (CRPS) is better.

| Method | Mean time | Forecast error |
| --- | ---: | ---: |
| Tempo v1 | 7.15 s | 3.42 s |
| Maia Ponder 23M | 7.79 s | 3.12 s |
| Mute Chess random delays | 1.49 s | 5.45 s |
| Mobile Maia random delays | 1.49 s | 5.51 s |

These are the sampled positions and raw timing targets, before additional clock protection and device delays. [Results by time control](https://github.com/Dash1971/open-human-timing/blob/a46bbb13553588ed773b95ad7753d95ec8152a51/study/tempo/comparison.csv) · [Reproduce the comparison](https://github.com/Dash1971/open-human-timing/blob/a46bbb13553588ed773b95ad7753d95ec8152a51/study/tempo/METHODS.md#four-way-comparison)

## 4. What we still need to learn

In a separate 2024 replay, 40.4% of 1+1 games ended on time with Tempo, compared with 49.0% in the human games. We want to understand how players enter time trouble, spot deceptive positions and measure real play on phones. We’re aiming to include Tempo v1 in Mobile Maia 2.9.

[Run the study](https://github.com/Dash1971/open-human-timing/tree/a46bbb13553588ed773b95ad7753d95ec8152a51/study/tempo/) · [Source and data credits](REPRODUCE.md#sources-and-attribution) · [AGPL-3.0-only](LICENSE)

Game data comes from the [Lichess open database](https://database.lichess.org/) under CC0. The research records omit player handles and public game IDs. [Earlier experiments and reproduction notes](https://github.com/Dash1971/open-human-timing/tree/a3df5aec575bebdc14a04254a8d22c91cd85ecc2/study).

The [original timing experiment](https://github.com/Dash1971/open-human-timing/blob/9bb7f53942698111895c42f270e9d4acad87835f/README.md) documents the older code on this branch. Use the linked Tempo snapshot to reproduce this report.
