// Simulates worlds of 4 and 5 teams on top of the real raid rules. Seeded; no clock and no Math.random.
// node sim.mjs [seeds]   prints the comparison and writes results.json
import { readFileSync, writeFileSync } from 'node:fs';
import { newWorld, applyEvent, rulesFor, whyNotRaid, workingSites, audit, mergeRules } from './rules.mjs';

const here = (f) => new URL(f, import.meta.url);
export const data = JSON.parse(readFileSync(here('./raid.data.json'), 'utf8'));
export const M0 = data.simModel;
const H = 3600;

export function rngFrom(seed) {
  let a = (seed ^ 0x9e3779b9) >>> 0;
  return () => { a = (a + 0x6d2b79f5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
}
const gauss = (r) => { let x = 0; for (let i = 0; i < 12; i++) x += r(); return x - 6; };
export function duelWin(gap, curve) { // chance that the better side wins, looked up in the data table
  const g = Math.abs(gap), last = curve[curve.length - 1]; let p = last[1];
  for (let i = 1; i < curve.length; i++) if (g <= curve[i][0]) { const [x0, y0] = curve[i - 1], [x1, y1] = curve[i]; p = y0 + ((y1 - y0) * (g - x0)) / (x1 - x0); break; }
  return gap >= 0 ? p : 1 - p;
}

function makeTeams(seed, n, M) {
  const r = rngFrom(seed * 7919 + n), hours = M.weeks * 168, teams = [];
  for (let i = 0; i < n; i++) {
    let x = r(), temper = 'balanced'; for (const [k, w] of Object.entries(M.temperamentWeights)) { if (x < w) { temper = k; break; } x -= w; }
    const tz = r() < M.sameRegionShare ? Math.floor(r() * 3) - 1 : [-8, -5, -6, 8, 5][Math.floor(r() * 5)], size = 2 + Math.floor(r() * 4), base = gauss(r) * 0.6, players = [];
    for (let k = 0; k < size; k++) {
      const weekly = M.weeklyHoursMedian * Math.exp(M.weeklyHoursSpread * gauss(r)), len = 2 + Math.floor(r() * 2), pDay = Math.min(1, weekly / 7 / len), start = 17 + Math.floor(r() * 4);
      const on = new Uint8Array(hours), hist = new Float64Array(168);
      for (let d = 0; d < M.weeks * 7; d++) if (r() < pDay) { const h0 = d * 24 + ((start - tz + 24) % 24) + (r() < 0.25 ? 1 : 0); for (let h = h0; h < Math.min(hours, h0 + len); h++) { on[h] = 1; hist[h % 168] += 1 / M.weeks; } }
      players.push({ id: `t${i}p${k}`, skill: base + gauss(r) * 0.6, on, hist });
    }
    const act = Array.from({ length: 168 }, (_, h) => Math.round(100 * players.reduce((s, p) => s + p.hist[h], 0)));
    teams.push({ id: `t${i}`, temper, players, act });
  }
  return teams;
}

// opts: ruleset, patch (rules), model (simModel), raids:false, cast: {teamIndex:{temper,dodge,awkward,noShow,target,buildShare}}
export function simulate(seed, nTeams, opts = {}) {
  const M = opts.model ? mergeRules(M0, opts.model) : M0, R = mergeRules(rulesFor(data, opts.ruleset ?? 'improved'), opts.patch);
  const T = makeTeams(seed, nTeams, M), r = rngFrom(seed * 104729 + 17), geo = rngFrom(seed * 31 + 5), hours = M.weeks * 168, s = newWorld();
  const raidsOn = opts.raids !== false;
  let eid = 0, now = 0, allFx = [];
  const send = (type, d = {}, at = now) => { at = Math.max(at, now); const x = applyEvent(s, { id: ++eid, now: at, type, ...d }, R); now = at; allFx.push(...x.effects); return x; };
  T.forEach((t, i) => {
    Object.assign(t, opts.cast?.[i] ?? {}); t.H = 0; t.P = 0; t.debt = 0; t.debtSite = -1; t.build = 0; t.hist = []; t.recover = []; t.net = 0; t.raidHrs = 0; t.atkHrs = 0; t.atk = 0; t.playHrs = 0; t.sour = {}; t.wasted = 0; t.losses = 0; t.wins = 0; t.fought = 0;
    send('registerTeam', { team: t.id }); for (const p of t.players) send('join', { team: t.id, player: p.id }); send('report', { team: t.id, activity: t.act });
  });
  const byId = Object.fromEntries(T.map((t) => [t.id, t])), stat = { fought: 0, stolen: 0, undefended: 0, forfeits: 0, noShows: 0, cancelled: 0, timeouts: 0 };
  const cap = (t) => M.capacityStart + M.capacityPerBuildHour * t.H, siteOut = (t) => cap(t) / Math.max(1, s.teams[t.id].sites.length);
  const attends = (p, h) => { const x = p.hist[h % 168] > 0.15 ? M.attendInWindow : [1, 2, 3].some((k) => p.hist[(h + k) % 168] > 0.15 || p.hist[(h + 168 - k) % 168] > 0.15) ? M.attendNear : M.attendFar; return r() < x; };
  const dist = () => R.raid.exitDistanceMetres[0] + Math.floor(geo() * (R.raid.exitDistanceMetres[1] - R.raid.exitDistanceMetres[0]));

  function settle() { // money side of what the rules decided
    for (const f of allFx.splice(0)) {
      if (f.type === 'tribute') { const d = byId[f.from], a = byId[f.to], u = f.share * R.core.costSiteHours * siteOut(d); d.P -= u; a.P += u * f.toRaidersShare; a.net += u * f.toRaidersShare; }
      if (f.type === 'coreMoved') {
        const d = byId[f.from], a = byId[f.to], unit = R.core.costSiteHours * Math.min(siteOut(d), siteOut(a)), u = unit * R.core.thiefUseShare;
        a.P += u; a.net += u; d.losses++; a.wins++; send('salvageCore', { team: f.to, core: f.core });
      }
      if (f.type === 'raidEnded') {
        const x = s.raids[f.raid], d = byId[x.defender], a = byId[x.attacker];
        if (f.result === 'attackerNoShow') { stat.noShows++; d.wasted++; }
        else { d.hist.push(x.endedAt); if (f.result === 'forfeit') { stat.forfeits++; a.P += a.paid; a.net += a.paid; } (a.souredBy ??= {})[d.id] = a.sour[d.id] = d.sour[a.id] = x.endedAt + M.tradeSourSeconds; }
      }
      if (f.type === 'raidCancelled') { stat.cancelled++; const a = byId[s.raids[f.raid].attacker]; if (f.refund) { a.P += a.paid; a.net += a.paid; } }
    }
  }
  function runRaid(raid, h) {
    const a = byId[raid.attacker], d = byId[raid.defender], imm = R.schedule.mode === 'immediate', pick = (t) => t.players.filter((p) => (imm ? p.on[h] : attends(p, h))).sort((x, y) => y.skill - x.skill);
    const A = a.noShow ? [] : pick(a), D = d.dodge ? [] : pick(d);
    for (const p of [...A, ...D]) { send('presence', { player: p.id, online: true }); send('muster', { raid: raid.id, player: p.id }); }
    const back = () => { for (const p of [...A, ...D]) send('presence', { player: p.id, online: false }); };
    send('tick', {}, raid.startAt + R.schedule.musterSeconds);
    if (raid.state !== 'active') { settle(); return back(); }
    const up = Object.keys(raid.raiders), df = Object.keys(raid.defenders), sk = (id) => byId[id.split('p')[0]].players.find((p) => p.id === id).skill;
    stat.fought++; a.fought++; const t0 = now;
    for (const [t, l, hrs] of [[a, up, M.raidHoursPerRaider], [d, df, M.raidHoursPerDefender]]) { t.H = Math.max(0, t.H - l.length * hrs * (t.buildShare ?? 1)); t.raidHrs += l.length * hrs; if (t === a) { a.atkHrs += l.length * hrs; a.atk++; } }
    let ai = 0, clock = M.approachSeconds[0] + Math.floor(r() * (M.approachSeconds[1] - M.approachSeconds[0]));
    const fight = (did) => { while (ai < up.length) { clock += M.duelSeconds; if (r() < duelWin(sk(up[ai]) - sk(did) - M.homeAdvantage, M.duelWinCurve)) return true; send('raiderDown', { raid: raid.id, player: up[ai++] }, t0 + clock); if (raid.state === 'ended') return false; } return false; };
    let ok = df.length ? df.every((x) => fight(x)) : r() < M.emptyBaseSuccess;
    if (ok && clock < R.schedule.raidSeconds) {
      send('pickup', { raid: raid.id, player: up[ai] }, t0 + clock);
      const chasers = df.slice(0, Math.ceil(df.length * M.chaserShare));
      for (const c of chasers) if (R.raid.defenderLives > 1 && r() < M.chaseCatchChance) {
        if (!fight(c)) { ok = false; break; }
        if (raid.state === 'coreDropped') send('pickup', { raid: raid.id, player: up[ai] }, t0 + clock);
      }
      if (ok) { clock += Math.ceil(s.teams[d.id].sites[raid.site].distance / R.raid.carrierSpeed); if (clock < R.schedule.raidSeconds) send('reachExit', { raid: raid.id, player: raid.carrier }, t0 + clock); else stat.timeouts++; }
    }
    if (raid.state !== 'ended') send('tick', {}, raid.endsAt);
    if (raid.result === 'extracted') { stat.stolen++; if (!df.length) stat.undefended++; }
    settle(); back();
  }
  // Players know who is around at their own hours, and do not pay to fight a team they never meet.
  const overlap = (a, d) => { let x = 0; for (let h = 0; h < 168; h++) x += Math.min(a.act[h], d.act[h]) / 100; return x; };
  const sealValue = (t) => R.seals.raidCost * R.seals.siteHoursPerSeal * siteOut(t);
  function consider(t, h) {
    let want = M.raidDesirePerWeek[t.temper] / 7; if (r() >= want) return;
    const cands = [];
    for (const d of T) if (d !== t && !(t.temper === 'alliance' && d.temper === 'alliance') && !(t.target !== undefined && T[t.target] !== d)) {
      if (R.schedule.mode !== 'immediate' && overlap(t, d) < M.minWeeklyOverlapHours) continue;
      const sites = s.teams[d.id].sites.map((_, i) => i).filter((i) => s.teams[d.id].sites[i].core); if (!sites.length) continue;
      const site = sites[Math.floor(r() * sites.length)], rev = s.revenge[t.id + '>' + d.id] !== undefined && !whyNotRaid(s, t.id, d.id, site, R, { revenge: true });
      if (!rev && whyNotRaid(s, t.id, d.id, site, R)) continue;
      const avg = (x) => x.players.reduce((q, p) => q + p.skill, 0) / x.players.length, p = 0.3 + 0.2 * (avg(t) - avg(d));
      const ev = p * R.core.costSiteHours * R.core.thiefUseShare * Math.min(siteOut(d), siteOut(t)) - (rev ? 0 : sealValue(t));
      cands.push({ d, site, rev, ev, cap: cap(d) });
    }
    if (!cands.length) return;
    if (t.temper === 'bully') cands.sort((x, y) => x.cap - y.cap); else cands.sort((x, y) => (y.rev - x.rev) || y.ev - x.ev);
    const c = cands[0]; if ((t.temper === 'balanced' || t.temper === 'trader') && c.ev <= 0) return;
    const x = send('declare', { team: t.id, target: c.d.id, site: c.site, revenge: c.rev }); if (!x.ok) return;
    const raid = s.raids[s.nextId - 1]; t.paid = c.rev ? 0 : sealValue(t); t.P -= t.paid; t.net -= t.paid;
    if (R.schedule.mode === 'immediate') return runRaid(raid, h);
    const near = (tm, at) => tm.act[Math.floor(at / H) % 168]; let bi = 0;
    raid.slots.forEach((q, i) => { const v = c.d.awkward ? -near(t, q) : near(c.d, q), w = c.d.awkward ? -near(t, raid.slots[bi]) : near(c.d, raid.slots[bi]); if (v > w) bi = i; });
    if (r() < 0.8) send('chooseSlot', { raid: raid.id, slot: bi, team: c.d.id });
  }

  for (let h = 0; h < hours; h++) {
    if (now < h * H) now = h * H;
    for (const x of Object.values(s.raids)) if (x.state === 'declared' && x.chooseBy <= now) send('tick'); else if (x.state === 'slotChosen' && x.startAt <= now) runRaid(x, h);
    settle();
    for (const [k, x] of Object.entries(s.raids)) if (x.state === 'ended' || x.state === 'cancelled') delete s.raids[k];
    for (const t of T) {
      const w = s.teams[t.id], on = t.players.reduce((q, p) => q + p.on[h], 0); t.playHrs += on;
      const live = workingSites(w), share = w.sites.length ? live / w.sites.length : 1;
      t.H += on * (t.buildShare ?? 1) * (0.5 + 0.5 * share);
      while (w.sites.length < M.siteAtTeamHours.length && t.H >= M.siteAtTeamHours[w.sites.length]) send('openSite', { team: t.id, distance: dist() });
      const one = siteOut(t); let out = 0;
      w.sites.forEach((x) => { if (x.core) out += one; else if (now - x.lostAt >= R.core.emergencyAfterSeconds) out += one * R.core.emergencyOutput; });
      if (!on) out *= M.offlineOutput; if (!live) out += on * M.handcraftSiteShare * one;
      if (raidsOn) { let g = 0; for (const o of T) if (o !== t) { const ow = s.teams[o.id]; g += (workingSites(ow) / Math.max(1, ow.sites.length)) * ((t.sour[o.id] ?? 0) > now ? M.tradeAfterRaid : 1); } const full = M.tradeGain * g / (T.length - 1); out *= 1 + full; t.soured = [...T].reduce((q, o) => q + (o !== t && t.souredBy?.[o.id] > now ? 1 : 0), 0); t.net -= one * live * M.tradeGain * t.soured * (1 - M.tradeAfterRaid) / (T.length - 1); } else out *= 1 + M.tradeGain;
      const lost = w.sites.findIndex((x) => !x.core);
      if (lost >= 0) {
        if (t.debtSite !== lost) { t.debtSite = lost; t.debt = R.core.costSiteHours * (1 - R.core.rebuildDiscount) * one; t.build = R.core.rebuildPlayerHours; }
        const pay = Math.min(out, t.debt); t.debt -= pay; out -= pay; if (t.debt <= 0) t.build -= on;
        if (t.debt <= 0 && t.build <= 0) { t.recover.push((now - w.sites[lost].lostAt) / H); send('buildCore', { team: t.id, site: lost }); t.debtSite = -1; }
      }
      t.P += out;
      if (h % 24 === 0) { const stage = M.stageAtTeamHours.filter((x) => t.H >= x).length, nowS = cap(t) * share; send('report', { team: t.id, strength: nowS, stage });
        let played = false; for (let k = Math.max(0, h - 24); k < h; k++) if (t.players.some((p) => p.on[k])) played = true; if (played) send('deliver', { team: t.id, seals: R.seals.perActiveDay }); }
      if (raidsOn && on && t.act[h % 168] >= 40 && (h % 24 === t.peak || t.peak === undefined && (t.peak = h % 24) >= 0)) consider(t, h);
    }
    settle();
  }
  audit(s);
  T.forEach((t) => { t.open = s.teams[t.id].sites.filter((x) => !x.core).length; });
  return { teams: T, stat, R, M, siteOut, state: s };
}

export const pct = (xs, p) => { if (!xs.length) return null; const a = [...xs].sort((x, y) => x - y), i = (a.length - 1) * p, k = Math.floor(i); return a[k] + (a[Math.min(k + 1, a.length - 1)] - a[k]) * (i - k); };
const sum = (xs) => xs.reduce((a, b) => a + b, 0);
export function measure(seeds, nTeams, opts = {}) {
  const v = { raids: [], gap: [], lost: [], rec: [], hopeless: 0, never: 0, gapRatio: [], time: [], teams: 0, lossRaider: [], lossOther: [], raided: 0, profit: 0, atkHrs: 0, atk: 0 }, st = {}; let build = 0, bw = 0;
  for (let i = 1 + (opts.firstSeed ?? 0); i <= seeds + (opts.firstSeed ?? 0); i++) {
    const a = simulate(i, nTeams, opts), b = simulate(i, nTeams, { ...opts, raids: false }), M = a.M;
    for (const k in a.stat) st[k] = (st[k] ?? 0) + a.stat[k];
    a.teams.forEach((t, j) => {
      v.teams++; v.raids.push(t.hist.length / M.weeks); if (t.hist.length) v.raided++;
      const g = t.hist.slice(1).map((x, k) => (x - t.hist[k]) / H); if (g.length) v.gap.push(Math.min(...g));
      const l = 1 - t.P / b.teams[j].P; v.lost.push(l); (t.atk ? v.lossRaider : v.lossOther).push(l); if (l > 1 - M.hopelessBelow) v.hopeless++; v.never += t.open;
      v.rec.push(...t.recover); v.time.push(t.raidHrs / Math.max(1, t.playHrs));
      if (t.atkHrs) { const u = a.siteOut(t); v.profit += t.net / u; v.atkHrs += t.atkHrs; build += (M.capacityPerBuildHour * M.buildValueHorizonHours / u) * t.atkHrs; bw += t.atkHrs; }
    });
    const rat = (x) => { const p = x.teams.map((t) => Math.max(t.P, 1)); return Math.max(...p) / Math.min(...p); }; v.gapRatio.push(rat(a) / rat(b));
  }
  const q = (xs) => ({ p5: pct(xs, 0.05), p50: pct(xs, 0.5), p95: pct(xs, 0.95), max: xs.length ? Math.max(...xs) : null });
  return {
    teams: v.teams, raidsPerTeamWeek: q(v.raids), shortestGapHours: { min: v.gap.length ? Math.min(...v.gap) : null, ...q(v.gap) }, raidedAtLeastOnceShare: v.raided / v.teams, progressLost: q(v.lost), progressLostRaiders: pct(v.lossRaider, 0.5), progressLostNonRaiders: pct(v.lossOther, 0.5),
    recoveryHours: q(v.rec), hopelessShare: v.hopeless / v.teams, gapGrowth: pct(v.gapRatio, 0.5), raidTimeShare: q(v.time), raiderSuccessShare: st.fought ? st.stolen / st.fought : 0,
    undefendedTheftShare: st.stolen ? st.undefended / st.stolen : 0, raidProfitVsBuilding: v.atkHrs ? v.profit / v.atkHrs / (build / bw) : 0, raidsStartedPerWorldWeek: (st.fought + st.forfeits) / seeds / M0.weeks, stats: st,
  };
}
export const targets = JSON.parse(readFileSync(here('./targets.json'), 'utf8')).bands;
export function checkBands(m) {
  return Object.entries(targets).map(([k, [lo, hi]]) => { const [a, b] = k.split('_'), x = b ? m[a][b] : m[a]; return { band: k, value: x, lo, hi, ok: x !== null && x >= lo && (hi === null || x <= hi) }; });
}
if (process.argv[1] && import.meta.url.endsWith(process.argv[1].split('/').pop())) {
  const seeds = Number(process.argv[2] ?? 300), out = {};
  for (const rs of ['none', 'suggested', 'improved']) for (const n of [4, 5]) out[`${rs}-${n}`] = measure(seeds, n, { ruleset: rs, firstSeed: 10000 }); // seeds never used while tuning
  writeFileSync(here('./results.json'), JSON.stringify({ seeds, firstSeed: 10001, results: out }, null, 1));
  const keys = Object.keys(out); console.log('band'.padEnd(26), 'target'.padEnd(14), keys.map((k) => k.padEnd(13)).join(''));
  const b = keys.map((k) => checkBands(out[k])); b[0].forEach((x, i) => console.log(x.band.padEnd(26), `${x.lo}-${x.hi ?? ''}`.padEnd(14), b.map((c) => (((c[i].value ?? NaN).toFixed(3)) + (c[i].ok ? '' : ' !')).padEnd(13)).join('')));
  for (const k of keys) console.log(k, JSON.stringify(out[k].stats), 'raiders lose', out[k].progressLostRaiders?.toFixed(3), 'others', out[k].progressLostNonRaiders?.toFixed(3), 'maxraids/wk', out[k].raidsPerTeamWeek.max.toFixed(2), 'mingap', out[k].shortestGapHours.min);
}
