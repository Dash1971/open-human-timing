// Append the pinned human_timing.dart body, as described in tempo/METHODS.md.
import 'dart:math';
import 'dart:convert';

void main() {
  final rng = Random(330);
  final tiers = [
    for (final base in [60, 180, 600])
      List<double>.generate(65536, (_) =>
          sampleHumanMoveTime(rng, baseSeconds: base, incrementSeconds: 0)
              .inMilliseconds / 1000)
        ..sort(),
  ];
  print(jsonEncode([
    for (final t in tiers)
      [for (int i = 0; i < t.length; i += 64)
          t.sublist(i, i + 64).reduce((a,b) => a + b) / 64],
  ]));
}
