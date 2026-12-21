// Raid rules as a state machine. No clock, no randomness, no I/O: every event carries `id` (rising) and `now` (seconds).
// step() is pure. applyEvent() is the same code on a state you own, for speed. 
// A refused event has no effect of its own (deadlines that had already passed still settle).
// raid.state: declared -> slotChosen -> active -> coreCarried <-> coreDropped -> extracted | returned -> ended, or cancelled.
// "extracted" and "returned" happen and settle inside one event, so a saved state never sits between a loss and a gain.

const H = 3600;
const isObj = (v) => v && typeof v === 'object' && !Array.isArray(v);
export function mergeRules(base, patch) {
  const out = { ...base };
  for (const k of Object.keys(patch ?? {})) out[k] = isObj(patch[k]) ? mergeRules(base[k] ?? {}, patch[k]) : patch[k];
  return out;
}
export const rulesFor = (data, name = 'improved') => mergeRules(data.rules, data.rulesets[name]);

export const newWorld = () => ({
  schemaVersion: 1, now: 0, lastEventId: 0, nextId: 1, teams: {}, players: {}, cores: {}, raids: {},
  pair: {}, revenge: {}, books: { sealsMinted: 0, sealsBurned: 0, coresMinted: 0, coresDestroyed: 0 },
});

export class Refused extends Error {}
const need = (ok, why) => { if (!ok) throw new Refused(why); };

export function step(state, event, R) {
  const next = structuredClone(state);
  const r = applyEvent(next, event, R);
  return { state: next, ...r };
}

export function applyEvent(s, ev, R) {
  if (!Number.isSafeInteger(ev.id) || ev.id <= s.lastEventId) return { ok: false, why: 'duplicate event', effects: [] };
  if (!Number.isSafeInteger(ev.now) || ev.now < s.now) return { ok: false, why: 'time went backwards', effects: [] };
  const h = Object.hasOwn(handlers, ev.type) ? handlers[ev.type] : null;
  if (!h) return { ok: false, why: 'unknown event', effects: [] };
  const effects = [];
  // Deadlines that passed before this event always settle first. A restart settles its own.
  if (ev.type !== 'serverRestart') runDeadlines(s, ev.now, R, effects);
  s.now = ev.now; s.lastEventId = ev.id;
  try { h(s, ev, R, effects); return { ok: true, effects }; }
  catch (e) { if (e instanceof Refused) return { ok: false, why: e.message, effects }; throw e; }
}

// ---------- helpers ----------
const open = (r) => r.state !== 'ended' && r.state !== 'cancelled';
const live = (r) => r.state === 'active' || r.state === 'coreCarried' || r.state === 'coreDropped';
export const openRaids = (s) => Object.values(s.raids).filter(open);
const members = (s, t) => Object.keys(s.players).filter((p) => s.players[p].team === t);
const pairKey = (a, d) => a + '>' + d;
const team = (s, id) => { need(typeof id === 'string' && Object.hasOwn(s.teams, id), 'no such team'); return s.teams[id]; };
const raidOf = (s, id) => { need(Object.hasOwn(s.raids, String(id)), 'no such raid'); return s.raids[id]; };
const siteOf = (t, i) => { need(Number.isInteger(i) && i >= 0 && i < t.sites.length, 'no such site'); return t.sites[i]; };
const costFactor = (r, R) => (r.kind === 'portal' ? R.portal.costMultiplier : 1);
export const minDefenders = (s, id, R) => Math.max(R.limits.minOnline, Math.ceil(members(s, id).length * R.limits.minOnlineShare));
export const workingSites = (t) => t.sites.filter((x) => x.core !== null).length;

function coreToSite(s, r) { s.cores[r.core].loc = { kind: 'site', team: r.defender, site: r.site }; }

// The only place where a raid ends. All gains and losses of the raid are in here.
function finish(s, r, result, R, fx) {
  const L = R.limits, a = s.teams[r.attacker], d = s.teams[r.defender], now = s.now;
  if (live(r)) {
    if (result === 'extracted') {
      s.cores[r.core].loc = { kind: 'vault', team: r.attacker };
      s.cores[r.core].bound = R.core.stolenIsBound; s.cores[r.core].stolen = true;
      d.sites[r.site].core = null; d.sites[r.site].lostAt = now; d.losses++;
      fx.push({ type: 'coreMoved', core: r.core, from: r.defender, to: r.attacker });
    } else { coreToSite(s, r); fx.push({ type: 'coreReturned', core: r.core }); }
  }
  s.books.sealsBurned += r.escrow; r.escrow = 0;
  const fought = result === 'extracted' || result === 'returned';
  if (fought || result === 'forfeit') {
    d.lastRaidAt = now;
    d.shieldUntil = Math.max(d.shieldUntil, now + (result === 'extracted' ? L.shieldAfterLossSeconds : L.shieldAfterDefenceSeconds));
    if (R.revenge.enabled && (!r.isRevenge || R.revenge.createsRevenge))
      s.revenge[pairKey(r.defender, r.attacker)] = R.revenge.expiresSeconds ? now + R.revenge.expiresSeconds : -1;
  }
  if (result === 'attackerNoShow') a.banUntil = Math.max(a.banUntil, now + L.attackerNoShowBanSeconds);
  if (!r.isRevenge) s.pair[pairKey(r.attacker, r.defender)] = now;
  r.path.push(result === 'extracted' ? 'extracted' : 'returned', 'ended');
  r.state = 'ended'; r.result = result; r.endedAt = now; r.carrier = null;
  if (result === 'forfeit') fx.push({ type: 'tribute', from: r.defender, to: r.attacker, site: r.site, share: R.forfeit.tributeShare, toRaidersShare: R.forfeit.tributeToRaidersShare });
  fx.push({ type: 'raidEnded', raid: r.id, result });
  for (const id of [r.attacker, r.defender]) if (s.teams[id].disbandPending) closeTeam(s, id, R, fx);
}
function cancel(s, r, why, refund, fx) {
  if (live(r)) coreToSite(s, r);
  if (refund) s.teams[r.attacker].seals += r.escrow; else s.books.sealsBurned += r.escrow;
  r.escrow = 0; r.state = 'cancelled'; r.result = why; r.endedAt = s.now; r.carrier = null; r.path.push('cancelled');
  if (r.isRevenge && refund) s.revenge[pairKey(r.attacker, r.defender)] = r.revengeWas;
  fx.push({ type: 'raidCancelled', raid: r.id, why, refund });
}
function closeTeam(s, id, R, fx) {
  const t = s.teams[id];
  for (const r of openRaids(s)) if (r.attacker === id || r.defender === id) cancel(s, r, 'disbanded', r.defender === id, fx);
  for (const c of Object.values(s.cores)) if (c.loc.team === id && c.loc.kind !== 'destroyed') destroyCore(s, c);
  for (const x of t.sites) x.core = null;
  s.books.sealsBurned += t.seals; t.seals = 0; t.disbanded = true; t.disbandPending = false;
  for (const p of members(s, id)) { s.players[p].team = null; s.players[p].joinedAt = s.now; }
  fx.push({ type: 'teamClosed', team: id });
}
function destroyCore(s, c) { c.loc = { kind: 'destroyed' }; s.books.coresDestroyed++; }

function slotsFor(s, r, R) {
  const S = R.schedule, now = s.now;
  if (S.slotPolicy === 'fixed') return S.fixedSlotHours.map((x) => now + x * H);
  const a = s.teams[r.attacker], d = s.teams[r.defender], nd = minDefenders(s, r.defender, R), first = Math.ceil(now / H) + S.slotMinLeadHours;
  const c = [];
  for (let h = first; h <= first + S.slotMaxLeadHours - S.slotMinLeadHours; h++) {
    const ed = d.activity[h % 168] / 100, ea = a.activity[h % 168] / 100;
    c.push({ h, score: 10 * Math.min(1, ed / Math.max(1, nd)) + 9 * Math.min(1, ea) + 0.5 * Math.min(ed, ea) });
  }
  c.sort((x, y) => y.score - x.score || x.h - y.h);
  const out = [];
  for (const x of c) if (out.length < S.slotCount && out.every((o) => Math.abs(o - x.h) >= S.slotSpacingHours)) out.push(x.h);
  return out.map((x) => x * H); // best first
}
function autoSlot(s, r) {
  const act = s.teams[r.defender].activity;
  return r.slots.reduce((b, x) => (act[Math.floor(x / H) % 168] > act[Math.floor(b / H) % 168] ? x : b), r.slots[0]);
}
function setSlot(r, at, R) { r.state = 'slotChosen'; r.startAt = at; r.path.push('slotChosen'); }

export function whyNotRaid(s, attacker, defender, siteIdx, R, { revenge = false, kind = 'world' } = {}) {
  try { checkDeclare(s, attacker, defender, siteIdx, R, revenge, kind); return null; } catch (e) { if (e instanceof Refused) return e.message; throw e; }
}
function checkDeclare(s, A, D, siteIdx, R, revenge, kind) {
  const L = R.limits, now = s.now, a = team(s, A), d = team(s, D);
  need(A !== D, 'own team'); need(!a.disbanded && !d.disbanded && !a.disbandPending && !d.disbandPending, 'team closed');
  const x = siteOf(d, siteIdx); need(x.core !== null, 'site has no core');
  need(kind === 'world' ? a.world === d.world : kind === 'portal' && a.world !== d.world, 'wrong world');
  const op = openRaids(s);
  need(!op.some((r) => r.attacker === A), 'already raiding'); need(!op.some((r) => r.defender === D), 'target already has a raid');
  need(now >= a.banUntil, 'banned after no-show');
  need(!a.restUntil && !d.restUntil, 'resting');
  need(a.stage >= L.minStageToRaid, 'raider stage too low'); need(d.stage >= L.minStageToBeRaided, 'target stage too low');
  need(now - d.createdAt >= L.newTeamSeconds, 'target is new'); need(now - a.createdAt >= L.newTeamSeconds, 'raider is new');
  need(workingSites(d) >= Math.max(1, L.minWorkingSites), 'target has too few working sites');
  const V = R.revenge, token = s.revenge[pairKey(A, D)];
  if (revenge) need(V.enabled && token !== undefined && (token === -1 || token > now), 'no revenge right');
  if (!(revenge && V.ignoresShield)) need(now >= d.shieldUntil, 'target protected');
  if (!(revenge && V.ignoresGap)) need(d.lastRaidAt === null || now - d.lastRaidAt >= L.minGapSeconds, 'target raided recently');
  if (!revenge && L.pairCooldownSeconds) { const p = s.pair[pairKey(A, D)]; need(p === undefined || now - p >= L.pairCooldownSeconds, 'you raided them recently'); }
  if (!(revenge && V.ignoresStrength) && L.strengthRatioMax) {
    const f = L.strengthUsesPeak ? 'peak' : 'strength'; need(a[f] <= d[f] * L.strengthRatioMax, 'target far behind');
  }
  if (kind === 'portal') {
    need(a.stage >= R.portal.minStage && Math.abs(a.stage - d.stage) <= R.portal.maxStageDifference, 'portal stage');
    need(a.lastPortalAt === null || now - a.lastPortalAt >= R.portal.cooldownSeconds, 'portal cooling down');
  }
  const cost = revenge ? V.cost : R.seals.raidCost * (kind === 'portal' ? R.portal.costMultiplier : 1);
  need(a.seals >= cost, 'not enough seals');
  return cost;
}

function runDeadlines(s, now, R, fx) {
  for (let guard = 0; guard < 1000; guard++) {
    let best = null, at = now + 1;
    for (const r of openRaids(s)) { const t = deadline(r, R); if (t < at) { at = t; best = r; } } // equal times: lowest raid id first
    if (!best) return;
    s.now = Math.max(s.now, at); fire(s, best, R, fx);
  }
  throw new Error('deadline loop');
}
function deadline(r, R) {
  if (r.state === 'declared') return r.chooseBy;
  if (r.state === 'slotChosen') return r.startAt + R.schedule.musterSeconds;
  let t = r.endsAt;
  if (r.state === 'coreDropped') t = Math.min(t, r.droppedAt + R.raid.dropReturnSeconds);
  for (const p of Object.values(r.raiders)) if (p.up && p.goneAt !== null) t = Math.min(t, p.goneAt + R.raid.reconnectSeconds);
  return t;
}
function fire(s, r, R, fx) {
  if (r.state === 'declared') return setSlot(r, autoSlot(s, r), R);
  if (r.state === 'slotChosen') return begin(s, r, R, fx);
  if (s.now >= r.endsAt) return finish(s, r, 'returned', R, fx);
  if (r.state === 'coreDropped' && s.now >= r.droppedAt + R.raid.dropReturnSeconds) return finish(s, r, 'returned', R, fx);
  for (const p of Object.values(r.raiders)) if (p.up && p.goneAt !== null && s.now >= p.goneAt + R.raid.reconnectSeconds) p.up = false;
  if (!Object.values(r.raiders).some((p) => p.up)) finish(s, r, 'returned', R, fx);
}
function begin(s, r, R, fx) {
  const here = (m) => Object.keys(m).filter((p) => s.players[p]?.online);
  let A = here(r.musterA), D = here(r.musterD);
  const nd = r.needDefenders;
  if (!A.length) return finish(s, r, 'attackerNoShow', R, fx);
  if (D.length < nd) {
    if (r.postponed < R.schedule.defenderPostponements) {
      r.postponed++; r.musterA = {}; r.musterD = {}; r.slots = slotsFor(s, r, R);
      setSlot(r, r.slots[0], R); fx.push({ type: 'raidPostponed', raid: r.id }); return;
    }
    if (R.forfeit.tributeShare > 0) {
      if (R.seals.refundOnDefenderFault) { s.teams[r.attacker].seals += r.escrow; r.escrow = 0; }
      return finish(s, r, 'forfeit', R, fx);
    }
    return cancel(s, r, 'tooFewDefenders', true, fx);
  }
  const x = s.teams[r.defender].sites[r.site];
  if (x.core === null) return cancel(s, r, 'noCore', true, fx);
  if (R.limits.equalNumbers) { const n = Math.min(A.length, D.length); A = A.slice(0, n); D = D.slice(0, n); }
  A = A.slice(0, R.limits.maxPerSide); D = D.slice(0, R.limits.maxPerSide);
  s.books.sealsBurned += r.escrow; r.escrow = 0;
  for (const p of A) r.raiders[p] = { up: true, goneAt: null, lives: R.raid.raiderLives };
  for (const p of D) r.defenders[p] = true;
  r.core = x.core; r.state = 'active'; r.path.push('active'); r.endsAt = s.now + R.schedule.raidSeconds;
  if (r.kind === 'portal') s.teams[r.attacker].lastPortalAt = s.now;
  fx.push({ type: 'alarm', raid: r.id, team: r.defender, site: r.site });
}
function dropCore(s, r, fx) {
  r.state = 'coreDropped'; r.path.push('coreDropped'); r.carrier = null; r.droppedAt = s.now;
  s.cores[r.core].loc = { kind: 'ground', raid: r.id }; fx.push({ type: 'coreDropped', raid: r.id });
}
const raider = (r, p) => { need(Object.hasOwn(r.raiders, String(p)) && r.raiders[p].up, 'not an active raider'); return r.raiders[p]; };

// ---------- events ----------
const handlers = {
  tick() {},
  registerTeam(s, e) {
    need(typeof e.team === 'string' && !Object.hasOwn(s.teams, e.team), 'team exists');
    s.teams[e.team] = { world: e.world ?? 'w1', createdAt: s.now, seals: 0, strength: 0, peak: 0, stage: 1, activity: Array(168).fill(0), sites: [],
      shieldUntil: 0, lastRaidAt: null, lastPortalAt: null, banUntil: 0, restUntil: 0, restEndedAt: null, losses: 0, disbanded: false, disbandPending: false };
  },
  join(s, e) { const t = team(s, e.team); need(!t.disbanded, 'team closed'); need(typeof e.player === 'string' && !s.players[e.player]?.team, 'already in a team'); s.players[e.player] = { team: e.team, joinedAt: s.now, online: s.players[e.player]?.online ?? false }; },
  // A player who leaves or is kicked in the middle of a raid stays in that raid on the same side until it ends.
  leave(s, e) { need(s.players[e.player]?.team, 'not in a team'); s.players[e.player].team = null; s.players[e.player].joinedAt = s.now; },
  presence(s, e, R, fx) {
    const p = s.players[e.player]; need(p, 'no such player'); p.online = !!e.online;
    for (const r of openRaids(s)) if (live(r) && Object.hasOwn(r.raiders, e.player)) {
      const x = r.raiders[e.player]; if (!x.up) continue;
      if (!p.online) { x.goneAt = s.now; if (r.carrier === e.player) dropCore(s, r, fx); } else x.goneAt = null;
    }
  },
  openSite(s, e) { const t = team(s, e.team); need(!t.disbanded, 'team closed'); t.sites.push({ core: null, lostAt: null, distance: e.distance }); mint(s, e.team, t.sites.length - 1); },
  // Server measurements. Activity is expected members online x100 for each hour of the week.
  report(s, e) { const t = team(s, e.team); if (e.strength !== undefined) { t.strength = e.strength; t.peak = Math.max(t.peak, e.strength); } if (e.stage !== undefined) t.stage = Math.max(t.stage, e.stage); if (e.activity) t.activity = e.activity; },
  deliver(s, e, R) { const t = team(s, e.team); need(!t.disbanded, 'team closed'); need(Number.isSafeInteger(e.seals) && e.seals > 0, 'bad amount'); const n = Math.min(e.seals, R.seals.cap - t.seals); need(n > 0, 'purse full'); t.seals += n; s.books.sealsMinted += n; },
  buildCore(s, e, R, fx) {
    const t = team(s, e.team), x = siteOf(t, e.site); need(x.core === null, 'site has a core');
    // The caller takes this cost from the team's storage in the same transaction, or does not send the event.
    fx.push({ type: 'corePaid', team: e.team, siteHours: R.core.costSiteHours * (1 - R.core.rebuildDiscount) }); mint(s, e.team, e.site);
  },
  installCore(s, e) {
    const t = team(s, e.team), x = siteOf(t, e.site), c = s.cores[e.core]; need(c && c.loc.kind === 'vault' && c.loc.team === e.team, 'core not in your vault'); need(x.core === null, 'site has a core');
    c.loc = { kind: 'site', team: e.team, site: e.site }; x.core = e.core;
  },
  giveCore(s, e) { team(s, e.team); const to = team(s, e.to), c = s.cores[e.core]; need(!to.disbanded, 'team closed'); need(c && c.loc.kind === 'vault' && c.loc.team === e.team, 'core not in your vault'); need(!c.bound, 'stolen cores cannot be traded'); c.loc = { kind: 'vault', team: e.to }; },
  salvageCore(s, e, R, fx) { team(s, e.team); const c = s.cores[e.core]; need(c && c.loc.kind === 'vault' && c.loc.team === e.team, 'core not in your vault'); destroyCore(s, c); fx.push({ type: 'parts', team: e.team, siteHours: R.core.costSiteHours * R.core.salvageShare }); },
  declare(s, e, R, fx) {
    const kind = e.kind ?? 'world', rev = !!e.revenge, cost = checkDeclare(s, e.team, e.target, e.site, R, rev, kind);
    const a = s.teams[e.team], d = s.teams[e.target], id = s.nextId++, key = pairKey(e.team, e.target);
    a.seals -= cost;
    if (R.limits.shieldEndsWhenDeclaring && !rev) a.shieldUntil = Math.min(a.shieldUntil, s.now);
    const r = s.raids[id] = { id, kind, attacker: e.team, defender: e.target, site: e.site, isRevenge: rev, revengeWas: s.revenge[key] ?? 0, escrow: cost, state: 'declared', path: ['declared'],
      declaredAt: s.now, chooseBy: s.now + R.schedule.chooseWithinSeconds, slots: [], startAt: null, needDefenders: minDefenders(s, e.target, R), postponed: 0,
      eligible: Object.fromEntries([e.team, e.target].flatMap((t) => members(s, t).filter((p) => s.now - s.players[p].joinedAt >= R.limits.rosterTenureSeconds).map((p) => [p, t]))),
      musterA: {}, musterD: {}, raiders: {}, defenders: {}, core: null, carrier: null, firstPickupAt: null, droppedAt: null, endsAt: null, result: null, endedAt: null };
    // Holds the defender to the members who can actually fight, so nobody is asked for more people than they have.
    r.needDefenders = Math.min(r.needDefenders, Math.max(R.limits.minOnline ? 1 : 0, Object.values(r.eligible).filter((t) => t === e.target).length));
    if (rev) delete s.revenge[key];
    if (R.schedule.mode === 'immediate') { r.slots = [s.now]; setSlot(r, s.now, R); } else r.slots = slotsFor(s, r, R);
    fx.push({ type: 'raidDeclared', raid: id });
  },
  chooseSlot(s, e, R) { const r = raidOf(s, e.raid); need(r.state === 'declared', 'too late to choose'); need(e.team === r.defender, 'only the defender chooses'); need(Number.isInteger(e.slot) && e.slot >= 0 && e.slot < r.slots.length, 'no such slot'); setSlot(r, r.slots[e.slot], R); },
  withdraw(s, e, R, fx) { const r = raidOf(s, e.raid); need(e.team === r.attacker, 'not your raid'); need(r.state === 'declared' || r.state === 'slotChosen', 'raid has started'); if (!r.isRevenge) s.pair[pairKey(r.attacker, r.defender)] = s.now; cancel(s, r, 'withdrawn', false, fx); },
  muster(s, e, R) {
    const r = raidOf(s, e.raid); need(r.state === 'slotChosen' && s.now >= r.startAt - R.schedule.musterSeconds, 'gathering is closed');
    const side = Object.hasOwn(r.eligible, String(e.player)) ? r.eligible[e.player] : null; need(side, 'not on the roster'); need(s.players[e.player].online, 'offline');
    (side === r.attacker ? r.musterA : r.musterD)[e.player] = true;
  },
  pickup(s, e, R, fx) {
    const r = raidOf(s, e.raid); need(r.state === 'active' || r.state === 'coreDropped', 'no core to take'); const p = raider(r, e.player); need(p.goneAt === null, 'offline');
    r.state = 'coreCarried'; r.path.push('coreCarried'); r.carrier = e.player; r.firstPickupAt ??= s.now; r.droppedAt = null;
    s.cores[r.core].loc = { kind: 'carried', raid: r.id, player: e.player }; fx.push({ type: 'corePulled', raid: r.id });
  },
  dropCore(s, e, R, fx) { const r = raidOf(s, e.raid); need(r.state === 'coreCarried' && r.carrier === e.player, 'not the carrier'); dropCore(s, r, fx); },
  raiderDown(s, e, R, fx) {
    const r = raidOf(s, e.raid); need(live(r), 'raid not running'); const p = raider(r, e.player); p.lives--; if (r.carrier === e.player) dropCore(s, r, fx);
    if (p.lives <= 0) p.up = false; if (!Object.values(r.raiders).some((q) => q.up)) finish(s, r, 'returned', R, fx);
  },
  touchReturn(s, e, R, fx) { const r = raidOf(s, e.raid); need(r.state === 'coreDropped' && Object.hasOwn(r.defenders, String(e.player)) && s.players[e.player]?.online, 'cannot return'); finish(s, r, 'returned', R, fx); },
  reachExit(s, e, R, fx) {
    const r = raidOf(s, e.raid); need(r.state === 'coreCarried' && r.carrier === e.player, 'not the carrier');
    const dist = s.teams[r.defender].sites[r.site].distance; need(s.now - r.firstPickupAt >= Math.floor(dist / R.raid.carrierSpeed), 'too fast'); // stops teleport cheats
    finish(s, r, 'extracted', R, fx);
  },
  rest(s, e, R) {
    const t = team(s, e.team);
    if (e.on) {
      need(!t.disbanded && !t.restUntil, 'already resting'); need(!openRaids(s).some((r) => r.attacker === e.team || r.defender === e.team), 'raid open'); need(t.restEndedAt === null || s.now - t.restEndedAt >= R.rest.cooldownSeconds, 'rested recently');
      t.restUntil = s.now + R.rest.minSeconds;
    } else { need(t.restUntil && s.now >= t.restUntil, 'rest not over'); t.restUntil = 0; t.restEndedAt = s.now; }
  },
  disband(s, e, R, fx) { const t = team(s, e.team); need(!t.disbanded, 'team closed'); if (openRaids(s).some((r) => live(r) && (r.attacker === e.team || r.defender === e.team))) t.disbandPending = true; else closeTeam(s, e.team, R, fx); },
  serverRestart(s, e, R, fx) {
    need(Number.isSafeInteger(e.downFrom) && e.downFrom <= s.now, 'bad time'); const down = s.now - e.downFrom, back = R.restart.graceSeconds + down;
    for (const p of Object.values(s.players)) p.online = false;
    for (const r of openRaids(s)) {
      if (r.state === 'declared') { r.chooseBy += down; if (r.slots[0] <= s.now + R.schedule.musterSeconds) cancel(s, r, 'serverDown', true, fx); continue; }
      const short = down <= R.restart.resumeIfDownSeconds;
      if (r.state === 'slotChosen') { if (r.startAt - R.schedule.musterSeconds <= s.now) { if (short) { r.startAt = s.now + back; r.musterA = {}; r.musterD = {}; } else cancel(s, r, 'serverDown', true, fx); } continue; }
      if (!short) { cancel(s, r, 'serverDown', false, fx); const c = costOf(r, R); s.teams[r.attacker].seals += c; s.books.sealsBurned -= c; continue; }
      if (r.state === 'coreCarried') dropCore(s, r, fx);
      r.endsAt += back; if (r.droppedAt !== null) r.droppedAt = s.now + R.restart.graceSeconds;
      for (const x of Object.values(r.raiders)) if (x.up) x.goneAt = s.now + R.restart.graceSeconds;
    }
  },
};
const costOf = (r, R) => (r.isRevenge ? R.revenge.cost : R.seals.raidCost * costFactor(r, R));
function mint(s, id, site) { const c = 'c' + s.nextId++; s.cores[c] = { loc: { kind: 'site', team: id, site }, bound: false, stolen: false }; s.teams[id].sites[site].core = c; s.books.coresMinted++; }

// Throws when a core or seal exists twice, or has gone missing.
export function audit(s) {
  const bad = (m) => { throw new Error('audit: ' + m); };
  let seals = 0; for (const t of Object.values(s.teams)) { if (t.seals < 0) bad('negative seals'); seals += t.seals; }
  for (const r of Object.values(s.raids)) { if (!open(r) && r.escrow) bad('escrow left'); seals += r.escrow; }
  if (seals + s.books.sealsBurned !== s.books.sealsMinted) bad('seals');
  let alive = 0, gone = 0;
  const seen = {};
  for (const [tid, t] of Object.entries(s.teams)) t.sites.forEach((x, i) => { if (x.core === null) return; if (seen[x.core]) bad('core in two sites'); seen[x.core] = [tid, i]; });
  for (const [id, c] of Object.entries(s.cores)) {
    if (c.loc.kind === 'destroyed') { gone++; if (seen[id]) bad('destroyed core in site'); continue; }
    alive++;
    if (c.loc.kind === 'site') { if (!seen[id] || seen[id][0] !== c.loc.team || seen[id][1] !== c.loc.site) bad('site mismatch'); }
    else if (c.loc.kind === 'vault') { if (seen[id]) bad('core in vault and site'); }
    else { const r = s.raids[c.loc.raid]; if (!r || !live(r) || r.core !== id) bad('core loose without a raid'); if ((c.loc.kind === 'carried') !== (r.state === 'coreCarried')) bad('carrier mismatch'); }
  }
  if (alive + s.books.coresDestroyed !== s.books.coresMinted || gone !== s.books.coresDestroyed) bad('cores');
}
