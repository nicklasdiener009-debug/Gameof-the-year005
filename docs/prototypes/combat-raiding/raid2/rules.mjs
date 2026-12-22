// Raid hour rules. step(state, event, D) is pure: no clock, no randomness, no I/O. Each event has a rising `id` and `now` in whole seconds.
// It follows structure/INTERFACES.md sections 8 and 9: sign-up, match, trips that end once, one place for every thing.
// A refused event changes nothing except that deadlines which had already passed are settled first.
export class Refused extends Error {}
const need = (ok, why) => { if (!ok) throw new Refused(why); };
const DAY = 86400, HOUR = 3600;
export const newWorld = () => ({ schemaVersion: 2, now: 0, lastId: 0, nextTrip: 1, teams: {}, players: {}, parts: {}, goods: {}, signups: {}, matches: {}, trips: {}, walls: {} });
export function step(state, ev, D) {
  if (!Number.isSafeInteger(ev.id) || ev.id <= state.lastId) return { state, ok: false, why: 'repeated event', effects: [] };
  if (!Number.isSafeInteger(ev.now) || ev.now < state.now) return { state, ok: false, why: 'time went backwards', effects: [] };
  if (!Object.hasOwn(H, ev.type)) return { state, ok: false, why: 'unknown event', effects: [] };
  const s = structuredClone(state), fx = []; settle(s, ev.now, D, fx); s.now = ev.now; s.lastId = ev.id;
  const t = structuredClone(s), fx2 = [...fx];
  try { H[ev.type](t, ev, D, fx2); return { state: t, ok: true, effects: fx2 }; }
  catch (e) { if (!(e instanceof Refused)) throw e; return { state: s, ok: false, why: e.message, effects: fx }; }
}
const get = (o, k, what) => { need(typeof k === 'string' && Object.hasOwn(o, k), 'no such ' + what); return o[k]; };
const members = (s, t) => Object.keys(s.players).filter((p) => s.players[p].team === t).sort();
const active = (s, t, D) => members(s, t).filter((p) => s.now - s.players[p].lastSeen <= D.rules.signup.activeMemberDays * DAY);
const online = (s, t) => members(s, t).filter((p) => s.players[p].online);
export const quorum = (s, t, D) => { const n = active(s, t, D).length; return Math.max(n <= 1 ? D.rules.signup.minOnlineSolo : D.rules.signup.minOnlineTeam, Math.ceil(n * D.rules.signup.minOnlinePct / 100)); };
const openMatch = (s, f) => Object.values(s.matches).find((m) => m.state === 'open' && f(m));
const tripOf = (s, p) => Object.values(s.trips).find((t) => t.player === p && t.state === 'open');
const carried = (s, p) => Object.values(s.parts).filter((x) => x.at.kind === 'bag' && x.at.player === p);
const day = (now) => Math.floor(now / DAY);
const lostToday = (s, t) => (s.teams[t].lostOn ?? []).filter((d) => d === day(s.now)).length;

// A trip ends once. `out` = alive through the exit; otherwise everything carried stays on the host.
function endTrip(s, tr, out, D, fx) {
  need(tr.state === 'open', 'trip already ended'); tr.state = 'closed'; tr.out = out; tr.endedAt = s.now;
  const m = s.matches[tr.match], p = s.players[tr.player]; p.where = 'home'; p.crossedAt = s.now;
  for (const x of carried(s, tr.player)) {
    if (out) { const victim = x.team; if (victim !== p.team) { s.teams[victim].lostOn = [...(s.teams[victim].lostOn ?? []).filter((d) => d >= day(s.now) - 1), day(s.now)]; x.team = p.team; x.boundUntil = s.now + D.rules.stolenPart.boundDays * DAY; m.partTaken = true; fx.push({ type: 'PartLost', part: x.id, from: victim, to: p.team }); } x.at = { kind: 'rack', team: p.team }; }
    else goHome(s, x, fx);
  }
  const g = s.goods; if (tr.sack) { const t = out ? p.team : m.defender; g[t] = (g[t] ?? 0) + tr.sack; tr.sack = 0; }
  if (!out) m.dead = [...new Set([...m.dead, tr.player])];
  fx.push({ type: out ? 'TripOut' : 'TripDied', player: tr.player, match: m.id });
}
function goHome(s, x, fx) { const f = x.from; const mach = s.teams[x.team]?.machines?.[f]; if (mach && mach.part === null) { mach.part = x.id; x.at = { kind: 'machine', team: x.team, machine: f }; } else x.at = { kind: 'rack', team: x.team }; fx.push({ type: 'PartReturned', part: x.id }); }
function closeMatch(s, m, why, D, fx) {
  for (const t of Object.values(s.trips)) if (t.match === m.id && t.state === 'open') endTrip(s, t, false, D, fx);
  for (const x of Object.values(s.parts)) if (x.at.kind === 'ground' && x.at.match === m.id) goHome(s, x, fx);
  m.state = 'ended'; m.why = why; m.endedAt = s.now; fx.push({ type: 'RaidEnded', match: m.id, why });
  for (const t of [m.raider, m.defender]) if (why === 'time' && s.teams[t] && (m.presentMinutes?.[t] ?? 0) >= D.rules.signup.countsAsOpenMinutes) s.teams[t].lastOpen = m.startsAt;
}
function settle(s, now, D, fx) {
  const R = D.rules.raid, due = [];
  for (const x of Object.values(s.parts)) if (x.at.kind === 'ground') due.push([x.at.since + R.dropReturnSeconds, 1, x.id, () => { if (x.at.kind === 'ground') goHome(s, x, fx); }]);
  for (const t of Object.values(s.trips)) if (t.state === 'open' && t.offSince !== null) due.push([t.offSince + R.disconnectBodySeconds, 2, t.id, () => { if (t.state === 'open' && t.offSince !== null) endTrip(s, t, false, D, fx); }]);
  for (const m of Object.values(s.matches)) if (m.state === 'open') due.push([m.startsAt + R.lengthSeconds, 3, m.id, () => { if (m.state === 'open') closeMatch(s, m, 'time', D, fx); }]);
  due.sort((a, b) => a[0] - b[0] || a[1] - b[1] || (a[2] < b[2] ? -1 : 1));
  for (const [at,,, f] of due) if (at <= now) { s.now = Math.max(s.now, at); f(); }
}
const raiding = (s, p) => { const t = tripOf(s, p); need(t, 'not on a raid'); need(t.offSince === null, 'disconnected'); return t; };

const H = {
  addTeam(s, e) { need(typeof e.team === 'string' && !Object.hasOwn(s.teams, e.team), 'team exists'); s.teams[e.team] = { world: e.world, stage: e.stage, playedHours: e.playedHours ?? 0, machines: {}, lastOpen: null, lostOn: [], raidsOn: [], createdAt: s.now }; s.goods[e.team] = e.goods ?? 0; },
  addPlayer(s, e) { get(s.teams, e.team, 'team'); need(!Object.hasOwn(s.players, e.player), 'player exists'); need(members(s, e.team).length < 4, 'team is full'); s.players[e.player] = { team: e.team, online: true, lastSeen: s.now, where: 'home', joinedAt: s.now, crossedAt: null, hitAt: null }; },
  // a new part comes from the factory; the only source of parts
  makePart(s, e, D) { const t = get(s.teams, e.team, 'team'); need(!Object.hasOwn(s.parts, e.part), 'part exists'); need(D.rules.raid.stealTiers.includes(e.tier) || e.tier === 2, 'no such tier'); s.parts[e.part] = { id: e.part, tier: e.tier, team: e.team, at: { kind: 'rack', team: e.team }, from: null, boundUntil: 0 }; void t; },
  placePart(s, e) { const x = get(s.parts, e.part, 'part'), t = get(s.teams, e.team, 'team'); need(x.at.kind === 'rack' && x.at.team === e.team, 'part is not in your rack'); const m = t.machines[e.machine] ??= { part: null }; need(m.part === null, 'machine has a part'); m.part = x.id; x.at = { kind: 'machine', team: e.team, machine: e.machine }; x.from = e.machine; },
  removePart(s, e) { const t = get(s.teams, e.team, 'team'), m = get(t.machines, e.machine, 'machine'); need(m.part, 'no part there'); need(!(s.signups[e.team]?.hour >= s.now), 'not while signed up'); need(!openMatch(s, (q) => q.defender === e.team), 'not during a raid'); const x = s.parts[m.part]; x.at = { kind: 'rack', team: e.team }; m.part = null; },
  givePart(s, e, D) { const x = get(s.parts, e.part, 'part'); get(s.teams, e.to, 'team'); need(x.at.kind === 'rack' && x.at.team === e.team, 'part is not in your rack'); need(s.now >= x.boundUntil, 'stolen part is still bound'); need(!openMatch(s, (m) => [m.raider, m.defender].includes(e.team) || [m.raider, m.defender].includes(e.to)), 'not during a raid'); need(!s.signups[e.team], 'not while signed up'); x.team = e.to; x.from = null; x.at = { kind: 'rack', team: e.to }; },
  signUp(s, e, D) {
    const t = get(s.teams, e.team, 'team'), S = D.rules.signup, p = get(s.players, e.player, 'player'); need(p.team === e.team && p.online, 'not an online member');
    need(Number.isSafeInteger(e.hour) && e.hour % HOUR === 0 && e.hour > s.now && e.hour - s.now <= HOUR, 'only the next full hour'); need(e.hour - s.now >= S.closesBeforeSeconds, 'sign-up closed');
    need(t.stage >= S.minStage && t.playedHours >= S.newTeamPlayedHours, 'too early for raids'); need((t.banUntil ?? 0) <= s.now, 'left the last raid hour'); need(!openMatch(s, (m) => m.raider === e.team || m.defender === e.team), 'still raiding');
    need((t.raidsOn ?? []).filter((d) => d === day(s.now)).length < S.maxRaidsSufferedPerDay, 'raided enough today');
    const u = s.signups[e.team]?.hour === e.hour ? s.signups[e.team] : { hour: e.hour, yes: [] }; if (!u.yes.includes(e.player)) u.yes.push(e.player); s.signups[e.team] = u;
  },
  cancelSignUp(s, e, D) { const u = get(s.signups, e.team, 'sign-up'); need(s.players[e.player]?.team === e.team, 'not a member'); need(u.hour - s.now >= D.rules.signup.closesBeforeSeconds, 'sign-up closed'); delete s.signups[e.team]; },
  // from the lobby, after both worlds confirmed. One direction: raider may raid defender.
  matchOpens(s, e, D) {
    need(e.raider !== e.defender, 'own team'); need(!Object.hasOwn(s.matches, e.match), 'match exists');
    for (const t of [e.raider, e.defender]) { get(s.teams, t, 'team'); const u = s.signups[t]; need(u && u.hour === e.hour, 'not signed up'); need(u.yes.filter((p) => s.players[p]?.team === t).length >= quorum(s, t, D), 'too few agreed'); }
    need(s.now >= e.hour && s.now < e.hour + 60, 'not the hour'); const a = s.teams[e.raider], d = s.teams[e.defender]; need(a.world !== d.world, 'same world'); need(a.stage === d.stage, 'other stage');
    need(!openMatch(s, (m) => m.raider === e.raider), 'already raiding'); need(!openMatch(s, (m) => m.defender === e.defender), 'already raided this hour');
    d.raidsOn = [...(d.raidsOn ?? []).filter((x) => x >= day(s.now) - 1), day(s.now)];
    s.matches[e.match] = { id: e.match, raider: e.raider, defender: e.defender, startsAt: e.hour, state: 'open', dead: [], broken: false, partTaken: false, wallDamage: 0, sacksTaken: 0, partAllowed: lostToday(s, e.defender) < D.rules.raid.maxPartsLostPerDay, presentMinutes: {} };
  },
  presence(s, e, D, fx) { const m = get(s.matches, e.match, 'match'); need(m.state === 'open', 'match over'); for (const t of [m.raider, m.defender]) if (online(s, t).length >= quorum(s, t, D)) m.presentMinutes[t] = Math.min(60, (m.presentMinutes[t] ?? 0) + 1); need((m.lastPresence ?? -60) <= s.now - 60, 'too soon'); m.lastPresence = s.now; },
  cross(s, e, D) {
    const m = get(s.matches, e.match, 'match'), p = get(s.players, e.player, 'player'), R = D.rules.raid; need(m.state === 'open', 'match over'); need(p.team === m.raider && p.online, 'not a raider'); need(p.where === 'home', 'already away'); need(!m.dead.includes(e.player), 'died in this raid');
    need(p.crossedAt === null || s.now - p.crossedAt >= R.crossCooldownSeconds, 'portal is cooling down'); need(p.hitAt === null || s.now - p.hitAt >= R.noCrossAfterHitSeconds, 'in a fight'); need(!carried(s, e.player).length, 'a key part can not go through this way');
    const id = 't' + s.nextTrip++; s.trips[id] = { id, player: e.player, match: m.id, state: 'open', offSince: null, sack: 0, startedAt: s.now }; p.where = m.id;
  },
  hitWall(s, e, D, fx) { const t = raiding(s, e.player), m = s.matches[t.match], w = s.walls[m.defender] ?? { health: 0, fed: false }; need(Number.isSafeInteger(e.damage) && e.damage > 0 && e.damage <= D.walls.rammingHealthPerSecond[1], 'impossible damage'); need(t.lastRam === undefined || s.now > t.lastRam, 'one blow a second'); t.lastRam = s.now; m.wallDamage += e.damage * (w.fed ? D.walls.fedDamagePct : D.walls.neglectedDamagePct); if (!m.broken && m.wallDamage >= w.health * 100) { m.broken = true; fx.push({ type: 'WallBroken', match: m.id }); } },
  startPull(s, e, D) { const t = raiding(s, e.player), m = s.matches[t.match]; need(m.broken, 'wall stands'); const x = s.teams[m.defender].machines[e.machine]?.part; need(x, 'no part there'); need(D.rules.raid.stealTiers.includes(s.parts[x].tier), 'this tier is safe'); need(m.partAllowed && !m.partTaken, 'no part can be taken now'); need(!Object.values(s.parts).some((q) => q.team === m.defender && q.at.match === m.id), 'another part is already out'); t.pull = { machine: e.machine, since: s.now, pct: Math.max(30, e.pullPct ?? 100) }; },
  steal(s, e, D, fx) { const t = raiding(s, e.player), m = s.matches[t.match]; need(t.pull, 'not pulling'); need(s.now - t.pull.since >= Math.floor(D.rules.raid.pullSeconds * t.pull.pct / 100), 'not loose yet'); need(m.partAllowed && !m.partTaken, 'no part can be taken now'); const mach = s.teams[m.defender].machines[t.pull.machine]; need(mach?.part, 'no part there'); need(!Object.values(s.parts).some((q) => q.team === m.defender && q.at.match === m.id), 'another part is already out'); const x = s.parts[mach.part]; mach.part = null; x.from = t.pull.machine; x.at = { kind: 'bag', player: e.player, match: m.id }; t.pull = null; fx.push({ type: 'PartStolen', part: x.id, match: m.id }); },
  hit(s, e) { const p = get(s.players, e.player, 'player'); p.hitAt = s.now; const t = tripOf(s, e.player); if (t) t.pull = null; },
  fillSack(s, e, D) { const t = raiding(s, e.player), m = s.matches[t.match]; need(m.broken || e.outer === true, 'wall stands'); need(t.sack === 0, 'sack is full'); need(Number.isSafeInteger(e.value) && e.value > 0 && e.value <= sackLimit(s, m, e.outer, D), 'too much for a sack'); need((s.goods[m.defender] ?? 0) >= e.value, 'nothing left'); s.goods[m.defender] -= e.value; t.sack = e.value; m.sacksTaken += e.value; },
  drop(s, e) { const t = raiding(s, e.player); for (const x of carried(s, e.player)) x.at = { kind: 'ground', match: t.match, since: s.now }; },
  pickUp(s, e) { const x = get(s.parts, e.part, 'part'); need(x.at.kind === 'ground', 'not on the ground'); const m = s.matches[x.at.match], p = get(s.players, e.player, 'player'); if (p.team === m.defender) { need(p.online && p.where === 'home', 'not here'); goHome(s, x, []); return; } const t = raiding(s, e.player); need(t.match === m.id, 'another raid'); x.at = { kind: 'bag', player: e.player, match: m.id }; },
  exit(s, e, D, fx) { const t = raiding(s, e.player), p = s.players[e.player]; need(p.hitAt === null || s.now - p.hitAt >= D.rules.raid.noCrossAfterHitSeconds, 'in a fight'); endTrip(s, t, true, D, fx); },
  die(s, e, D, fx) { const p = get(s.players, e.player, 'player'), t = tripOf(s, e.player); if (t) { for (const x of carried(s, e.player)) x.at = { kind: 'ground', match: t.match, since: s.now }; endTrip(s, t, false, D, fx); } p.downUntil = s.now + D.rules.raid.respawnSeconds; },
  disconnect(s, e, D) { const p = get(s.players, e.player, 'player'); need(p.online, 'already offline'); p.online = false; p.lastSeen = s.now; const t = tripOf(s, e.player); if (t) { t.offSince = s.now; t.pull = null; for (const x of carried(s, e.player)) x.at = { kind: 'ground', match: t.match, since: s.now }; } },
  reconnect(s, e) { const p = get(s.players, e.player, 'player'); need(!p.online, 'already online'); p.online = true; p.lastSeen = s.now; const t = tripOf(s, e.player); if (t) t.offSince = null; },
  leaveTeam(s, e) { const p = get(s.players, e.player, 'player'); need(!openMatch(s, (m) => [m.raider, m.defender].includes(p.team)), 'not during a raid'); need(!s.signups[p.team] || s.signups[p.team].hour < s.now, 'not while signed up'); delete s.players[e.player]; },
  feedWall(s, e) { get(s.teams, e.team, 'team'); need(!openMatch(s, (m) => m.defender === e.team && m.broken), 'wall is already broken'); s.walls[e.team] = { health: e.health, fed: e.fed === true }; },
  hostLost(s, e, D, fx) { const m = get(s.matches, e.match, 'match'); need(m.state === 'open', 'match over'); // section 8, point 8: brought things come back, taken things stay with the host
    for (const t of Object.values(s.trips)) if (t.match === m.id && t.state === 'open') { t.state = 'void'; const p = s.players[t.player]; p.where = 'home'; for (const x of carried(s, t.player)) goHome(s, x, fx); s.goods[m.defender] += t.sack; t.sack = 0; }
    closeMatch(s, m, 'host lost', D, fx); },
  tick() {},
};
export function sackLimit(s, m, outer, D) { const n = Math.min(4, Math.max(1, members(s, m.defender).length)), h = D.sackValuePerHour[s.teams[m.defender].stage - 1]; return Math.floor(h * D.sim.sizeOutput[n - 1] * (outer ? D.rules.raid.outerSackHours : D.rules.raid.sackHours)); }
// Speed of machines of tier 4 and up, from days on which the team played since it was last open.
export function openingPct(playedDaysSinceOpen, tier, D, shareWhoLeft = 1) { const o = D.rules.opening; if (tier < o.tierFrom || o.mode === 'none') return 100; if (o.mode === 'bonus') return playedDaysSinceOpen <= o.bonusPlayedDays ? 100 + Math.floor(o.bonusSpeedPct * shareWhoLeft) : 100; return playedDaysSinceOpen > o.afterPlayedDays ? D.tierSpeedPct[tier - 1 - o.slowdownTiers] / D.tierSpeedPct[tier - 1] * 100 : 100; }
// Every part is in exactly one place and every machine agrees with its part.
export function audit(s) {
  const bad = []; for (const x of Object.values(s.parts)) { const a = x.at; if (a.kind === 'machine' && s.teams[a.team]?.machines[a.machine]?.part !== x.id) bad.push(x.id + ' machine'); if (a.kind === 'bag' && !tripOf(s, a.player)) bad.push(x.id + ' bag without trip'); if (a.kind === 'ground' && s.matches[a.match]?.state !== 'open') bad.push(x.id + ' ground after end'); }
  for (const [k, t] of Object.entries(s.teams)) for (const [m, v] of Object.entries(t.machines)) if (v.part !== null) { const x = s.parts[v.part]; if (!x || x.at.kind !== 'machine' || x.at.machine !== m || x.at.team !== k) bad.push(k + '/' + m); }
  return bad;
}
export const totalGoods = (s) => Object.values(s.goods).reduce((a, b) => a + b, 0) + Object.values(s.trips).reduce((a, t) => a + t.sack, 0);
