// How the raid model's group fight compares with the game's own fight code: win rate of the smaller side.
import fs from 'node:fs'; import { rng, duelWin } from './engine.mjs';
const D = JSON.parse(fs.readFileSync(new URL('./raid2.data.json', import.meta.url))), rnd = rng(3);
export function group(a, b, F) { const A = Array(a).fill(100), B = Array(b).fill(100);
  while (A.length && B.length) { const m = Math.min(A.length, B.length), xa = A.length - m, xb = B.length - m, q = Math.floor(rnd() * m);
    const gap = (A[q] - B[q]) / 100 * F.woundPoints + F.helperPoints * (Math.min(1, xa / m) - Math.min(1, xb / m)), win = rnd() < duelWin(gap, F), h = F.winnerHealthPct[0] + rnd() * (F.winnerHealthPct[1] - F.winnerHealthPct[0]);
    if (win) { A[q] = Math.min(A[q], h); B.splice(q, 1); B.push(...B.splice(m - 1, 0)); } else { B[q] = Math.min(B[q], h); A.splice(q, 1); } }
  return A.length > 0; }
for (const H of [0, 10, 20, 30, 45, 70, 100, 150, 200]) { const F = { ...D.fight, helperPoints: H, homePoints: 0 }; console.log('helper', H, [[1, 2], [2, 3], [3, 4], [1, 3], [2, 4]].map(([a, b]) => { let w = 0; for (let i = 0; i < 20000; i++) w += group(a, b, F); return `${a}v${b} ${(w / 200).toFixed(1)}%`; }).join('  ')); }
