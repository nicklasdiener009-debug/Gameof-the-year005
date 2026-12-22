const DATA = patch(RAW);
// What one guard is worth: how often a team loses a key part or a sack to raiders of its own size. node guard.mjs
import { DATA as RAW, patch, LEVELS, KIT, makeTeam, wallFor } from './equilibrium.mjs'; import { raidHour, rng } from './engine.mjs';
for (const n of [2, 3, 4]) for (const level of ['none', 'bell']) { const row = [];
  for (let home = 0; home <= 2 && home < n; home++) { const o = { tools: LEVELS[level], raider: KIT[level].slice(0, n), wall: wallFor(level, DATA) }, rnd = rng(7); let lost = 0, dead = 0; const N = 4000;
    for (let i = 0; i < N; i++) { const t = [makeTeam(n, [n - home, 0, 1], o), makeTeam(n, [n, 0, 1], o), makeTeam(n, [n, 0, 1], o)]; const r = raidHour(t, DATA, rnd)[0]; lost += r.partLost; }
    row.push(`${home} at home ${(100 * lost / N).toFixed(0)}%`); }
  console.log(`team of ${n}, ${level}: base robbed with ${row.join(', ')}`); }
