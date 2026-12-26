"""What stands between the trees and fills the open land: bushes, brambles, young trees. Made here, no scans.

Many of them are seen at once, so each is one material, and comes in three steps: from 0, 25 and 60 m, like the trees'
(trees.FROM). Their leaves are strips with a picture of a leafy branch (sprays.py); a step further off has the same
outline with fewer, larger ones. Their shadow is made of single leaves, which have no holes to look up. Written like trees.py: x north, y up,
z east, in metres; red at a corner is the leaf's tone, green how much light reaches it.
"""
import numpy as np

import sprays
from trees import SPRAYS, UP, boughs, unit

# Triangles of the three steps, and of the shadow.
STEPS = (3000, 800, 300)
SHADE = 220
# Name: seed, which leaves (land_numbers.SPRAYS), height, half its width, stems. bow: how far the stems hang over; long: a spray.
KINDS = {
    "hazel_1": dict(seed=1, part="Bush", tall=2.5, wide=1.35, stems=13, bow=.55, long=0.56),
    "hazel_2": dict(seed=2, part="Bush", tall=1.9, wide=1.45, stems=15, bow=.70, long=0.6),
    "bramble_1": dict(seed=3, part="Bush", tall=.75, wide=1.25, stems=17, bow=1.7, long=0.44),
    "bramble_2": dict(seed=4, part="Bush", tall=.60, wide=.95, stems=14, bow=1.9, long=0.4),
    "young_oak": dict(seed=5, part="Twig", tall=3.9, wide=1.05, stems=1, bow=.12, long=0.62, from_=.28),
    "young_birch": dict(seed=6, part="Sprig", tall=4.4, wide=.80, stems=1, bow=.10, long=0.46, from_=.22),
    "young_fir_1": dict(seed=7, part="Bough", tall=2.8, wide=.95),
    "young_fir_2": dict(seed=8, part="Bough", tall=1.7, wide=.75),
}


def stem(points, radius, sides=3):
    """A thin branch of few corners."""
    way = unit(np.gradient(points, axis=0))
    a = unit(np.cross(way, [.31, .17, .93]))
    b = np.cross(way, a)
    turn = np.arange(sides) * 2 * np.pi / sides
    ring = a[:, None] * np.cos(turn)[None, :, None] + b[:, None] * np.sin(turn)[None, :, None]
    p = points[:, None] + ring * np.asarray(radius)[:, None, None]
    r, s = np.meshgrid(np.arange(len(points) - 1), np.arange(sides), indexing="ij")
    q, e = (r * sides + s).ravel(), (r * sides + (s + 1) % sides).ravel()
    return p.reshape(-1, 3), ring.reshape(-1, 3), np.concatenate([np.stack([q, e, q + sides], 1), np.stack([e, e + sides, q + sides], 1)])


def wood(stems, step, most):
    """The stems, simpler with each step; none are left at the last one but a single trunk."""
    p, n, i, first = [], [], [], 0
    for points, radius in stems[:max(1, len(stems) // (step + 1))] if step < 2 or len(stems) == 1 else []:
        keep = np.unique(np.linspace(0, len(points) - 1, (7, 4, 3)[step]).astype(int))
        a, b, c = stem(points[keep], np.asarray(radius)[keep] * (1, 1.2, 1.5)[step])
        if first + len(a) > most:
            break
        p.append(a), n.append(b), i.append(c + first)
        first += len(a)
    if not p:
        return np.zeros((0, 3)), np.zeros((0, 3)), np.zeros((0, 3), int)
    return np.concatenate(p), np.concatenate(n), np.concatenate(i)


def bush(one, step):
    """Stems from one foot that bow outwards, and leaves on all of them; with a single stem a young tree."""
    rng = np.random.default_rng(one["seed"])
    tall, wide, many = one["tall"], one["wide"], one["stems"]
    t, stems, at, way = np.linspace(0, 1, 13), [], [], []
    for k in range(many):
        turn = 2.399 * k + rng.normal() * .3
        out = np.array([np.cos(turn), 0, np.sin(turn)])
        far = wide * (rng.uniform(.35, 1) if many > 1 else .15)
        high = tall * (1 - .35 * (far / wide) ** 2 * (many > 1)) * rng.uniform(.8, 1)
        # Up, and over: brambles come down to the ground again.
        up = high * np.sin(np.clip(t * (np.pi / 2) * (1 + .5 * one["bow"]), 0, 2.7)) if one["bow"] > 1 else high * (t - .16 * one["bow"] * t ** 3)
        points = out * (far * t ** (1.0 if one["bow"] > 1 else 1.7))[:, None] + UP * (up - .12 * (t == 0))[:, None]
        points[1:-1] += rng.normal(size=(11, 3)) * [.03, .01, .03]
        stems.append((points, (.017 if many > 1 else .034) * (1.08 - t) * (tall / 2.4) ** .5))
        twigs = 44 if many > 1 else 420
        u = rng.uniform(one.get("from_", .12), 1, twigs)
        foot = np.stack([np.interp(u, t, points[:, j]) for j in range(3)], 1)
        side = rng.normal(size=(twigs, 3)) * [1, .45, 1] + [0, .25, 0]
        reach = (.34 if many > 1 else wide * (1.12 - u) ** .7 * .95) * rng.uniform(.25, 1, twigs)
        at.append(foot + unit(side) * reach[:, None] * min(1, tall))
        way.append(unit(side))
    at, way = np.concatenate(at), np.concatenate(way)
    at[:, 1] = np.maximum(at[:, 1], .05)
    share, more, parts = SPRAYS[step or 0]
    more = min(more, 1.6 if one["stems"] > 1 else 1.4)
    p, n, i = wood(stems, step or 0, 300)
    many = min(len(at), 380 if one["stems"] > 1 else 300)
    left = int(many * share) if step is not None else SHADE - 20
    pick = rng.permutation(len(at))[:many][:left]
    at, way = at[pick], way[pick]
    middle = np.array([0, tall * .42, 0])
    out = unit((at - middle) / [wide, tall * .6, wide])
    go = unit(way * .6 + out * .5 + rng.normal(size=at.shape) * .35 + UP * .12)
    up = unit(UP * .8 + out * .5 + rng.normal(size=at.shape) * .5)
    size = one["long"] * rng.uniform(.75, 1.25, len(at)) * more
    if one["stems"] == 1:
        size *= np.clip((tall * 1.06 - at[:, 1]) / (tall * .5), .38, 1)          # a young tree ends in a point
    tone = rng.random(len(at)) * .72
    deep = np.clip(np.linalg.norm((at - middle) / [wide, tall * .6, wide], axis=1), .05, 1)
    # Half inside the bush, so that its outline stays where its twigs end.
    foot = at - go * (size * (1 - .45 / more))[:, None]
    foot[:, 1] = np.maximum(foot[:, 1], .02)
    if step is None:
        return {"Leaf": shade(foot, go, np.cross(up, go), size, .34)}
    leaves = sprays.strips(rng, foot, go, up, size, .95, unit(out * .8 + UP * .5), tone, deep, parts, .15)
    leaves["p"][:, 1] = np.maximum(leaves["p"][:, 1], .02)
    return joined(one["part"], (p, n, i), leaves)


def shade(foot, way, side, long, broad):
    """What throws the shadow: a triangle in the place of each strip."""
    side, long = unit(side), long[:, None]
    p = np.stack([foot, foot + way * long + side * long * broad, foot + way * long - side * long * broad], 1)
    many = len(p)
    return dict(p=p.reshape(-1, 3), n=np.tile(UP, (many * 3, 1)), uv=np.tile([.5, .5], (many * 3, 1)), i=np.arange(many * 3).reshape(-1, 3), c=np.ones((many * 3, 4)))


def young_fir(one, step):
    """Whorls of boughs on a thin trunk, the lowest nearly on the ground."""
    rng = np.random.default_rng(one["seed"])
    tall, wide = one["tall"], one["wide"]
    paths, y, turn, t = [], .10, 0.0, np.linspace(0, 1, 5)
    while y < tall * .95:
        left = 1 - y / tall
        for _ in range(6):
            turn += 2.399 + rng.normal() * .2
            reach = wide * (left ** .85 + .06) * rng.uniform(.7, 1.12)
            out = np.array([np.cos(turn), 0, np.sin(turn)])
            foot = np.array([0, max(.05, y + rng.normal() * tall * .02), 0])
            paths.append((foot + out * (t * reach)[:, None] + UP * (reach * (t * (.55 - .75 * left) + .10 * t ** 3))[:, None], reach))
        y += tall * (.045 + .055 * left)
    top = np.stack([0 * t, tall * (.80 + .21 * t), 0 * t], 1)
    leaves = boughs(one, [*paths, (top, tall * .2)], step or 0, STEPS[step or 0] - 60, .50 * (tall / 2.8) ** .5)
    leaves["p"][:, 1] = np.maximum(leaves["p"][:, 1], .02)
    if step is None:
        # The first and the last two corners of each strip.
        a = leaves["p"].reshape(-1, 6, 3)[:SHADE]
        foot, way = a[:, :2].mean(1), a[:, 4:].mean(1) - a[:, :2].mean(1)
        long = np.linalg.norm(way, axis=1)
        return {"Leaf": shade(foot, unit(way), a[:, 1] - a[:, 0], long * 1.5, .5)}
    high = np.linspace(-.1, tall * .97, 13)
    p, n, i = wood([(np.stack([0 * high, high, 0 * high], 1), .035 * tall / 2.8 * (1.05 - np.linspace(0, 1, 13)))], step, 300)
    return joined(one["part"], (p, n, i), leaves)


def joined(part, stems, leaves):
    """Stems and leaves as one part: the stems show the filled corner of the leaves' picture."""
    p, n, i = stems
    bare = dict(p=p, n=unit(n), uv=np.tile(sprays.FULL, (len(p), 1)), i=i, c=np.tile([0., 0, 0, .3], (len(p), 1)))
    return {part: {key: np.concatenate([bare[key], leaves[key] + (len(p) if key == "i" else 0)]) for key in bare}}


def make(name, step=0):
    """`step` 0 to 2, or None for what throws the shadow."""
    one = KINDS[name]
    return young_fir(one, step) if one["part"] == "Bough" else bush(one, step)
