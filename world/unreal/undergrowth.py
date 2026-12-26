"""What stands between the trees and fills the open land: bushes, brambles, young trees. Made here, no scans.

Many of them are seen at once, so each is one material, and comes in three steps: from 0, 25 and 60 m, like the trees'
(trees.FROM). A step further off has the same outline with fewer, larger leaves. Written like trees.py: x north, y up,
z east, in metres; red at a corner is the leaf's tone, green how much light reaches it.
"""
import numpy as np

from trees import UP, comb, unit

# Triangles of the three steps.
STEPS = (8800, 960, 220)
# Name: seed, how it grows, which leaves, height, half its width, stems. bow: how far the stems hang over.
KINDS = {
    "hazel_1": dict(seed=1, part="Leaf", tall=2.5, wide=1.35, stems=13, bow=.55, leaf=.07),
    "hazel_2": dict(seed=2, part="Leaf", tall=1.9, wide=1.45, stems=15, bow=.70, leaf=.095),
    "bramble_1": dict(seed=3, part="Leaf", tall=.75, wide=1.25, stems=17, bow=1.7, leaf=.075),
    "bramble_2": dict(seed=4, part="Leaf", tall=.60, wide=.95, stems=14, bow=1.9, leaf=.07),
    "young_oak": dict(seed=5, part="Leaf", tall=3.9, wide=1.05, stems=1, bow=.12, leaf=.105, from_=.28),
    "young_birch": dict(seed=6, part="Gold", tall=4.4, wide=.80, stems=1, bow=.10, leaf=.07, from_=.22),
    "young_fir_1": dict(seed=7, part="Needle", tall=2.8, wide=.95),
    "young_fir_2": dict(seed=8, part="Needle", tall=1.7, wide=.75),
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
    # Bunches of leaves at the twigs' ends.
    most = STEPS[0] // 4 - 130
    who = rng.integers(0, len(at), most)
    base = at[who] + rng.normal(size=(most, 3)) * .05 * min(1.0, tall)
    middle = np.array([0, tall * .42, 0])
    out = unit((base - middle) / [wide, tall * .6, wide])
    face = unit(way[who] * .7 + out * .5 + rng.normal(size=(most, 3)) * .6 - UP * .12)
    size = one["leaf"] * rng.uniform(.8, 1.25, most)
    tone, deep = rng.random(most) * .72, np.clip(np.linalg.norm((base - middle) / [wide, tall * .6, wide], axis=1), .05, 1)
    p, n, i = wood(stems, step, 300)
    left = (STEPS[step] - len(i)) // (4, 2, 1)[step]
    pick = np.arange(most) if step == 0 else rng.permutation(most)[:left]
    more = (most / len(pick)) ** (0, .43, .40)[step]
    x = unit(np.cross(unit(UP + out * .6 + rng.normal(size=(most, 3)) * .3), face))[pick]
    # Close by a rounded leaf whose tip hangs; then foot, right, tip, left; at the last step a triangle.
    long, broad = (face[pick] * (size[pick] * more)[:, None]), x * (size[pick] * more * (.29 if step < 2 else .60))[:, None]
    foot = base[pick] - long * (0, 0, .35)[step]
    corner = np.stack([foot, foot + long * .5 + broad, foot + long, foot + long * .5 - broad], 1)
    uv = np.array([[.5, 1.], [.76, .4], [.5, 0], [.24, .4]])
    tri = np.array([(0, 3, 1), (3, 2, 1)])
    if step == 0:
        hang = np.cross(long, x) * rng.uniform(.05, .22, (len(pick), 1))
        hang *= np.where(hang[:, 1:2] > 0, -1, 1)
        low, high = foot + long * .30, foot + long * .68 + hang * .4
        corner = np.stack([foot, low + broad, high + broad * .82, foot + long + hang, high - broad * .82, low - broad], 1)
        uv = np.array([[.5, 1.], [.76, .68], [.71, .32], [.5, 0], [.29, .32], [.24, .68]])
        tri = np.array([(0, 5, 1), (5, 4, 1), (4, 2, 1), (4, 3, 2)])
    if step == 2:
        corner, uv, tri = np.stack([foot - broad * .8, foot + broad * .8, foot + long * 1.2], 1), np.array([[.3, .7], [.7, .7], [.5, .1]]), np.array([(0, 2, 1)])
    corner[..., 1] = np.minimum(corner[..., 1], tall * 1.15)
    c = corner.shape[1]
    normal = np.repeat(unit(out[pick] * .8 + UP * .5), c, 0)
    leaf_tri = (tri[None] + np.arange(len(pick))[:, None, None] * c).reshape(-1, 3)
    shades = np.stack([np.repeat(tone[pick], c), np.repeat(deep[pick], c)], 1)
    return joined(one["part"], (p, n, np.tile([.5, .5], (len(p), 1)), i, np.tile([0., .0], (len(p), 1))), (corner.reshape(-1, 3), normal, np.tile(uv, (len(pick), 1)), leaf_tri, shades))


def young_fir(one, step):
    """Whorls of drooping boughs, each a few long pointed fans of needles."""
    rng = np.random.default_rng(one["seed"])
    tall, wide = one["tall"], one["wide"]
    foot, way, size, y, turn = [], [], [], .06, 0.0
    while y < tall * .97:
        left = 1 - y / tall
        for _ in range(7):
            turn += 2.399 + rng.normal() * .2
            out = np.array([np.cos(turn), .16 - .42 * left, np.sin(turn)])
            reach = wide * (left ** .8 + .05) * rng.uniform(.6, 1.15)
            high = max(.03, y + rng.normal() * tall * .035 * left)
            for k in range(6):
                s = k / 6
                for sign in (-1, 1):
                    side = np.cross(UP, unit(out)) * sign
                    foot.append(np.array([0, high, 0]) + out * reach * s)
                    way.append(unit(unit(out) + side * rng.uniform(.6, .95) * (k < 5) - UP * rng.uniform(.0, .22)))
                    size.append(reach * (.46 - .26 * s) + .05)
        y += tall * (.028 + .040 * left)
    foot, way, size = np.array(foot), np.array(way), np.array(size)
    p, n, i = wood([(np.stack([0 * (h := np.linspace(-.1, tall, 13)), h, 0 * h], 1), .035 * tall / 2.8 * (1.05 - np.linspace(0, 1, 13)))], step, 300)
    if step == 0:
        pairs = np.clip((size * (STEPS[0] - 200) / size.sum() / 2).astype(int), 2, 9)
        corner, who, t = comb(foot, way, size * 1.12, pairs, .07 + .15 * size, rng)
        normal = np.repeat(unit(UP * .8 + unit(corner.mean(1) * [1, 0, 1]) * .7), 3, 0)
        deep = np.stack([.3 + .4 * t, .3 + .4 * t, np.ones(len(who))], 1).ravel()
        return joined(one["part"], (p, n, np.tile([.5, .5], (len(p), 1)), i, np.tile([0., .3], (len(p), 1))),
                      (corner.reshape(-1, 3), normal, np.tile([.5, .5], (len(who) * 3, 1)), np.arange(len(who) * 3).reshape(-1, 3),
                       np.stack([np.repeat(rng.random(len(foot))[who], 3), deep], 1)))
    each = 2 if step < 2 else 1
    many = min(len(foot), (STEPS[step] - len(i)) // each)
    pick = np.sort(rng.permutation(len(foot))[:many])
    more = (len(foot) / many) ** .5
    foot, way, size = foot[pick], way[pick], size[pick] * more ** (.6 if step < 2 else .2)
    side = unit(np.cross(UP, way) + rng.normal(size=(many, 3)) * .25)
    long, broad = way * size[:, None], side * (size * .17 * more ** (.8 if step < 2 else 1.1))[:, None]
    corner = np.stack([foot, foot + long * .4 + broad, foot + long - UP * size[:, None] * .1, foot + long * .4 - broad], 1)
    tri, c = np.array([(0, 3, 1), (3, 2, 1)]), 4
    if step == 2:
        corner, tri, c = np.stack([foot - broad, foot + broad, foot + long * 1.1], 1), np.array([(0, 2, 1)]), 3
    normal = np.repeat(unit(UP * .8 + unit(corner.mean(1) * [1, 0, 1]) * .7), c, 0)
    deep = np.tile([.3, .7, 1., .7] if c == 4 else [.4, .4, 1.], many)
    return joined(one["part"], (p, n, np.tile([.5, .5], (len(p), 1)), i, np.tile([0., .3], (len(p), 1))),
                  (corner.reshape(-1, 3), normal, np.tile([.5, .5], (many * c, 1)), (tri[None] + np.arange(many)[:, None, None] * c).reshape(-1, 3),
                   np.stack([np.repeat(rng.random(many), c), deep], 1)))


def joined(part, *pieces):
    first = np.cumsum([0] + [len(one[0]) for one in pieces[:-1]])
    p, n, uv, shades = (np.concatenate([one[k] for one in pieces]) for k in (0, 1, 2, 4))
    return {part: dict(p=p, n=unit(n), uv=uv, i=np.concatenate([one[3] + f for one, f in zip(pieces, first)]).astype(int),
                       c=np.column_stack([shades, np.zeros(len(p)), np.ones(len(p))]))}


def make(name, step=0):
    one = KINDS[name]
    return young_fir(one, step) if one["part"] == "Needle" else bush(one, step)
