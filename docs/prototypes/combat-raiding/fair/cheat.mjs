import { load, many } from './sim.mjs';
const D = load(); for (const x of (process.env.SET ?? '').split(',').filter(Boolean)) { const [k, v] = x.split('='); const ks = k.split('.'); let o = D; for (const q of ks.slice(0, -1)) o = o[q]; o[ks.at(-1)] = JSON.parse(v); }
// Every kind of fighter with a real and with a faked slow connection against the same kind with a fast one: node cheat.mjs part(0-3) fights
const part = +process.argv[2], n = +process.argv[3]; const L = [];
for (const skill of [.1, .3, .7, .9]) for (const fake of [0, 100, 200]) L.push([`skill ${skill} fake ${fake}`, { skill, fake }, { skill }]);
for (const weapon of ['axe', 'fists']) for (const fake of [0, 100, 200]) L.push([`${weapon} fake ${fake}`, { weapon, fake }, { weapon }]);
for (const style of ['parry', 'early', 'thrust', 'counter', 'nofeint', 'oneside']) for (const fake of [0, 150]) L.push([`${style} fake ${fake}`, { style, fake }, {}]);
for (const weapon of ['axe', 'fists']) for (const rtt of [130, 230]) L.push([`${weapon} honest ${rtt}`, { weapon, rtt }, { weapon }]);
for (const skill of [.1, .9]) for (const rtt of [130, 230]) L.push([`skill ${skill} honest ${rtt}`, { skill, rtt }, { skill }]);
L.forEach(([k, a, b], i) => { if (i % 4 === part) { const r = many(D, a, b, n, 40 + i); console.log(String(i).padStart(2), k.padEnd(24), r.win, '±' + r.ci, r.median_s + 's'); } });
