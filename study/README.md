# Open Human Timing · Reproduction notes

**[Tempo v3 · New study and results](tempo/README.md)** · [Human clocks](clocks.pdf) · [Model comparison](tempo.pdf) · [Reproduce v3](tempo/METHODS.md) · [Use v3](tempo/PORTS.md)

## Earlier v2 research

**Read the illustrated reports** · [Human time use](human.pdf) · [Design and evaluation](model.pdf)

[Clock reserve study](reserve/) · [Five-page report](reserve.pdf) · [How to reproduce](reserve/METHODS.md)

[Follow-up on Bullet flags](bullet/) · [Illustrated results](bullet.pdf)

For interactive control selectors download [human.html](human.html) or [model.html](model.html) and open locally in any modern browser. Both work offline. The [evaluation plan](PLAN.md) preceded fitting. The [frozen model and development results](https://github.com/Dash1971/open-human-timing/commit/447cf83102b86e4a136aa758fd19c8a95979f574) preceded scoring May and June. This is a research release. Neither app was modified.

## Use the model

Load [rhythm.json](../models/rhythm.json) once, then use [JavaScript](../rhythm.mjs) in Mute Chess or [Dart](../rhythm.dart) in Mobile Maia. [Python](../rhythm.py) is the reference. Each implementation uses the language's standard library. They all consume the same table and exactly one independent uniform draw per sampled turn.

```js
import {readFileSync} from 'node:fs';
import {target, wait} from './rhythm.mjs';
const table = JSON.parse(readFileSync('models/rhythm.json', 'utf8'));
const turn = {u: 0.71, base: 60, inc: 1, left: 54.2, ply: 18,
              material: 16, legal: 28, entropy: 2.24, style: 'fast'};
const total = target(table, turn);
const extraMilliseconds = Math.floor(1000 * wait(total, turn.left, 0.095067));
console.log({total, extraMilliseconds});
```

```dart
// In Flutter, declare the table as an asset and import rhythm.dart as oht.
final table = jsonDecode(await rootBundle.loadString('assets/rhythm.json'))
    as Map<String, dynamic>;
final seconds = oht.target(table, u: 0.71, base: 60, inc: 1, left: 54.2,
    ply: 18, material: 16, legal: 28, entropy: 2.24, style: 'fast');
final extra = Duration(milliseconds:
    (1000 * oht.wait(seconds, 54.2, 0.095067)).floor());
```

- Use **seconds** for starting bank, increment, remaining clock at the start of the turn, elapsed time and target. Capture time before inference. Recheck the actual clock and game state before sending. Do not delay a cancelled turn. Retain each app's enable switch, existing stricter limits, first-move rules and versioned game policies. Never share the move sampler's random stream.
- `ply` counts half-moves already played from the standard start. Both first moves get zero additional wait. The table covers the 11 controls in [the data](data/). Other positive base controls choose the nearest estimated duration in log space with a 0.35 mismatch cost for crossing zero increment, then scale by the duration ratio. This fallback is unvalidated. No support is claimed for correspondence, variants or clocks starting from zero.
- Count remaining non-pawn material on both sides with queen 4, rook 2 and minor 1. Supply the legal move count and natural-log entropy `−Σ p log(p)` of Maia's legal probabilities, normalized **before** temperature or top-p filtering. Ignore zero probabilities. Reuse the inference that selects the move. Mute may need to carry this scalar out of its worker and Mobile Maia out of its evaluator. If unavailable, omit entropy for a phase-only fallback. A forced move still gets its own row. The study used 79M with history. Other weights and history settings need separate validation.
- Keep one of `very-fast`, `fast`, `normal`, `slow`, `very-slow` per bot. Normal is the default. The tests use an equal mix. The output is a desired total time to receipt. The supplied `wait` helper subtracts elapsed time and submission and keeps 100 ms in reserve. For the unguarded experiment only, the simulated bill is `max(target, processing + submission)`. It can exceed the clock. The guarded comparison is the relevant one when using the helper. Existing host limits can shorten delays further.
- These are library functions, not patches to live applications. Callers provide trusted table data. No sleep, background task, service, network request or extra inference is started by the library.

## Reproduce from the published data

Use a clean checkout at the report revision, from the repository root. CPython 3.12, chess 1.11.2 and NumPy 2.5.5 were used. No inference, network or API credentials are needed once dependencies are available. The scripts overwrite local results in place. Use a disposable checkout.

```sh
python3.12 -m venv /tmp/oht-repro
. /tmp/oht-repro/bin/activate
python -m pip install chess==1.11.2 numpy==2.5.5
shasum -a 256 -c study/data/SHA256SUMS
python -m study.humans
python -m study.score select
python -m study.score dev
python -m study.score test
python -m study.checks
python -m study.ports
python -m unittest discover -s tests
python -m study.report
git diff --exit-code -- models/rhythm.json study/data study/results study/human.html study/model.html
```

Node 24 and the Dart 3.13 SDK suffice for `node study/ports.mjs` and `dart study/ports.dart`. They check the 600 common vectors and print warm timing measurements. Optional PDF generation and selector checks use `node study/print.cjs` with Playwright and installed Chrome. Output timing and PDF metadata depend on the machine. The measured Mac desktop numbers in the report are a reference, not expected exact outputs.

## Re-extract from scratch

Only needed to audit provenance. Use the adapter, 79M ONNX file, ONNX Runtime 1.32.0 and zstd described in [the original setup](../REPRODUCE.md). Keep scratch local and private. The extractor uses the pinned worker and model hashes. The [archive digests](data/archives.csv) identify the exact compressed prefixes.

```sh
T=$(mktemp -d)
git init -q "$T/mute"
git -C "$T/mute" fetch --depth 1 --filter=blob:none https://github.com/Dash1971/mute-chess.git d74d4c48ec879e4a9761132ffddafa4f2b044f88
git -C "$T/mute" checkout FETCH_HEAD -- lila-adapter
ADAPTER="$T/mute/lila-adapter"
python -m pip install onnxruntime==1.32.0
curl -fLsS https://media.githubusercontent.com/media/Dash1971/maia-chess-android/5f6743eed5491d2e8413fe0dfd1f8ef612d0aa84/assets/models/maia3-79m.onnx -o "$T/79m.onnx"
for m in 01 02 03 04 05 06; do
  curl -fLsS --range 0-16777215 --max-filesize 16777216 \
    "https://database.lichess.org/standard/lichess_db_standard_rated_2026-$m.pgn.zst" \
    -o "$T/$m.zst"
  python -m study.collect "$T" "$m"
  PYTHONPATH="$ADAPTER" python research/replay_features.py "$T" "$T/79m.onnx" "$m"
done
python -m study.collect "$T" pack
shasum -a 256 -c study/data/SHA256SUMS
```

The final step uses public Lichess game exports for the PGN time-forfeit cases. Account names for deduplication and public game IDs for verification exist only in disposable scratch. Discard it afterwards. Hardware-dependent inference can change last decimals of the entropy field. The distributed rows are the exact inputs for the reported results.

## How to read the sample

We took the first qualifying games in each archive in order. Both players needed ratings between 600 and 2600. We required a standard start, no BOT title, an ordinary rated game outside tournaments, a normal or time-forfeit result, at least twelve clock values, both first clocks equal to the starting time, and possible nonnegative durations. A case-insensitive account name could appear only once across all six months. That makes our validation about other accounts. One game cannot establish a persistent speed profile for an individual. Six short monthly windows can also overrepresent some hours and regions.

| 2026 split | Detailed games | Additional clocks | Timed moves in both |
|---|---:|---:|---:|
| Jan–Mar · fit | 613 | 5,277 | 379,389 |
| April · select settings | 201 | 1,749 | 123,114 |
| May–June · test | 405 | 3,492 | 250,486 |
| Total | 1,219 | 10,518 | 752,989 |

[Input files](data/) contain one JSON object per game in collection order. Each month and control contributes at most 20 detailed games followed by up to 200 extra games with clocks. Quotas give relatively rare controls more weight than they would have on a live site. Games at 5+2 were scarce, with only 19 in six months and five in the final test. The 258 clock expiries and 27 disconnect claims in the detailed cohort came from separately checking every PGN time forfeit. A clock expiry counts even if the result was a draw. Other causes such as someone walking away cannot be determined from the result. The older [86,448-game study](../HUMAN.md#larger-human-reference) provides a separate comparison with repeated players allowed.

| Field | Meaning |
|---|---|
| month, tc, base, inc | Two-digit month and time control in seconds. For example, 120+1 is 2+1. |
| ratings | White and Black ratings at the start. |
| clocks | After-move seconds, alternating White and Black. From index 2, time used at index i equals clocks[i−2] + inc − clocks[i]. Zero can reflect rounding. |
| moves | Detailed games only. Alternating UCI moves from the initial position. |
| ending | Detailed only. normal, timeout for a disconnect claim or outoftime for a verified clock expiry. |
| turns | Detailed only. Pairs of legal policy entropy in nats and legal move count before each timed move. Entry 0 precedes White’s second move. A verified flag adds the final position with no move or clock observation. |

The game source is [Lichess CC0](https://database.lichess.org/). Games can still be recognizable by their moves. The sample omits handles, URLs and game IDs. The public source and extraction procedure allow an independent audit. The study does not redistribute neural weights. See [the project license](../LICENSE) and [attribution](../REPRODUCE.md#sources-and-attribution).

## What the fitted model does

- [Fit](fit.py) builds a distribution of move lengths for each control, move range (2–5, 6–10, 11–16, 17–25, 26 onward) and clock band. Two near-zero bands end at increment plus one and five seconds. Others split at 8%, 30% and 65% fullness. Through move 16, fullness subtracts earned increments from time left and divides by the starting clock. Subsequently it divides time left by the base plus 40 increments. Sparse groups borrow observations from the wider clock and move groups. Durations inside each bin are approximated by linear interpolation. Whole-second source clocks cannot establish exact premove or subsecond frequencies.
- We distribute each observed duration across its possible percentile interval in that clock distribution. The detailed training games then teach us how these ranks vary with phase and Maia uncertainty. Opening ends at move 10. After that, up to eight material units means endgame. Other positions are middlegames. One legal reply is forced. Otherwise entropy splits at 0.9 and 2.1 nats. The table also retains a phase-only distribution for missing entropy. The position signal uses eight historical frames padded with the initial position and both ratings, with legal probabilities normalized before any sampling. This is a proxy for uncertainty. It cannot measure a forced tactic that Maia misreads.
- A uniform timing draw u becomes u + strength × style × u × (1−u). The five styles run from −1 to +1 in steps of 0.5. The adjusted draw selects a position percentile, then a duration. [April selection](results/selection.csv) chose strength 0.60 through move 16 and 0.35 afterwards, a 0.95 time multiplier and an additional 1.12 multiplier after move 16 without increment. No May or June results were used to choose parameters.
- The clock distributions use all training records. The position distributions use the detailed training records only. The downloadable [table](../models/rhythm.json) is 73,132 bytes. Its [checksum](data/SHA256SUMS) stayed fixed through evaluation.

## Replays and scores

[Paired simulations](replay.py) use the same positions, two repeats of each of 25 ordered style pairings and the same seeded draws across candidates. That gives 20,250 replay paths per policy on 405 test games. The independent unit is the game. All clock paths start at the real base and apply increments only after surviving a timed move. Simulated costs are 95.067 ms plus 50 ms submission per move unless specified otherwise.

1. [Turn errors](results/test-turns.csv) use the human clock before each completed turn with positive time left. Generated times are clipped at the available time and compared at whole-second resolution. We average across available phases. Distribution distance (Wasserstein-1) is the average separation between corresponding quantiles. SD error is the absolute difference in population standard deviations. Both are divided by (base + 40 increments) / 40.
2. [Clock errors](results/test-clocks.csv) compare distributions after moves 10, 16 and 26, divided by base + 40 increments. Move 36 is descriptive. A human line must reach each checkpoint. For these clock comparisons alone, both simulated clocks continue down the fixed line, keeping any expired side at zero. They are hypothetical trajectories after a loss.
3. [Game errors](results/test-controls.csv) measure absolute differences in rates of reaching five seconds before increment on a completed move and flagging by the end of the recorded line. Pressure events stop at the first flag. A human clock expiry supplies one final unplayed opportunity to flag. This uses hindsight to define the endpoint, never to select a duration. Actual players could change moves, resign or play on with a different clock.
4. The [summary](results/test-summary.csv) averages controls within each pool, then pools equally and metrics equally. The five metrics have different scales. The combined measure is a design choice. A lower score does not imply improvement on every measure. The [previous research candidate](../FULLNESS.md) uses its own pressure rules. The new model also changes the clock policy. The clock-only comparison isolates the position adjustment within the new model.
5. Two supplementary checks followed evaluation. [Speed spread](results/speed-check.csv) compares simulated move-16 clocks to 3,114 additional test games reaching that move. These have different positions. [Paired flag intervals](results/flag-check.csv) resample whole games within each control 10,000 times with replacement, taking the 2.5th and 97.5th percentiles of model minus human flag rates. They describe sample variation, without multiple-comparison correction or a refit. Five games cannot establish a reliable interval for 5+2.

## Interpretation for Mute Chess and Mobile Maia

Move-distribution error fell 38.5% and SD error fell 42.5% across pools. The model with a reserve scored 0.0813 versus 0.0981 for the earlier candidate. Without a reserve it scored 0.0720. In the latter comparison, flag error improved in Blitz and Rapid but worsened in Bullet. In 1+1, the reserve prevented every simulated flag. With a one-second increment, finishing a move above zero leaves enough time for the next fixed processing cost. Clock protection is a product choice with a measurable effect.

For a first local integration, keep the host’s deadline and measure actual processing, queuing, submission and cancellation on the target device. Do not force a loss or delay a live game to meet a quota. Whole-second PGNs, the small number of games per control, and replaying fixed moves all limit what we can conclude. The next independent check should be complete games on previously unseen positions with real device latency, measuring the side that flags as well as the game result.

[Sigman and colleagues](https://pmc.ncbi.nlm.nih.gov/articles/PMC2965049/) motivated measuring tails by phase. [ALLIE](https://blog.ml.cmu.edu/2025/04/21/allie-a-human-aligned-chess-bot/) predicts time with move and outcome. [ChessMimic](https://arxiv.org/abs/2606.04473) trains separate models by task and rating. We use the existing [Maia-3](https://github.com/CSSLab/maia3) policy with a small second-stage lookup to keep incremental CPU cost low. These systems have different evaluation targets. This study makes no claim to outperform their reported results.

## Measurement record

The [timing measurements](results/runtime.csv) include both the report run and the verification run on the same arm64 Mac. They are medians after warm-up. CPU frequency, background work and runtime compilation can move these numbers. For each iteration we copied one of the 600 cases with ply set to 38 and 45 seconds left, evaluated the target and calculated the extra wait. All three implementations returned a total wait of 462600.2100064775 seconds over the 30,000 calls in the verification batch. No actual delays were scheduled. These figures exclude decoding the table, producing and normalizing the legal policy, computing entropy, and message passing. A caller that already has normalized probabilities can accumulate entropy in a single pass over legal moves.
