// Tries to abuse the raid rules, under the suggested and the improved rules. node abuse.mjs [seeds]
import { writeFileSync } from 'node:fs';
import { simulate, measure, checkBands, data, pct } from './sim.mjs';
import { newWorld, applyEvent, rulesFor, whyNotRaid, audit } from './rules.mjs';
const DAY = 86400, seeds = Number(process.argv[2] ?? 150), out = {};
const avg = (x) => x.reduce((a, b) => a + b, 0) / x.length;

// Team 0 under a cast, compared with the same team in the same world under another cast.
function victim(ruleset, cast, base = null, n = 5, extra = {}) {
  const raids = [], lost = [], rel = [], wasted = [], losses = [], sevenDay = [];
  for (let i = 1; i <= seeds; i++) {
    const a = simulate(i, n, { ruleset, cast, ...extra }).teams[0], b = simulate(i, n, { ruleset, cast, ...extra, raids: false }).teams[0];
    raids.push(a.hist.length / data.simModel.weeks); lost.push(1 - a.P / b.P); wasted.push(a.wasted / data.simModel.weeks); losses.push(a.losses);
    sevenDay.push(Math.max(0, ...a.hist.map((x) => a.hist.filter((y) => y >= x && y < x + 7 * DAY).length)));
    if (base) rel.push(a.P / simulate(i, n, { ruleset, cast: base, ...extra }).teams[0].P);
  }
  const r = (x) => +x.toFixed(3);
  return { raidsPerWeek: r(avg(raids)), raidsPerWeekP95: r(pct(raids, 0.95)), mostRaidsIn7Days: Math.max(...sevenDay), coresLost: r(avg(losses)), progressLost: r(avg(lost)), progressLostP95: r(pct(lost, 0.95)), emptyEveningsPerWeek: r(avg(wasted)), ...(base ? { progressAgainstHonestTeam: r(pct(rel, 0.5)) } : {}) };
}
const T = (temper, o = {}) => ({ temper, ...o }), wolves = { 1: T('aggressive'), 2: T('aggressive'), 3: T('aggressive'), 4: T('aggressive') };

// Friends raid a willing team as often as the rules allow. How much of the time can no outsider raid that team, and what does the group earn?
function friends(ruleset, k, throwFight) {
  const R = rulesFor(data, ruleset), s = newWorld(); let id = 0, now = 0; const send = (type, d = {}) => applyEvent(s, { id: ++id, now, type, ...d }, R);
  const names = ['v', 'out', ...Array.from({ length: k }, (_, i) => 'f' + i)];
  for (const t of names) { send('registerTeam', { team: t }); for (let i = 0; i < 3; i++) send('join', { team: t, player: t + i }); send('report', { team: t, strength: 10, stage: 3, activity: Array(168).fill(300) }); for (let i = 0; i < 4; i++) send('openSite', { team: t, distance: 500 }); }
  now = 15 * DAY; const start = now; for (const t of names) for (let i = 0; i < 3; i++) send('presence', { player: t + i, online: true });
  let blocked = 0, hours = 0, raids = 0, group = 0; const day = {}; const C = R.core.costSiteHours;
  for (; now < start + 98 * DAY; now += 3600) {
    send('tick'); if (hours % 24 === 0) for (const t of names) send('deliver', { team: t, seals: R.seals.perActiveDay });
    for (const f of names.slice(2)) if (send('declare', { team: f, target: 'v', site: 0 }).ok) { group -= R.seals.raidCost * R.seals.siteHoursPerSeal; const r = s.raids[s.nextId - 1]; send('chooseSlot', { raid: r.id, team: 'v', slot: 0 }); day[r.id] = f; break; }
    for (const r of Object.values(s.raids)) if (r.state === 'slotChosen' && now >= r.startAt) {
      const f = day[r.id]; send('muster', { raid: r.id, player: f + 0 }); send('muster', { raid: r.id, player: f + 1 }); send('muster', { raid: r.id, player: 'v0' }); send('muster', { raid: r.id, player: 'v1' }); const keep = now; now = r.startAt + R.schedule.musterSeconds; send('tick');
      if (r.state === 'active') { raids++; if (throwFight) { send('pickup', { raid: r.id, player: f + 0 }); now += 200; for (const p of [0, 1]) send('raiderDown', { raid: r.id, player: f + p }); now += 30; send('tick'); }
        else { send('pickup', { raid: r.id, player: f + 0 }); now += Math.ceil(4000 / R.raid.carrierSpeed) > 800 ? 200 : 0; send('reachExit', { raid: r.id, player: f + 0 }); if (r.result === 'extracted') { group += C * R.core.thiefUseShare - C * (1 - R.core.rebuildDiscount); send('salvageCore', { team: f, core: r.core }); send('buildCore', { team: 'v', site: 0 }); } } }
      now = Math.max(keep, 0);
      if (now < s.now) now = Math.ceil(s.now / 3600) * 3600;
    }
    hours++; if (whyNotRaid(s, 'out', 'v', 1, { ...R, seals: { ...R.seals, raidCost: 0 } })) blocked++;
  }
  audit(s); return { raids, shareOfTimeSafeFromOthers: +(blocked / hours).toFixed(2), groupProfitSiteHours: Math.round(group) };
}

if (process.argv[2] === 'friends') { for (const rs of ['suggested', 'improved']) for (const a of [[1, false], [1, true], [3, false], [3, true]]) console.log(rs, a, friends(rs, ...a)); process.exit(); }
for (const rs of ['suggested', 'improved']) {
  const o = out[rs] = {};
  o.allianceOf2 = victim(rs, { 0: T('trader'), 1: T('alliance', { target: 0 }), 2: T('alliance', { target: 0 }) });
  o.allianceOf4 = victim(rs, { 0: T('trader'), 1: T('alliance', { target: 0 }), 2: T('alliance', { target: 0 }), 3: T('alliance', { target: 0 }), 4: T('alliance', { target: 0 }) });
  o.allianceOf4SameHours = victim(rs, { 0: T('trader'), 1: T('alliance', { target: 0 }), 2: T('alliance', { target: 0 }), 3: T('alliance', { target: 0 }), 4: T('alliance', { target: 0 }) }, null, 5, { model: { sameRegionShare: 1 } });
  o.oneFriendWins = friends(rs, 1, false); o.oneFriendLosesOnPurpose = friends(rs, 1, true); o.threeFriendsLoseOnPurpose = friends(rs, 3, true);
  o.neverShowsUpToDefend = victim(rs, { 0: T('trader', { dodge: true }), ...wolves }, { 0: T('trader'), ...wolves });
  o.awkwardSlot = victim(rs, { 0: T('trader', { awkward: true }), ...wolves }, { 0: T('trader'), ...wolves });
  o.declaresAndStaysAway = victim(rs, { 0: T('trader'), 1: T('alliance', { target: 0, noShow: true }), 2: T('trader'), 3: T('trader'), 4: T('trader') });
  o.buildsHalfToStayWeak = victim(rs, { 0: T('trader', { buildShare: 0.5 }), ...wolves }, { 0: T('trader'), ...wolves });
  const B = (k) => checkBands(measure(seeds, 5, { ruleset: rs, ...k })).filter((x) => !x.ok).map((x) => `${x.band}=${x.value?.toFixed(3)}`);
  if (rs === 'improved') o.bandsThatFailWhen = {
    everyTeamIsAggressive: B({ cast: { 0: T('aggressive'), ...wolves } }), factoriesStopWhenOffline: B({ model: { offlineOutput: 0 } }), factoriesStopWhenOffline_coreCosts25: B({ model: { offlineOutput: 0 }, patch: { core: { costSiteHours: 25 }, seals: { siteHoursPerSeal: 0.17 } } }), halfInOtherTimeZones: B({ model: { sameRegionShare: 0.5 } }),
    skillMattersMore: B({ model: { duelWinCurve: [[0, 0.5], [0.5, 0.72], [1, 0.87], [1.5, 0.95], [2, 0.98], [4, 0.995]] } }), skillMattersLess: B({ model: { duelWinCurve: [[0, 0.5], [1, 0.6], [2, 0.7], [4, 0.8]] } }),
    strongHomeSide: B({ model: { homeAdvantage: 0.6 } }), raidedTeamsRefuseTradeForTwoWeeks: B({ model: { tradeAfterRaid: 0.4, tradeSourSeconds: 1209600 } }), halfOutputWithoutCore: B({ patch: { core: { emergencyOutput: 0.5 } } }), noRebuildDiscount: B({ patch: { core: { rebuildDiscount: 0 } } }),
  };
}
writeFileSync(new URL('./abuse-results.json', import.meta.url), JSON.stringify({ seeds, ...out }, null, 1)); console.log(JSON.stringify(out, null, 0).replaceAll('},', '},\n'));
