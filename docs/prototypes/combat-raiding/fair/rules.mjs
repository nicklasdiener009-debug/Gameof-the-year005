// Fair-fight rules, abstract: directions, times, stamina and damage, no geometry. step() is pure bookkeeping
// on whole ticks (60 a second) with no random numbers. Used to choose numbers; the game's own core decides fights.
export const HZ = 60;
export const ticks = ms => Math.round(ms * HZ / 1000);
export const apart = (a, b) => { const d = Math.abs(a - b) % 360; return d > 180 ? 360 - d : d; };
// 0 = from above, clockwise as the defender sees it
export const partOf = (kind, dir) => {
  if (kind === 'thrust') return dir <= 45 || dir >= 315 ? 'head' : dir >= 135 && dir <= 225 ? 'stomach' : 'chest';
  const d = apart(dir, 0);
  return d <= 30 ? 'head' : d <= 75 ? 'chest' : d <= 115 ? 'arm' : 'leg';
};
export const fighter = (D, weapon, tier = 'worn') => ({ w: D.weapons[weapon], tier: D.tiers[tier], life: D.life * 100, stam: D.stamina.max * 100,
  mode: 'idle', since: 0, until: 0, kind: 'strike', dir: 0, contact: -1, decide: -1, committed: -999, answer: false,
  guard: false, gdir: 0, raised: -999, dropped: -999, beat: -999, effort: -999, wear: { head: 0, chest: 0, stomach: 0, arm: 0, leg: 0 }, hits: 0 });
const weak = (D, f, part) => 100 - Math.floor((100 - D.wear.worst_pct) * Math.min(f.wear[part], D.wear.full_at * 100) / (D.wear.full_at * 100));
const go = (f, mode, t, len) => { f.mode = mode; f.since = t; f.until = t + len; };
const spend = (D, f, n, t) => { f.stam = Math.max(0, f.stam - n * 100); f.effort = t; };
/** How long after contact each fighter's guard still counts. `share`: how much of the longer time the other one gets too. */
export const waits = (D, delays) => { if (!D.net.wait) return [0, 0]; const cap = ticks(D.net.wait_cap_ms), w = delays.map(d => Math.min(d, cap)), m = Math.max(...w); return w.map(x => Math.round(x + (m - x) * (D.net.share ?? 0))); };
/** inputs: {guard, gdir, beat, act: null|'wind'|'redirect'|'cancel'|'release', kind, dir}; delays: measured view delay in ticks per fighter */
export function step(D, s, inputs, delays) {
  const t = ++s.t; s.ev.length = 0;
  for (let i = 0; i < 2; i++) {
    const f = s.f[i], q = inputs[i];
    if (['open', 'stagger', 'recover', 'clash'].includes(f.mode) && t >= f.until) go(f, 'idle', t, 0);
    // stamina
    if (!f.guard && f.mode !== 'wind' && f.mode !== 'strike' && t - f.effort > ticks(D.stamina.wait_ms))
      f.stam = Math.min(D.stamina.max * 100, f.stam + Math.floor(D.stamina.back_per_s * 100 / HZ * weak(D, f, 'chest') / 100));
    // acting
    const kind = f.w[f.kind];
    if (q.act === 'wind' && f.mode === 'idle' && f.stam >= f.w[q.kind].cost * 100) { f.kind = q.kind; f.dir = q.dir; go(f, 'wind', t, ticks(f.answer ? D.windup.answer_ms : f.w[q.kind].windup_ms)); f.answer = false; }
    else if (f.mode === 'wind' && q.act === 'redirect' && f.stam >= D.stamina.redirect * 100) { f.dir = q.dir; f.until = Math.max(f.until, t + ticks(D.windup.redirect_ms)); spend(D, f, D.stamina.redirect, t); }
    else if (f.mode === 'wind' && q.act === 'cancel') { spend(D, f, D.stamina.cancel, t); go(f, 'idle', t, 0); }
    else if (f.mode === 'wind' && q.act === 'release' && t >= f.until) { spend(D, f, Math.ceil(kind.cost * 100 / weak(D, f, 'arm')), t); go(f, 'strike', t, 0); f.committed = t; f.contact = t + ticks(kind.commit_ms); f.decide = -1; }
    // guard
    const may = q.guard && f.mode === 'idle' && f.stam > 0;
    if (may && !f.guard) { f.raised = t; f.gdir = q.gdir; }
    if (!may && f.guard) f.dropped = t;
    f.guard = may;
    // a beat: from the raised guard, against the coming blade. In time it is a parry; too early the guard is out of place for a moment
    if (may && q.beat && t - f.beat >= ticks(D.guard.beat_again_ms)) { f.beat = t; spend(D, f, D.stamina.beat, t); }
    if (may) { const turn = D.guard.turn_deg_s / HZ; let d = ((q.gdir - f.gdir + 540) % 360) - 180; d = Math.max(-turn, Math.min(turn, d)); f.gdir = (f.gdir + d + 360) % 360; }
  }
  // contacts: the defender's guard is judged at the moment the blow lands on the defender's own screen (measured delay),
  // but what follows from it starts for both at the same time, after the slower one's delay. Otherwise the wait gives free tempo.
  const w2 = waits(D, delays), wait = i => w2[i];
  for (let i = 0; i < 2; i++) { const a = s.f[i], b = s.f[1 - i]; if (a.mode !== 'strike' || t < a.contact) continue;
    // both moments are fixed when the blow lands: the measured delay changes all the time, and a wait that shrinks would skip its moment
    if (t === a.contact) { a.judge = t + wait(1 - i); a.decide = t + (D.net.same_wait ? Math.max(wait(0), wait(1)) : wait(1 - i)); }
    if (t === a.judge) { const beat = t - b.beat, parry = beat <= ticks(D.guard.parry_ms); a.seen = { guard: b.guard && (parry || beat > ticks(D.guard.beat_out_ms)), gdir: b.gdir, parry, open: b.mode === 'open' }; } }
  // blows are decided in the order they landed, never in the order the waits end
  const first = i => { const o = s.f[1 - i]; return !(o.mode === 'strike' && o.contact < s.f[i].contact && o.decide >= 0 && t < o.decide); };
  const due = [0, 1].filter(i => s.f[i].mode === 'strike' && s.f[i].decide >= 0 && t >= s.f[i].decide && first(i)).sort((x, y) => s.f[x].contact - s.f[y].contact);
  for (const i of due) {
    const a = s.f[i], b = s.f[1 - i], k = a.w[a.kind]; if (a.mode !== 'strike') continue;
    if (b.mode === 'strike') { // both committed: blades meet if neither could have seen the other's in time
      const unseen = D.net.clash_unseen ? delays[1 - i] : 0;
      if (Math.abs(b.contact - a.contact) <= ticks(D.hit.clash_ms) || b.committed - a.committed <= unseen && b.committed >= a.committed) { for (const f of [a, b]) go(f, 'clash', t, ticks(D.hit.clash_rest_ms)); s.ev.push({ e: 'clash' }); continue; }
    }
    const v = a.seen;
    if (v.guard && apart(v.gdir, a.dir) <= k.zone * b.w.guard_zone_pct / 100) {
      if (v.parry) { b.stam = Math.min(D.stamina.max * 100, b.stam + D.stamina.parry_back * 100); b.answer = true; go(a, 'open', t, ticks(D.guard.parried_open_ms)); s.ev.push({ e: 'parry', by: 1 - i }); }
      else { spend(D, b, k.block_cost, t); go(a, 'recover', t, Math.floor(ticks(k.recover_ms) * 100 / weak(D, a, 'leg')));
        if (b.stam === 0) { go(b, 'open', t, ticks(D.stamina.empty_open_ms)); b.guard = false; b.dropped = t; } s.ev.push({ e: 'block', by: 1 - i }); }
      continue;
    }
    const part = partOf(a.kind, a.dir);
    let dmg = k.damage * 100 * D.parts[part] / 100 * a.tier.damage / 100 * b.tier.taken / 100 * weak(D, a, 'arm') / 100;
    if (v.open) dmg = dmg * D.open_damage_pct / 100;
    dmg = Math.floor(dmg); const before = b.life; b.life -= dmg; b.wear[part] += dmg; b.hits++;
    if (t - (a.hitAt ?? -999) < 40) s.ev.push({ e: 'trade' }); b.hitAt = t;
    s.ev.push({ e: 'hit', by: i, dmg, before, part, open: v.open });
    go(a, 'recover', t, ticks(k.recover_ms) >> 1);
    if (b.mode !== 'strike' || D.hit.stops_committed) { go(b, 'stagger', t, ticks(D.hit.stagger_ms)); b.guard = false; b.dropped = t; }
    if (b.life <= 0) { s.over = true; s.winner = i; return s; }
  }
  return s;
}
export const start = (D, a, b) => ({ t: 0, f: [a, b], ev: [], over: false, winner: -1 });
