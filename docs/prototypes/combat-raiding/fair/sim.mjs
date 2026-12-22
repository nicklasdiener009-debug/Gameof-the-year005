// node sim.mjs [fights per number]   -> prints the table and writes results.json
import { readFileSync, writeFileSync } from 'node:fs';
import { step, start, fighter, ticks, waits } from './rules.mjs';
import { bot, rng } from './bots.mjs';
export const load = () => JSON.parse(readFileSync(new URL('./fair.data.json', import.meta.url)));
/** p: {skill, style, weapon, tier, rtt, fake} */
export function fight(D, ps, seed, watch) {
  const f = ps.map(p => fighter(D, p.weapon ?? 'sword', p.tier)); const s = start(D, f[0], f[1]);
  const r = [rng(seed * 2 + 1), rng(seed * 2 + 7919)]; const b = ps.map((p, i) => bot(D, p.skill ?? 0.5, p.style ?? 'normal', r[i]));
  const behind = ticks(D.net.behind_ms), seen = ps.map(p => ticks(p.rtt ?? 30) + behind);
  // Time is counted when an action reaches the server. The own body is shown ahead, so only the enemy is seen late:
  // by the way there and back plus the picture's lag. That is also what the server measures. A faker answers late on purpose.
  const measured = ps.map((p, i) => seen[i] + (p.fake ? ticks(p.fake) : 0));
  const w = waits(D, measured);
  const hist = [[], []]; const st = { first: -1, half: -1, hits: [0, 0], blocks: 0, parries: 0, clashes: 0, trades: 0, oneShot: 0, hash: 0 };
  const limit = D.limit_s * 60;
  while (!s.over && s.t < limit) {
    for (let i = 0; i < 2; i++) { const x = s.f[i]; hist[i].push({ mode: x.mode, since: x.since, dir: x.dir, guard: x.guard, gdir: x.gdir, contact: x.contact, life: x.life }); }
    const inp = [null, null];
    for (let i = 0; i < 2; i++) { const h = hist[1 - i], foe = { ...h[Math.max(0, h.length - 1 - seen[i])] }; foe.contactIn = foe.contact - (s.t - seen[i]) + (D.net.wait ? w[i] - Math.min(seen[i], ticks(D.net.wait_cap_ms)) : 0); // a faker knows the guard is judged later
      inp[i] = b[i](s.t, s.f[i], foe); }
    step(D, s, inp, measured); watch?.(s, inp);
    for (const e of s.ev) { if (e.e === 'hit') { st.hits[e.by]++; if (st.first < 0) st.first = e.by; if (st.half < 0 && s.f[1 - e.by].life <= D.life * 50) st.half = 1 - e.by; if (e.before === D.life * 100 && e.dmg >= e.before) st.oneShot++; } else if (e.e === 'block') st.blocks++; else if (e.e === 'parry') st.parries++; else if (e.e === 'trade') st.trades++; else st.clashes++;
      st.hash = Math.imul(st.hash ^ s.t * 31 + (e.dmg ?? 7), 16777619) >>> 0; }
  }
  return { ...st, winner: s.winner, t: s.t, life: s.f.map(x => x.life) };
}
export function many(D, a, b, n, seed = 1) {
  let win = 0, first = 0, firstN = 0, half = 0, halfN = 0, hits = 0, blocks = 0, parries = 0, clashes = 0, trades = 0, out = 0, one = 0; const T = [];
  for (let i = 0; i < n; i++) { const sw = i & 1, r = fight(D, sw ? [b, a] : [a, b], seed * 100003 + i); const me = sw ? 1 : 0;
    if (r.winner < 0) { out++; win += r.life[me] > r.life[1 - me] ? 1 : r.life[me] === r.life[1 - me] ? 0.5 : 0; } else { win += r.winner === me; if (r.first >= 0) { firstN++; first += r.first === r.winner; } if (r.half >= 0) { halfN++; half += r.half === r.winner; } hits += r.hits[r.winner]; }
    blocks += r.blocks; parries += r.parries; clashes += r.clashes; trades += r.trades; one += r.oneShot; T.push(r.t / 60); }
  T.sort((x, y) => x - y); const p = win / n, d = n - out || 1;
  return { win: +(p * 100).toFixed(1), ci: +(196 * Math.sqrt(p * (1 - p) / n)).toFixed(1), median_s: +T[n >> 1].toFixed(1), p90_s: +T[Math.floor(n * .9)].toFixed(1), hits_to_kill: +(hits / d).toFixed(1), first_wins: Math.round(first / (firstN || 1) * 100), half_comeback: Math.round(half / (halfN || 1) * 100), blocks: +(blocks / n).toFixed(1), parries: +(parries / n).toFixed(1), clashes: +(clashes / n).toFixed(1), trades: +(trades / n).toFixed(1), limit_pct: +(out / n * 100).toFixed(1), one_shot: one, n };
}
export const TRICKS = ['guard', 'never', 'feint', 'nofeint', 'oneside', 'thrust', 'tap', 'parry', 'counter', 'clock', 'early'];
if (import.meta.url === `file://${process.argv[1]}`) {
  const D = load(), n = +(process.argv[2] ?? 2000), res = {}; let seed = 1;
  for (const x of (process.env.SET ?? '').split(',').filter(Boolean)) { const [k, v] = x.split('='); const ks = k.split('.'); let o = D; for (const q of ks.slice(0, -1)) o = o[q]; o[ks.at(-1)] = JSON.parse(v); }
  const run = (name, a, b = {}, d = D) => { if (process.env.ONLY && !name.match(process.env.ONLY)) return; const r = many(d, a, b, n, seed++); res[name] = r; console.log(`${name.padEnd(34)} ${String(r.win).padStart(5)}% ±${r.ci}  ${r.median_s}s/${r.p90_s}  kill ${r.hits_to_kill} first ${r.first_wins} half ${r.half_comeback}  bl ${r.blocks} pa ${r.parries} cl ${r.clashes} tr ${r.trades}  limit ${r.limit_pct}% one ${r.one_shot}`); };
  run('equal', {}); for (const g of [.1, .2, .3, .4, .6, .8]) run(`skill gap ${g}`, { skill: .5 + g / 2 }, { skill: .5 - g / 2 });
  for (const t of TRICKS) run(`trick ${t}`, { style: t }); run('two only guard', { style: 'guard' }, { style: 'guard' }); run('two wait for parries', { style: 'parry' }, { style: 'parry' });
  for (const x of [80, 100, 150, 200, 250]) run(`delay ${x}`, { rtt: x }); for (const x of [100, 200]) run(`delay ${x} without the wait`, { rtt: x }, {}, { ...D, net: { ...D.net, wait: false, clash_unseen: false } }); run('delay both 150', { rtt: 150 }, { rtt: 150 }); for (const x of [100, 200]) run(`delay faked ${x}`, { fake: x });
  const T = Object.keys(D.tiers); for (let i = 1; i < 5; i++) run(`colour ${T[i]} v ${T[i - 1]}`, { tier: T[i] }, { tier: T[i - 1] }); run('colour royal v worn', { tier: 'royal' }, { tier: 'worn' }); run('worn, 0.3 better, v royal', { skill: .65 }, { skill: .35, tier: 'royal' });
  run('weapon axe v sword', { weapon: 'axe' }); run('weapon fists v sword', { weapon: 'fists' }); run('weapon fists v axe', { weapon: 'fists' }, { weapon: 'axe' }); run('weapon axe v axe', { weapon: 'axe' }, { weapon: 'axe' });
  if (process.env.OUT) writeFileSync(process.env.OUT, JSON.stringify(res, null, 1));
}
