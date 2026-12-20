// Open Human Timing v2. Seconds throughout. Pass jsonDecode(asset) to target.
import 'dart:math' as math;

const styles = ['very-fast', 'fast', 'normal', 'slow', 'very-slow'];

double _inverse(double u, List<dynamic> cdf, List<dynamic> edges) {
  var i = 0;
  while ((cdf[i] as num) <= u) {
    i++;
  }
  final num lo = i == 0 ? 0 : cdf[i - 1];
  final num x = edges[i], y = edges[i + 1], hi = cdf[i];
  return (x + (y - x) * (u - lo) / (hi - lo)).toDouble();
}

double target(
  Map<String, dynamic> table, {
  required double u,
  required double base,
  required double inc,
  required double left,
  required int ply,
  required int material,
  required int legal,
  double? entropy,
  String style = 'normal',
}) {
  if (table['version'] != 2 ||
      ![u, base, inc, left].every((x) => x.isFinite) ||
      base <= 0 ||
      inc < 0 ||
      left < 0 ||
      u < 0 ||
      u >= 1 ||
      material < 0 ||
      ply < 0 ||
      legal < 1 ||
      !styles.contains(style) ||
      (entropy != null && (!entropy.isFinite || entropy < 0))) {
    throw ArgumentError('Invalid timing input');
  }
  if (ply < 2 || left == 0) return 0;
  final duration = base + 40 * inc;
  double best = double.infinity;
  late List<dynamic> ref;
  for (final List<dynamic> c in table['controls']) {
    final distance =
        math.log(duration / (c[0] + 40 * c[1])).abs() +
        ((inc == 0) != (c[1] == 0) ? .35 : 0);
    if (distance < best) {
      ref = c;
      best = distance;
    }
  }
  final phase = ply < 20
      ? 0
      : material <= 8
      ? 2
      : 1;
  final stage = ply < 10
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
  final fraction = ply < 32
      ? (left - (ply ~/ 2 - 1) * inc) / base
      : left / duration;
  final band = left <= inc + 1
      ? 0
      : left <= inc + 5
      ? 1
      : fraction < .08
      ? 2
      : fraction < .30
      ? 3
      : fraction < .65
      ? 4
      : 5;
  final speed = (styles.indexOf(style) - 2) * .5;
  final rank =
      u + (table['style'][ply < 32 ? 0 : 1] as num) * speed * u * (1 - u);
  final q = _inverse(
    math.min(rank, 1 - 1e-12),
    table['position'][phase * 5 + h],
    table['ranks'],
  );
  return _inverse(
        math.min(q, 1 - 1e-12),
        table['clock'][ref[2]][stage * 6 + band],
        table['edges'],
      ) *
      (duration / (ref[0] + 40 * ref[1])) *
      (table['pace'][ref[3]] as num) *
      (ply >= 32 && inc == 0 ? table['lateNoIncrement'] as num : 1);
}

double wait(
  double seconds,
  double left,
  double elapsed, [
  double submit = .05,
  double reserve = .1,
]) {
  if (![
    seconds,
    left,
    elapsed,
    submit,
    reserve,
  ].every((x) => x.isFinite && x >= 0)) {
    throw ArgumentError('Invalid clock or cost');
  }
  return math.max(0.0, math.min(seconds, left - reserve) - elapsed - submit);
}

/// Optional study correction for an existing valid v2 target, before wait().
double bulletTrial(
  double seconds, {
  required double base,
  required double inc,
  required double left,
  required int ply,
  required int legal,
}) {
  if (ply < 32 || legal <= 1 || left <= 0) return seconds;
  final double limit, extra;
  if (base == 60 && inc == 0) {
    limit = 3;
    extra = .30 * seconds;
  } else if (inc == 1 && (base == 60 || base == 120)) {
    limit = base == 60 ? 6 : 8;
    extra = (base == 60 ? .60 : .30) * math.min(1.0, seconds / .4);
  } else {
    return seconds;
  }
  return seconds + ((limit - left) / 2).clamp(0.0, 1.0) * extra;
}
