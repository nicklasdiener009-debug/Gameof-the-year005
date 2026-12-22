// Many teams over many weeks in one matchmaking region. node sim.mjs [seeds]   (needs eq.jsonl from equilibrium.mjs)
import fs from 'node:fs'; import { fileURLToPath } from 'node:url';
import { rng, raidHour, payoff } from './engine.mjs'; import { DATA, LEVELS, KIT, wallFor, patch } from './equilibrium.mjs';
const here = (f) => new URL(f, import.meta.url);
export const MIX = {}; if (fs.existsSync(here('./eq.jsonl'))) for (const l of fs.readFileSync(here('./eq.jsonl'), 'utf8').trim().split('\n')) { const o = JSON.parse(l); if (o.counter) MIX[o.level + o.n] = o.mix; }
export const pct = (a, p) => { if (!a.length) return NaN; const b = [...a].sort((x, y) => x - y); return b[Math.min(b.length - 1, Math.floor(p * b.length))]; };
const mean = (a) => a.reduce((x, y) => x + y, 0) / Math.max(1, a.length);

// Teams that signed up for the same hour become raiding rings. Each step loosens the skill limit. Returns lists of teams.
export function matchRings(list, D, hour) {
  const M = D.rules.match, rings = [], left = new Set([...list].sort((a, b) => a.rating - b.rating || a.id - b.id));
  const seen = (a, b) => (a.met[b.id] ?? -1e9) > hour - M.samePairDays * 24;
  for (const gap of M.skillGapSteps) for (const size of [3, 2]) for (const a of [...left]) {
    if (!left.has(a)) continue; const ring = [a];
    for (const b of left) { if (ring.length === size) break; if (b !== a && ring.every((c) => Math.abs(c.stage - b.stage) <= (M.stageGapMax ?? 0) && (M.stageGapMax ? Math.min(c.stage, b.stage) >= 3 : true) && Math.abs(c.n - b.n) <= M.sizeGapMax && Math.abs(c.rating - b.rating) <= gap && !seen(c, b))) ring.push(b); }
    if (ring.length === size && (size === 3 || M.mutualAllowedBelowTeams)) { ring.forEach((x) => { left.delete(x); ring.forEach((y) => { if (y !== x) { x.met[y.id] = hour; (x.metCount ??= {})[y.id] = (x.metCount?.[y.id] ?? 0) + 1; } }); }); rings.push(ring); }
  }
  return { rings, left: [...left] };
}
export function world(D, seed, o = {}) {
  const S = D.sim, rnd = rng(seed), N = o.teams ?? S.teams, weeks = o.weeks ?? S.weeks, open = D.rules.opening;
  const gauss = () => { let x = 0; for (let i = 0; i < 6; i++) x += rnd(); return (x - 3) * 1.414; }, wpick = (w) => { let x = rnd() * w.reduce((a, b) => a + b, 0); for (let i = 0; i < w.length; i++) if ((x -= w[i]) < 0) return i; return 0; };
  const T = Array.from({ length: N }, (_, id) => { const n = wpick(S.sizeWeights) + 1, skill = 50 + gauss() * S.skillSpread; return { id, n, skill, rating: skill + gauss() * S.ratingNoise, fun: S.funMean + gauss() * S.funSpread, days: S.playDaysPerWeek[0] + Math.floor(rnd() * (S.playDaysPerWeek[1] - S.playDaysPerWeek[0] + 1)), start: S.startProgress[0] + rnd() * (S.startProgress[1] - S.startProgress[0]), prog: 0, hours: 0, elig: 0, met: {}, sinceOpen: 0, bonus: 0, share: 0, raids: 0, lost: 0, signed: 0, matched: 0, unRow: 0, weeksSigned: new Set(), weeksElig: new Set(), trick: false, free: 0, loss: 0, won: 0, onRaid: 0, stage: 1 }; });
  for (const t of T) t.prog = t.start; o.setup?.(T, rnd);
  const byHour = Array.from({ length: 24 }, () => ({ signed: 0, matched: 0, good: 0 })), log = { suffered: 0, stolen: 0, siteRaids: 0, siteWins: 0 };
  for (let day = 0; day < weeks * 7; day++) {
    const wk = Math.floor(day / 7), we = day % 7 >= 5;
    for (const t of T) { t.today = rnd() < Math.min(1, t.days / 7 * (we ? S.weekendFactor : 1)); t.sess = wpick(S.activityByHour); t.len = S.sessionHours[0] + Math.floor(rnd() * (S.sessionHours[1] - S.sessionHours[0] + 1)); if (t.trick) t.sess = 3 + Math.floor(rnd() * 3); if (t.friend && t.id === 1) { t.today = T[0].today; t.sess = T[0].sess; t.len = T[0].len; } t.lostToday = 0; t.raidsToday = 0; t.wish = null; if (t.today) { t.sinceOpen++; if (t.bonus > 0) t.bonus--; } }
    for (let h = 0; h < 24; h++) {
      const want = [];
      for (const t of T) {
        if (!t.today || (h - t.sess + 24) % 24 >= t.len) continue;
        t.stage = S.stageAtHours.filter((x) => t.prog >= x).length;
        const can = t.stage >= D.rules.signup.minStage && t.prog >= D.rules.signup.newTeamPlayedHours && t.raidsToday < D.rules.signup.maxRaidsSufferedPerDay;
        if (can) t.weeksElig.add(wk);
        if (can && t.wish === null) { // decide once a day, at the hour the session starts
          const late = t.stage >= open.tierFrom, w = S.machineSpeedWeight, playedH = mean(S.sessionHours);
          const keep = open.mode === 'slowdown' && late ? (t.sinceOpen >= open.afterPlayedDays ? (1 - D.tierSpeedPct[2] / D.tierSpeedPct[3]) * w * playedH * open.afterPlayedDays : 0) : open.mode === 'bonus' && t.bonus <= 1 ? open.bonusSpeedPct / 100 * w * playedH * open.bonusPlayedDays : 0;
          const net = t.fun - S.timeCostHours + 0.4 + keep + (t.skill - 50) * 0.01 - 0.25 * t.raidsToday; t.wish = rnd() < 1 / (1 + Math.exp(-net / S.softness));
          if (t.trick) t.wish = true;
        }
        if (can && t.wish && h % (o.poolHours ?? 1) === 0) { t.wish = false; want.push(t); t.signed++; t.weeksSigned.add(wk); byHour[h].signed++; continue; }
        build(t, 1);
      }
      if (!want.length) continue;
      const { rings, left } = matchRings(want, D, day * 24 + h);
      for (const t of left) { build(t, 1); t.unRow++; if (t.unRow <= D.rules.signup.unmatchedCountsMaxInRow || o.unmatchedAlways) { opened(t, 1); t.free++; } }
      for (const ring of rings) {
        const teams = ring.map((t) => {
          let n = 0; for (let i = 0; i < t.n; i++) if (rnd() * 100 < S.presentPct) n++; n = Math.max(n, Math.ceil(t.n / 2), t.n > 1 ? Math.min(2, t.n) : 1);
          const al = S.alarmByStage[t.stage], lv = al[wpick(al.map((x) => x[1]))][0], mix = MIX[lv + n]; let x = rnd(), s = mix[0]; for (const m of mix) if ((x -= m[3]) < 0) { s = m; break; }
          t.lv = lv; return { skills: Array(n).fill(t.skill), site: s[0], outer: s[1], back: s[2], tools: new Set(LEVELS[lv]), raiderTools: new Set(KIT[lv].slice(0, n)), wallHealth: wallFor(lv, D), fed: rnd() < 0.95, pullPct: 100, partSafe: t.lostToday >= D.rules.raid.maxPartsLostPerDay };
        });
        const res = raidHour(teams, D, rnd);
        const D0 = { ...D, sim: { ...S, leaveBonusHours: 0 } };
        ring.forEach((t, i) => { const r = res[i], v = payoff(r, teams[i], D0); t.prog += v; t.onRaid++; t.hours++; t.matched++; t.unRow = 0; byHour[h].matched++; t.raidsToday++;
          const raidedBy = res[(i - 1 + ring.length) % ring.length], by = teams[(i - 1 + ring.length) % ring.length]; if (by.site + by.outer > 0) t.raids++; t.lost += r.partLost; t.lostToday += r.partLost; t.loss += r.partLost * S.partHours + r.sackLost; t.won += r.part * S.partHours + r.hours; log.siteRaids += r.siteRaid; log.siteWins += r.part;
          if (ring.every((u) => u.stage === t.stage && Math.abs(u.n - t.n) <= 1 && Math.abs(u.skill - t.skill) <= 15)) byHour[h].good++;
          opened(t, (teams[i].site + teams[i].outer) / teams[i].skills.length); });
      }
    }
  }
  function opened(t, share) { if (share <= 0) return; t.share = share; t.bonus = open.bonusPlayedDays; t.sinceOpen = 0; }
  function build(t, h) {
    const late = t.stage >= open.tierFrom, w = S.machineSpeedWeight; let f = 1;
    if (open.mode === 'bonus' && t.bonus > 0 && t.stage >= 3) f += open.bonusSpeedPct / 100 * t.share * w;
    if (open.mode === 'slowdown' && late && t.sinceOpen > open.afterPlayedDays) f -= (1 - D.tierSpeedPct[2] / D.tierSpeedPct[3]) * w;
    t.prog += h * f; t.hours += h;
  }
  return { T, byHour, log, weeks };
}
export function summary(runs) {
  const T = runs.flatMap((r) => r.T), E = T.filter((t) => t.weeksElig.size >= 3), rel = (t) => (t.prog - t.start) / Math.max(1, t.hours), q = (f, a = E) => [pct(a.map(f), 0.05), pct(a.map(f), 0.5), pct(a.map(f), 0.95)].map((x) => +x.toFixed(3));
  const camp = (t) => t.weeksSigned.size / t.weeksElig.size < 0.25, peaceful = E.filter((t) => t.fun < pct(E.map((x) => x.fun), 0.3)), week = (t, x) => x / t.weeksElig.size;
  const sum = (f) => runs.reduce((a, r) => a + f(r), 0), hrs = Array.from({ length: 24 }, (_, h) => { const g = (k) => sum((r) => r.byHour[h][k]); return { h, signedPerHour: +(g('signed') / runs.length / runs[0].weeks / 7).toFixed(2), matched: +(g('matched') / Math.max(1, g('signed'))).toFixed(2), good: +(g('good') / Math.max(1, g('matched'))).toFixed(2) }; });
  const sg = sum((r) => r.byHour.reduce((a, x) => a + x.signed, 0)), mt = sum((r) => r.byHour.reduce((a, x) => a + x.matched, 0)), gd = sum((r) => r.byHour.reduce((a, x) => a + x.good, 0));
  return { teams: E.length, camping: +(E.filter(camp).length / E.length).toFixed(3), hopeless: E.filter((t) => rel(t) < 0.6).length / E.length, progressPerHour: q(rel), solo: q(rel, E.filter((t) => t.n === 1)), weak: q(rel, E.filter((t) => t.skill < 40)), strong: q(rel, E.filter((t) => t.skill > 60)), peaceful: q(rel, peaceful),
    raidHoursPerWeek: q((t) => week(t, t.matched)), partsLostPerWeek: q((t) => week(t, t.lost)), partsLostPerWeekOfThoseWhoRaid: q((t) => week(t, t.lost), E.filter((t) => !camp(t))), siteRaidSuccess: +(sum((r) => r.log.siteWins) / sum((r) => r.log.siteRaids)).toFixed(3), lossPerRaidHour: +(mean(E.filter((t) => t.matched).map((t) => t.loss / t.matched))).toFixed(3), theftShareOfProgress: q((t) => (t.loss - t.won) / t.hours), solosTheft: q((t) => (t.loss - t.won) / t.hours, E.filter((t) => t.n === 1)), weakTheft: q((t) => (t.loss - t.won) / t.hours, E.filter((t) => t.skill < 40)), hoursPlayedPerPartLost: +(E.reduce((a, t) => a + t.hours, 0) / Math.max(1, E.reduce((a, t) => a + t.lost, 0))).toFixed(1), matched: +(mt / sg).toFixed(3), good: +(gd / mt).toFixed(3), hrs };
}
if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const seeds = +(process.argv[2] ?? 6), out = {}, B = patch(DATA, {});
  const V = { bonus: {}, slowdown: { 'rules.opening.mode': 'slowdown' }, neither: { 'rules.opening.mode': 'none' }, bonusNoGoods: { 'rules.raid.sackHours': 0, 'rules.raid.outerSackHours': 0, 'rules.raid.outerStashHours': 0 }, slowdownHeavy: { 'rules.opening.mode': 'slowdown', 'sim.machineSpeedWeight': 0.6 }, bonusHeavy: { 'sim.machineSpeedWeight': 0.6 } };
  for (const [k, p] of Object.entries(V)) { const D = patch(B, p); out[k] = summary(Array.from({ length: seeds }, (_, i) => world(D, 1000 + i))); const { hrs, ...x } = out[k]; console.log(k, JSON.stringify(x)); }
  out.population = {}; for (const n of [25, 50, 100, 200, 400, 800, 1600]) { const s = summary(Array.from({ length: Math.max(1, Math.ceil(seeds * 100 / n)) }, (_, i) => world(B, 5000 + i, { teams: n, weeks: 6 }))); out.population[n] = { matched: s.matched, good: s.good, hrs: s.hrs }; const band = (a, b) => { const z = s.hrs.filter((x) => x.h >= a && x.h < b), w = z.reduce((c, x) => c + x.signedPerHour, 0); return (100 * z.reduce((c, x) => c + x.matched * x.signedPerHour, 0) / w).toFixed(0) + '%'; }; console.log('teams', n, 'matched', s.matched, 'good', s.good, 'night 2-8', band(2, 8), 'morning 8-13', band(8, 13), 'afternoon 13-18', band(13, 18), 'evening 18-23', band(18, 23)); }
  // what helps a small game
  out.small = {}; for (const [k, p, o] of [['as designed', {}, {}], ['raids every 2nd hour', {}, { poolHours: 2 }], ['raids every 3rd hour', {}, { poolHours: 3 }], ['stage may differ by 1', { 'rules.match.stageGapMax': 1 }, {}], ['skill up to 40 apart', { 'rules.match.skillGapSteps': [10, 15, 25, 40] }, {}], ['same pair after 2 days', { 'rules.match.samePairDays': 2 }, {}], ['all four', { 'rules.match.stageGapMax': 1, 'rules.match.skillGapSteps': [10, 15, 25, 40], 'rules.match.samePairDays': 2 }, { poolHours: 2 }]])
    for (const n of [50, 200]) { const s = summary(Array.from({ length: Math.ceil(seeds * 100 / n) }, (_, i) => world(patch(B, p), 7000 + i, { teams: n, weeks: 6, ...o }))); (out.small[k] ??= {})[n] = { matched: s.matched, good: s.good }; console.log(n, k, 'matched', s.matched, 'good', s.good); }
  fs.writeFileSync(here('./results.json'), JSON.stringify(out, null, 1));
}
