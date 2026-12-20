// Import the real frozen v4 timing policy from a local Mute checkout.
import { writeFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';

const dir = pathToFileURL(resolve(process.argv[2]) + '/');
const { loadRoster } = await import(new URL('roster.mjs', dir));
const { targetTimeForPolicy, TIMING_VERSION } = await import(new URL('policy.mjs', dir));
const { TIMING_STYLES } = await import(new URL('personality.mjs', dir));
if (TIMING_VERSION !== 'lognormal-lichess-controls-personality-v4') throw Error('Expected Mute v4');
const bots = (await loadRoster()).filter(b => b.personality.humanTiming);
const styles = Object.entries(TIMING_STYLES).map(([key, factor]) => [
  factor, bots.filter(b => b.personality.timingStyle === key).length / bots.length,
]);

let state = 330;
function random() {
  state = (Math.imul(state, 1664525) + 1013904223) >>> 0;
  return state / 4294967296;
}

// All clocks within a v4 tier share the same sampler. Preserve the style mixture.
const samples = [60, 180, 600].map(baseSeconds => {
  const times = Array.from({length: 65536}, () => {
    const p = bots[Math.floor(random() * bots.length)].personality;
    return targetTimeForPolicy({...p, timingVersion: TIMING_VERSION},
      {baseSeconds, incrementSeconds: 0}, random) / 1000;
  }).sort((a, b) => a - b);
  return Array.from({length: 1024}, (_, j) =>
    times.slice(j * 64, j * 64 + 64).reduce((a, b) => a + b) / 64);
});
writeFileSync(process.argv[3], JSON.stringify({styles, samples}) + '\n');
