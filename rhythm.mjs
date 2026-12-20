// Open Human Timing v2. No IO, chess engine or package dependency.
const styles = ['very-fast', 'fast', 'normal', 'slow', 'very-slow'];

function inverse(u, cdf, edges) {
  let i = 0;
  while (cdf[i] <= u) i++;
  const lo = i ? cdf[i - 1] : 0;
  return edges[i] + (edges[i + 1] - edges[i]) * (u - lo) / (cdf[i] - lo);
}

/** Total seconds to receipt. Load models/rhythm.json once. */
export function target(t, {u, base, inc, left, ply, material, legal, entropy = null, style = 'normal'}) {
  if (t.version !== 2 || ![base, inc, left, u, material].every(Number.isFinite) ||
      base <= 0 || inc < 0 || left < 0 || u < 0 || u >= 1 || material < 0 ||
      !Number.isInteger(ply) || ply < 0 || !Number.isInteger(legal) || legal < 1 ||
      !styles.includes(style) || (entropy !== null && (!Number.isFinite(entropy) || entropy < 0)))
    throw new RangeError('Invalid timing input');
  if (ply < 2 || left === 0) return 0;
  const duration = base + 40 * inc;
  let best = Infinity, ref;
  for (const c of t.controls) {
    const distance = Math.abs(Math.log(duration / (c[0] + 40*c[1]))) + ((inc === 0) !== (c[1] === 0) ? .35 : 0);
    if (distance < best) {
      ref = c;
      best = distance;
    }
  }
  const phase = ply < 20 ? 0 : material <= 8 ? 2 : 1;
  const stage = ply < 10 ? 0 : ply < 20 ? 1 : ply < 32 ? 2 : ply < 50 ? 3 : 4;
  const h = legal === 1 ? 0 : entropy === null ? 4 : entropy < .9 ? 1 : entropy < 2.1 ? 2 : 3;
  const fraction = ply < 32 ? (left - (Math.floor(ply/2) - 1) * inc) / base : left / duration;
  const band = left <= inc + 1 ? 0 : left <= inc + 5 ? 1 : fraction < .08 ? 2 : fraction < .3 ? 3 : fraction < .65 ? 4 : 5;
  const speed = (styles.indexOf(style) - 2) * .5;
  const rank = u + t.style[ply < 32 ? 0 : 1] * speed * u * (1-u);
  const q = inverse(Math.min(rank, 1-1e-12), t.position[phase*5 + h], t.ranks);
  return inverse(Math.min(q, 1-1e-12), t.clock[ref[2]][stage*6 + band], t.edges) *
    (duration / (ref[0] + 40*ref[1])) * t.pace[ref[3]] * (ply >= 32 && inc === 0 ? t.lateNoIncrement : 1);
}

/** Additional wait in seconds. Keep the host's stricter deadline. */
export function wait(seconds, left, elapsed, submit = .05, reserve = .1) {
  if (![seconds, left, elapsed, submit, reserve].every(x => Number.isFinite(x) && x >= 0))
    throw new RangeError('Invalid clock or cost');
  return Math.max(0, Math.min(seconds, left-reserve) - elapsed - submit);
}

/** Optional study correction for an existing valid v2 target, before wait(). */
export function bulletTrial(seconds, {base, inc, left, ply, legal}) {
  if (ply < 32 || legal <= 1 || left <= 0) return seconds;
  let limit, extra;
  if (base === 60 && inc === 0) {
    limit = 3;
    extra = .30 * seconds;
  } else if (inc === 1 && (base === 60 || base === 120)) {
    limit = base === 60 ? 6 : 8;
    extra = (base === 60 ? .60 : .30) * Math.min(1, seconds / .4);
  } else return seconds;
  return seconds + Math.min(1, Math.max(0, (limit - left) / 2)) * extra;
}
