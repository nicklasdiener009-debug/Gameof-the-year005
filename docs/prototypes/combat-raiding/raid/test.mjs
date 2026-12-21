// node --test test.mjs
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { newWorld, step, applyEvent, rulesFor, audit, openRaids, whyNotRaid } from './rules.mjs';
import { simulate, measure, checkBands, rngFrom, data } from './sim.mjs';

const R = rulesFor(data), DAY = 86400, L = R.limits, S = R.schedule;
function world({ size = 3, rules = R, teams = ['a', 'b', 'c'], worlds = {} } = {}) {
  const w = { s: newWorld(), id: 0, now: 0, R: rules };
  w.send = (type, d = {}, dt = 0) => { w.now += dt; const x = step(w.s, { id: ++w.id, now: w.now, type, ...d }, w.R); w.s = x.state; audit(w.s); return x; };
  w.ok = (...x) => { const r = w.send(...x); assert.equal(r.ok, true, r.why); return r; };
  w.no = (why, ...x) => { const r = w.send(...x); assert.equal(r.ok, false, 'should be refused: ' + why); assert.equal(r.why, why); };
  for (const t of teams) { w.ok('registerTeam', { team: t, world: worlds[t] }); for (let i = 0; i < size; i++) { w.ok('join', { team: t, player: t + i }); w.ok('presence', { player: t + i, online: true }); } w.ok('report', { team: t, strength: 10, stage: 3, activity: Array(168).fill(size * 100) }); w.ok('openSite', { team: t, distance: 500 }); w.ok('openSite', { team: t, distance: 500 }); w.ok('deliver', { team: t, seals: 20 }); }
  w.now = 20 * DAY;
  w.raid = () => w.s.raids[1000] ?? Object.values(w.s.raids).at(-1);
  w.start = (a = 'a', d = 'b', o = {}) => { w.ok('declare', { team: a, target: d, site: 0, ...o }); const r = w.raid(); w.ok('chooseSlot', { raid: r.id, team: d, slot: 0 }); w.now = w.raid().startAt; for (let i = 0; i < size; i++) { w.ok('muster', { raid: r.id, player: a + i }); w.ok('muster', { raid: r.id, player: d + i }); } w.ok('tick', {}, S.musterSeconds); return r.id; };
  return w;
}
const cores = (w, t) => w.s.teams[t].sites.filter((x) => x.core).length;

test('a successful raid moves exactly one core', () => {
  const w = world(), id = w.start(), core = w.raid().core; w.ok('pickup', { raid: id, player: 'a0' }, 60);
  w.no('too fast', 'reachExit', { raid: id, player: 'a0' }, 10);
  w.ok('reachExit', { raid: id, player: 'a0' }, 200);
  assert.equal(cores(w, 'b'), 1); assert.deepEqual(w.s.cores[core].loc, { kind: 'vault', team: 'a' });
  assert.deepEqual(w.raid().path, ['declared', 'slotChosen', 'active', 'coreCarried', 'extracted', 'ended']);
  w.no('not the carrier', 'reachExit', { raid: id, player: 'a0' }); w.no('stolen cores cannot be traded', 'giveCore', { team: 'a', to: 'c', core });
  w.ok('salvageCore', { team: 'a', core }); w.no('core not in your vault', 'salvageCore', { team: 'a', core });
});
test('the same event sent twice counts once', () => { const w = world(); w.ok('declare', { team: 'a', target: 'b', site: 0 }); const seals = w.s.teams.a.seals; const x = step(w.s, { id: w.id, now: w.now, type: 'deliver', team: 'a', seals: 5 }, R); assert.equal(x.ok, false); assert.equal(x.state.teams.a.seals, seals); });
test('step does not change its input', () => { const w = world(), before = JSON.stringify(w.s); step(w.s, { id: w.id + 1, now: w.now, type: 'declare', team: 'a', target: 'b', site: 0 }, R); assert.equal(JSON.stringify(w.s), before); });
test('carrier dies: core drops, a friend picks it up, or it goes home after the delay', () => {
  for (const friend of [true, false]) { const w = world(), id = w.start(); w.ok('pickup', { raid: id, player: 'a0' }, 60); w.ok('raiderDown', { raid: id, player: 'a0' }, 5); assert.equal(w.raid().state, 'coreDropped'); w.no('not an active raider', 'pickup', { raid: id, player: 'a0' });
    if (friend) { w.ok('pickup', { raid: id, player: 'a1' }, 5); assert.equal(w.raid().state, 'coreCarried'); } else { w.ok('tick', {}, R.raid.dropReturnSeconds); assert.equal(w.raid().result, 'returned'); assert.equal(cores(w, 'b'), 2); } }
});
test('defender touching the dropped core sends it home', () => { const w = world(), id = w.start(); w.ok('pickup', { raid: id, player: 'a0' }, 60); w.ok('dropCore', { raid: id, player: 'a0' }); w.no('cannot return', 'touchReturn', { raid: id, player: 'a1' }); w.ok('touchReturn', { raid: id, player: 'b0' }); assert.equal(cores(w, 'b'), 2); });
test('time runs out while carrying, even if the exit is reached in the same second', () => { const w = world(), id = w.start(); w.ok('pickup', { raid: id, player: 'a0' }, 60); w.now = w.raid().endsAt; w.no('not the carrier', 'reachExit', { raid: id, player: 'a0' }); assert.equal(w.raid().result, 'returned'); assert.equal(cores(w, 'b'), 2); });
test('disconnects: carrier drops at once, others get time to return, all gone ends the raid', () => {
  const w = world(), id = w.start(); w.ok('pickup', { raid: id, player: 'a0' }, 60); w.ok('presence', { player: 'a0', online: false }); assert.equal(w.raid().state, 'coreDropped');
  w.ok('pickup', { raid: id, player: 'a1' }, 5); w.ok('presence', { player: 'a0', online: true }, 20); assert.equal(w.raid().raiders.a0.up, true);
  const v = world(), i2 = v.start(); for (const p of ['a0', 'a1', 'a2']) v.ok('presence', { player: p, online: false }); v.ok('tick', {}, R.raid.reconnectSeconds); assert.equal(v.raid().result, 'returned'); assert.ok(i2);
});
test('defender never chooses: the server picks', () => { const w = world(); w.ok('declare', { team: 'a', target: 'b', site: 0 }); w.ok('tick', {}, S.chooseWithinSeconds); assert.equal(w.raid().state, 'slotChosen'); assert.ok(w.raid().slots.includes(w.raid().startAt)); w.no('too late to choose', 'chooseSlot', { raid: w.raid().id, team: 'b', slot: 1 }); });
test('raiders stay away: seals gone, ban, no protection gained by the target', () => { const w = world(); w.ok('declare', { team: 'a', target: 'b', site: 0 }); w.now += 5 * DAY; w.ok('tick'); assert.equal(w.raid().result, 'attackerNoShow'); assert.equal(w.s.teams.a.seals, 10); assert.equal(w.s.teams.b.shieldUntil, 0); w.no('banned after no-show', 'declare', { team: 'a', target: 'c', site: 0 }); assert.equal(whyNotRaid(w.s, 'c', 'b', 0, R), null); });
test('defenders stay away: moved once, then a tribute, never a core', () => {
  const w = world(); w.ok('declare', { team: 'a', target: 'b', site: 0 }); let fx = [];
  for (let k = 0; k < 2; k++) { if (w.raid().state === 'declared') w.ok('tick', {}, S.chooseWithinSeconds); w.now = w.raid().startAt; w.ok('muster', { raid: w.raid().id, player: 'a0' }); fx = w.ok('tick', {}, S.musterSeconds).effects; }
  assert.equal(w.raid().result, 'forfeit'); assert.ok(fx.some((f) => f.type === 'tribute')); assert.equal(cores(w, 'b'), 2); assert.equal(w.s.teams.a.seals, 20);
});
test('two declarations at once: the first counts, the second costs nothing', () => { const w = world(); w.ok('declare', { team: 'a', target: 'b', site: 0 }); w.no('target already has a raid', 'declare', { team: 'c', target: 'b', site: 1 }); assert.equal(w.s.teams.c.seals, 20); w.no('already raiding', 'declare', { team: 'a', target: 'c', site: 0 }); });
test('server restart: short pause resumes, long pause cancels and pays back, no core lost', () => {
  const w = world(), id = w.start(); w.ok('pickup', { raid: id, player: 'a0' }, 60); const end = w.raid().endsAt; w.now += 200; w.ok('serverRestart', { downFrom: w.now - 180 }); assert.equal(w.raid().state, 'coreDropped'); assert.equal(w.raid().endsAt, end + 180 + R.restart.graceSeconds);
  w.ok('presence', { player: 'a1', online: true }, 30); w.ok('pickup', { raid: id, player: 'a1' }); assert.equal(w.raid().state, 'coreCarried');
  const v = world(), i2 = v.start(); v.ok('pickup', { raid: i2, player: 'a0' }, 60); v.now += 4000; v.ok('serverRestart', { downFrom: v.now - 3990 }); assert.equal(v.raid().state, 'cancelled'); assert.equal(v.s.teams.a.seals, 20); assert.equal(cores(v, 'b'), 2);
});
test('disband: before, during, both sides', () => {
  const w = world(); w.ok('declare', { team: 'a', target: 'b', site: 0 }); w.ok('disband', { team: 'b' }); assert.equal(w.raid().state, 'cancelled'); assert.equal(w.s.teams.a.seals, 20);
  const v = world(), id = v.start(); v.ok('disband', { team: 'b' }); assert.equal(v.s.teams.b.disbanded, false); v.ok('pickup', { raid: id, player: 'a0' }, 60); v.ok('reachExit', { raid: id, player: 'a0' }, 200); assert.equal(v.s.teams.b.disbanded, true); assert.equal(v.s.teams.a.sites.length, 2);
  const u = world(); u.ok('declare', { team: 'a', target: 'b', site: 0 }); u.ok('disband', { team: 'a' }); assert.equal(u.raid().state, 'cancelled'); assert.equal(u.s.books.sealsBurned, 20);
});
test('roster: new members cannot fight, kicked members still can, both sides equal', () => {
  const w = world(); w.ok('leave', { player: 'c0' }); w.ok('join', { team: 'a', player: 'c0' }); w.ok('declare', { team: 'a', target: 'b', site: 0 }); const id = w.raid().id; w.ok('leave', { player: 'b0' }); w.ok('chooseSlot', { raid: id, team: 'b', slot: 0 }); w.now = w.raid().startAt;
  w.no('not on the roster', 'muster', { raid: id, player: 'c0' }); for (const p of ['a0', 'a1', 'a2', 'b0', 'b1']) w.ok('muster', { raid: id, player: p }); w.ok('tick', {}, S.musterSeconds);
  assert.equal(Object.keys(w.raid().raiders).length, 2); assert.equal(Object.keys(w.raid().defenders).length, 2);
});
test('protection, gap, pair limit, and protection ends when you raid', () => {
  const w = world(), id = w.start(); w.ok('pickup', { raid: id, player: 'a0' }, 60); w.ok('reachExit', { raid: id, player: 'a0' }, 200); const t = w.now;
  w.ok('buildCore', { team: 'b', site: 0 }); w.no('target protected', 'declare', { team: 'c', target: 'b', site: 1 }); w.now = t + L.shieldAfterLossSeconds; assert.equal(whyNotRaid({ ...w.s, now: w.now }, 'c', 'b', 1, R), null); w.no('you raided them recently', 'declare', { team: 'a', target: 'b', site: 1 });
  const v = world(), i2 = v.start(); v.ok('tick', {}, S.raidSeconds + 1); assert.ok(i2 && v.s.teams.b.shieldUntil > v.now); v.ok('declare', { team: 'b', target: 'c', site: 0 }); assert.ok(v.s.teams.b.shieldUntil <= v.now);
});
test('revenge: free, once, expires, gives no revenge back', () => {
  const w = world(), id = w.start(); w.ok('tick', {}, S.raidSeconds); const seals = w.s.teams.b.seals; w.start('b', 'a', { revenge: true }); assert.equal(w.s.teams.b.seals, seals); w.ok('tick', {}, S.raidSeconds); w.now += 3 * DAY; w.no('no revenge right', 'declare', { team: 'b', target: 'a', site: 0, revenge: true }); w.no('no revenge right', 'declare', { team: 'a', target: 'b', site: 0, revenge: true });
  const v = world(); v.start(); v.ok('tick', {}, S.raidSeconds); v.now += R.revenge.expiresSeconds; v.no('no revenge right', 'declare', { team: 'b', target: 'a', site: 0, revenge: true }); assert.ok(id);
});
test('strength uses the best level ever reached, so shrinking does not help', () => { const w = world(); w.ok('report', { team: 'b', strength: 1 }); w.ok('declare', { team: 'a', target: 'b', site: 0 }); const v = world(); v.ok('report', { team: 'a', strength: 30 }); v.no('target far behind', 'declare', { team: 'a', target: 'b', site: 0 }); });
test('new teams can neither raid nor be raided; last working site is safe', () => { const w = world(); w.ok('registerTeam', { team: 'n' }); w.ok('report', { team: 'n', stage: 3 }); w.ok('openSite', { team: 'n', distance: 500 }); w.no('target is new', 'declare', { team: 'a', target: 'n', site: 0 }); w.no('raider is new', 'declare', { team: 'n', target: 'a', site: 0 }); w.now += 15 * DAY; w.no('target has too few working sites', 'declare', { team: 'a', target: 'n', site: 0 }); });
test('rest stops raids both ways, not while a raid is open', () => { const w = world(); w.ok('rest', { team: 'b', on: true }); w.no('resting', 'declare', { team: 'a', target: 'b', site: 0 }); w.no('rest not over', 'rest', { team: 'b', on: false }); w.ok('rest', { team: 'b', on: false }, R.rest.minSeconds); w.no('rested recently', 'rest', { team: 'b', on: true }); w.ok('declare', { team: 'a', target: 'b', site: 0 }); w.now += 1; w.no('raid open', 'rest', { team: 'a', on: true }); });
test('portal: other world, same late stage, dearer, cools down', () => {
  const w = world({ worlds: { b: 'w2', c: 'w2' } }); w.no('wrong world', 'declare', { team: 'a', target: 'b', site: 0 }); w.no('portal stage', 'declare', { team: 'a', target: 'b', site: 0, kind: 'portal' }); for (const t of ['a', 'b', 'c']) w.ok('report', { team: t, stage: 5 }); w.no('not enough seals', 'declare', { team: 'a', target: 'b', site: 0, kind: 'portal' });
  w.ok('deliver', { team: 'a', seals: 10 }); const id = w.start('a', 'b', { kind: 'portal' }); w.ok('pickup', { raid: id, player: 'a0' }, 60); w.ok('reachExit', { raid: id, player: 'a0' }, 200); assert.equal(cores(w, 'b'), 1); w.ok('deliver', { team: 'a', seals: 30 }); w.now += 8 * DAY; w.no('portal cooling down', 'declare', { team: 'a', target: 'c', site: 1, kind: 'portal' });
});
test('taking cores apart or building them never makes a profit', () => { const c = R.core; assert.ok(c.salvageShare < 1 - c.rebuildDiscount); assert.ok(c.thiefUseShare <= 1 - c.rebuildDiscount + 1e-9); assert.ok(R.forfeit.tributeToRaidersShare <= 1); });
test('a seal purse can hold the price of every raid', () => { assert.ok(R.seals.cap >= R.seals.raidCost * R.portal.costMultiplier); });

test('random event storms never lose or copy a core or seal, and replay the same', () => {
  const types = ['tick', 'join', 'leave', 'presence', 'openSite', 'report', 'deliver', 'buildCore', 'installCore', 'giveCore', 'salvageCore', 'declare', 'declare', 'declare', 'chooseSlot', 'withdraw', 'muster', 'muster', 'pickup', 'pickup', 'dropCore', 'raiderDown', 'touchReturn', 'reachExit', 'reachExit', 'rest', 'disband', 'serverRestart', 'registerTeam', 'nonsense'];
  const seen = {};
  for (let seed = 1; seed <= 200; seed++) for (const name of ['improved', 'suggested', 'none']) {
    const rules = rulesFor(data, name), r = rngFrom(seed), log = [], pick = (a) => a[Math.floor(r() * a.length)]; let s = newWorld(), now = 0, id = 0;
    const go = (e) => { log.push(e); const x = applyEvent(s, e, rules); audit(s); if (x.ok) seen[e.type] = (seen[e.type] ?? 0) + 1; for (const f of x.effects) if (f.type === 'raidEnded') seen[f.result] = (seen[f.result] ?? 0) + 1; return x; };
    const T = ['t0', 't1', 't2', 't3'];
    for (const [i, t] of T.entries()) { go({ id: ++id, now, type: 'registerTeam', team: t, world: i === 3 ? 'w2' : 'w1' }); for (let k = 0; k < 3; k++) { go({ id: ++id, now, type: 'join', team: t, player: t + k }); go({ id: ++id, now, type: 'presence', player: t + k, online: true }); } go({ id: ++id, now, type: 'report', team: t, stage: 5, strength: 5, activity: Array(168).fill(200) }); for (let k = 0; k < 3; k++) go({ id: ++id, now, type: 'openSite', team: t, distance: 450 }); }
    now = 16 * DAY;
    for (let k = 0; k < 500; k++) {
      const op = openRaids(s), raid = op.length ? pick(op) : null; let type = pick(types); if (type === 'disband' && r() < 0.9 || type === 'serverRestart' && r() < 0.6) type = 'tick';
      const wait = raid?.state === 'slotChosen' ? raid.startAt : 0, jump = Math.floor(r() * (raid?.state === 'coreDropped' ? 20 : raid?.endsAt ? 60 : 9000)); now = wait > now && now + jump > wait ? wait : now + (wait && now >= wait ? Math.min(jump, 620) : jump);
      if (raid?.endsAt && r() < 0.6) type = raid.state === 'coreCarried' ? pick(['tick', 'reachExit', 'raiderDown', 'dropCore', 'presence']) : pick(['pickup', 'pickup', 'touchReturn', 'raiderDown', 'tick']);
      const c = pick(Object.keys(s.cores)), vault = Object.entries(s.cores).filter(([, x]) => x.loc.kind === 'vault'), v = vault.length && r() < 0.7 ? pick(vault) : null;
      const gap = (t) => s.teams[t].sites.findIndex((x) => !x.core), robbed = T.filter((t) => gap(t) >= 0); let to = pick(T);
      if (v && !raid?.endsAt && robbed.length) { if (gap(v[1].loc.team) >= 0 && r() < 0.3) type = 'installCore'; else if (r() < 0.1) { type = 'giveCore'; to = pick(robbed); } }
      const roster = raid ? Object.keys(raid.eligible) : []; const player = type === 'touchReturn' && raid ? pick(Object.keys(raid.defenders).concat('t00')) : raid?.carrier && r() < 0.6 ? raid.carrier : roster.length ? pick(roster) : pick(T) + Math.floor(r() * 3);
      go({ id: r() < 0.02 ? id : ++id, now, type, team: v ? v[1].loc.team : type === 'chooseSlot' && raid ? raid.defender : pick(T), target: pick(T), to, site: type === 'installCore' && v ? gap(v[1].loc.team) : Math.floor(r() * 4), raid: raid?.id ?? 1, player, core: v ? v[0] : c, slot: Math.floor(r() * 4), online: r() < 0.7, on: r() < 0.5, seals: 1 + Math.floor(r() * 12), stage: 5, distance: 450, revenge: r() < 0.3, kind: r() < 0.25 ? 'portal' : 'world', downFrom: Math.max(0, now - Math.floor(r() * 900)) });
      if (raid?.state === 'slotChosen' && now >= raid.startAt) for (const p of roster) if (r() < 0.8) { go({ id: ++id, now, type: 'presence', player: p, online: true }); go({ id: ++id, now, type: 'muster', raid: raid.id, player: p }); }
    }
    let again = newWorld(); for (const e of log) again = seed % 20 ? (applyEvent(again, e, rules), again) : step(again, e, rules).state;
    assert.equal(JSON.stringify(again), JSON.stringify(s));
  }
  for (const k of ['extracted', 'returned', 'attackerNoShow', 'forfeit', 'installCore', 'salvageCore', 'giveCore', 'disband', 'serverRestart', 'reachExit', 'touchReturn', 'withdraw']) assert.ok(seen[k] > 5, `storm hardly reached ${k}: ${seen[k]}`);
});
test('the world simulation gives the same result twice', () => { const f = () => { const x = simulate(7, 5); return JSON.stringify([x.teams.map((t) => [t.P, t.hist]), x.stat, x.state]); }; assert.equal(f(), f()); });
test('the improved rules stay inside every target band', () => { for (const n of [4, 5]) { const bad = checkBands(measure(300, n, { firstSeed: 10000 })).filter((x) => !x.ok); assert.deepEqual(bad, [], JSON.stringify(bad)); } });
test('no Date or Math.random in rules or simulation', () => { for (const f of ['rules.mjs', 'sim.mjs']) assert.ok(!/Math\.random\(|Date\b/.test(readFileSync(new URL(f, import.meta.url), 'utf8'))); });
