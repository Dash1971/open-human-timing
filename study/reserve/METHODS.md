# Reproducing the clock reserve experiment

[Results](README.md) · [Protocol](PLAN.md) · [Offline report](../reserve.html) · [PDF](../reserve.pdf)

## Run from published data

Start from the repository root in a clean checkout of this revision. We used Python 3.12.13. Only the first installation needs the network. No model weights, inference, accounts, app services or API keys are needed to recompute the tables.

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install chess==1.11.2 numpy==2.5.5
python -m study.reserve_eval development
python -m study.reserve_eval fresh
python -m study.report
python -m unittest discover -s tests
git diff --exit-code -- study/reserve study/reserve.html
```

Open `study/reserve.html` locally to explore all controls. To check the existing ports separately use `node study/ports.mjs` and `dart study/ports.dart`. For the optional print copy and responsive checks run `node study/print.cjs reserve` with Chrome and Playwright. PDF timestamps can change.

## Games and clocks

The 2025 sample consists of the [392 previous Bullet records](../bullet/fresh.jsonl) plus [726 Blitz and Rapid records](fresh.jsonl). The sample contains 71,158 completed timed moves and 267 final decisions left unfinished on the clock. All came from the first 16 MiB of each monthly rated standard archive. We preserved the existing Bullet order and excluded those players before collecting the other controls. We visited March, June, September and December first, then the remaining months in chronological order. Each month supplied eight games per non-Bullet control except for 5+2, where we took all available eligible games up to 220 per month. The final 54 games at 5+2 merit particular care. There were 2,236 distinct account names across the twelve windows. No 2025 games trained the model. We had already seen the Bullet results in the previous study.

Eligible games have the standard start, at least 12 plies, ordinary rated game headers, ratings from 600 through 2600, no BOT title, usable clocks, and a normal ending or time forfeit. We require two previously unused accounts and legal replay. Archive windows and the minimum length can affect the estimates. This is a controlled comparison on selected lines, not a random sample of all play.

The [2026 replication](development/) reuses the original 1,219 detailed games including training and tuning data. Use [Bullet clocks](../bullet/calibration.jsonl) and [the remaining clocks](clocks.jsonl), each filtered separately in train, development, test order. The same accounts can occur in different years. The [earlier broad estimates](../../results/human.csv) come from a different mix of 86,448 games and a sampled audit of forfeits. At 5+2 that older estimate rests on just 17 games.

The [game schema](../README.md#how-to-read-the-sample) adds `cs`, one post-move clock reading in centiseconds per played ply. Each agrees with its archive clock to within half a second. Consecutive readings from the same player give total move time as previous clock plus increment minus current clock. Clip negative measurements to zero. Ignore the first move by each player. Count only `outoftime` as clock expiry, including draws. Keep other games in the denominator, including 13 `timeout` disconnections. A confirmed flag has one extra position for the unsuccessful decision. No unplayed duration enters the human completed-move statistics.

## What changes between runs

The [v2 table](../../models/rhythm.json) has SHA-256 `32d8f590a6a744855a8560a57fcf649d96385494252ed2678969fbbcf4ac7958`. Each player uses a fixed style. All 25 ordered pairs play four draws per game. The same random percentiles feed both policies. NumPy generator seeds are 112358 plus the zero-based index in ascending (base seconds, increment) order, plus ten for 2025. The model sees its own clock, the control, the ply, material and uncertainty from legal Maia move probabilities. It never sees the eventual human result.

```text
cost       = processing + 0.050
protected  = max(cost, min(desired, time_left - 0.100))
zero_cap   = max(cost, min(desired, time_left))
natural    = max(cost, desired)
```

The values are total debits in seconds. A debit at least as large as the clock ends the game immediately. There is no increment on that move and no simulated sleep beyond expiry. Otherwise subtract the debit and add the increment. The reference processing cost is 0.095067 s. Slower devices use 0.5 and 1 s per move. These are constant costs, without jitter, cancellation, network compensation or extra app deadlines.

Under exact arithmetic the zero cap and natural expiry give the same first flag. The evaluator checks that on every reference line. In a separate check we floor just the **additional wait** to whole milliseconds as in the existing port examples. A clipped wait can round under the deadline. Natural expiry leaves the desired duration alone and the clock decides whether the move arrived. This experiment changes no library defaults.

The `pressure` rows apply the [previous Bullet adjustments](../bullet/PLAN.md) on top of v2, beginning on move 17 and skipping forced moves. They add up to 600 ms under six seconds at 1+1 or 300 ms under eight seconds at 2+1, fading near the threshold and for very quick moves. The primary v2 comparison does neither. We retained baseline 1+0 because the prior adjustment overshot low-clock risk.

## Reading the tables

CSV rates are fractions. Times are seconds. Controls use starting seconds plus increment. For a fixed game the first flag ends the outcome. A surviving game at the recorded endpoint contributes zero flags, even when play might have continued. Each table also has a [development copy](development/).

* [Overview](overview.csv) reports absolute error reduction, `|protected − human| − |natural − human|`. `gain_lo/hi` and `gap_lo/hi` give 95% percentile intervals from 10,000 paired resamples of complete game records within each control. Gap is natural minus human. We retain all 100 draws together. These are pointwise intervals conditional on the fitted model and random draws, with no multiple-comparison correction. The report averages absolute gaps equally over eleven controls.
* [Outcomes](outcomes.csv) includes each source record's flag indicator and simulated fractions. The record number starts at zero **within each control**. [Matchups](matchups.csv) counts first flags by color for every ordered pair. [Personalities](personalities.csv) gives each configured side's own and opposing flag probabilities. The mean own rate across styles is half the overall game rate. `mean_clock16` follows the hypothetical checkpoint convention below.
* [One side](one-side.csv) replaces either player's timing while the original opponent keeps their recorded moves and clock. Only a confirmed flag at the final decision can end that opponent's clock first. If the replacement survives its own original flag, the outcome remains unresolved. We average both colors. This test holds moves fixed and cannot predict a human response to faster or slower opposition.
* [Observed pace](pace.csv) uses games where both sides finished move 16. Classify each player by starting bank plus 15 increments minus the clock after that move. Boundaries come from control-specific quintiles of the original training clocks, including clock-only games. Upper bounds are inclusive. Equal times can create uneven groups. The 5+2 cutoffs rely on just 22 training sides. Compare later own flags. Every human side is counted once and each eligible simulated side once per draw. `reached_under5` counts sides beginning at least one decision after move 16 with under five seconds left, including an unsuccessful final decision. This exploratory breakdown and the +50 sensitivity use the same original pace group.
* [Metrics](metrics.csv) and [phases](phases.csv) compare human moves with sampled successful moves on the same observed clocks, including possible successes at a human flag. Wasserstein-1 is the mean distance between corresponding quantiles, rounded to centiseconds before comparing. SD error is the absolute difference in population standard deviations. Average the three phases equally. `path_` and `live_` use each simulated player's own remaining time up to the first flag instead. A surviving final response contributes a completed move. Clock distance averages the two sides together at moves 10, 16 and 26, then averages checkpoints. For that diagnostic alone each expired clock stays at zero while the other clock can continue.
* `human_low` and `simulated_low` count games with a completed move leaving at most five seconds **before** increment on a recorded move. `expected_lt5` and `expected_all` sum predicted expiries over actual human opportunities, divided by games. These can include multiple risks per game. `floor_expiry` is the game share where processing and submission alone suffice to flag. `target_expiry` covers all remaining flags. [Expiry bands](expiry.csv) give the clock at the start of the losing turn. [Latency](latency.csv) separates costs per style.
* [Horizons](horizons.csv) uses the same [Bullet continuations](../bullet/continuations.jsonl) and [new extra lines](continuations.jsonl) across timing draws. Each verified human flag has one sampled 79M Maia continuation using the recorded ratings and eight positions of history. `index` is zero-based within the corresponding fresh file. The first suffix move fills the original unplayed decision. Further moves each have an entropy and legal count. Stop at a board ending, threefold repetition, fifty-move claim or 50 additional moves per side. There is no resignation model. Other endings remain fixed. We verify legality and exact agreement with every first flag through the original endpoint. Only 2025 has extensions.

## Optional source audit

Follow the [original extraction instructions](../README.md#re-extract-from-scratch) for the pinned Mute adapter, Maia 79M weights, zstd, ONNX Runtime 1.32.0 and January–June 2026 prefixes. Fetch the twelve 2025 prefixes as in the [Bullet audit](../bullet/README.md#optional-source-audit). Use a private temporary directory `T`. These commands assume the published Bullet files are present.

```sh
python -m study.reserve_data "$T" original
python -m study.reserve_data "$T" old-clocks
python -m study.reserve_data "$T" fresh
for m in 01 02 03 04 05 06 07 08 09 10 11 12; do
  PYTHONPATH="$ADAPTER" python research/replay_features.py "$T" "$T/79m.onnx" "2025-$m"
done
python -m study.reserve_data "$T" pack
PYTHONPATH="$ADAPTER:research" python study/continue_bullet.py "$T/79m.onnx" study/reserve
```

The [2025 hashes](../bullet/archives.sha256) and [2026 hashes](../data/archives.csv) cover prefixes only. The public export is read sequentially in batches of at most 200 games. Public availability can change. Use the released inputs for exact replication because inference hardware can also shift entropy or sampled continuations. No handles or game IDs are published in these records. Public game scores can be recognized. Discard temporary identifiers and archives after auditing. [Lichess game data](https://database.lichess.org/) are CC0.
