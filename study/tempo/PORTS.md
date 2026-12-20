# Using Tempo v3

[Study](README.md) · [Model](../../models/tempo.json) · [Reproduction](METHODS.md)

Use the same JSON table in all three implementations. Load it once. The functions return seconds and never sleep, send a move or decide a game result.

## Mute Chess

The [Python reference](../../tempo.py) imports the existing phase helpers from [rhythm.py](../../rhythm.py). In the Maia worker, take the legal logits before changing temperature or applying top-p. Compute entropy over their softmax and carry the scalar and legal move count with the prediction. Reuse the board for material. This needs no second inference. Keep the actual game clock and scheduling in the host. Alternatively run the [JavaScript implementation](../../tempo.mjs) with those same inputs.

```python
from tempo import Tempo, delay

model = Tempo.load("models/tempo.json")
target = model.target(base=60, inc=1, left=39, ply=34, material=16,
                      legal=28, entropy=2.24, style="fast",
                      game=.31, block=.59, u=.71)
print(target, delay(target, .095067))
```

```js
import { readFileSync } from 'node:fs';
import { Tempo, delay } from './tempo.mjs';
const model = new Tempo(JSON.parse(readFileSync('models/tempo.json', 'utf8')));
const target = model.target({base:60, inc:1, left:39, ply:34, material:16,
  legal:28, entropy:2.24, style:'fast', game:.31, block:.59, u:.71});
console.log(target, delay(target, .095067));
```

## Mobile Maia

The [Dart implementation](../../tempo.dart) has no package dependencies. Use the normal asset loader in Flutter, or run this example as a standalone file beside `tempo.dart`. Reuse the legal policy in the move evaluator. Keep timing randomness independent of move sampling and respect the human timing toggle.

```dart
import 'dart:convert';
import 'dart:io';
import 'tempo.dart';

void main() {
  final data = jsonDecode(File('models/tempo.json').readAsStringSync());
  final model = Tempo(data);
  final target = model.target(base:60, inc:1, left:39, ply:34, material:16,
    legal:28, entropy:2.24, style:'fast', game:.31, block:.59, u:.71);
  print([target, delay(target, .095067)]);
}
```

All three examples produce about **4.954152 s desired total** and **4.809085 s extra wait** after accounting for 95.067 ms already elapsed and 50 ms estimated submission.

## State and units

| Input | Meaning |
|---|---|
| `base`, `inc`, `left` | Starting seconds per side, increment in seconds and that player’s clock when the turn began. Supply the actual clock including increments earned. |
| `ply` | Number of half-moves already played from the normal start. The first move for each side gets zero additional wait. |
| `material` | Both sides together, queen 4, rook 2, bishop or knight 1, pawn and king 0. |
| `legal`, `entropy` | Number of legal moves and −Σ p ln p on the normalized legal policy before sampling adjustments. Skip zero probabilities. Omit entropy for the neutral fallback. A forced reply still uses its own distribution. Never sample a game-over position. |
| `style` | `very-fast`, `fast`, `normal` (default), `slow` or `very-slow`. Assign once to the bot, independent of control. The measured population mixes all five equally. |
| `game` | Uniform draw in [0, 1) once for each player in each game. |
| `block` | Independent uniform draw per side whenever `floor((ply - 2) / 10)` changes, starting at ply 2. |
| `u` | Fresh uniform draw for this side and turn. Retain all three values across retries or reconnects. Do not reuse the constant demonstration inputs. |

The table covers 11 controls in standard chess. A different positive starting clock uses the nearest control by absolute log duration ratio, adding 0.35 to the distance for crossing between increment and no increment. Duration means `base + 40 × inc`. This fallback and different Maia weights, history settings, variants and very slow devices have no comparable validation.

## Clock contract

Capture monotonic turn start before inference. After computing the move, `delay(target, elapsed, submit)` returns `max(0, target − elapsed − submit)`. It reserves no final 100 ms. If time expires first, cancel the pending move and let the authoritative game clock resolve it. Never add an increment to an expired move, force a result or send after a turn, clock or game change. A caller requiring earlier deadlines can shorten the wait, which changes the measured probabilities. Neither app’s current clock protections or policies have been changed.

## Cost and compatibility

The table is 86,297 bytes in UTF-8. Each prediction reads bounded tables and interpolates. [Python](../tempo_ports.py), [Node](../tempo_ports.mjs) and [Dart](../tempo_ports.dart) check the same [1,608 cases](vectors.json) to 0.1 microsecond tolerance. These include 1,320 comparisons against the vectorized experiment plus 288 boundary and fallback cases. [Tests](../../tests/test_tempo.py) also compare first-flag outcomes on all 25 pairings of the longest line at each control.

| Local arm64 desktop | Median per call | Timer |
|---|---:|---|
| Python 3.12.13 | 12.05 µs | Process CPU |
| Node 24.24.0 | 0.56 µs | Process CPU |
| Dart 3.13.7 | 1.21 µs | Elapsed |

Five measured runs of 30,000 calls follow one warm-up, cycling through the same cases. Other CPU work was in progress. Inputs were ready in memory. The benchmark includes the target and delay calls and excludes policy extraction, entropy computation, random draws, loading, inference and sleeping. Run the scripts on the target hardware for device-specific cost. No phone latency, battery or live network result is claimed.
