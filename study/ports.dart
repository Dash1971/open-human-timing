import 'dart:io';
import 'dart:convert';

import '../rhythm.dart';

dynamic read(String path) => jsonDecode(File(path).readAsStringSync());

void main() {
  final Map<String, dynamic> table = read('models/rhythm.json');
  final List<dynamic> cases = read('study/data/vectors.json');
  double predict(Map<String, dynamic> v) => target(
    table,
    u: v['u'].toDouble(),
    base: v['base'].toDouble(),
    inc: v['inc'].toDouble(),
    left: v['left'].toDouble(),
    ply: v['ply'],
    material: v['material'],
    legal: v['legal'],
    entropy: v['entropy']?.toDouble(),
    style: v['style'],
  );
  for (final row in cases) {
    final seconds = predict(row[0]);
    final delay = wait(seconds, row[0]['left'].toDouble(), .095067);
    if ((seconds - row[1]).abs() > 1e-8 || (delay - row[2]).abs() > 1e-8)
      throw StateError('Port mismatch: $row');
  }
  final List<dynamic> pressure = read('study/bullet/cases.json');
  for (final row in pressure) {
    final v = row[0];
    final value = bulletTrial(
      v['seconds'].toDouble(),
      base: v['base'].toDouble(),
      inc: v['inc'].toDouble(),
      left: v['left'].toDouble(),
      ply: v['ply'],
      legal: v['legal'],
    );
    if ((value - row[1]).abs() > 1e-8)
      throw StateError('Pressure mismatch: $row');
  }
  print('${pressure.length} Bullet pressure checks passed');
  final times = <double>[];
  double total = 0;
  for (var r = 0; r < 6; r++) {
    final clock = Stopwatch()..start();
    total = 0;
    for (var i = 0; i < 30000; i++) {
      final v = <String, dynamic>{
        ...cases[i % cases.length][0],
        'ply': 38,
        'left': 45,
      };
      total += wait(predict(v), 45, .095067);
    }
    clock.stop();
    if (r > 0) times.add(clock.elapsedMicroseconds / 30000);
  }
  times.sort();
  print('${cases.length} passed. Dart elapsed us ${times[2]} checksum $total');
}
