// Upkeep of walls: what each wall eats, how it climbs with the value inside, and whether spreading out pays.  node walls.mjs
import fs from 'node:fs';
export const D = JSON.parse(fs.readFileSync(new URL('./raid2.data.json', import.meta.url)));
const V = { timber_beam: 2, brick: 1, iron_strap: 1, steel_plate: 7, cut_stone: 1, crucible_steel: 9 }; // `value` in content/data/items
export const climb = (points, table) => { for (let i = table.length - 1; i >= 0; i--) if (points >= table[i][0]) { const b = table[i + 1]; return b ? table[i][1] + Math.floor((points - table[i][0]) * (b[1] - table[i][1]) / (b[0] - table[i][0])) : table[i][1]; } return table[0][1]; };
// One ring. partsValue = key parts of tier 3+ at the site, in "full machines"; metres of wall grow with the floor space used.
export function ring(stage, partsHere, team, D, metres = null) {
  const type = Object.values(D.walls.types).filter((t) => t.stage <= stage).at(-1);
  const m = metres ?? D.sim.wall.metresPerRootPart * Math.sqrt(Math.max(partsHere, D.sim.wall.smallest));
  const base = Math.ceil(m / 4) * Object.entries(type.upkeep).reduce((a, [i, n]) => a + n * V[i], 0);
  return base * climb(partsHere, D.walls.upkeepByParts) / 100 * D.walls.upkeepSizePct[team] / 100;
}
export const perDay = (stage, team, D) => D.sackValuePerHour[stage - 1] * D.sim.sizeOutput[team - 1] * D.sim.wall.hoursPerDay;
if (process.argv[1]?.endsWith('walls.mjs')) {
  const out = [];
  for (const stage of [3, 4, 5]) for (const team of [1, 2, 4]) {
    const parts = D.sim.wall.partsByStage[stage - 1] * D.sim.sizeOutput[team - 1], day = perDay(stage, team, D), one = ring(stage, parts, team, D);
    const spread = (k) => k * ring(stage, parts / k, team, D);
    out.push({ stage, team, parts: Math.round(parts), one: one / day, two: spread(2) / day, three: spread(3) / day, four: spread(4) / day, oneOverThree: one / spread(3) });
  }
  console.log('share of a day of output          one site  two  three  four   one/three');
  for (const o of out) console.log(`stage ${o.stage} team of ${o.team}, ${String(o.parts).padStart(3)} key parts:  ${['one', 'two', 'three', 'four'].map((k) => (100 * o[k]).toFixed(1).padStart(5) + '%').join(' ')}   ${o.oneOverThree.toFixed(2)}`);
  fs.writeFileSync(new URL('./walls-results.json', import.meta.url), JSON.stringify(out, null, 1));
}
