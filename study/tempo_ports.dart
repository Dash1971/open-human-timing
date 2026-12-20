import 'dart:io';
import 'dart:convert';

import '../tempo.dart';

dynamic read(String path) => jsonDecode(File(path).readAsStringSync());

void main() {
  final model = Tempo(read("models/tempo.json"));
  final List<dynamic> rows = read("study/tempo/vectors.json");
  double predict(dynamic v) => model.target(
    base: v['base'].toDouble(),
    inc: v['inc'].toDouble(),
    left: v['left'].toDouble(),
    ply: v['ply'],
    material: v['material'],
    legal: v['legal'],
    style: v['style'],
    entropy: v['entropy']?.toDouble(),
    game: v['game'].toDouble(),
    block: v['block'].toDouble(),
    u: v['u'].toDouble(),
  );
  for (final row in rows) {
    final actual = predict(row[0]);
    if ((actual - row[1]).abs() > 1e-7 ||
        (delay(actual, .095067) - row[2]).abs() > 1e-7)
      throw StateError('Port mismatch $row');
  }
  final samples = <double>[];
  double sum = 0;
  for (int r = 0; r < 6; r++) {
    sum = 0;
    final watch = Stopwatch()..start();
    for (int i = 0; i < 30000; i++) {
      sum += delay(predict(rows[i % rows.length][0]), .095067);
    }
    watch.stop();
    if (r > 0) samples.add(watch.elapsedMicroseconds / 30000);
  }
  samples.sort();
  print('${rows.length} Dart elapsed microseconds ${samples[2]} $sum');
}
