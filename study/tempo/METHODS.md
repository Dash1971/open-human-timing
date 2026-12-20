# Reproducing the Tempo v1 study

[Findings](README.md) · [Human report](../clocks.pdf) · [Model report](../tempo.pdf) · [Integration examples](PORTS.md) · [Locked comparison](PLAN.md)

## Rebuild from published data

Use a disposable checkout of the research branch. Run from the repository root, without Python optimization. Save `git rev-parse HEAD` to identify your revision. The commands regenerate the public tables in place. After installing dependencies, the analysis runs offline without accounts, chess engines or neural weights.

```sh
git clone --branch codex/clock-ceiling-experiment https://github.com/Dash1971/open-human-timing.git
cd open-human-timing
git rev-parse HEAD
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install chess==1.11.2 numpy==2.5.5
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
shasum -a 256 -c study/tempo/inputs.sha256
python -m study.humans
python -m study.tempo_select
python -m study.tempo_results fresh
python -m study.tempo_results test
python -m study.tempo_results human
python -m study.tempo_diagnostics
python -m study.tempo_ports
python -m study.tempo_comparison
python -m study.report
python -m unittest discover -s tests
git diff --exit-code -- models/tempo.json study/tempo study/results study/clocks.html study/tempo.html
```

We used CPython 3.12.13. The original independent checkout reproduced the model, numeric CSVs and vectors byte for byte. The launch comparison was regenerated twice with identical output. Windows line endings, library versions and machine arithmetic can affect bytes. The model SHA-256 is `2250790d32fd9541f84f3a650348181817a1d451822b7af27c4ae1e20091966f`. The evaluation data SHA-256 is `516e9629d6f358b660fbf037fb9089a97cd53d79d89372718dd8f416db554a3f`.

Open `study/clocks.html` and `study/tempo.html` locally. Optional comparisons use Node 24 and Dart 3.13. To regenerate PDFs and run desktop and narrow-screen selector checks, use the existing Playwright print script with Chrome installed. PDF timestamps and CPU measurements vary.

```sh
node study/tempo_ports.mjs
dart study/tempo_ports.dart
dart analyze tempo.dart study/tempo_ports.dart
node study/print.cjs clocks
node study/print.cjs tempo
```

## Four-way comparison

[Download the comparison](comparison.csv) or run `python -m study.tempo_comparison` from the repository root. This uses the published [position inputs](positions.csv), [Mobile Maia samples](mobile.json), [timing table](../../models/tempo.json) and [Mute and Ponder measurements](../../results/comparison.csv). It reproduces all 15 rows without a neural model download.

This is an additional descriptive comparison. The October 2026 positions predate the launch report and overlap the period used in earlier research. They do not constitute a new blind evaluation. The separate 2024 replay uses different games and asks how clocks evolve across a whole line. Do not combine the sample counts.

- The 456 games yielded 4,558 rated positions with a positive recorded clock. The `game` column is a sequential local index. For the original position extraction follow [the pinned archive, encoder and Ponder instructions](../../REPRODUCE.md). Iterate `research.features.positions(root, "test")` in file order. Save game index, time control in seconds, zero-based ply, previous clock, material across both armies (queen 4, rook 2, minor 1), legal move count, entropy in nats from `policy` and observed seconds (previous clock plus increment minus new clock). The source clock stamps have whole-second precision.
- At each position use the recorded remaining time. Score the raw target before any additional host delay or safety rule, keeping the built-in limits of the existing timers. Mute includes its sampled roster mixture. Mobile Maia uses one shared distribution per speed category. The standalone 23M Maia Ponder reference uses its predicted distribution over time bins. Read `raw_mean` and `raw_crps` for `current` and `ponder` in the original measurements. This is an offline benchmark. It cannot establish live app latency.
- Tempo uses 10,000 draws per position, equally weighted over five styles, with NumPy seed 8055. Each position samples its own game and block effects to measure a marginal forecast. The full-game experiment holds those effects across turns. The comparison averages positions equally. CRPS for a distribution X and recorded time y is E|X−y| − ½E|X−X′| for independent draws X and X′. Smaller is better. Average before rounding.
- To refresh [the Mobile Maia reference](https://github.com/Dash1971/maia-chess-android/blob/3e5635948874b6620ae0070b87c31e229d2484aa/lib/src/human_timing.dart), concatenate its unmodified timing function with the [sampling entry point](../tempo_mobile.dart). Only the library directive is omitted. Dart 3.13.7, seed 330, 65,536 draws per tier. Each group of 64 consecutive sorted draws contributes one equally weighted mean.

```sh
D=$(mktemp -d)
curl -fsSL https://raw.githubusercontent.com/Dash1971/maia-chess-android/3e5635948874b6620ae0070b87c31e229d2484aa/lib/src/human_timing.dart -o "$D/timing.dart"
cat study/tempo_mobile.dart > "$D/sample.dart"
tail -n +2 "$D/timing.dart" >> "$D/sample.dart"
dart "$D/sample.dart" > "$D/mobile.json"
cmp "$D/mobile.json" study/tempo/mobile.json
python -m study.tempo_comparison
git diff --exit-code -- study/tempo/comparison.csv
```

The public name is **Tempo v1**. Historical CSV identifiers and the JSON format number are preserved to keep the original data, evaluation lock and model checksum verifiable. See [the figure source](../tempo_report.py) for row selection.

## Which games went where?

The three detailed sets contain ordinary rated standard games from the [Lichess open database](https://database.lichess.org/). Each game starts from the standard position with ratings between 600 and 2600, no BOT title, usable clocks, at least 12 plies and a normal result or time forfeit. We keep the earliest eligible games within quotas from the first 16 MiB of each monthly compressed file. This can bias the sample by hour, region, rating and length. We exclude repeat handles within each year's collection. Accounts can recur across years. The older year is a temporal holdout, so this tests generalization across samples and cannot establish future performance.

| Period and code name | Games | Role and published input |
|---|---:|---|
| Jan–Jun 2026 · `development` | 1,219 | Fit time distributions. Use [detailed rows](../data/) in train, dev, test order with centiseconds from [Bullet](../bullet/calibration.jsonl) and [other clocks](../reserve/clocks.jsonl). Original train clocks including the extra clock-only rows define observed speed thresholds. |
| Jan–Dec 2025 · `fresh` | 1,118 | Choose parameters. [392 Bullet lines](../bullet/fresh.jsonl) and [726 other lines](../reserve/fresh.jsonl). The name comes from earlier research. This is tuning data for Tempo. |
| Jan–Dec 2024 · `test` | 1,023 | [Unseen evaluation lines](evaluation.jsonl). All 12 months in order, eight slots per control per month except up to 18 for 1+1 and 220 for 5+2. We found 104 for 1+1, 55 for 5+2 and 96 for every other control. 63,463 completed timed decisions, 258 expiries and 23 disconnection claims. |

The separate [86,448-game survey](../../HUMAN.md) covers two windows in September and October 2026. The [published aggregate counts](../../results/human.csv) include all the inputs used from this survey. For each control we multiply the proportion of time forfeits by the proportion confirmed as clock expiry among audited forfeits. Pool rates weight controls by game count. Players may repeat. Rebuild the counts from the [pinned prefixes](../../REPRODUCE.md#1-prepare-the-inputs) with `python -m research.human "$T" --fetch`. The detailed and survey samples have different clock mixes.

### Reading a record

Use [the original schema](../README.md#how-to-read-the-sample). Each JSON line stores one game. `tc` uses base seconds plus increment seconds. Alternating White and Black post-move clock readings in `cs` come from the public game export in centiseconds. Where split across files, use [the loader](../reserve_eval.py) to join by collection order and check month and control. UCI moves reconstruct each board. The pre-move `turns` pairs give natural-log entropy and legal move count starting with White’s second move. Each eligible game went through legal replay. The export clock must agree with the archive to half a second. Keep one reading per completed ply.

For ply index `i ≥ 2` use `max(0, (cs[i−2] − cs[i])/100 + inc)`. First moves are free. The clock measures charged time including any server compensation. It cannot identify a premove or recover pure thinking time. Count `outoftime` as clock expiry, including a draw. Keep `timeout` disconnect claims separate. The unplayed turn on a flag gets a position but no completed duration. The first human report also reuses [the 2026 matched comparison](../humans.py) on archive whole seconds. Match high and low uncertainty within phase, stage, control, time-left band and 400-point rating band. Weight each comparison by the smaller sample count in the two groups. This is observational.

## Building the table

1. [Fit](../tempo_fit.py) on the 2026 records. Let one nominal move cost `U = (base + 40 × inc)/40`. Use five stages with boundaries at 10, 20, 32 and 50 plies, and a sixth for low material after 20 plies. Each has four remaining-clock bands split at 2U, 5U and 13U. Divide time by `U × min(1, (left + 3.5 × inc + 0.25U)/(12U))^0.55` before estimating quantiles. Keep a failed decision’s remaining time as a lower bound only below 2U. This heuristic can understate intended time. Longer failures do not enter the fit.
2. Estimate 36 weighted quantiles per cell. Each matching record gets weight one. Add up to 45 observations’ worth from the same pool and cell, 22 from neighbouring clock bands in this control and stage, 12 from the same cell across controls, and 10 from this control’s later stages in the same band. Interpolate at weighted midpoints with endpoints clipped to 0.0005 and 0.9995.
3. [Extract](../../research/replay_features.py) legal Maia-3 79M probabilities using both players’ ratings and eight history positions, padding with the initial board. Normalize legal logits before sampling adjustments. Compute −Σp ln p. Split by phase and forced reply or uncertainty below 0.9, 0.9 to under 2.1, or at least 2.1 nats. Fit a 32-bin distribution of within-cell ranks with five pseudocounts per bin. Missing entropy uses a uniform rank fallback. Pre-move inputs exclude the move ultimately played and the game outcome.
4. [Sample](../../tempo.py) a rank using three normal scores. Draw once within the assigned style’s fifth of the unit interval, once per five timed turns per side and once each move. Combine with weights `a`, `d` and `sqrt(1−a²−d²)`, then convert back to a percentile, apply the position distribution and interpolate the duration. The eight rule values are opening and later game weights, three phase-specific temporary weights, global scale, pressure multiplier and scale from ply 32. Pressure ramps in below 4U, reaching full strength at 2U, except for forced moves.
5. [Search](../tempo_select.py) five weight profiles × twelve budget settings on 2025, one replay for each of 25 ordered style pairs per line. Select the lowest average criterion within six groups covering one-minute Bullet, two-minute Bullet, Blitz with or without increment and Rapid with or without increment. In the seven-part loss give timing distribution and spread three votes each and other errors one each. Add the absolute gap to the earlier survey with weight `min(1, survey games / 180)` and divide by total weight. All [660 candidates](selection.csv) are published. Earlier experiments influenced this criterion. [The lock](https://github.com/Dash1971/open-human-timing/commit/fc4b3633aced4d9220c6bdbd0fade04e48caf1cf) preceded scoring the 2024 rows.

## Scoring and uncertainty

Use [the same replay](../bullet_eval.py) for the earlier protected and uncapped samplers, [the earlier pressure trial](../bullet/PLAN.md) on 1+1 and 2+1, and Tempo v1. All versions use the same turn draws. Index controls from zero in ascending (base, increment) order. Turn seeds are 11031 plus that index, plus 100 for tuning or 200 for evaluation. Game and block seeds are 9000 plus the index. Use NumPy default_rng. Every ordered pair of styles gets four repetitions in the final comparison. The statistical unit is the original game. There are 1,023 such units.

Bill `max(0.095067 + 0.050, target)` seconds. The protected comparison first limits the desired target to `left − 0.100`. Real processing can still exhaust a protected clock. At or beyond the deadline, terminate before awarding an increment. Without a flag, increment after each successful move. Stop at the recorded endpoint, including the original failed decision. Results measure flag risk within that horizon. A different chess move, resignation, connection or device could change it.

The [primary score](../tempo_score.py) averages the following errors equally, then averages controls equally within each pool and gives each pool one third. Pools use `base + 40 × inc` with boundaries of 180 and 480 seconds.

* **Move distribution and spread.** Compare successful decisions at original human clocks. Include any hypothetical successes on the failed turn. Compute Wasserstein distance (area between cumulative time distributions rounded to centiseconds) and absolute difference in population standard deviations. Divide both by U. Weight the three phases equally. The report also shows surviving decisions on the model’s own clock.
* **Remaining clock.** Average Wasserstein distance in seconds after moves 10, 16 and 26 among records long enough, then divide by `40U`. This diagnostic continues the clocks separately after a flag. The expired bank stays zero and the other can keep playing. Outcome and live timing statistics stop at the first flag.
* **Low clock and game flags.** Absolute gaps in the proportions reaching at most five seconds after a completed recorded move before increment, and expiring on either side.
* **Flagging by pace.** Group each player by time spent through move 16 using the same 2026 control-specific quintile boundaries. Within games reaching that checkpoint, compare individual flag rates weighted by human group counts. The code skips missing groups. Assigned personalities and measured speeds answer different questions.
* **Consecutive moves.** Compare correlations of consecutive same-player log(seconds + 0.2) within each phase, averaged across phases as absolute differences. Use surviving simulated paths.

[Paired intervals](validation/paired.csv) resample complete records within control 10,000 times with seed 67224. Keep every paired draw together. `gain` equals old absolute flag gap minus new absolute flag gap. `residual` is Tempo minus human. Pointwise percentile intervals condition on these samples, parameters and random draws. There is no multiple-testing adjustment. The human report's speed intervals are descriptive binomial Wilson intervals.

## Data index

[Validation](validation/) and [tuning](tuning/) share the same layout. All times use seconds and rates are fractions unless labelled. The control-local record number in [games.csv](validation/games.csv) is the zero-based position after filtering the input file to that control.

| File | Contents |
|---|---|
| [Human outcomes](human.csv), [phase](human-phase.csv), [choice](human-choice.csv) | Counts, means, standard deviations and quantiles by year and clock. |
| [Summary](validation/summary.csv), [scores](validation/scores.csv) | All seven errors and their mean, by pool or control. |
| [Phases](validation/phases.csv), [choices](validation/choices.csv) | `human` observations, `sample` on the original clocks, `live` on simulated surviving paths. |
| [Styles](validation/styles.csv), [pairings](validation/pairs.csv), [observed pace](validation/pace.csv) | Own and opposing flag probabilities, first flags by side and measured start groups. `human_side` is the overall per-side baseline, with no assumed personality. |
| [Pressure](validation/pressure.csv), [latency](validation/latency.csv) | Counts by clock band and sensitivity to 0, 95.067, 500 or 1,000 ms processing plus 50 ms submission. |

The following [additional diagnostics](../tempo_diagnostics.py) came after seeing results. No parameters changed. [Component checks](sensitivity.csv) remove both persistent weights, only the temporary block, or uncertainty on non-forced moves, or restore the reserve. [Difficulty](difficulty.csv) compares mean durations by low, medium and high uncertainty in the middlegame. Average the absolute error divided by U across all 33 control and group combinations. Tempo scores 0.0744, compared with 0.2970 when uncertainty is disabled. [Speed](speed.csv) measures seconds spent through move 16. [Timeline](timeline.csv) groups successful turns by move number through move 50. These curves reflect the changing mix of games.

[Endpoint sensitivity](horizon.csv) reuses [Bullet](../bullet/continuations.jsonl) and [other](../reserve/continuations.jsonl) 2025 Maia continuations solely on human flag lines. Stop at the first simulated expiry, terminal position or selected extra horizon. Zero extra moves must reproduce the original replay. The held-out score uses no synthetic continuation.

## Optional archive audit

Use the pinned worker, weights, zstd, ONNX Runtime and private temporary directory from [the extraction setup](../README.md#re-extract-from-scratch). The [2025 and 2026 audit](../reserve/METHODS.md#optional-source-audit) covers the previous inputs. For 2024 start with `T`, `ADAPTER` and `$T/79m.onnx` prepared and the Python environment active. This requests public game exports sequentially in batches of up to 200.

```sh
for m in 01 02 03 04 05 06 07 08 09 10 11 12; do
  curl -fsSL --range 0-16777215 --max-filesize 16777216 \
    "https://database.lichess.org/standard/lichess_db_standard_rated_2024-$m.pgn.zst" \
    -o "$T/2024-$m.zst"
  python -m study.tempo_sample "$T" "2024-$m"
done
python -m study.tempo_sample "$T" audit
for m in 01 02 03 04 05 06 07 08 09 10 11 12; do
  PYTHONPATH="$ADAPTER" python research/replay_features.py "$T" "$T/79m.onnx" "2024-$m"
done
python -m study.tempo_sample "$T" pack
shasum -a 256 -c study/tempo/inputs.sha256
```

[Archive hashes](archives.sha256) identify compressed prefixes. Hardware can shift inference slightly, and public exports may change. Use the published feature rows to reproduce exact values. We omit handles, game IDs, URLs and weights. Ordered moves may still identify public games. Remove private intermediates after audit. [Lichess game data are CC0](https://database.lichess.org/). See [code license](../../LICENSE) and [attribution](../../REPRODUCE.md#sources-and-attribution).
