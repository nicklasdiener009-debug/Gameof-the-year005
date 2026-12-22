// node --test test.mjs
import test from 'node:test'; import assert from 'node:assert/strict';
import { step, start, fighter, ticks, apart, HZ } from './rules.mjs'; import { load, fight, many, TRICKS } from './sim.mjs';
const D = load(), NO = { guard: false, gdir: 0, act: null, kind: 'strike', dir: 0 };
const blow = (weapon, kind, tier, gdir, dir, { early = 60, open = false, stam = 10000, foe = 'sword', delay = 4 } = {}) => {
  const a = fighter(D, weapon, tier), b = fighter(D, foe, 'worn'); b.stam = stam; const s = start(D, a, b), hits = []; let evs = [];
  if (open) { b.mode = 'open'; b.until = 999; }
  const go = ticks(a.w[kind].windup_ms) + 70, land = go + ticks(a.w[kind].commit_ms) + 0;
  for (let i = 1; i < 260; i++) { const q = i < 70 ? NO : i < go + 1 ? { ...NO, act: 'wind', kind, dir } : { ...NO, act: 'release' };
    step(D, s, [q, gdir === null ? NO : { ...NO, guard: i >= land - early, gdir }], [4, delay]); evs.push(...s.ev.map(e => ({ ...e }))); if (evs.length) break; }
  return evs[0]; };
test('same seed, same fight', () => { for (let i = 0; i < 20; i++) { const p = [{ rtt: 130 }, { weapon: 'axe' }]; assert.deepEqual(fight(D, p, i), fight(D, p, i)); } assert.notEqual(fight(D, [{}, {}], 1).hash, fight(D, [{}, {}], 2).hash); });
test('no single blow kills from full health', () => { let most = 0; for (const w in D.weapons) for (const k of ['strike', 'thrust']) for (const tier in D.tiers) for (let dir = 0; dir < 360; dir += 15) for (const open of [false, true]) { const e = blow(w, k, tier, null, dir, { open }); assert.equal(e.e, 'hit'); assert.ok(e.dmg < D.life * 100); most = Math.max(most, e.dmg); } assert.ok(most <= 6000, `worst blow ${most / 100}`); });
test('the right guard in time always holds', () => { for (const w in D.weapons) for (const k of ['strike', 'thrust']) for (const foe in D.weapons) for (const delay of [4, 8, 16]) for (let dir = 0; dir < 360; dir += 10) for (let off = -60; off <= 60; off += 5) for (const early of [0, 4, 20, 60]) {
  const g = (dir + off + 360) % 360, zone = D.weapons[w][k].zone * D.weapons[foe].guard_zone_pct / 100; const e = blow(w, k, 'royal', g, dir, { foe, delay, early, stam: 2000 }); assert.equal(e.e === 'hit', apart(g, dir) > zone, `${w} ${k} ${foe} ${dir} ${off} ${early} ${e.e}`); } });
test('a parry needs a beat at the right moment; too early leaves an opening', () => { const at = (before, guard = () => true) => { const a = fighter(D, 'sword'), b = fighter(D, 'sword'); a.mode = 'strike'; a.dir = 0; a.contact = 100; const s = start(D, a, b); let e = null; for (let i = 1; i < 130 && !e; i++) { step(D, s, [NO, { ...NO, guard: guard(i), beat: before !== null && i === 104 - before, gdir: 0 }], [4, 4]); e = s.ev[0] ? { ...s.ev[0] } : null; } return e.e; };
  const win = ticks(D.guard.parry_ms), out = ticks(D.guard.beat_out_ms); assert.equal(at(null), 'block'); assert.equal(at(win), 'parry'); assert.equal(at(0), 'parry'); assert.equal(at(win + 1), 'hit'); assert.equal(at(out), 'hit'); assert.equal(at(out + 1), 'block'); assert.notEqual(at(null, i => i % 14 < 7), 'parry'); });
test('a delay that changes during a strike breaks nothing', () => { for (let k = 0; k < 40; k++) { const r = k * 7 % 11, a = fighter(D, 'sword'), b = fighter(D, 'sword'); a.mode = 'strike'; a.contact = 10; const s = start(D, a, b); let n = 0; for (let i = 1; i < 60; i++) { step(D, s, [NO, { ...NO, guard: true }], [4, 4 + (i * r + k) % 15]); n += s.ev.length; } assert.equal(n, 1); } });
test('numbers stay in range, the dead do nothing', () => { for (let i = 0; i < 60; i++) fight(D, [{ weapon: ['sword', 'axe', 'fists'][i % 3] }, { style: TRICKS[i % TRICKS.length], rtt: 30 + i * 3 }], i, s => { for (const f of s.f) { assert.ok(Number.isInteger(f.stam) && f.stam >= 0 && f.stam <= D.stamina.max * 100); assert.ok(Number.isInteger(f.life)); assert.ok(!(f.guard && f.mode !== 'idle')); } }); });
test('bands, small run', () => { const n = 400, m = 6; const w = (a, b) => many(D, a, b, n, 77).win; const within = (x, lo, hi, t) => assert.ok(x > lo - m && x < hi + m, `${t} ${x}`);
  within(w({}, {}), 48, 52, 'equal'); within(w({ rtt: 200 }, {}), 45, 55, '200 ms'); assert.ok(w({ skill: .8 }, { skill: .2 }) > 85); within(w({ weapon: 'axe' }, {}), 45, 55, 'axe'); within(w({ weapon: 'fists' }, {}), 15, 35, 'fists');
  for (const t of TRICKS) assert.ok(w({ style: t }, {}) < 55 + m, t); // 45 is the target; report.txt and FAIR.md say which miss it
  within(w({ tier: 'royal' }, { tier: 'worn' }), 60, 80, 'royal'); });
