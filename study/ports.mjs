import fs from 'node:fs';
import assert from 'node:assert/strict';
import {target, wait, bulletTrial} from '../rhythm.mjs';

const read = file => JSON.parse(fs.readFileSync(file, 'utf8'));
const table = read('models/rhythm.json');
const tests = read('study/data/vectors.json');
for (const [input, seconds, delay] of tests) {
  const actual = target(table, input);
  assert.ok(Math.abs(actual - seconds) < 1e-8);
  assert.ok(Math.abs(wait(actual, input.left, .095067) - delay) < 1e-8);
}
const pressure = read('study/bullet/cases.json');
for (const [input, expected] of pressure)
  assert.ok(Math.abs(bulletTrial(input.seconds, input) - expected) < 1e-8);
console.log(pressure.length, 'Bullet pressure checks passed');
const timings = [];
let total;
for (let r = 0; r < 6; ++r) {
  const start = process.cpuUsage();
  total = 0;
  for (let i = 0; i < 30000; ++i) {
    const input = {...tests[i % tests.length][0], ply:38, left:45};
    total += wait(target(table, input), 45, .095067);
  }
  const cpu = process.cpuUsage(start);
  if (r) timings.push((cpu.user + cpu.system) / 30000);
}
console.log(tests.length, 'passed. Node CPU us', timings.sort((a,b)=>a-b)[2], 'checksum', total);
