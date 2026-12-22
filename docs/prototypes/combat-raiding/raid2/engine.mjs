// One raid hour. A list of teams in a ring: team i raids team i+1, so everyone attacks and can be attacked.
// Each team splits into a party for the walled site, a party for the open mines outside the wall ("outer"), and guards.
// Seeded, fixed ticks, no clock, no Math.random. All numbers come from raid2.data.json.
export function rng(seed) { let a = seed >>> 0; return () => { a = (a + 0x6D2B79F5) >>> 0; let t = Math.imul(a ^ (a >>> 15), a | 1); t = (t + Math.imul(t ^ (t >>> 7), t | 61)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
export const duelWin = (gap, F) => 1 / (1 + Math.exp(-F.slope * gap));

// team: { skills, site, outer, back (0..1 share that turns back on alarm), tools:Set, raiderTools:Set, wallHealth, fed, pullPct, hubBell, afk }
export function raidHour(teams, D, rnd, log = null) {
  const R = D.rules.raid, W = D.walls, F = D.fight, S = D.sim, T = D.tools, dt = S.tickSeconds, n = teams.length;
  const hit = (pct) => rnd() * 100 < pct, note = (...x) => log?.push(x);
  const total = S.sites.reduce((a, s) => a + s.weight, 0);
  const pickSite = () => { let x = rnd() * total; for (const s of S.sites) if ((x -= s.weight) < 0) return s; return S.sites[0]; };
  const st = teams.map((tm, i) => ({
    ps: tm.skills.map((k, j) => ({ k, h: 100, out: j < tm.site ? 'site' : j < tm.site + tm.outer ? 'outer' : null, at: 0, deaths: 0, healAt: 0, raid: null, arr: 0 })),
    stone: tm.tools.has('homing_stone') ? 1 : 0, clock: tm.tools.has('clockwork_guard') && !(teams[(i - 1 + n) % n].raiderTools.has(T.clockwork_guard.counter) && hit(T.clockwork_guard.jamPct)) ? { k: T.clockwork_guard.skill, h: 100, healAt: 0, clock: true } : null, voice: null, awayKnows: Infinity, returned: false, broken: false,
    r: { part: 0, partLost: 0, hours: 0, sackLost: 0, deaths: 0, homeDeaths: 0, kills: 0, caught: 0, homeSeconds: 0, siteRaid: tm.site > 0 ? 1 : 0, wallBroken: 0, returnedInTime: 0 },
  }));
  const raids = [];
  teams.forEach((tm, i) => { for (const kind of ['site', 'outer']) if (tm[kind] > 0) { const d = (i + 1) % n, site = pickSite();
    raids.push({ i, d, kind, site, gate: kind === 'site' ? site.gateRun : S.outerRunSeconds, ride: kind === 'site' ? site.homeRide : S.outerRideSeconds, phase: 'run', t0: S.startSpreadSeconds[0] + rnd() * (S.startSpreadSeconds[1] - S.startSpreadSeconds[0]), dist: 0, wall: 0, work: 0, need: 0, exitM: 0, known: Infinity, hinder: false }); } });
  const size = [0, ...S.sizeOutput], live = (x) => x.phase !== 'done';
  const crew = (x) => st[x.i].ps.filter((p) => p.out === x.kind);
  const eff = (p) => p.k - (100 - p.h) / 100 * F.woundPoints;
  for (let t = 0; t <= R.lengthSeconds; t += dt) {
    for (const x of raids) {
      if (!live(x) || t < x.t0) continue;
      const tm = teams[x.i], vt = teams[x.d], A = st[x.i], V = st[x.d], outer = x.kind === 'outer', att = crew(x);
      if (!att.length) { x.phase = 'done'; continue; }
      const has = (tool) => vt.tools.has(tool), works = (tool) => { const q = T[tool]; return has(tool) && hit(q.counter && tm.raiderTools.has(q.counter) ? q.counteredPct : q.detectPct); };
      const guards = V.ps.filter((p) => !p.out && p.at <= t);
      const alert = (why) => { if (x.known === Infinity) { x.known = t; note(t, 'alert', x.d, x.kind, why); } };
      const patrol = (mult) => { if (x.known === Infinity && guards.length && !vt.afk && rnd() < 1 - Math.pow(1 - S.guardNoticePerMinute, guards.length * dt / 60 * mult)) alert('seen'); };
      if (x.known < Infinity && guards.length && !vt.afk && V.awayKnows === Infinity) { V.voice ??= hit(S.voicePct); if (V.voice) V.awayKnows = t; }
      let fighting = false, free = att.length;
      if (x.phase !== 'run') {
        const force = V.ps.filter((p) => !p.out && p.raid === x && p.arr <= t);
        const hide = !outer && x.phase === 'wall' && force.length < att.length; x.hinder = hide && force.length > 0;
        const D1 = hide ? [] : force.slice(); if (V.clock && !outer && x.phase !== 'wall') D1.push(V.clock);
        if (D1.length) {
          fighting = true;
          const m = Math.min(att.length, D1.length), xa = att.length - m, xd = D1.length - m; free = x.phase === 'carry' ? 0 : xa;
          for (let q = 0; q < m; q++) {
            if (rnd() >= dt / F.duelSeconds) continue;
            const a = att[q], b = D1[q];
            const gap = eff(a) - (x.phase === 'carry' && q === m - 1 && !xa ? F.carrierPenaltyPoints : 0) - eff(b) - F.homePoints + F.helperPoints * (Math.min(1, xa / m) - Math.min(1, xd / m));
            const win = rnd() < duelWin(gap, F), w = win ? a : b, l = win ? b : a;
            w.h = Math.min(w.h, F.winnerHealthPct[0] + rnd() * (F.winnerHealthPct[1] - F.winnerHealthPct[0])); w.healAt = t + F.healSeconds;
            if (l.clock) { V.clock = null; continue; }
            l.h = 100; l.deaths++; l.raid = null;
            if (win) { V.r.homeDeaths++; A.r.kills++; l.at = t + R.respawnSeconds + R.respawnAddSeconds * (l.deaths - 1); }
            else { A.r.deaths++; V.r.kills++; l.out = null; l.at = t + R.respawnSeconds; }
          }
        } else for (const p of [...att, ...force]) if (p.h < F.healToPct && t >= p.healAt) p.h = F.healToPct;
      }
      const alive = crew(x); if (!alive.length) { x.phase = 'done'; note(t, 'wiped', x.i, x.kind); continue; }
      free = Math.min(free, alive.length);
      if (x.phase === 'run') {
        x.dist += R.runSpeedMps * dt; if (x.dist < x.gate * R.runSpeedMps) continue;
        x.phase = outer ? 'work' : 'wall'; x.need = R.outerGrabSeconds; note(t, x.phase, x.i, x.kind);
        const m = works('mirror'), w = works('tripwire') | works('geese');
        if (outer ? (m && hit(S.outerSeenPct)) || (w && hit(S.outerWiredPct)) : m || w) { alert('alarm'); if (m && has('bell')) V.awayKnows = Math.min(V.awayKnows, t); }
        if (!outer && works('bell')) { alert('bell'); V.awayKnows = Math.min(V.awayKnows, t); }
      } else if (x.phase === 'wall') {
        patrol(x.ride <= 20 ? S.noiseAtSite : 1);
        x.wall += W.rammingHealthPerSecond[Math.min(4, free)] * (vt.fed ? W.fedDamagePct : W.neglectedDamagePct) / 100 * dt * (x.hinder ? R.stonesFromWallPct / 100 : 1);
        x.strength ??= vt.wallHealth * (1 + (rnd() * 2 - 1) * S.wallSpreadPct / 100);
        if (x.wall >= x.strength) { x.phase = 'work'; V.r.wallBroken = 1; x.need = R.searchSeconds + R.pullSeconds * (vt.pullPct ?? 100) / 100; note(t, 'wall broken', x.d);
          const f = T.false_heart; if (has('false_heart') && hit(f.counter && tm.raiderTools.has(f.counter) ? f.counteredPct : f.foolPct)) x.need += f.wastedSeconds; }
      } else if (x.phase === 'work') {
        patrol(x.ride <= 20 ? S.noiseAtSite : 1); if (!outer && vt.hubBell) alert('hub bell');
        if (free > 0) x.work += dt;
        if (x.work >= x.need) { x.phase = 'carry'; note(t, 'carry', x.i, x.kind); x.exitM = R.campDistanceM; if (R.exit === 'gate') x.exitM = x.gate * R.runSpeedMps;
          if (!outer && has('portcullis')) { const p = T.portcullis; x.exitM += R.carrierSpeedMps * (p.counter && tm.raiderTools.has(p.counter) ? p.counteredSeconds : p.extraExitSeconds); } }
      } else if (x.phase === 'carry' && !fighting) {
        x.exitM -= (outer ? R.sackSpeedMps : R.carrierSpeedMps) * dt;
        if (x.exitM <= 0) {
          const part = !outer && !vt.partSafe ? 1 : 0, per = outer ? Math.min(R.outerSackHours * alive.length, R.outerStashHours) : R.sackHours * alive.length, goods = per * size[vt.skills.length] / size[4];
          A.r.part += part; V.r.partLost += part; A.r.hours += goods / size[tm.skills.length]; V.r.sackLost += goods / size[vt.skills.length];
          x.phase = 'done'; note(t, 'out', x.i, x.kind); for (const p of alive) { p.out = null; p.at = t + R.crossSeconds; }
        }
      }
    }
    // defenders ride to the raids they know of, the walled site first
    for (let d = 0; d < n; d++) {
      const s = st[d]; if (teams[d].afk) continue;
      const known = raids.filter((x) => x.d === d && live(x) && x.known <= t && t >= x.t0).sort((a, b) => (a.kind === 'site' ? 0 : 1) - (b.kind === 'site' ? 0 : 1));
      for (const p of s.ps) {
        if (p.out || p.at > t) continue;
        if (p.raid && live(p.raid)) continue; p.raid = null; if (!known.length) continue;
        const need = known.find((x) => s.ps.filter((q) => q.raid === x).length < crew(x).length + 1) ?? known[0];
        let ride = need.ride; if (teams[d].tools.has('dogs') && need.phase === 'carry' && !(T.dogs.counter && teams[need.i].raiderTools.has(T.dogs.counter))) ride *= 1 - T.dogs.chaseSpeedBonusPct / 100;
        p.raid = need; p.arr = t + ride;
      }
      if (!s.returned && s.awayKnows <= t) {
        s.returned = true;
        for (const x of raids) if (x.i === d && live(x) && x.phase !== 'carry') {
          const c = crew(x); for (let q = 0; q < Math.round(c.length * teams[d].back); q++) { const p = c[c.length - 1 - q]; let go = x.dist / R.runSpeedMps + R.crossSeconds; if (s.stone) { s.stone = 0; go = Math.min(go, T.homing_stone.channelSeconds); } p.out = null; p.at = t + go; s.r.returnedInTime++; }
        }
      }
      for (const p of s.ps) if (!p.out && !p.raid && p.at <= t) s.r.homeSeconds += dt;
    }
  }
  return st.map((s) => { s.r.caught = s.ps.filter((p) => p.out).length; return s.r; });
}

// The part of the bonus a team gets: with half of it away `half`, with everybody away all of it, straight lines between.
export const bonusShare = (out, n, half) => { const x = out / n; return x <= 0.5 ? half * x * 2 : half + (1 - half) * (x - 0.5) * 2; };

// Hours of progress won or lost by one team. Zero means an hour in which nobody of the team did anything.
export function payoff(r, team, D) {
  const S = D.sim, n = team.skills.length;
  return (r.part - r.partLost) * S.partHours + r.hours - r.sackLost + r.kills * S.kitHours * S.kitLootShare - (r.deaths + r.caught) * S.kitHours - r.homeDeaths * S.kitHoursHome
    + (team.idle ? 0 : r.homeSeconds) / 3600 / n * S.guardBuildShare + S.leaveBonusHours * (team.idle ? 1 : bonusShare(team.site + team.outer * (D.rules.opening.outerCountsPct ?? 100) / 100, n, (D.rules.opening.halfAwayPct ?? 50) / 100));
}
