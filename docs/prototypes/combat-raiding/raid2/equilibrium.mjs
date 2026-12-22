// Best split between raiders and home guards, found by regret matching. node equilibrium.mjs [size] [level]
import fs from 'node:fs'; import { rng, raidHour, payoff } from './engine.mjs';
export const DATA = JSON.parse(fs.readFileSync(new URL('./raid2.data.json', import.meta.url)));
export const LEVELS = {
  none: [], middle: ['tripwire', 'geese'], bell: ['tripwire', 'geese', 'bell'], mirror: ['tripwire', 'geese', 'bell', 'mirror'],
  veryLate: ['bell', 'mirror', 'dogs'], // the best three; a site may hold three
  all: ['tripwire', 'geese', 'bell', 'mirror', 'portcullis', 'dogs', 'homing_stone', 'clockwork_guard', 'false_heart'] };
// the tools a team of raiders of that time would bring, one each
export const KIT = { none: [], middle: ['wire_cutters', 'soft_boots'], bell: ['bell_felt', 'soft_boots', 'wire_cutters'], mirror: ['smoke_pot', 'bell_felt', 'soft_boots', 'wire_cutters'], veryLate: ['bell_felt', 'smoke_pot', 'marrow_bone', 'soft_boots'], all: ['smoke_pot', 'bell_felt', 'touchstone', 'iron_wedge'] };
export const wallFor = (level, D) => { const late = !['none', 'middle'].includes(level), t = D.walls.types[late ? 'bastion_wall' : 'bound_wall']; return t.health * 100 / D.walls.ramStagePct[t.stage - 1]; };
export const strategies = (n) => { const s = []; for (let a = 0; a <= n; a++) for (let o = 0; o + a <= n; o++) for (const b of a + o ? [0, 1] : [0]) s.push([a, o, b]); return s; };
export const makeTeam = (n, s, o = {}) => ({ skills: Array(n).fill(o.skill ?? 50), site: s[0], outer: s[1], back: s[2], tools: new Set(o.tools ?? []), raiderTools: new Set(o.raider ?? []), wallHealth: o.wall ?? 1800, fed: o.fed ?? true, pullPct: o.pullPct ?? 100, hubBell: o.hubBell });
const pick = (q, r) => { let x = r(); for (let i = 0; i < q.length; i++) if ((x -= q[i]) < 0) return i; return q.length - 1; };
export function solve(n, o, D, { iters = +(process.env.IT ?? 40), per = 40, final = 1000, seed = 1 } = {}) {
  o = { wall: D.walls.types.bound_wall.health, ...o };
  const S = strategies(n), K = S.length, rnd = rng(seed), regret = new Array(K).fill(0), avg = new Array(K).fill(0);
  let q = new Array(K).fill(1 / K);
  const evalS = (k, N, q) => { let u = 0; for (let i = 0; i < N; i++) { const t = [S[k], S[pick(q, rnd)], S[pick(q, rnd)]].map((s) => makeTeam(n, s, o)); u += payoff(raidHour(t, D, rnd)[0], t[0], D); } return u / N; };
  for (let it = 1; it <= iters; it++) {
    const u = S.map((_, k) => evalS(k, per, q)), m = u.reduce((a, x, k) => a + x * q[k], 0);
    for (let k = 0; k < K; k++) { regret[k] = Math.max(0, regret[k] + u[k] - m); avg[k] += q[k] * it; }
    const s = regret.reduce((a, b) => a + b, 0); q = s > 0 ? regret.map((x) => x / s) : q;
  }
  const z = avg.reduce((a, b) => a + b, 0), mix = avg.map((x) => x / z);
  const u = S.map((_, k) => evalS(k, final, mix)), val = u.reduce((a, x, k) => a + x * mix[k], 0);
  // what the mix looks like from outside
  const g = {}, N = 4000; for (let i = 0; i < N; i++) { const t = [0, 1, 2].map(() => makeTeam(n, S[pick(mix, rnd)], o)); for (const r of raidHour(t, D, rnd)) for (const k in r) g[k] = (g[k] ?? 0) + r[k] / N / 3; }
  const by = (f) => Array.from({ length: n + 1 }, (_, a) => ({ share: mix.reduce((x, m, k) => x + (f(S[k]) === a ? m : 0), 0), best: Math.max(...u.filter((_, k) => f(S[k]) === a)) }));
  const out = mix.reduce((x, m, k) => x + m * (S[k][0] + S[k][1]), 0);
  return { n, value: val, exploit: Math.max(...u) - val, away: by((s) => s[0] + s[1]), turnBack: mix.reduce((x, m, k) => x + m * S[k][2] * (S[k][0] + S[k][1]), 0) / Math.max(1e-9, out), outerShare: mix.reduce((x, m, k) => x + m * S[k][1], 0) / Math.max(1e-9, out),
    siteRaids: g.siteRaid, success: g.part / Math.max(1e-9, g.siteRaid), deaths: g.deaths, partLost: g.partLost, mix: S.map((s, k) => [...s, +mix[k].toFixed(3)]) };
}
// PATCH='{"rules.raid.respawnSeconds":300}' changes numbers for one run
export const patch = (D, p = JSON.parse(process.env.PATCH ?? '{}')) => { D = structuredClone(D); for (const k in p) { const a = k.split('.'), l = a.pop(); a.reduce((o, x) => o[x], D)[l] = p[k]; } return D; };
if (process.argv[1]?.endsWith('equilibrium.mjs')) {
  const [,, n, lv, raider] = process.argv;
  const PD = patch(DATA), r = solve(+n, { tools: LEVELS[lv], raider: raider === 'no' ? [] : raider ? raider.split(',') : KIT[lv].slice(0, +n), wall: wallFor(lv, PD) }, PD);
  if (process.env.OUT) fs.appendFileSync(process.env.OUT, JSON.stringify({ level: lv, counter: raider !== 'no', ...r }) + '\n');
  console.log(`${lv.padEnd(9)}${raider === 'no' ? 'no counter ' : ''}n=${n} away`, r.away.map((x, a) => `${a}:${(100 * x.share).toFixed(0)}%(${x.best.toFixed(2)})`).join(' '), `outer ${(100 * r.outerShare).toFixed(0)}% back ${(100 * r.turnBack).toFixed(0)}% siteRaids ${(100 * r.siteRaids).toFixed(0)}% success ${(100 * r.success).toFixed(0)}% value ${r.value.toFixed(2)} expl ${r.exploit.toFixed(3)} top`, r.mix.filter((m) => m[3] > 0.08).map((m) => m.slice(0, 3).join('/') + '=' + m[3]).join(' '));
}
