// Draws the book that all screens live in: vellum, leather, gold, vines, seal.
//
//     node client/ui/art/make_art.cjs            writes the .png files beside this file
//
// Needs playwright with chromium. Everything is drawn by this file; no outside pictures.
const { chromium } = require('playwright');
const path = require('path');

const INK = '#2a211a', LAPIS = '#23477f', WAX = '#a2341f', LEAF = '#4a7350', CREAM = '#f3ead6';
const GOLD = 'url(#gold)';

// The same "random" numbers every time, so that a new run gives the same pictures.
let seed = 7;
const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
const f = (n) => n.toFixed(1);

const DEFS = `
<linearGradient id="gold" x1="0" y1="0" x2="1" y2="1">
  <stop offset="0" stop-color="#fbe9a8"/><stop offset=".35" stop-color="#d9a93f"/>
  <stop offset=".55" stop-color="#f7dd88"/><stop offset="1" stop-color="#a66f1e"/>
</linearGradient>
<radialGradient id="ball" cx=".35" cy=".3" r=".8">
  <stop offset="0" stop-color="#fff3bf"/><stop offset=".5" stop-color="#dfae44"/><stop offset="1" stop-color="#8f5e18"/>
</radialGradient>
<linearGradient id="lapis" x1="0" y1="0" x2="0" y2="1">
  <stop offset="0" stop-color="#2f5a9c"/><stop offset="1" stop-color="#1b3766"/>
</linearGradient>
<filter id="vellum" x="0" y="0" width="1" height="1">
  <feTurbulence type="fractalNoise" baseFrequency=".008 .012" numOctaves="4" seed="3" stitchTiles="stitch" result="clouds"/>
  <feColorMatrix in="clouds" values="0 0 0 0 .52  0 0 0 0 .38  0 0 0 0 .2  .9 0 0 0 -.36" result="stain"/>
  <feTurbulence type="fractalNoise" baseFrequency=".5 .04" numOctaves="3" seed="8" stitchTiles="stitch" result="hair"/>
  <feColorMatrix in="hair" values="0 0 0 0 .4  0 0 0 0 .3  0 0 0 0 .18  0 .55 0 0 -.25" result="fibre"/>
  <feTurbulence type="fractalNoise" baseFrequency=".9" numOctaves="2" seed="5" stitchTiles="stitch" result="grain"/>
  <feColorMatrix in="grain" values="0 0 0 0 1  0 0 0 0 .97  0 0 0 0 .88  0 0 .9 0 -.42" result="light"/>
  <feMerge><feMergeNode in="SourceGraphic"/><feMergeNode in="stain"/><feMergeNode in="fibre"/><feMergeNode in="light"/></feMerge>
</filter>
<filter id="leather" x="0" y="0" width="1" height="1">
  <feTurbulence type="turbulence" baseFrequency=".055" numOctaves="4" seed="11" stitchTiles="stitch" result="n"/>
  <feDiffuseLighting in="n" surfaceScale="2.6" lighting-color="#5a3123" result="lit"><feDistantLight azimuth="235" elevation="52"/></feDiffuseLighting>
  <feTurbulence type="fractalNoise" baseFrequency=".01" numOctaves="3" seed="2" stitchTiles="stitch" result="c"/>
  <feColorMatrix in="c" values="0 0 0 0 .08  0 0 0 0 .04  0 0 0 0 .03  1.4 0 0 0 -.45" result="wear"/>
  <feMerge><feMergeNode in="lit"/><feMergeNode in="wear"/></feMerge>
</filter>
<filter id="wax" x="-.2" y="-.2" width="1.4" height="1.4">
  <feGaussianBlur in="SourceAlpha" stdDeviation="3" result="b"/>
  <feSpecularLighting in="b" surfaceScale="5" specularConstant=".7" specularExponent="22" lighting-color="#ffd9c4" result="s"><feDistantLight azimuth="225" elevation="48"/></feSpecularLighting>
  <feComposite in="s" in2="SourceAlpha" operator="in" result="s2"/>
  <feMerge><feMergeNode in="SourceGraphic"/><feMergeNode in="s2"/></feMerge>
</filter>
<filter id="drop"><feDropShadow dx="1.5" dy="2.5" stdDeviation="2" flood-color="#1a0f08" flood-opacity=".55"/></filter>`;

/** A gear with `teeth` teeth (a multiple of 12, as everywhere in the game). */
function gear(x, y, r, fill, teeth = 12, hole = 0.34, line = 1.6) {
  let d = '';
  const step = (Math.PI * 2) / teeth;
  for (let i = 0; i < teeth; i++) {
    const a = i * step;
    for (const [part, far] of [[-0.29, 0.8], [-0.19, 1], [0.19, 1], [0.29, 0.8]]) {
      d += `${d ? 'L' : 'M'}${f(x + Math.cos(a + part * step) * r * far)} ${f(y + Math.sin(a + part * step) * r * far)}`;
    }
  }
  d += 'Z';
  const h = r * hole;
  d += `M${f(x + h)} ${f(y)}A${f(h)} ${f(h)} 0 1 0 ${f(x - h)} ${f(y)}A${f(h)} ${f(h)} 0 1 0 ${f(x + h)} ${f(y)}Z`;
  return `<path d="${d}" fill="${fill}" fill-rule="evenodd" stroke="${INK}" stroke-width="${line}" stroke-linejoin="round"/>`;
}

/** An ivy leaf: three lobes and a lighter vein, turned by `a` degrees. */
function leaf(x, y, size, a, fill) {
  return `<g transform="translate(${f(x)} ${f(y)}) rotate(${f(a)}) scale(${f(size / 20)})">
    <path d="M0 0C3 -7 8 -11 13 -9C11 -6 12 -4 13 -3C18 -4 22 -2 25 0C22 2 18 4 13 3C12 4 11 6 13 9C8 11 3 7 0 0Z" fill="${fill}" stroke="${INK}" stroke-width="1.5" stroke-linejoin="round"/>
    <path d="M3 0H19M9 -1L12 -6M9 1L12 6" stroke="${CREAM}" stroke-width="1" fill="none" opacity=".75"/></g>`;
}

/** Gold ball with three ink hairs. */
function bezant(x, y, r, a) {
  let hairs = '';
  for (const t of [-0.5, 0, 0.5]) {
    hairs += `<path d="M${f(x)} ${f(y)}q${f(Math.cos(a + t) * r * 2)} ${f(Math.sin(a + t) * r * 2)} ${f(Math.cos(a + t * 1.7) * r * 3.4)} ${f(Math.sin(a + t * 1.7) * r * 3.4)}"/>`;
  }
  return `<g fill="none" stroke="${INK}" stroke-width=".9">${hairs}</g><circle cx="${f(x)}" cy="${f(y)}" r="${r}" fill="url(#ball)" stroke="${INK}" stroke-width="1"/>`;
}

/** A tendril that rolls up; returns its path and its heart. */
function curl(x, y, r, from, way, turns = 1.35) {
  let d = '';
  const n = 40, cx = x + Math.cos(from) * r, cy = y + Math.sin(from) * r;
  for (let i = 0; i <= n; i++) {
    const t = i / n, a = from + Math.PI + way * t * turns * Math.PI * 2, far = r * (1 - 0.72 * t);
    d += `${i ? 'L' : 'M'}${f(cx + Math.cos(a) * far)} ${f(cy + Math.sin(a) * far)}`;
  }
  return { d, cx, cy };
}

const stem = (d, wide = 3) =>
  `<path d="${d}" fill="none" stroke="${INK}" stroke-width="${wide + 2.2}" stroke-linecap="round" stroke-linejoin="round"/>
   <path d="${d}" fill="none" stroke="${LEAF}" stroke-width="${wide}" stroke-linecap="round" stroke-linejoin="round"/>
   <path d="${d}" fill="none" stroke="#a9c79a" stroke-width="${wide * 0.3}" stroke-linecap="round" stroke-linejoin="round"/>`;

/** The vine down the margin. It can be repeated from top to bottom. */
function vine(w, h, waves) {
  const mid = w / 2, swing = w * 0.13, colours = [LAPIS, WAX, LEAF];
  let line = '', back = '', front = '';
  const at = (y) => mid + Math.sin((y / h) * waves * Math.PI * 2) * swing;
  for (let y = 0; y <= h; y += 4) line += `${y ? 'L' : 'M'}${f(at(y))} ${y}`;
  const halves = waves * 2;
  for (let i = 0; i < halves; i++) {
    const y = ((i + 0.5) * h) / halves, side = i % 2 ? -1 : 1, r = w * 0.2;
    const c = curl(at(y), y, r, side > 0 ? 0.55 : Math.PI - 0.55, side);
    back += stem(c.d, 2.6);
    front += i % 4 === 1 ? gear(c.cx, c.cy, r * 0.62, GOLD)
      : leafRose(c.cx, c.cy, r * 0.5, colours[i % 3]);
    for (const [dy, s] of [[-0.3, -side], [0.32, -side], [0.12, -side], [-0.42, side], [0.44, side]]) {
      const ly = y + (dy * h) / halves;
      front += leaf(at(ly), ly, 15 + rnd() * 6, s > 0 ? -28 + rnd() * 40 : 180 - 12 + rnd() * 40, colours[(i + (dy > 0.2 ? 1 : dy > 0 ? 2 : 0)) % 3]);
    }
    front += bezant(mid + side * w * 0.4, y - h / halves * 0.36, 3.6, side > 0 ? 0 : Math.PI);
    front += bezant(mid - side * w * 0.36, y + h / halves * 0.12, 3, side > 0 ? Math.PI : 0);
  }
  return back + stem(line, 3.4) + front;
}

/** A flower that is also a small wheel. */
function leafRose(x, y, r, fill) {
  let out = '';
  for (let i = 0; i < 6; i++) {
    const a = (i * Math.PI) / 3;
    out += `<ellipse cx="${f(x + Math.cos(a) * r * 0.6)}" cy="${f(y + Math.sin(a) * r * 0.6)}" rx="${f(r * 0.5)}" ry="${f(r * 0.34)}" transform="rotate(${i * 60} ${f(x + Math.cos(a) * r * 0.6)} ${f(y + Math.sin(a) * r * 0.6)})" fill="${fill}" stroke="${INK}" stroke-width="1.2"/>`;
  }
  return out + `<circle cx="${f(x)}" cy="${f(y)}" r="${f(r * 0.32)}" fill="url(#ball)" stroke="${INK}" stroke-width="1"/>`;
}

/** The field behind the first letter of a title: gold frame, blue ground, vines and gears. */
function initial(s) {
  let out = `<rect x="3" y="3" width="${s - 6}" height="${s - 6}" fill="${GOLD}" stroke="${INK}" stroke-width="2.5"/>
    <rect x="13" y="13" width="${s - 26}" height="${s - 26}" fill="url(#lapis)" stroke="${INK}" stroke-width="2"/>`;
  const g = [];
  for (const [x, y, from, way] of [[24, 30, 0.9, 1], [s - 24, 30, 2.25, -1], [24, s - 30, -0.9, -1], [s - 24, s - 30, -2.25, 1]]) {
    const c = curl(x, y, s * 0.13, from, way, 1.2);
    g.push(`<path d="${c.d}" fill="none" stroke="#dfae44" stroke-width="2.6" stroke-linecap="round"/>`);
    g.push(leafRose(c.cx, c.cy, s * 0.05, WAX));
  }
  for (let i = 0; i < 46; i++) {
    const x = 20 + rnd() * (s - 40), y = 20 + rnd() * (s - 40);
    g.push(`<circle cx="${f(x)}" cy="${f(y)}" r="1.1" fill="#cfe0f5" opacity=".55"/>`);
  }
  for (const [x, y] of [[3, 3], [s - 3, 3], [3, s - 3], [s - 3, s - 3]]) out += gear(x + (x < 9 ? 7 : -7), y + (y < 9 ? 7 : -7), 9, GOLD, 12, 0.3, 1.4);
  return out + g.join('');
}

/** Brass corner of the cover, for the top left; the others are turned. */
function corner(s) {
  return `<g filter="url(#drop)"><path d="M2 2H${s - 6}C${s - 12} 14 ${s * 0.62} 14 ${s * 0.56} ${s * 0.3}C${s * 0.5} ${s * 0.46} ${s * 0.46} ${s * 0.5} ${s * 0.3} ${s * 0.56}C14 ${s * 0.62} 14 ${s - 12} 2 ${s - 6}Z" fill="${GOLD}" stroke="${INK}" stroke-width="2"/></g>
    <path d="M8 8H${s - 24}C${s * 0.6} 12 ${s * 0.52} 16 ${s * 0.48} ${s * 0.28}C${s * 0.44} ${s * 0.42} ${s * 0.4} ${s * 0.44} ${s * 0.28} ${s * 0.48}C16 ${s * 0.52} 12 ${s * 0.6} 8 ${s - 24}Z" fill="none" stroke="#6d4311" stroke-width="1.4"/>
    ${gear(s * 0.25, s * 0.25, s * 0.17, 'url(#ball)', 12, 0.36, 1.6)}
    <circle cx="${s * 0.68}" cy="9" r="3" fill="url(#ball)" stroke="${INK}"/><circle cx="9" cy="${s * 0.68}" r="3" fill="url(#ball)" stroke="${INK}"/>`;
}

/** Wax seal with the guild's gear pressed in. The number goes over it. */
function seal(s) {
  let d = '';
  const n = 26;
  for (let i = 0; i <= n; i++) {
    const a = (i / n) * Math.PI * 2, r = s * (0.43 + 0.035 * Math.sin(a * 3 + 1) + 0.02 * Math.sin(a * 7));
    d += `${i ? 'L' : 'M'}${f(s / 2 + Math.cos(a) * r)} ${f(s / 2 + Math.sin(a) * r)}`;
  }
  return `<g filter="url(#drop)"><path d="${d}Z" fill="${WAX}" stroke="#6d1c0e" stroke-width="2" stroke-linejoin="round" filter="url(#wax)"/></g>
    <circle cx="${s / 2}" cy="${s / 2}" r="${s * 0.31}" fill="#8c2817" stroke="#701d0f" stroke-width="2"/>
    <circle cx="${s / 2}" cy="${s / 2}" r="${s * 0.31}" fill="none" stroke="#d2694f" stroke-width="1.2" stroke-dasharray="${f(s * 0.6)} ${f(s * 2)}" transform="rotate(20 ${s / 2} ${s / 2})"/>`;
}

/** A pen flourish under a heading; the middle stretches. */
function flourish(w, h) {
  const y = h / 2;
  return `<path d="M2 ${y}C10 ${y - 9} 18 ${y - 9} 20 ${y}C21 ${y + 7} 12 ${y + 8} 11 ${y + 2}C10 ${y - 3} 18 ${y - 1} 30 ${y}L${w - 4} ${y}" fill="none" stroke="${WAX}" stroke-width="2" stroke-linecap="round"/>
    <path d="M34 ${y + 3.5}H${w - 30}" stroke="${WAX}" stroke-width=".9"/>`;
}

const tile = (id, colour, s) => `<rect width="${s}" height="${s}" fill="${colour}" filter="url(#${id})"/>`;

const PICTURES = [
  ['vellum', 512, 512, () => tile('vellum', '#ecdfc3', 512)],
  ['leather', 384, 384, () => tile('leather', '#3f2017', 384)],
  ['vine', 120, 720, () => vine(120, 720, 3)],
  ['initial', 192, 192, () => initial(192)],
  ['corner', 128, 128, () => corner(128)],
  ['seal', 128, 128, () => seal(128)],
  ['flourish', 256, 24, () => flourish(256, 24)],
];

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage();
  for (const [name, w, h, draw] of PICTURES) {
    await page.setViewportSize({ width: w, height: h });
    await page.setContent(`<body style="margin:0;background:transparent"><svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h}" style="display:block"><defs>${DEFS}</defs>${draw()}</svg>`);
    await page.screenshot({ path: path.join(__dirname, `${name}.png`), omitBackground: true });
  }
  await browser.close();
})();
