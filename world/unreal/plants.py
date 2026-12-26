#!/usr/bin/env python3
"""The shapes for unreal/Source/FFWorld/Public/FFGrowth.h: turf laid together from scanned tufts,
and our own reeds, heather and dye plants.

    python3 world/unreal/plants.py <folder>      after scans.py; writes <shape>.glb

One piece of turf stands for more than twenty tufts, so a meadow is a few thousand copies instead of a hundred
thousand. Written x north, y up, z east, in metres. Our own plants have one material, Herb: red
at a corner picks a colour of HERBS, green how light it is.
"""
import json
import sys
from pathlib import Path

import numpy as np

import trees
from trees import unit

# The places in HERBS of unreal/Make/land_numbers.py.
DEEP, GREEN, STRAW, BROWN, HEATHER, WELD, WOAD, MADDER, PALE, GOLD, CHAR, STONE = range(12)

# Which tufts, how many, over what radius, and how much smaller they get at the rim.
TURF = {
    "turf_1": ("grass_medium_01", {"mid_b": 9, "small_a": 7, "small_b": 6, "tall_c": 5}, .62),
    "turf_2": ("grass_medium_01", {"mid_b": 11, "small_a": 6, "small_b": 5, "tall_a": 5}, .66),
    "turf_3": ("grass_medium_01", {"mid_b": 6, "mid_c": 4, "small_b": 9, "tall_a": 4, "tall_b": 5}, .60),
    "turf_high_1": ("grass_medium_02", {"d": 3, "e": 7, "c": 7, "a": 4}, .52),
    "turf_high_2": ("grass_medium_02", {"e": 9, "c": 6, "a": 6}, .60),
}


def turf(tufts, many, wide, seed):
    """Several tufts in one shape, tight in the middle and loose at the rim, so that pieces run into each other."""
    rng, parts = np.random.default_rng(seed), []
    names = [name for name, k in many.items() for _ in range(k)]
    rng.shuffle(names)
    for k, name in enumerate(names):
        p, n, uv, i = tufts[name]
        # A sunflower's spacing: even, but in no rows.
        far, turn = wide * np.sqrt((k + .5) / len(names)) * rng.uniform(.85, 1.12), k * 2.39996 + rng.normal(0, .25)
        own, size = rng.uniform(0, 2 * np.pi), rng.uniform(1.0, 1.75) * (1.12 - .35 * far / wide)
        c, s = np.cos(own), np.sin(own)
        turned = np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
        tilt = rng.normal(0, .10, 2)
        q = p @ turned.T * size
        q[:, 1] += q[:, 0] * tilt[0] + q[:, 2] * tilt[1]
        parts.append((q + [far * np.cos(turn), -.012, far * np.sin(turn)], n @ turned.T, uv, i, np.full(len(p), rng.uniform(.8, 1))))
    first = np.cumsum([0] + [len(part[0]) for part in parts[:-1]])
    shade = np.concatenate([part[4] for part in parts])
    return {"Scan": dict(p=np.concatenate([a[0] for a in parts]), n=unit(np.concatenate([a[1] for a in parts])), uv=np.concatenate([a[2] for a in parts]),
                         i=np.concatenate([a[3] + f for a, f in zip(parts, first)]), c=np.stack([shade, shade, shade, np.ones_like(shade)], 1))}


class Herb:
    """Collects blades, stalks and little lumps."""

    def __init__(self, seed):
        self.rng, self.p, self.n, self.i, self.c, self.count = np.random.default_rng(seed), [], [], [], [], 0

    def add(self, p, n, i, colour, light):
        self.p.append(p); self.n.append(unit(n)); self.i.append(np.asarray(i) + self.count)
        self.c.append(np.stack([np.full(len(p), colour / 11), np.minimum(np.broadcast_to(light, len(p)), 1), np.zeros(len(p)), np.ones(len(p))], 1))
        self.count += len(p)

    def blade(self, foot, turn, tall, wide, bow, colour, light=1.0, bends=5, twist=.5, tip=.05):
        """A long leaf that bows over, with a crease along the middle."""
        t = np.linspace(0, 1, bends + 1)
        out = np.array([np.cos(turn), 0, np.sin(turn)])
        lean = bow * t ** 2.2
        # As long as it is tall: what bows over comes down.
        middle = np.asarray(foot) + np.outer(np.sin(lean) * t * tall, out) + np.outer(np.cos(lean * .9) * t * tall, [0, 1, 0])
        a = turn + np.pi / 2 + twist * t
        side = np.stack([np.cos(a), np.zeros_like(a), np.sin(a)], 1)
        half = wide / 2 * np.maximum(np.minimum(1, (1 - t) * 2.6), tip)[:, None]
        way = unit(np.gradient(middle, axis=0))
        face = unit(np.cross(side, way))
        p = np.concatenate([middle - side * half, middle - face * half * .35, middle + side * half])
        n = np.concatenate([face - side * .5, face, face + side * .5])
        k, r = bends + 1, np.arange(bends)
        tri = [np.stack(q, 1) for o in (0, k) for q in ((r + o, r + o + k, r + o + 1), (r + o + 1, r + o + k, r + o + k + 1))]
        self.add(p, n, np.concatenate(tri), colour, np.tile(light * (.45 + .55 * t), 3))

    def tube(self, points, radius, colour, light=1.0, sides=5):
        points, radius = np.asarray(points, float), np.broadcast_to(radius, len(points))
        way = unit(np.gradient(points, axis=0))
        a = unit(np.cross(way, [.31, .11, .94])); b = np.cross(way, a)
        turn = np.arange(sides) * 2 * np.pi / sides
        ring = a[:, None] * np.cos(turn)[None, :, None] + b[:, None] * np.sin(turn)[None, :, None]
        p = points[:, None] + ring * radius[:, None, None]
        r, s = np.meshgrid(np.arange(len(points) - 1), np.arange(sides), indexing="ij")
        q, e = r * sides + s, r * sides + (s + 1) % sides
        tri = np.concatenate([np.stack([q, e, q + sides], -1).reshape(-1, 3), np.stack([e, e + sides, q + sides], -1).reshape(-1, 3)])
        self.add(p.reshape(-1, 3), ring.reshape(-1, 3), tri, colour, light)

    def lump(self, at, size, colour, light=1.0):
        """Eight faces: a bud or a floret."""
        axes = np.array([[1, 0, 0], [0, 1, 0], [0, 0, 1], [-1, 0, 0], [0, -1, 0], [0, 0, -1]], float)
        turn = self.rng.uniform(0, np.pi)
        c, s = np.cos(turn), np.sin(turn)
        axes = axes @ np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]]).T
        tri = [(0, 1, 2), (2, 1, 3), (3, 1, 5), (5, 1, 0), (2, 4, 0), (3, 4, 2), (5, 4, 3), (0, 4, 5)]
        self.add(np.asarray(at) + axes * size, axes, np.array(tri), colour, light * self.rng.uniform(.6, 1))

    def leaf(self, at, turn, up, long, wide, colour, light=1.0):
        """A small folded leaf: four corners."""
        way = np.array([np.cos(turn) * np.cos(up), np.sin(up), np.sin(turn) * np.cos(up)])
        side = unit(np.cross(way, [0, 1, 0]))
        face = np.cross(side, way)
        at = np.asarray(at)
        p = np.array([at, at + way * long * .45 + side * wide / 2 + face * wide * .15, at + way * long, at + way * long * .45 - side * wide / 2 + face * wide * .15])
        self.add(p, np.array([face, face + side * .4, face, face - side * .4]), np.array([(0, 1, 2), (0, 2, 3)]), colour, light)

    def done(self):
        p, i = np.concatenate(self.p), np.concatenate(self.i)
        return {"Herb": dict(p=p, n=np.concatenate(self.n), uv=p[:, [0, 1]], i=i, c=np.concatenate(self.c))}


def reed(seed, heads=5, blades=46, tall=1.75):
    h, rng = Herb(seed), np.random.default_rng(seed + 1)
    for k in range(blades):
        a, d = rng.uniform(0, 2 * np.pi), .30 * np.sqrt(rng.random())
        dry = rng.random() < .25
        h.blade([d * np.cos(a), -.05, d * np.sin(a)], a + rng.normal(0, .7), tall * rng.uniform(.55, 1.0), rng.uniform(.012, .022), rng.uniform(.15, 1.0) * (1.6 if dry else 1),
                STRAW if dry else GREEN, rng.uniform(.55, 1), 6)
    for k in range(heads):
        a, d, top = rng.uniform(0, 2 * np.pi), .22 * np.sqrt(rng.random()), tall * rng.uniform(.85, 1.12)
        lean = rng.normal(0, .05, 2)
        at = lambda t: np.array([d * np.cos(a) + lean[0] * t * top, t * top, d * np.sin(a) + lean[1] * t * top])
        h.tube([at(0), at(.5), at(1)], [.005, .004, .0025], STRAW, .7, 4)
        long = rng.uniform(.13, .19)
        h.tube([at((top - .12 - long * u) / top) for u in (0, .12, .5, .88, 1)], [.004, .012, .0135, .012, .004], BROWN, rng.uniform(.8, 1.2), 7)
    return h.done()


def heather(seed, sprigs=85, blooming=.75):
    """A cushion of thin sprigs, dark below, with small bells towards the tips."""
    h, rng = Herb(seed), np.random.default_rng(seed + 1)
    for k in range(sprigs):
        turn, out = k * 2.39996 + rng.normal(0, .3), np.sqrt((k + .5) / sprigs)
        long, lean = rng.uniform(.24, .40) * (1.15 - .35 * out), out * rng.uniform(.7, 1.15)
        way = np.array([np.cos(turn) * np.sin(lean), np.cos(lean), np.sin(turn) * np.sin(lean)])
        foot = np.array([np.cos(turn), 0, np.sin(turn)]) * out * .14
        bow = np.array([0, .06, 0])
        at = lambda t: foot + way * long * t + bow * t * t * out
        h.tube([at(0), at(.5), at(1)], [.004, .003, .0015], BROWN, .7, 3)
        flowers = rng.random() < blooming
        for t in np.linspace(.22, 1, 13):
            for s in range(2):
                a = rng.uniform(0, 2 * np.pi)
                if flowers and t > rng.uniform(.45, .7):
                    h.lump(at(t) + rng.normal(0, .006, 3), rng.uniform(.005, .0085), HEATHER, .55 + .6 * t)
                else:
                    h.leaf(at(t), a, rng.uniform(.2, .9), rng.uniform(.014, .026), .005, DEEP if t < .5 else GREEN, .5 + .5 * t)
    return h.done()


def dyer(seed, kind, stalks=7):
    """The plants of the dyers: weld in tall yellow candles, woad as a blue cloud, madder in red heads."""
    h, rng = Herb(seed), np.random.default_rng(seed + 1)
    for k in range(stalks):
        a, d = k * 2.39996, .20 * np.sqrt((k + .5) / stalks)
        tall, lean = rng.uniform(.42, .72), rng.normal(0, .10, 2) + [np.cos(a) * .12, np.sin(a) * .12]
        at = lambda t: np.array([d * np.cos(a) + lean[0] * t * t * tall, t * tall, d * np.sin(a) + lean[1] * t * t * tall])
        h.tube([at(t) for t in (0, .35, .7, 1)], [.0045, .004, .003, .002], GREEN, .7, 4)
        for t in np.linspace(.05, .62, 9):
            h.leaf(at(t), rng.uniform(0, 2 * np.pi), rng.uniform(.1, .7), rng.uniform(.07, .13) * (1.1 - t), .020, GREEN, .5 + .5 * t)
        if kind == WELD:
            for t in np.linspace(.55, 1, 34):
                turn = rng.uniform(0, 2 * np.pi)
                h.lump(at(t) + .012 * (1.25 - t) * 2 * np.array([np.cos(turn), 0, np.sin(turn)]), rng.uniform(.006, .010), WELD, .6 + .5 * t)
        elif kind == WOAD:
            for b in range(6):
                turn, start = rng.uniform(0, 2 * np.pi), at(rng.uniform(.62, .92))
                end = start + np.array([np.cos(turn) * .09, rng.uniform(.05, .13), np.sin(turn) * .09])
                h.tube([start, end], [.002, .001], GREEN, .8, 3)
                for f in range(8):
                    h.lump(start + (end - start) * rng.uniform(.5, 1.1) + rng.normal(0, .010, 3), rng.uniform(.006, .011), WOAD, rng.uniform(.7, 1.3))
        else:
            for f in range(30):
                turn, far = rng.uniform(0, 2 * np.pi), .034 * np.sqrt(rng.random())
                h.lump(at(1) + [far * np.cos(turn), .012 - far * .35, far * np.sin(turn)], rng.uniform(.006, .010), MADDER, rng.uniform(.6, 1.2))
    return h.done()


def crop(seed, kind, stems, tall, wide):
    """A handful of a field: barley with its bearded ears, flax in blue flower, poppies, or herbs in purple candles."""
    h, rng = Herb(seed), np.random.default_rng(seed + 1)
    for k in range(stems):
        a, d, high = k * 2.39996 + rng.normal(0, .3), wide * np.sqrt((k + .5) / stems), tall * rng.uniform(.82, 1.1)
        lean = rng.normal(0, .09, 2) + [np.cos(a) * .06, np.sin(a) * .06]
        at = lambda t: np.array([d * np.cos(a) + lean[0] * t * t * high, t * high, d * np.sin(a) + lean[1] * t * t * high])
        if kind == GOLD:
            h.tube([at(0), at(.55), at(.88)], [.0026, .0022, .0016], STRAW, .75, 3)
            for t in (.25, .5):
                h.blade(at(t), rng.uniform(0, 2 * np.pi), high * .30, .011, rng.uniform(1.0, 1.9), STRAW, .8, 3)
            # The ear nods to one side, and its beard stands off.
            turn = rng.uniform(0, 2 * np.pi)
            nod = np.array([np.cos(turn) * .6, .8, np.sin(turn) * .6])
            ear = [at(.88) + nod * long for long in (0, .035, .075)]
            h.tube(ear, [.004, .0085, .003], GOLD, rng.uniform(.8, 1), 5)
            for b in range(5):
                h.leaf(ear[1] - nod * .02, turn + b * 1.257, 1.0, .15, .0035, GOLD, 1)
        elif kind == WOAD:
            h.tube([at(0), at(.5), at(1)], [.0020, .0016, .0010], GREEN, .8, 3)
            for t in np.linspace(.15, .85, 6):
                h.leaf(at(t), rng.uniform(0, 2 * np.pi), .9, .035, .006, GREEN, .5 + .5 * t)
            for t in (1, .93):
                for petal in range(5):
                    h.leaf(at(t), petal * 1.257 + k + t, .35, .025, .024, WOAD, rng.uniform(.8, 1))
        elif kind == MADDER:
            h.tube([at(0), at(.6), at(1)], [.0026, .0022, .0018], GREEN, .8, 3)
            for b in range(5):
                h.leaf(at(.04 + .05 * b), rng.uniform(0, 2 * np.pi), rng.uniform(.3, .9), rng.uniform(.10, .17), .028, GREEN, .6)
            if rng.random() < .75:
                for petal in range(6):
                    h.leaf(at(1), petal * 1.047 + k, .55, .050, .062, MADDER, rng.uniform(.75, 1))
                h.lump(at(1) + [0, .008, 0], .008, DEEP, .5)
            else:
                h.lump(at(1), .013, GREEN, .9)              # still a bud, or gone to seed
        else:
            h.tube([at(0), at(.5), at(1)], [.0030, .0024, .0014], GREEN, .7, 3)
            for t in np.linspace(.08, .55, 7):
                h.leaf(at(t), rng.uniform(0, 2 * np.pi), rng.uniform(.2, .8), rng.uniform(.04, .08), .018, GREEN, .55 + .5 * t)
            for t in np.linspace(.55, 1, 14):
                turn = rng.uniform(0, 2 * np.pi)
                h.lump(at(t) + .009 * (1.3 - t) * np.array([np.cos(turn), 0, np.sin(turn)]) * 2, rng.uniform(.006, .009), kind, .6 + .4 * t)
    return h.done()


def antler(seed):
    """Dropped by a stag: it lies on its tips, about 70 cm long."""
    h, rng = Herb(seed), np.random.default_rng(seed + 1)
    t = np.linspace(0, 1, 9)
    beam = np.stack([.62 * t, .035 + .17 * np.sin(t * np.pi) * (1 - .3 * t), .22 * t * t], 1)
    h.tube(beam, .021 * (1.05 - .8 * t), PALE, .8, 7)
    h.lump(beam[0], .034, STRAW, .8)
    for at, long, up in ((1, .20, -.1), (3, .22, .9), (5, .19, 1.1), (7, .13, .7)):
        way = np.array([.45, up, -.75]) * long * rng.uniform(.9, 1.1)
        h.tube([beam[at], beam[at] + way * .5 + [0, .012, 0], beam[at] + way * [1.1, 1, .8] + [0, .035, 0]], [.014, .010, .002], PALE, .85, 6)
    return h.done()


def wool(seed, locks=64):
    """What sheep leave behind in the grass: a loose tuft of curls."""
    h, rng = Herb(seed), np.random.default_rng(seed + 1)
    for k in range(locks):
        a, d = k * 2.39996, .085 * np.sqrt((k + .5) / locks)
        foot = np.array([d * np.cos(a), .012 + .045 * (1 - d / .09), d * np.sin(a)])
        turn, t = rng.uniform(0, 2 * np.pi), np.linspace(0, 1, 6)
        curl = np.stack([np.cos(turn + 5 * t) * .026, .026 * np.sin(4 * t + turn), np.sin(turn + 5 * t) * .026], 1) + np.outer(t, [np.cos(a) * .03, -.012, np.sin(a) * .03])
        h.tube(foot + curl, .0050 * (1.1 - .7 * t), PALE, rng.uniform(.75, 1), 4)
    return h.done()


def silk(seed, twigs=26):
    """A low mulberry bush: broad leaves, and pale gold cocoons spun between them."""
    h, rng = Herb(seed), np.random.default_rng(seed + 1)
    for k in range(twigs):
        turn, out = k * 2.39996, np.sqrt((k + .5) / twigs)
        lean, long = out * rng.uniform(.6, .95), rng.uniform(.8, 1.25)
        way = np.array([np.cos(turn) * np.sin(lean), np.cos(lean), np.sin(turn) * np.sin(lean)])
        at = lambda t: way * long * t + np.array([np.cos(turn), 0, np.sin(turn)]) * .06 + [0, .10 * t * (1 - t), 0]
        h.tube([at(0), at(.5), at(1)], [.011, .007, .003], BROWN, .9, 4)
        for t in np.linspace(.25, 1, 11):
            h.leaf(at(t), rng.uniform(0, 2 * np.pi), rng.uniform(-.5, .5), rng.uniform(.10, .15), .085, GREEN, .45 + .55 * t * out)
        for t in rng.uniform(.4, .98, 3):
            a = rng.uniform(0, 2 * np.pi)
            side = np.array([np.cos(a), .2, np.sin(a)]) * .022
            h.tube([at(t) + side * .6 + way * k_ for k_ in (-.020, -.012, .004, .020)], [.002, .012, .013, .002], GOLD if rng.random() < .6 else PALE, 1, 6)
    return h.done()


def straw(seed, stalks=38):
    """Lost from a load: stalks that lie every way."""
    h, rng = Herb(seed), np.random.default_rng(seed + 1)
    for k in range(stalks):
        at, turn = np.array([*rng.normal(0, .16, 1), rng.uniform(.004, .03), *rng.normal(0, .16, 1)]), rng.uniform(0, np.pi)
        way = np.array([np.cos(turn), rng.uniform(-.02, .05), np.sin(turn)]) * rng.uniform(.10, .26)
        h.tube([at - way / 2, at + way / 2], [.0035, .0025], STRAW if rng.random() < .7 else GOLD, rng.uniform(.6, 1), 3)
    return h.done()


def chips(seed, many=30):
    """Where somebody has split wood."""
    h, rng = Herb(seed), np.random.default_rng(seed + 1)
    for k in range(many):
        at, turn = np.array([rng.normal(0, .18), rng.uniform(.005, .025), rng.normal(0, .18)]), rng.uniform(0, np.pi)
        way = np.array([np.cos(turn), rng.uniform(-.2, .2), np.sin(turn)]) * rng.uniform(.04, .11)
        h.tube([at - way / 2, at + way / 2], rng.uniform(.004, .010), STRAW if rng.random() < .6 else BROWN, rng.uniform(.55, .9), 4)
    return h.done()


def mushroom(seed, many=6):
    h, rng = Herb(seed), np.random.default_rng(seed + 1)
    for k in range(many):
        a, d, high = k * 2.39996, .09 * np.sqrt((k + .5) / many), rng.uniform(.035, .09)
        foot = np.array([d * np.cos(a), 0, d * np.sin(a)])
        top = foot + [rng.normal(0, .012), high, rng.normal(0, .012)]
        h.tube([foot, top], [.008, .006], PALE, .8, 5)
        wide = high * rng.uniform(.40, .62)
        h.tube([top - [0, .004, 0], top + [0, wide * .25, 0], top + [0, wide * .5, 0]], [wide, wide * .72, .002], MADDER if rng.random() < .35 else BROWN, rng.uniform(.8, 1.1), 8)
    return h.done()


def daisy(seed, many=14):
    h, rng = Herb(seed), np.random.default_rng(seed + 1)
    for k in range(many):
        a, d, high = k * 2.39996, .22 * np.sqrt((k + .5) / many), rng.uniform(.07, .17)
        foot = np.array([d * np.cos(a), 0, d * np.sin(a)])
        top = foot + [rng.normal(0, .02), high, rng.normal(0, .02)]
        h.tube([foot, top], [.0022, .0016], GREEN, .8, 3)
        kind = PALE if rng.random() < .65 else WELD
        for petal in range(7):
            h.leaf(top, petal * .898 + k, .15, .022, .012, kind, 1)
        h.lump(top + [0, .004, 0], .006, GOLD, 1)
    return h.done()


def camp(seed):
    """A fire that somebody has left: a ring of stones, ash, burnt ends, a log to sit on."""
    h, rng = Herb(seed), np.random.default_rng(seed + 1)
    h.tube([[0, 0, 0], [0, .025, 0], [0, .032, 0]], [.34, .24, .01], CHAR, .9, 12)
    for k in range(10):
        a = k * .628 + rng.normal(0, .08)
        h.lump([.42 * np.cos(a), .05, .42 * np.sin(a)], rng.uniform(.085, .12), STONE, rng.uniform(.6, 1))
    for k in range(5):
        a = k * 1.257 + rng.normal(0, .2)
        h.tube([[.30 * np.cos(a), .05, .30 * np.sin(a)], [.03 * np.cos(a), .11, .03 * np.sin(a)]], [.035, .028], CHAR, rng.uniform(.9, 1), 6)
    h.tube([[-.75, .16, .95], [.75, .16, .9]], .16, BROWN, .8, 9)
    for x in (-.753, .753):
        h.tube([[x, .16, .95 - .033 * (x + .75)], [x * 1.004, .16, .95 - .033 * (x + .75)]], [.155, .002], PALE, .7, 9)
    return h.done()


def millstone(seed):
    """A worn-out stone that was never carried away."""
    h = Herb(seed)
    h.tube([[0, 0, 0], [0, .20, 0], [0, .215, 0]], [.66, .63, .52], STONE, .8, 18)
    h.tube([[0, .215, 0], [0, .217, 0]], [.52, .11], STONE, 1.0, 18)
    h.tube([[0, .217, 0], [0, .219, 0]], [.11, .001], CHAR, .7, 18)
    for k in range(12):
        a = k * np.pi / 6
        h.tube([[.14 * np.cos(a), .219, .14 * np.sin(a)], [.50 * np.cos(a + .3), .219, .50 * np.sin(a + .3)]], .007, CHAR, 1, 3)
    return h.done()


def planks(seed):
    """Sawn boards, stacked knee high on two bearers."""
    h, rng = Herb(seed), np.random.default_rng(seed + 1)
    for x in (-.65, .65):
        h.tube([[x, .05, -.42], [x, .05, .42]], .06, BROWN, .7, 4)
    for row, many in enumerate((5, 5, 4, 2)):
        for k in range(many):
            z, y = (k - (many - 1) / 2) * .17 + rng.normal(0, .012), .14 + row * .085
            shift = rng.normal(0, .06)
            h.tube([[-1.0 + shift, y, z], [1.0 + shift, y, z + rng.normal(0, .015)]], .058, PALE, rng.uniform(.55, .85), 4)
    return h.done()


def rough(h, rng, by, mottle=.45):
    """Makes the part added last uneven in shape and in colour, as bark and earth are."""
    h.p[-1] = h.p[-1] + rng.normal(0, by, h.p[-1].shape)
    h.c[-1][:, 1] *= rng.uniform(1 - mottle, 1, len(h.p[-1]))


def roots(seed, many=4):
    """Roots that the rain has washed bare: gnarled, half in the soil, running off to one side."""
    h, rng = Herb(seed), np.random.default_rng(seed + 1)

    def root(start, turn, long, thick):
        t = np.linspace(0, 1, 16)
        a = turn + np.cumsum(rng.normal(0, .22, 16))
        step = long / 15
        path = np.asarray(start, float) + np.stack([np.cumsum(np.cos(a)) * step, np.zeros(16), np.cumsum(np.sin(a)) * step], 1)
        path[:, 1] = thick * .65 * (1 - t) + thick * .6 * np.sin(t * rng.uniform(5, 12) + rng.uniform(0, 6)) * (1 - t) - .045 * t
        h.tube(path, thick * (1 - t) ** .7 + .004, BROWN if rng.random() < .5 else CHAR, 1, 6)
        rough(h, rng, thick * .13, .6)
        return path

    for k in range(many):
        start = [rng.normal(0, .08), 0, (k - many / 2) * .16]
        main = root(start, (k - (many - 1) / 2) * .38 + rng.normal(0, .15), rng.uniform(.6, 1.5), rng.uniform(.028, .050))
        for at in (4, 9):
            root(main[at], rng.choice([-1, 1]) * rng.uniform(.6, 1.3), rng.uniform(.2, .45), .013)
    return h.done()


def mound(h, rng, at, wide, high, colour, light, crumbs, size):
    """A heap of loose earth or needles."""
    at = np.asarray(at, float)
    h.tube([at + [0, high * t, 0] for t in (-.2, .15, .45, .75, .92, 1)], [wide * 1.15, wide * .90, wide * .66, wide * .40, wide * .20, .004], colour, light, 13)
    rough(h, rng, wide * .11, .6)
    for k in range(crumbs):
        a, d = rng.uniform(0, 2 * np.pi), rng.random() ** .6
        h.lump(at + [np.cos(a) * d * wide, high * max(1 - d, 0) * .95 + .008, np.sin(a) * d * wide], rng.uniform(.6, 1.4) * size, colour, light * rng.uniform(.8, 1.5))


def molehills(seed, many=4):
    h, rng = Herb(seed), np.random.default_rng(seed + 1)
    at = np.zeros(3)
    for k in range(many):
        mound(h, rng, at, rng.uniform(.14, .25), rng.uniform(.07, .13), BROWN, .42, 130, .013)
        at = at + [rng.uniform(.3, .6), 0, rng.normal(0, .3)]
    return h.done()


def anthill(seed):
    """A wood ants' heap of needles and twigs, knee high."""
    h, rng = Herb(seed), np.random.default_rng(seed + 1)
    mound(h, rng, [0, 0, 0], .48, .34, BROWN, 1.0, 420, .026)
    for k in range(340):
        a, d = rng.uniform(0, 2 * np.pi), rng.random()
        at = np.array([np.cos(a) * d * .50, .36 * (1 - d) + .015, np.sin(a) * d * .50])
        way = unit(rng.normal(0, 1, 3) * [1, .25, 1]) * rng.uniform(.04, .09)
        h.tube([at - way / 2, at + way / 2], .004, STRAW, rng.uniform(.5, 1), 3)
    return h.done()


def burrow(seed):
    """A den: the earth thrown out in a fan, and the dark mouth behind it."""
    h, rng = Herb(seed), np.random.default_rng(seed + 1)
    a = np.linspace(.25, np.pi - .25, 9)
    for k in range(9):                                       # the lip of earth over the mouth
        mound(h, rng, [np.cos(a[k]) * .27, 0, -np.sin(a[k]) * .20], .15, .10 + .13 * np.sin(a[k]), BROWN, .8, 18, .024)
    h.tube([[0, .002, -.04], [0, .014, -.04], [0, .016, -.04]], [.20, .18, .001], CHAR, .5, 12)
    mound(h, rng, [0, 0, .28], .36, .07, BROWN, 1.2, 90, .022)
    return h.done()


def bones(seed):
    """What a wolf has left of a deer: ribs on a spine, the skull a little way off, long bones strewn."""
    h, rng = Herb(seed), np.random.default_rng(seed + 1)
    spine = np.array([[x, .05 + .03 * np.sin(x * 4), .03 * np.sin(x * 6)] for x in np.linspace(-.35, .35, 12)])
    h.tube(spine, .022, PALE, .9, 6)
    for k in range(1, 11, 2):
        h.lump(spine[k] + [0, .015, 0], .030, PALE, .9)
        for s in (-1, 1):
            tall = rng.uniform(.16, .27) * (1 if s > 0 else .6)
            rib = [spine[k] + [.05 * u * u, tall * np.sin(u * 2.3), s * .17 * np.sin(u * 1.8)] for u in np.linspace(0, 1, 7)]
            h.tube(rib, np.linspace(.013, .004, 7), PALE, rng.uniform(.75, 1), 4)
    skull = np.array([.62, .07, .24])
    h.tube([skull, skull + [.07, .012, .02], skull + [.17, -.025, .05], skull + [.25, -.04, .07]], [.055, .085, .036, .018], PALE, 1.0, 8)
    for s in (-1, 1):
        h.lump(skull + [.09, .065, .02 + s * .045], .022, CHAR, .6)
    for k in range(6):
        at, turn = np.array([rng.normal(0, .5), .022, rng.normal(0, .4)]), rng.uniform(0, np.pi)
        way = np.array([np.cos(turn), 0, np.sin(turn)]) * rng.uniform(.12, .30)
        h.tube([at - way / 2, at + way / 2], .014, PALE, rng.uniform(.7, 1), 5)
        for end in (at - way / 2, at + way / 2):
            h.lump(end, .027, PALE, .9)
    # weathered: stained and uneven
    for k in range(len(h.c)):
        h.c[k][:, 1] *= rng.uniform(.45, .75)
    return h.done()


def feathers(seed, many=16):
    """Where a fox took a bird."""
    h, rng = Herb(seed), np.random.default_rng(seed + 1)
    for k in range(many):
        at, turn = np.array([rng.normal(0, .18), rng.uniform(.012, .045), rng.normal(0, .18)]), rng.uniform(0, 2 * np.pi)
        long, colour = rng.uniform(.07, .17), PALE if rng.random() < .45 else (CHAR if rng.random() < .3 else STONE)
        up = rng.uniform(-.05, .25)
        h.leaf(at, turn, up, long, long * .22, colour, 1)
        h.tube([at - np.array([np.cos(turn), 0, np.sin(turn)]) * long * .2, at + np.array([np.cos(turn), np.sin(up), np.sin(turn)]) * long * .8], .0022, PALE, .9, 3)
    return h.done()


def nest(seed, eggs=4):
    """A bird that nests on the ground: a ring of dry stalks, and what it sits on."""
    h, rng = Herb(seed), np.random.default_rng(seed + 1)
    for k in range(340):
        a, r, y = rng.uniform(0, 2 * np.pi), rng.uniform(.11, .19), rng.uniform(.005, .085)
        arc = [[np.cos(a + u) * (r + rng.normal(0, .012)), y + rng.normal(0, .01), np.sin(a + u) * (r + rng.normal(0, .012))] for u in (0, .45, .9)]
        h.tube(arc, .0045, STRAW if rng.random() < .6 else BROWN, rng.uniform(.6, 1), 3)
    for k in range(eggs):
        a = k * 2 * np.pi / eggs
        at = np.array([np.cos(a) * .045, .035, np.sin(a) * .045])
        h.tube([at + [u, 0, u * .3] for u in (-.033, -.022, 0, .022, .033)], [.003, .020, .026, .019, .003], PALE, 1.0, 7)
    return h.done()


def box(h, at, size, turn, colour, light=1.0, tip=0.0):
    """A sawn or forged bar: `size` long, high and wide, turned about the upright, `tip` raising its far end."""
    x = np.array([np.cos(turn) * np.cos(tip), np.sin(tip), np.sin(turn) * np.cos(tip)])
    z = np.array([-np.sin(turn), 0, np.cos(turn)])
    axes = [x * size[0] / 2, np.cross(z, x) * size[1] / 2, z * size[2] / 2]
    for k in range(3):
        for s in (1, -1):
            a, b = axes[(k + 1) % 3], axes[(k + 2) % 3]
            if s < 0:
                a, b = b, a
            mid = np.asarray(at, float) + s * axes[k]
            h.add(np.array([mid - a - b, mid + a - b, mid + a + b, mid - a + b]), np.tile(s * axes[k], (4, 1)), [(0, 1, 2), (0, 2, 3)],
                  colour, light * h.rng.uniform(.85, 1))


def ring(h, at, wide, thick, colour, light=1.0, round_=28, from_=0, to=2 * np.pi, sides=6):
    a = np.linspace(from_, to, round_)
    h.tube(np.asarray(at, float) + np.stack([np.cos(a) * wide, np.zeros(round_), np.sin(a) * wide], 1), thick, colour, light, sides)


def timber(h, rng, start, end, thick, bark=True):
    """A short round of wood with pale sawn ends and their rings."""
    start, end = np.asarray(start, float), np.asarray(end, float)
    way = unit(end - start)
    h.tube([start, (start + end) / 2, end], [thick, thick * .96, thick * .93], BROWN if bark else STRAW, .55, 9)
    rough(h, rng, thick * .06, .5)
    for at, wide, out in ((start, thick, -way), (end, thick * .93, way)):
        h.tube([at, at + out * .004], [wide * .96, .001], STRAW, rng.uniform(.8, 1), 9)
        h.tube([at + out * .003, at + out * .006], [wide * .35, .001], BROWN, 1, 7)


def wheel(seed, spokes=10):
    """A cart wheel off its axle, lying flat, a felloe and two spokes gone."""
    h, rng = Herb(seed), np.random.default_rng(seed + 1)
    ring(h, [0, .055, 0], .55, .042, BROWN, 1.0, 30, .5, 2 * np.pi - .2)
    ring(h, [0, .048, 0], .597, .017, CHAR, 1.0, 40)
    h.tube([[0, 0, 0], [0, .10, 0], [0, .15, 0], [0, .17, 0]], [.11, .12, .085, .05], BROWN, 1.0, 10)
    h.tube([[0, .171, 0], [0, .173, 0]], [.04, .001], CHAR, 1, 8)
    for k in range(spokes):
        a = k * 2 * np.pi / spokes
        if k not in (0, 6):
            box(h, [np.cos(a) * .32, .07, np.sin(a) * .32], [.44, .034, .05], a, BROWN, 1.0)
    box(h, [.78, .03, .22], [.34, .055, .07], 1.9, BROWN, .9)
    box(h, [.52, .02, -.56], [.40, .034, .05], .4, STRAW, .5)
    return h.done()


def sack(h, rng, at, turn, long, wide, high):
    t = np.linspace(0, 1, 11)
    way = np.array([np.cos(turn), 0, np.sin(turn)])
    radius = np.array([.05, .72, .95, 1, .97, .93, .84, .66, .30, .16, .34]) * wide / 2
    h.tube(np.asarray(at) + np.outer((t - .5) * long, way) + np.outer(radius * high / wide, [0, 1, 0]), radius, STRAW, rng.uniform(.5, .75), 14)
    p = h.p[-1]
    base = at[1] + (p[:, 1] - at[1]) * high / wide
    h.p[-1] = np.stack([p[:, 0], base, p[:, 2]], 1)
    rough(h, rng, .009, .3)
    neck = np.asarray(at) + way * long * .37 + [0, .16 * high, 0]
    h.tube([neck - way * .012, neck + way * .012], wide * .11, BROWN, 1, 8)


def sacks(seed):
    """Sacks set down and not fetched; one has burst and spilt its grain."""
    h, rng = Herb(seed), np.random.default_rng(seed + 1)
    sack(h, rng, [0, 0, 0], .2, .72, .42, .25)
    sack(h, rng, [.06, 0, .40], -.15, .68, .40, .23)
    sack(h, rng, [.02, .17, .18], .7, .64, .38, .22)
    if seed % 2:
        sack(h, rng, [.70, 0, -.25], 2.3, .66, .40, .18)
        mound(h, rng, [.40, 0, -.02], .19, .06, GOLD, .9, 150, .010)
    return h.done()


def crate(seed):
    """A crate that broke when it was dropped: two sides still stand, the rest lies about."""
    h, rng = Herb(seed), np.random.default_rng(seed + 1)
    for x, z in ((-.3, -.24), (.3, -.24), (-.3, .24)):
        box(h, [x, .19, z], [.055, .38, .055], 0, BROWN, .9)
    for k in range(3):
        y = .06 + k * .12
        box(h, [0, y, -.265], [.66, .095, .022], 0, STRAW, .55)
        box(h, [-.325, y, -.02 * k], [.022, .095, .54 - .10 * k], 0, STRAW, .5)
    for k in range(5):
        box(h, [-.24 + k * .12, .02, rng.normal(0, .02)], [.095, .022, .50], 0, STRAW, .45)
    for k in range(8):
        box(h, [rng.uniform(-.2, .75), .02 + .008 * k, rng.uniform(.1, .65)], [rng.uniform(.25, .6), .022, .09], rng.uniform(0, np.pi), STRAW,
            rng.uniform(.4, .7), rng.normal(0, .08))
    return h.done()


def woodpile(seed):
    """Short logs stacked knee high between stakes, and two that rolled off."""
    h, rng = Herb(seed), np.random.default_rng(seed + 1)
    for row, many in enumerate((6, 5, 3 if seed % 2 else 4)):
        for k in range(many):
            x, y, r = (k - (many - 1) / 2) * .15 + rng.normal(0, .008), .072 + row * .125, rng.uniform(.062, .076)
            off = rng.normal(0, .03)
            timber(h, rng, [x, y, -.32 + off], [x + rng.normal(0, .01), y, .32 + off], r)
    for x in (-.47, .47):
        box(h, [x, .19, 0], [.05, .38, .05], rng.uniform(0, 1), BROWN, .9)
    timber(h, rng, [.62, .07, -.20], [.95, .07, .25], .07)
    timber(h, rng, [-.60, .065, .45], [-.95, .065, .15], .065)
    return h.done()


def chopping(seed):
    """A chopping block with split wood and chips about it, the hatchet laid across."""
    h, rng = Herb(seed), np.random.default_rng(seed + 1)
    timber(h, rng, [0, 0, 0], [0, .34, 0], .21)
    box(h, [.02, .362, 0], [.46, .030, .038], .5, STRAW, .75)
    box(h, [.215, .368, .11], [.085, .034, .135], .5, CHAR, 1)
    for k in range(14):
        a, d = rng.uniform(0, 2 * np.pi), rng.uniform(.32, .75)
        box(h, [np.cos(a) * d, .035 + .02 * rng.random(), np.sin(a) * d], [rng.uniform(.22, .34), .055, .08], rng.uniform(0, np.pi),
            STRAW if rng.random() < .7 else BROWN, rng.uniform(.6, .9), rng.normal(0, .12))
    for k in range(110):
        a, d = rng.uniform(0, 2 * np.pi), rng.uniform(.2, .9)
        box(h, [np.cos(a) * d, .006, np.sin(a) * d], [rng.uniform(.025, .07), .008, .022], rng.uniform(0, np.pi), STRAW, rng.uniform(.6, 1))
    return h.done()


def pail(h, rng, at, turn=None):
    """A coopered pail with two iron hoops, standing, or on its side if it has a turn."""
    before = len(h.p)
    for k in range(14):
        a = k * 2 * np.pi / 14
        out = np.array([np.cos(a), 0, np.sin(a)])
        h.tube([out * .13, out * .16 + [0, .29, 0]], [.030, .036], BROWN if k % 3 else STRAW, rng.uniform(.6, .9), 4)
    ring(h, [0, .06, 0], .168, .009, CHAR, 1, 20)
    ring(h, [0, .23, 0], .189, .009, CHAR, 1, 20)
    h.tube([[0, .03, 0], [0, .05, 0]], [.135, .001], CHAR, .8, 14)
    for k in range(before, len(h.p)):
        p = h.p[k]
        if turn is not None:
            x, y = p[:, 1] - .15, .18 - p[:, 0]
            c, s = np.cos(turn), np.sin(turn)
            p = np.stack([c * x - s * p[:, 2], y, s * x + c * p[:, 2]], 1)
            n = h.n[k]
            nx, ny = n[:, 1], -n[:, 0]
            h.n[k] = np.stack([c * nx - s * n[:, 2], ny, s * nx + c * n[:, 2]], 1)
        h.p[k] = p + at


def bucket(seed):
    h, rng = Herb(seed), np.random.default_rng(seed + 1)
    pail(h, rng, [0, 0, 0])
    if seed % 2:
        pail(h, rng, [.48, 0, .16], .6)
    return h.done()


def rope(seed, turns=6):
    """A coil of hemp rope, its end trailing off."""
    h, rng = Herb(seed), np.random.default_rng(seed + 1)
    t = np.linspace(0, 1, turns * 24)
    a = t * turns * 2 * np.pi
    r = .21 - .05 * np.sin(t * 9) * .4 - .06 * t + rng.normal(0, .002, len(t))
    coil = np.stack([np.cos(a) * r, .022 + .07 * t, np.sin(a) * r], 1)
    h.tube(coil, .019, STRAW, .75, 6)
    s = np.linspace(0, 1, 20)
    tail = coil[0] + np.stack([s * .25 + .12 * np.sin(s * 5), np.zeros(20), -s * .55], 1)
    h.tube(tail, .019, STRAW, .65, 6)
    rough(h, rng, .002, .4)
    return h.done()


def staves(seed):
    """What is left of a barrel: staves fallen apart and a hoop or two."""
    h, rng = Herb(seed), np.random.default_rng(seed + 1)
    for k in range(9):
        at, turn = [rng.normal(0, .25), .018 + .006 * k, rng.normal(0, .22)], rng.normal(.4, .5)
        way = np.array([np.cos(turn), 0, np.sin(turn)])
        t = np.linspace(-.5, .5, 7)
        h.tube(at + np.outer(t * .72, way) + np.outer(.05 - .2 * t * t, [0, 1, 0]), [.022, .030, .036, .038, .036, .030, .022], BROWN, rng.uniform(.7, 1.3), 4)
    ring(h, [.25, .022, .15], .31, .011, CHAR, 1)
    ring(h, [-.22, .05, -.12], .28, .011, BROWN, .8, 28, .7, 5.9)
    return h.done()


def scrap(seed):
    """Offcuts from a smithy: bar ends, a bent strap, a horseshoe, cinders."""
    h, rng = Herb(seed), np.random.default_rng(seed + 1)
    for k in range(11):
        box(h, [rng.normal(0, .22), .014, rng.normal(0, .22)], [rng.uniform(.06, .32), .022, rng.uniform(.022, .05)], rng.uniform(0, np.pi),
            CHAR if rng.random() < .6 else BROWN, 1.0, rng.normal(0, .06))
    for k in range(2):
        ring(h, [rng.normal(0, .2), .014, rng.normal(0, .2)], .065, .013, BROWN if k else STONE, .8, 14, k * 3 + .6, k * 3 + 5.4)
    ring(h, [.1, .02, -.1], .24, .009, CHAR, 1, 16, .2, 3.6)
    for k in range(45):
        h.lump([rng.normal(0, .2), .008, rng.normal(0, .2)], rng.uniform(.008, .024), CHAR, rng.uniform(.6, 1))
    return h.done()


def embers(seed):
    """Where a smith tipped out the hearth: ash, clinker, and a few pieces still red."""
    h, rng = Herb(seed), np.random.default_rng(seed + 1)
    mound(h, rng, [0, 0, 0], .34, .09, STONE, .7, 70, .030)
    for k in range(150):
        a, d = rng.uniform(0, 2 * np.pi), rng.random()
        at = [np.cos(a) * d * .42, .10 * max(1 - d, 0) + .012, np.sin(a) * d * .42]
        h.lump(at, rng.uniform(.012, .032), CHAR, rng.uniform(.7, 1))
    for k in range(14):
        h.lump([rng.normal(0, .08), .09, rng.normal(0, .08)], rng.uniform(.008, .018), MADDER if k % 3 else GOLD, 1.4)
    return h.done()


def hoofprints(seed, steps=7):
    """A horse led across soft earth: each shoe has left its rim."""
    h, rng = Herb(seed), np.random.default_rng(seed + 1)
    for k in range(steps):
        x, z = (k - steps / 2) * .42 + rng.normal(0, .03), (.13 if k % 2 else -.13) + rng.normal(0, .02)
        ring(h, [x, -.006, z], .062, .012, BROWN, .35, 12, .7, 2 * np.pi - .7, 5)
        h.tube([[x, -.008, z], [x, .003, z]], [.05, .001], BROWN, .25, 9)
    return h.done()


def litter(seed):
    """The sweepings of a busy place: splinters, shards, clods and bits of straw."""
    h, rng = Herb(seed), np.random.default_rng(seed + 1)
    for k in range(40):
        at, turn = [rng.normal(0, .3), .008, rng.normal(0, .3)], rng.uniform(0, np.pi)
        kind = rng.integers(4)
        if kind == 0:
            box(h, at, [rng.uniform(.06, .17), .012, .022], turn, STRAW, rng.uniform(.4, .8))
        elif kind == 1:
            h.lump(at, rng.uniform(.012, .035), BROWN, rng.uniform(.8, 1.4))
        elif kind == 2:
            box(h, at, [rng.uniform(.04, .08), .012, rng.uniform(.03, .06)], turn, BROWN if rng.random() < .6 else STONE, rng.uniform(.25, .45))
        else:
            way = np.array([np.cos(turn), 0, np.sin(turn)]) * rng.uniform(.05, .11)
            h.tube([at - way, at + way], .0035, GOLD, rng.uniform(.5, .9), 3)
    return h.done()


def rut(seed, long=1.3, apart=.62):
    """Two wheel furrows a cart's width apart, along x: flat ragged bands of wet soil, clods and stones beside them."""
    h, rng = Herb(seed), np.random.default_rng(seed + 1)
    x = np.linspace(-long / 2, long / 2, 7)
    for side in (-apart, apart):
        middle = side + rng.normal(0, .014, 7)
        left, right = (np.stack([x, np.full(7, .004), middle + s * rng.uniform(.045, .085, 7)], 1) for s in (-1, 1))
        for k in range(6):
            h.add(np.array([left[k], left[k + 1], right[k + 1], right[k]]), np.tile([0, 1, 0], (4, 1)), [(0, 2, 1), (0, 3, 2)],
                  BROWN, rng.uniform(.32, .46))
        for _ in range(26):
            h.lump([rng.uniform(-long / 2, long / 2), -.006, side + rng.choice((-1, 1)) * rng.uniform(.07, .2)],
                   rng.uniform(.012, .032), BROWN if rng.random() < .75 else STONE, rng.uniform(.3, .6))
    return h.done()


def pool(seed, rings=5, round_=30, of="Tar"):
    """A pool of tar or water about a metre across from its middle: its skin dips under the ground at the rim, which draws the shore."""
    rng = np.random.default_rng(seed)
    a = np.arange(round_) * 2 * np.pi / round_
    edge = 1 + sum(much * np.cos(k * a + rng.uniform(0, 6.3)) for k, much in ((2, .24), (3, .13), (5, .06)))
    t = np.linspace(0, 1, rings + 1)[1:]
    up = .030 - .075 * t ** 5
    ring = np.stack([np.cos(a) * edge, np.zeros(round_), np.sin(a) * edge], 1)
    p = np.concatenate([[[0, .03, 0]], *(ring * far + [0, high, 0] for far, high in zip(t, up))])
    here, next_ = np.arange(round_), (np.arange(round_) + 1) % round_
    tri = [np.stack([here * 0, 1 + next_, 1 + here], 1)]
    for k in range(rings - 1):
        one, two = 1 + k * round_, 1 + (k + 1) * round_
        tri += [np.stack([one + here, one + next_, two + here], 1), np.stack([one + next_, two + next_, two + here], 1)]
    n = trees.unit(np.concatenate([[[0, 1, 0]], *(ring * [1, 0, 1] * .30 * far ** 4 + [0, 1, 0] for far in t)]))
    return {of: dict(p=p, n=n, uv=p[:, [0, 2]], i=np.concatenate(tri), c=np.ones((len(p), 4)))}


def flyers(kind, colours):
    """Small animals of the air, all around the foot of the shape: breeze.py takes each along its way. Blue tells them apart,
    alpha the left wing (0), the body (a half) and the right wing (1). Four specks far out, alpha a quarter, make the shape as
    wide as its animals fly, or it would be left out while they are still seen."""
    h, tags = Herb(7), []
    long, wings = {"Butterfly": (.022, [(.012, .034, .040), (-.012, .028, .030)]), "Dragonfly": (.062, [(.012, .055, .012), (-.002, .050, .013)]), "Firefly": (.011, [])}[kind]
    for k, colour in enumerate(colours):
        first = h.count
        h.tube([[-long * .7, 0, 0], [0, .001, 0], [long * .4, 0, 0]], [.0012, .0026, .0018] if kind != "Firefly" else [.003, .007, .003], CHAR if kind == "Butterfly" else colour, .8, 4)
        tags += [(k / 4 + .05, .5)] * (h.count - first)
        for side in (-1, 1):
            for ahead, far, broad in wings:
                at = np.array([[ahead + broad * .2, 0, 0], [ahead + broad * .75, 0, side * far * .85], [ahead - broad * .1, 0, side * far], [ahead - broad * .5, 0, side * far * .55], [ahead - broad * .35, 0, 0]])
                h.add(at, np.tile([0., 1, 0], (5, 1)), np.array([(0, 1, 2), (0, 2, 3), (0, 3, 4)]), colour if kind == "Butterfly" else PALE, np.array([.6, .85, 1, 1, .7]))
                tags += [(k / 4 + .05, 0. if side < 0 else 1.)] * 5
    for at in ([-2, 0, -2], [2, 0, 2], [-2, 1.4, 2], [2, 1.4, -2]):
        h.add(np.asarray(at, float) + [[0, 0, 0], [.0005, 0, 0], [0, 0, .0005]], np.tile([0., 1, 0], (3, 1)), np.array([(0, 1, 2)]), CHAR, 1)
        tags += [(0., .25)] * 3
    part = h.done()["Herb"]
    part["c"][:, 2:] = tags
    return {kind: part}


OWN = {
    "reed_1": lambda: reed(3), "reed_2": lambda: reed(4, 2, 58, 1.45), "heather_1": lambda: heather(5), "heather_2": lambda: heather(6, 105, .5),
    "weld": lambda: dyer(7, WELD), "woad": lambda: dyer(8, WOAD), "madder": lambda: dyer(9, MADDER),
    "tar_1": lambda: pool(21), "tar_2": lambda: pool(22), "spring_1": lambda: pool(23, of="Well"), "spring_2": lambda: pool(24, of="Well"),
    "barley_1": lambda: crop(31, GOLD, 26, .85, .30), "barley_2": lambda: crop(32, GOLD, 22, .92, .32),
    "flax_1": lambda: crop(33, WOAD, 26, .62, .30), "flax_2": lambda: crop(34, WOAD, 22, .70, .32),
    "poppy_1": lambda: crop(35, MADDER, 14, .58, .26), "poppy_2": lambda: crop(36, MADDER, 12, .66, .28),
    "herbs_1": lambda: crop(37, HEATHER, 16, .42, .20), "herbs_2": lambda: crop(38, WELD, 10, .34, .18), "herbs_3": lambda: crop(39, PALE, 13, .38, .20),
    "antler_1": lambda: antler(41), "antler_2": lambda: antler(42), "wool_1": lambda: wool(43), "wool_2": lambda: wool(44, 48),
    "silk_1": lambda: silk(45), "silk_2": lambda: silk(46, 20),
    "straw_1": lambda: straw(53), "straw_2": lambda: straw(54, 26),
    "chips_1": lambda: chips(55), "chips_2": lambda: chips(56, 18), "mushroom_1": lambda: mushroom(57), "mushroom_2": lambda: mushroom(58, 4),
    "daisy_1": lambda: daisy(59), "daisy_2": lambda: daisy(60, 9), "camp": lambda: camp(61), "millstone": lambda: millstone(62), "planks": lambda: planks(63),
    "roots_1": lambda: roots(65), "roots_2": lambda: roots(66, 4), "molehills_1": lambda: molehills(69), "molehills_2": lambda: molehills(70, 3), "anthill": lambda: anthill(71), "burrow": lambda: burrow(72),
    "bones": lambda: bones(73), "feathers_1": lambda: feathers(74), "feathers_2": lambda: feathers(75, 9), "nest": lambda: nest(76),
    "wheel": lambda: wheel(81), "sacks_1": lambda: sacks(83), "sacks_2": lambda: sacks(84), "crate": lambda: crate(85),
    "woodpile_1": lambda: woodpile(87), "woodpile_2": lambda: woodpile(88), "chopping": lambda: chopping(89), "bucket_1": lambda: bucket(91), "bucket_2": lambda: bucket(92),
    "rope": lambda: rope(93), "staves_1": lambda: staves(95), "staves_2": lambda: staves(96), "scrap_1": lambda: scrap(97), "scrap_2": lambda: scrap(98),
    "embers": lambda: embers(99), "hoofprints": lambda: hoofprints(101), "litter_1": lambda: litter(103), "litter_2": lambda: litter(104),
    "rut_1": lambda: rut(105), "rut_2": lambda: rut(106),
    "butterfly_1": lambda: flyers("Butterfly", [PALE, WELD, PALE]), "butterfly_2": lambda: flyers("Butterfly", [WOAD, GOLD]),
    "dragonfly": lambda: flyers("Dragonfly", [WOAD, GREEN]), "firefly": lambda: flyers("Firefly", [WELD] * 4),
}

# The old trunk lies on three points of its own shape at this roll and this rise.
LIES = (.714, .114)

SMALL_ROCKS = [f"rock_moss_set_02_rock{k:02}" for k in range(7, 14)]
FLAT_ROCKS = [f"rock_moss_set_02_rock{k:02}" for k in (7, 8, 9, 10, 12)]
# For each plant of FFGrowth.h its shapes. What isn't made here comes from a scan or from trees.py.
SHAPES = {
    "turf": ["turf_1", "turf_2", "turf_3"], "turf_high": ["turf_high_1", "turf_high_2"], "fern": [f"fern_02_{k}" for k in "abcd"],
    "nettle": ["nettle_plant_tall_a", "nettle_plant_tall_b", "nettle_plant_medium_a"], "celandine": [f"celandine_01_{k}" for k in "abcde"],
    "blossom": ["weld", "woad", "weld", "madder"], "heather": ["heather_1", "heather_2"], "reed": ["reed_1", "reed_2"], "shrub": ["shrub_02_a", "shrub_02_c", "shrub_02_d"],
    "sapling": ["young_fir_1", "young_fir_2"], "hazel": ["hazel_1", "hazel_2"], "bramble": ["bramble_1", "bramble_2"], "young_tree": ["young_oak", "young_birch", "young_oak"], "pebble": SMALL_ROCKS, "rock": SMALL_ROCKS, "crag": [f"rock_moss_set_01_rock{k:02}" for k in range(1, 7)],
    "branches": [f"dry_branches_medium_01_{k}" for k in "abc"], "log": ["log"], "tar": ["tar_1", "tar_2"], "stump": ["tree_stump_01"],
    # Only in fields, on pastures and at springs.
    "barley": ["barley_1", "barley_2"], "flax": ["flax_1", "flax_2"], "herbs": ["herbs_1", "herbs_2", "herbs_3"], "poppy": ["poppy_1", "poppy_2"],
    "woad": ["woad"], "madder": ["madder"], "antler": ["antler_1", "antler_2"], "wool": ["wool_1", "wool_2"], "silk": ["silk_1", "silk_2"],
    "tuft": ["turf_1", "turf_2"], "grit": SMALL_ROCKS, "straw": ["straw_1", "straw_2"], "chips": ["chips_1", "chips_2"],
    "mushroom": ["mushroom_1", "mushroom_2"], "daisy": ["daisy_1", "daisy_2"],
    "camp": ["camp"], "millstone": ["millstone"], "planks": ["planks"],
    "stones": FLAT_ROCKS, "roots": ["roots_1", "roots_2"], "deadwood": [f"dry_branches_medium_01_{k}" for k in "bc"], "molehill": ["molehills_1", "molehills_2"],
    "weed": ["turf_high_1", "turf_high_2"],
    "wheel": ["wheel"], "sacks": ["sacks_1", "sacks_2"], "crate": ["crate"], "woodpile": ["woodpile_1", "woodpile_2"], "chopping": ["chopping"], "bucket": ["bucket_1", "bucket_2"], "rope": ["rope"], "staves": ["staves_1", "staves_2"], "scrap": ["scrap_1", "scrap_2"], "embers": ["embers"], "hoofprints": ["hoofprints"], "litter": ["litter_1", "litter_2"],
    "anthill": ["anthill"], "burrow": ["burrow"], "bones": ["bones"], "feathers": ["feathers_1", "feathers_2"], "nest": ["nest"],
    "rut": ["rut_1", "rut_2"], "spring": ["spring_1", "spring_2"], "spring_reed": ["reed_1", "reed_2"], "seep": ["tar_1", "tar_2"],
    "butterfly": ["butterfly_1", "butterfly_2"], "dragonfly": ["dragonfly"], "firefly": ["firefly"],
}


def log(part):
    """The fallen trunk as it comes to rest, so that it only has to follow the slope."""
    p, n, uv, i = part
    (roll, up), (long, rise) = ((np.cos(t), np.sin(t)) for t in LIES[:2])
    # First along its length, about north; then it rolls about east; as patch.py lays it.
    turn = np.array([[roll, -up, 0], [up, roll, 0], [0, 0, 1]]) @ np.array([[1, 0, 0], [0, long, -rise], [0, rise, long]])
    p, n = p @ turn.T, n @ turn.T
    low = np.sort(p[:, 1])[len(p) // 200]
    return {"Scan": dict(p=p - [p[:, 0].mean(), low + .10, p[:, 2].mean()], n=n, uv=uv, i=i, c=np.ones((len(p), 4)))}


def ledge(part, seed, high=.31):
    """A rock pressed flat, with ore along its cracks: red at a corner says how much."""
    p, n, uv, i = part
    q = p * 2.1 + seed
    # Thin sheets through the rock where two soft fields cross zero, wider in some places than in others.
    near = np.minimum(abs(trees.wobble(q, seed)), abs(trees.wobble(q * 1.7, seed + 1)) * 1.3)
    much = np.clip(1.5 - near / (.035 + .065 * np.clip(trees.wobble(p, seed + 2) + .5, 0, 1)), 0, 1)
    p, n = p * [1.15, high / p[:, 1].max(), 1.15], unit(n * [1, 1.8, 1])
    return {"Ore": dict(p=p, n=n, uv=uv, i=i, c=np.stack([much, np.ones(len(p)), np.ones(len(p)), np.ones(len(p))], 1))}


def main(to, scanned):
    """`scanned(name)` gives the parts of a scan. Returns {shape: (triangles, scan or None)}."""
    made = {}
    for k, (name, (scan, many, wide)) in enumerate(TURF.items()):
        tufts = {part[len(scan) + 1:]: value for part, value in scanned(scan).items()}
        made[name] = trees.write(turf(tufts, many, wide, 40 + k), to / f"{name}.glb"), scan
    for name, make in OWN.items():
        made[name] = trees.write(make(), to / f"{name}.glb"), None
    made["log"] = trees.write(log(scanned("dead_tree_trunk_02")["dead_tree_trunk_02"]), to / "log.glb"), "dead_tree_trunk_02"
    rocks = scanned("rock_moss_set_02")
    for k, name in enumerate(("rock07", "rock12", "rock10"), 1):
        made[f"ore_{k}"] = trees.write(ledge(rocks[f"rock_moss_set_02_{name}"], 50 + k), to / f"ore_{k}.glb"), "rock_moss_set_02"
    return made


if __name__ == "__main__":
    import brook_files
    folder = Path(sys.argv[1])
    folder.mkdir(parents=True, exist_ok=True)
    print(json.dumps(main(folder, brook_files.scanned)))
