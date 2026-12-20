# Bullet pressure follow-up

We used all 360 detailed Bullet games from the six-month study as calibration data, including its former test set. They no longer qualify as independent tests here. We verified clocks in centiseconds and recovered a final opportunity to move only for confirmed clock expiries. We counted source records and checked their public game statuses for the new sample before freezing. We have not scored candidate timing on those games.

## Fresh validation

The first 16 MiB of each 2025 monthly rated standard Lichess archive supply 392 additional games. For March, June, September and December take up to 30 games each of 1+0 and 2+1 and 60 of 1+1. Then take up to 24 more 1+1 games per remaining month in month order. Remove duplicate players within these twelve windows. No 2025 games contributed to fitting or calibration. Player overlap across years is possible. The model receives no account identity. Use all eligible records, with one fixed random seed per control and identical draws across variants.

## Frozen before validation

We tried changing the whole target, just the long tail, a fixed addition and an addition that scales down for very quick moves. We selected manually on the 2026 calibration results. We considered both full-game flag rates and the estimated number of expiries on human clocks. These answer different questions. Matching the game rate alone can make a bot too slow at the same clock.

All changes start on move 17 and skip forced moves. The multiplier on the correction rises linearly from zero at the threshold to one two seconds below it.

| Control | Threshold | Maximum correction |
|---|---:|---|
| 1+0 | 3 s | 30% of the sampled duration |
| 1+1 | 6 s | 600 ms times min(1, duration / 400 ms) |
| 2+1 | 8 s | 300 ms times min(1, duration / 400 ms) |

The increment rules keep the original ordering of fast and slow samples and avoid a minimum imposed pause. 1+0 retained the narrower change because its low-clock mean was already high. We exclude moves with one legal reply, clocks above the threshold and other controls. Do not change the table or the deadline helper.

## Criteria

Primary question for 1+1, also report 1+0 and 2+1 independently. An improvement means a smaller absolute discrepancy in either-player flag rate on fixed lines with both sides drawing their own time. Require no more than 0.01 seconds deterioration in phase-averaged move distribution distance or SD error and no more than 0.15 seconds deterioration in checkpoint clock distance. These are engineering tolerances on point estimates, not formal equivalence tests. Report individual changes and uncertainty, including failures. Also check timing under eight seconds, all five personalities, a 100 ms reserve and slower processing. Never change the selected candidates after seeing this sample.

Compute move distribution distance and absolute standard deviation error on completed moves using centisecond data, including the simulated survivors of all observed decisions on the corresponding real clocks. Compare phase errors with equal weight. Compare clock distributions at 10, 16 and 26 using the original checkpoint convention. Also run the earlier whole-second procedure for comparability. For uncertainty, resample games with their paired outcomes. A fixed human line can end before a surviving bot would flag. Report the risk at actual human clocks separately. A reserve that guarantees a timely move cannot generate voluntary time losses on increment clocks under a processing cost smaller than the increment.
