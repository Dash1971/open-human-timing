// Open Human Timing · Tempo v1. All durations use seconds. No package dependencies.
import 'dart:math' as math;

const styles = ['very-fast', 'fast', 'normal', 'slow', 'very-slow'];

int _upper(List<dynamic> values, double x) {
  int lo = 0, hi = values.length;
  while (lo < hi) {
    final mid = (lo + hi) >>> 1;
    if ((values[mid] as num) <= x) {
      lo = mid + 1;
    } else {
      hi = mid;
    }
  }
  return lo;
}

double _index(List<dynamic> values, double x) {
  if (x <= values.first) return 0;
  if (x >= values.last) return (values.length - 1).toDouble();
  final i = _upper(values, x) - 1;
  final num lo = values[i], hi = values[i + 1];
  return i + (x - lo) / (hi - lo);
}

double _mix(List<dynamic> values, double x) {
  final i = math.min(x.floor(), values.length - 2);
  final num lo = values[i], hi = values[i + 1];
  return (lo + (x - i) * (hi - lo)).toDouble();
}

class Tempo {
  final Map<String, dynamic> table;
  final _controls = <(String, int, int)>[];
  Tempo(this.table) {
    if (table['version'] != 3) throw ArgumentError('Unsupported table schema');
    for (final String key in table['rules'].keys) {
      final c = key.split('+').map(int.parse).toList();
      _controls.add((key, c[0] + 40 * c[1], c[1]));
    }
  }

  // Draw game once per side, block every five timed moves, u every decision.
  double target({
    required double base,
    required double inc,
    required double left,
    required int ply,
    required int material,
    required int legal,
    double? entropy,
    String style = 'normal',
    required double game,
    required double block,
    required double u,
  }) {
    final speed = styles.indexOf(style);
    if (![base, inc, left, u, game, block].every((x) => x.isFinite && x >= 0) ||
        speed < 0 ||
        base <= 0 ||
        u >= 1 ||
        game >= 1 ||
        block >= 1 ||
        ply < 0 ||
        material < 0 ||
        legal < 1 ||
        (entropy != null && (!entropy.isFinite || entropy < 0)))
      throw ArgumentError('Invalid turn');
    if (ply < 2 || left == 0) return 0;
    final duration = base + 40 * inc, unit = duration / 40;
    double best = double.infinity;
    late String key;
    for (final c in _controls) {
      final distance =
          math.log(duration / c.$2).abs() +
          ((inc == 0) != (c.$3 == 0) ? 0.35 : 0);
      if (distance < best) {
        key = c.$1;
        best = distance;
      }
    }
    final List<dynamic> v = table['rules'][key], probs = table['probs'];
    final phase = ply < 20
        ? 0
        : material <= 8
        ? 2
        : 1;
    final stage = phase == 2
        ? 5
        : ply < 10
        ? 0
        : ply < 20
        ? 1
        : ply < 32
        ? 2
        : ply < 50
        ? 3
        : 4;
    final h = legal == 1
        ? 0
        : entropy == null
        ? 4
        : entropy < .9
        ? 1
        : entropy < 2.1
        ? 2
        : 3;
    final num a = v[phase == 0 ? 0 : 1], d = v[2 + phase];
    double normal(double x) => _index(probs, x) * .04 - 4;
    final z =
        a * normal((speed + game) / 5) +
        d * normal(block) +
        math.sqrt(1 - a * a - d * d) * normal(u);
    final p = _mix(probs, ((z + 4) * 25).clamp(0.0, 200.0).toDouble());
    final List<dynamic> curve = table['position'][phase * 5 + h];
    final i = _upper(curve, p);
    final num lo = i == 0 ? 0 : curve[i - 1], hi = curve[i];
    final rank = (i + (p - lo) / (hi - lo)) / 32;
    final k = left < 2 * unit
        ? 0
        : left < 5 * unit
        ? 1
        : left < 13 * unit
        ? 2
        : 3;
    final scale =
        unit *
        math.pow(
          math.min(1.0, (left + 3.5 * inc + .25 * unit) / (12 * unit)),
          .55,
        );
    final fade = legal == 1 ? 0.0 : ((4 - left / unit) / 2).clamp(0.0, 1.0);
    return _mix(
          table['times'][key][4 * stage + k],
          _index(table['quantiles'], rank),
        ) *
        scale *
        (v[5] as num) *
        (ply >= 32 ? v[7] as num : 1) *
        (1 + ((v[6] as num) - 1) * fade);
  }
}

// Allow real clock expiry. Cancel on a turn change or flag.
double delay(double target, double elapsed, [double submit = .05]) {
  if (![target, elapsed, submit].every((x) => x.isFinite && x >= 0))
    throw ArgumentError('Invalid duration');
  return math.max(0.0, target - elapsed - submit);
}
