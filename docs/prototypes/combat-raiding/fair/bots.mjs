// Computer fighters with human limits: reaction time, wrong side, bad timing. skill 0..1.
import { ticks, apart } from './rules.mjs';
export function rng(seed) { let a = seed >>> 0; const f = () => { a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
  f.g = () => Math.sqrt(-2 * Math.log(1 - f())) * Math.cos(6.283185307 * f()); return f; }
const IDLE = { beat: false, guard: false, gdir: 0, act: null, kind: 'strike', dir: 0 };
/** style: normal, or one of the one-trick fighters */
export function bot(D, skill, style, r) {
  const lerp = (a, b) => a + (b - a) * skill;
  const react = () => ticks(lerp(430, 270) + r.g() * lerp(55, 35)); // sees a new side, answers with the hand
  const m = { next: ticks(300 + r() * 500), key: '', plan: null, guardUntil: -1, gdir: 0, raiseAt: -1, atk: null, tap: 0, seen: [] };
  return (t, me, foe) => { // foe is what this player's screen shows; foe.contactIn = ticks until contact on this screen
    const out = { ...IDLE, gdir: m.gdir };
    const w = me.w;
    // --- reading the enemy: a new wind-up, a changed side or the release is a new thing to react to
    const threat = foe.mode === 'wind' || foe.mode === 'strike';
    const key = threat ? `${foe.since}|${foe.mode === 'strike' ? 'S' : 'W'}|${foe.dir}` : '';
    if (key !== m.key) { m.key = key;
      if (threat) { const err = r.g() * lerp(30, 12); // reads the side a bit wrong
        const known = m.plan && m.plan.dir === foe.dir && m.plan.ready <= t; // release of a side already read needs only a simple reaction
        if (foe.mode === 'strike') { m.seen.push(foe.dir); if (m.seen.length > 3) m.seen.shift(); }
        const habit = m.seen.length === 3 && m.seen.every(d => apart(d, foe.dir) <= 25); // an enemy who always comes from one side is expected
        const wrong = !habit && r() < lerp(0.10, 0.02);
        m.plan = { ready: t + (known || habit ? ticks(lerp(260, 190)) : react()), dir: foe.dir, gdir: (foe.dir + (wrong ? 120 : err) + 360) % 360, strike: foe.mode === 'strike', contact: t + foe.contactIn, parry: r() < (style === 'parry' ? 1 : style === 'guard' || style === 'early' ? 0 : lerp(0.1, 0.55)), late: Math.round(r.g() * ticks(lerp(85, 40))) };
      } else m.plan = null; }
    const p = m.plan;
    const wantGuard = () => { if (style === 'never') return false;
      if (style === 'tap') { m.tap++; const c = m.tap % 24; if (p && t >= p.ready) m.gdir = p.gdir; return c < 12; }
      if (!p || t < p.ready) return style === 'guard' || me.guard && !!p;
      m.gdir = p.gdir; return true; };
    if (p && t >= p.ready) m.gdir = p.gdir;
    // --- attacking
    if (me.mode === 'wind' && m.atk) {
      const a = m.atk;
      if (a.feint && !a.done && t >= a.feintAt) { a.done = true; out.act = 'redirect'; out.dir = a.dir2; a.go = t + ticks(D.windup.redirect_ms) + Math.round(r() * 5); return out; }
      if (style !== 'counter' && foe.mode === 'strike' && p && t >= p.ready && r() < 0.5 && style !== 'never') { out.act = 'cancel'; m.atk = null; return out; }
      if (t >= a.go) { out.act = 'release'; return out; } // stays wound up until the rules allow the release
      return out; }
    m.atk = me.mode === 'strike' ? m.atk : null;
    if (me.mode !== 'idle') return out;
    const pick = () => { // the side farthest from the enemy's guard, with some variety
      if (style === 'oneside') return 90; const base = foe.guard ? foe.gdir + 180 : r() * 360; return Math.round((base + r.g() * 60 + 720) % 360); };
    const begin = (fast) => { const kind = style === 'thrust' || style !== 'oneside' && r() < 0.25 ? 'thrust' : 'strike'; const dir = pick();
      if (me.stam < w[kind].cost * 100) return false;
      const feint = !fast && style !== 'nofeint' && (style === 'feint' || r() < lerp(0.1, 0.35)) && me.stam > (w[kind].cost + D.stamina.redirect + 10) * 100;
      const wind = ticks(w[kind].windup_ms);
      m.atk = { feint, feintAt: t + Math.max(3, wind - Math.round(r() * 6)), dir2: Math.round((dir + 100 + r() * 160) % 360), go: t + (fast ? 1 : wind + Math.round(r() * r() * 20)) };
      out.act = 'wind'; out.kind = kind; out.dir = dir; return true; };
    if (foe.mode === 'open' && (style !== 'guard') && r() < lerp(0.10, 0.35)) { if (begin(true)) return out; }
    if (me.answer && r() < lerp(0.10, 0.35) && style !== 'guard') { if (begin(true)) return out; }
    if (style === 'counter' && foe.mode === 'strike' && t >= p.ready) { if (begin(true)) return out; }
    if (threat && style !== 'never') { out.guard = wantGuard(); out.gdir = m.gdir; if (p?.parry && p.strike && t >= p.ready && !p.beat && t >= p.contact - Math.round(ticks(D.guard.parry_ms) / 2) + p.late) { p.beat = true; out.beat = me.guard; } return out; }
    if (style === 'guard') { out.guard = me.stam > 3000; out.gdir = m.gdir; return out; }
    if (style === 'parry') return out;
    if (style === 'clock' && me.life > foe.life) return out;
    const reserve = style === 'never' ? 9 : lerp(20, 38);
    if (t >= m.next && me.stam > reserve * 100) { m.next = t + ticks(style === 'never' ? 50 : 250 + r() * 900); begin(false); return out; }
    if (style === 'tap') { out.guard = wantGuard(); out.gdir = m.gdir; }
    return out;
  };
}
