#!/usr/bin/env python3
"""Grows our trees: branches reach for points in the crown, as real ones reach for light.

    python3 world/unreal/trees.py <folder>    writes oak_<n>.glb, fir_<n>.glb and birch_<n>.glb

Written x north, y up, z east, in metres. Parts: Bark, Pine or Birch (one picture of bark covers a
metre), Bough, Twig or Sprig (the crown of a fir, an oak or a birch in the game: strips with a picture of a leafy
branch, sprays.py) and, for a tree with every single leaf and for its shadow, Leaf, Gold, Needle or Beard (each is a cut shape, never a picture with holes; leaf.png is of make_leaf). The colour of a
corner holds: red a tone for each leaf, green how far out in the crown, alpha the sway.
"""
import json
import struct
import sys
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

import sprays

UP = np.array([0.0, 1.0, 0.0])

OAKS = [
    # seed, height, half width of the crown, thickness of the trunk, start of the crown, lean
    dict(seed=11, tall=13.0, wide=8.4, thick=.80, clear=2.5, lean=(.10, -.06), wild=.75, beard=1.0, leaves=17),
    dict(seed=23, tall=15.0, wide=6.6, thick=.52, clear=4.2, lean=(-.04, .06), wild=.55, beard=.5, knobs=13, uneven=.30),
    dict(seed=37, tall=11.0, wide=5.4, thick=.40, clear=2.8, lean=(.09, -.05), wild=.6, beard=.5),
    # Low and broad, and one that lost half its crown.
    dict(seed=41, tall=10.0, wide=8.0, thick=.62, clear=2.0, lean=(.05, .08), wild=.7, beard=.7, knobs=12, uneven=.34, leaves=7),
    dict(seed=58, tall=14.0, wide=5.6, thick=.50, clear=3.4, lean=(-.08, -.05), wild=.65, beard=.6, knobs=9, uneven=.55),
]

# Slender, with a trunk that runs up through the crown, and small leaves.
BIRCHES = [
    dict(seed=61, tall=14.0, wide=2.7, thick=.17, clear=3.4, lean=(.03, .02), wild=.5, beard=0, knobs=22, uneven=.25, lead=.90, crooked=.05, leaf=.95, leaves=22, bark="Birch", crown="Gold"),
    dict(seed=67, tall=11.5, wide=2.5, thick=.13, clear=2.2, lean=(-.05, .04), wild=.5, beard=0, knobs=18, uneven=.35, lead=.88, crooked=.07, leaf=.95, leaves=22, bark="Birch", crown="Gold"),
]

# What is left of old oaks: few boughs, bare.
DEAD = [
    dict(seed=71, tall=10.0, wide=4.6, thick=.46, clear=3.2, lean=(.06, -.08), wild=.8, beard=.9, knobs=8, uneven=.5, goals=900),
    dict(seed=79, tall=8.0, wide=3.0, thick=.40, clear=4.0, lean=(-.12, .05), wild=.9, beard=1.0, knobs=5, uneven=.6, goals=420),
]

FIRS = [
    dict(seed=5, tall=19.0, wide=4.3, thick=.29, clear=1.6, lean=(.004, .0)),
    dict(seed=8, tall=15.0, wide=3.9, thick=.21, clear=1.1, lean=(.0, .012)),
    dict(seed=13, tall=22.0, wide=4.5, thick=.33, clear=3.4, lean=(-.006, .004)),
]


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


# ---- growing

def crown(rng, one, many):
    """Points that the branches grow towards: thick at the outside, with hollows between the boughs."""
    p = unit(rng.normal(size=(many * 6, 3))) * rng.random((many * 6, 1)) ** .42
    p[:, 1] = np.where(p[:, 1] < 0, p[:, 1] * .62, p[:, 1])
    k = one.get("knobs", 19)
    knobs = unit(rng.normal(size=(k, 3)) * [1, .75, 1]) * rng.uniform(.52, .8, (k, 1))
    p = p[cKDTree(knobs).query(p)[0] < rng.uniform(.34, .50, len(p))][:many]
    if "uneven" in one:
        # Wider to one side, and lower on another.
        round_, a = np.arctan2(p[:, 2], p[:, 0]), rng.random(2) * 6.3
        far = np.hypot(p[:, 0], p[:, 2])[:, None]
        p = p * np.where([True, False, True], 1 + one["uneven"] * np.cos(round_ - a[0])[:, None], 1 - one["uneven"] * .8 * far * (1 + np.cos(round_ - a[1])[:, None]) / 2)
    middle = one["clear"] + (one["tall"] - one["clear"]) * .40
    half = (one["tall"] - middle)
    return p * [one["wide"], half, one["wide"]] + [one["lean"][0] * one["tall"], middle, one["lean"][1] * one["tall"]]


def grow(rng, one):
    """Nodes and, for each, its parent."""
    step = .22
    goals = crown(rng, one, one.get("goals", 5200))
    at, parent = [np.zeros(3)], [-1]
    way = unit(np.array([one["lean"][0], 1.0, one["lean"][1]]))
    bend = one.get("crooked", .20)
    while at[-1][1] < max(one["clear"], one["tall"] * one.get("lead", 0)):
        # An old trunk is never straight.
        way = unit(way + rng.normal(size=3) * [bend, .0, bend] + UP * .10)
        at.append(at[-1] + way * step)
        parent.append(len(at) - 2)
    at = np.array(at)
    kids = np.bincount([p for p in parent if p >= 0], minlength=len(at))
    for _ in range(170):
        far, near = cKDTree(at).query(goals)
        live = far < 6.0
        if not live.any():
            break
        pull = np.zeros_like(at)
        np.add.at(pull, near[live], unit(goals[live] - at[near[live]]))
        who = np.flatnonzero((np.linalg.norm(pull, axis=1) > 1e-6) & (kids < 3))
        if not len(who):
            break
        back = unit(at[who] - at[np.maximum(np.array(parent)[who], 0)])
        way = unit(unit(pull[who]) + back * .55 + rng.normal(size=(len(who), 3)) * one["wild"] + UP * .03)
        new = at[who] + way * step
        fresh = cKDTree(at).query(new)[0] > step * .55
        new, who = new[fresh], who[fresh]
        if not len(new):
            break
        kids = np.concatenate([kids, np.zeros(len(new), int)])
        np.add.at(kids, who, 1)
        parent += list(who)
        at = np.concatenate([at, new])
        goals = goals[cKDTree(new).query(goals)[0] > .42]
    return at, np.array(parent)


def thickness(at, parent, one):
    """Every branch carries what grows on it."""
    carried = np.zeros(len(at))
    for i in range(len(at) - 1, -1, -1):
        carried[i] = max(carried[i], 1.0)
        if parent[i] >= 0:
            carried[parent[i]] += carried[i]
    # The trunk gets its own thickness, the twigs keep theirs.
    return .006 + (one["thick"] - .006) * ((carried - 1) / (carried[0] - 1)) ** .56, carried


def chains(parent, r):
    """Cuts the tree into long branches, each running on into its thickest child."""
    kids = [[] for _ in parent]
    for i, p in enumerate(parent):
        if p >= 0:
            kids[p].append(i)
    out, todo = [], [(0, -1)]
    while todo:
        first, base = todo.pop()
        run = [base] if base >= 0 else []
        i = first
        while True:
            run.append(i)
            if not kids[i]:
                break
            order = sorted(kids[i], key=lambda k: -r[k])
            todo += [(k, i) for k in order[1:]]
            i = order[0]
        out.append((run, base >= 0))
    return out


# ---- shapes

def wobble(p, seed):
    """Soft bumps in space, about -1 to 1."""
    rng = np.random.default_rng(seed)
    out = 0
    for k, much in ((1.3, .5), (2.9, .3), (6.1, .2)):
        a = rng.normal(size=(3, 3)) * k
        ph = rng.random(3) * 6.3
        s = np.sin(p @ a.T + ph)
        out = out + much * (s[:, 0] * s[:, 1] + s[:, 2]) * .7
    return out


def spare(points, radius, step):
    """Fewer rings for a branch further away; both ends stay."""
    if not step or len(points) < 4:
        return points, radius
    keep = np.unique(np.r_[np.arange(0, len(points), 1 + step), len(points) - 1])
    return points[keep], radius[keep]


def tube(points, radius, trunk, seed, step=0, most=64):
    """A branch with a skin. The trunk spreads into roots and carries ribs and burrs."""
    n = len(points)
    way = unit(np.gradient(points, axis=0))
    side = unit(np.cross(way[0], [.31, .17, .93]))
    sides = [side]
    for i in range(1, n):
        side = unit(side - way[i] * (side @ way[i]))
        sides.append(side)
    sides = np.array(sides)
    other = np.cross(way, sides)
    big = radius[min(1, n - 1)]
    m = 64 if trunk else 5 if big < .012 else 7 if big < .03 else 12 if big < .1 else 24
    m = max(3, min(m >> step, most))
    a = np.linspace(0, 2 * np.pi, m + 1)
    ring = np.cos(a)[None, :, None] * sides[:, None] + np.sin(a)[None, :, None] * other[:, None]
    r = np.repeat(radius[:, None], m + 1, 1)
    if trunk:
        h = np.maximum(points[:, 1], 0)[:, None]
        foot = np.exp(-h / .7)
        ribs = np.abs(np.cos(a * 3.5 + .6)) ** 1.5 * .55 + np.abs(np.sin(a * 2.5 + 1.9)) ** 2 * .35
        r = r * (1 + foot * (.18 + .62 * ribs[None])) * (1 + .10 * np.cos(a * 4 + points[:, 1:2] * 1.3) * (1 - foot)) * (1.12 - .10 * np.minimum(h, 3))
    if big > .05:
        p = (points[:, None] + ring * r[..., None]).reshape(-1, 3)
        r = r * (1 + (.15 if trunk else .11) * wobble(p, seed).reshape(r.shape))
        r[:, -1] = r[:, 0]
    skin = points[:, None] + ring * r[..., None]
    along = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(points, axis=0), axis=1))])
    round_ = max(1, round(2 * np.pi * big))
    uv = np.stack([np.repeat((a / (2 * np.pi) * round_)[None], n, 0), np.repeat(along[:, None] * (1 if big > .06 else 2), m + 1, 1)], -1)
    du = np.gradient(skin, axis=1)
    du[:, 0] = du[:, -1] = skin[:, 1] - skin[:, -2]
    normal = unit(np.cross(du, np.gradient(skin, axis=0)))
    normal *= np.sign(np.sum(normal * ring, -1, keepdims=True).mean())
    i, j = np.mgrid[0:n - 1, 0:m]
    q = (i * (m + 1) + j).ravel()
    tri = np.concatenate([np.stack([q, q + 1, q + m + 1], 1), np.stack([q + 1, q + m + 2, q + m + 1], 1)])
    return skin.reshape(-1, 3), normal.reshape(-1, 3), uv.reshape(-1, 2), tri


def leaf_shape():
    """A lobed oak leaf a metre long, flat in x and z, with its rib along z: corners and triangles."""
    edge = [(.0, .0), (.035, .10), (.10, .20), (.085, .27), (.20, .40), (.14, .47), (.26, .62), (.17, .69), (.19, .82), (.09, .92), (0, 1.0)]
    right = np.array(edge)
    rib = np.array([(0, z) for _, z in edge[1:-1]])
    flat = np.concatenate([right, rib, right[1:-1] * [-1, 1]])
    k = len(right)
    R = lambda i: i                       # right edge
    M = lambda i: 0 if i == 0 else k - 1 if i == k - 1 else k + i - 1
    W = lambda i: 0 if i == 0 else k - 1 if i == k - 1 else k + len(rib) + i - 1
    tri = []
    for i in range(k - 1):
        for a in ((M(i), M(i + 1), R(i + 1)), (M(i), R(i + 1), R(i))):
            if len(set(a)) == 3:
                tri.append(a)
        for a in ((M(i), W(i + 1), M(i + 1)), (M(i), W(i), W(i + 1))):
            if len(set(a)) == 3:
                tri.append(a)
    # Folded a little along the rib, and hanging at the tip.
    height = np.abs(flat[:, 0]) * .35 - flat[:, 1] ** 2 * .16
    p = np.stack([flat[:, 0], height, flat[:, 1]], 1)
    uv = np.stack([flat[:, 0] + .5, 1 - flat[:, 1]], 1)
    return p, uv, np.array(tri)


def simple_leaf():
    """Its lobes with eight triangles, straight from edge to edge."""
    p, uv, _ = leaf_shape()
    keep = [0, 4, 5, 6, 7, 10, 23, 24, 25, 26]        # foot, right edge, tip, left edge
    tri = [(0, 6, 1), (9, 5, 4)]
    for a in range(3):
        tri += [(6 + a, 7 + a, 2 + a), (6 + a, 2 + a, 1 + a)]
    tri = np.array(tri)
    return p[keep], uv[keep], tri


def spread(points, many):
    """`many` of the points, taken evenly from all over, so that few leave no holes: their numbers."""
    cell = ((points - points.min(0)) / max(np.ptp(points, axis=0).max(), 1e-9) * 1023).astype(np.int64)
    key = sum(((cell[:, i] >> b) & 1) << (3 * b + i) for b in range(10) for i in range(3))
    at = ((np.arange(many) + np.random.default_rng(many).random(many)) * len(points) / max(many, 1)).astype(int)
    return np.sort(np.argsort(key, kind="stable")[at])


def fewer(part, corners, step, most):
    """The same crown with fewer, larger leaves: two triangles close by, one further off; `most` triangles at most."""
    many = len(part["p"]) // corners
    was = int(many * LEAVES[step])
    left = min(was, most // (2 if step == 0 else 1))
    pick = (np.sort(np.random.default_rng(step).permutation(many)[:left]) if left == was
            else spread(part["p"][::corners], left))
    of = np.array([0, 3, 5, 8] if step == 0 else [2, 5, 8])       # foot, right, tip, left; every leaf starts at its foot
    tri = np.array([(0, 3, 1), (3, 2, 1)] if step == 0 else [(2, 1, 0)])
    a = pick[:, None] * corners + of
    foot = part["p"][pick * corners][:, None]
    # A little less than the area that went, or the crown closes up; what the budget takes is made up in full, and further off, where few are left, more than that.
    p = foot + (part["p"][a] - foot) * LEAVES[step] ** -.42 * (1.0 if step == 0 else 1.7) * (was / left) ** (.5 if step < 2 else .65)
    i = tri[None] + np.arange(len(pick))[:, None, None] * len(of)
    return dict(p=p.reshape(-1, 3), n=part["n"][a].reshape(-1, 3), uv=part["uv"][a].reshape(-1, 2), i=i.reshape(-1, 3), c=part["c"][a].reshape(-1, 4))


def leaves(rng, at, parent, carried, one, each):
    """Rosettes of leaves on thin wood, turned to the light."""
    thin = np.flatnonzero((carried < 9) & (at[:, 1] > one["clear"] * .7))
    middle = np.array([one["lean"][0] * one["tall"], one["clear"] + (one["tall"] - one["clear"]) * .35, one["lean"][1] * one["tall"]])
    who = np.repeat(thin, each)
    way = unit(at[who] - at[parent[who]])
    out = unit(at[who] - middle)
    face = unit(way * .55 + out * .35 + rng.normal(size=(len(who), 3)) * .75 + [0, .12, 0])
    up = unit(UP * .75 + out * .5 + rng.normal(size=(len(who), 3)) * .45)
    x = unit(np.cross(up, face))
    y = np.cross(face, x)
    size = rng.uniform(.10, .155, len(who)) * one.get("leaf", 1.0)
    # They stand in bunches at the ends of short twigs.
    bunch = unit(rng.normal(size=(len(thin) * 3, 3)) + np.repeat(unit(at[thin] - middle), 3, 0) * .5) * rng.uniform(.08, .30, (len(thin) * 3, 1))
    pick = np.repeat(np.arange(len(thin)), each) * 3 + rng.integers(0, 3, len(who))
    base = at[who] + bunch[pick] + rng.normal(size=(len(who), 3)) * .035
    p, uv, tri = simple_leaf()
    basis = np.stack([x, y, face], 1)
    corners = base[:, None] + np.einsum("ik,nkj->nij", p, basis) * size[:, None, None]
    # The light on a leaf follows the crown more than the leaf, or the tree turns to noise.
    normal = unit(y * .6 + out * .7 + UP * .15)
    k = len(p)
    tone = np.repeat(rng.random(len(who)), k)
    depth = np.repeat(np.clip(np.linalg.norm((at[who] - middle) / [one["wide"], one["tall"] - middle[1], one["wide"]], axis=1), 0, 1), k)
    index = (tri[None] + np.arange(len(who))[:, None, None] * k).reshape(-1, 3)
    return corners.reshape(-1, 3), np.repeat(normal, k, 0), np.tile(uv, (len(who), 1)), index, tone, depth


def beard(rng, at, r, one):
    """Grey lichen that hangs from old boughs: thin strands in bunches."""
    old = np.flatnonzero((r > .016) & (r < .13) & (at[:, 1] > one["clear"] * .8))
    pick = rng.choice(old, int(len(old) * .17 * one["beard"]), replace=False)
    who = np.repeat(pick, 13)
    k = len(who)
    long = np.repeat(rng.uniform(.12, .95, len(pick)) ** 2.0, 13) * rng.uniform(.4, 1.2, k) * 1.15 + .06
    a = rng.random(k) * 6.3
    side = np.stack([np.cos(a), np.zeros(k), np.sin(a)], 1)
    top = at[who] + rng.normal(size=(k, 3)) * [.10, .0, .10] - UP * (r[who] * .7)[:, None]
    wide = rng.uniform(.006, .016, k)
    t = np.array([0, .33, .7, 1.0])
    sway = rng.normal(size=(k, 3)) * .07 * [1, 0, 1]
    mid = top[:, None] - UP * (t[None, :, None] * long[:, None, None]) + sway[:, None] * (np.sin(t * 4)[None, :, None] * long[:, None, None])
    w = (wide[:, None] * np.array([.7, 1.0, .7, .1]))[..., None] * side[:, None]
    p = np.stack([mid - w, mid + w], 2).reshape(-1, 3)
    n = np.repeat(unit(np.cross(side, UP) * .6 + UP * .6), 8, 0)
    j = np.arange(3) * 2
    one_ = np.concatenate([np.stack([j, j + 2, j + 1], 1), np.stack([j + 1, j + 2, j + 3], 1)])
    tri = (one_[None] + np.arange(k)[:, None, None] * 8).reshape(-1, 3)
    c = np.stack([np.repeat(rng.random(k), 8), np.full(8 * k, .8), np.zeros(8 * k), np.ones(8 * k)], 1)
    return dict(p=p, n=n, uv=np.zeros((len(p), 2)), i=tri, c=c)


def roots(rng, one):
    """Thick roots that leave the trunk, wind over the ground and go under: (points, thickness)."""
    turn = rng.random() * 6.3
    for k in range(8):
        a = turn + k * .785 + rng.normal() * .16
        reach = one["thick"] * rng.uniform(2.6, 5.2)
        t = np.linspace(0, 1, 26)
        side = (np.sin(t * rng.uniform(3, 5) + k) * .16 + np.sin(t * rng.uniform(7, 9)) * .05) * reach * t
        away = one["thick"] * .55 + t * reach
        out, over = np.array([np.cos(a), 0, np.sin(a)]), np.array([-np.sin(a), 0, np.cos(a)])
        thick = one["thick"] * rng.uniform(.24, .40) * (1 - t) ** .8 + .035
        # High on the trunk, then lying half in the ground, at last below it.
        up = one["thick"] * 1.5 * np.exp(-t * 7.5) + thick * .15 - .55 * t ** 2.2 + .05 * np.sin(t * 9 + k) * (1 - t)
        yield out * away[:, None] + over * side[:, None] + UP * up[:, None], thick


# From how many metres on the lighter versions stand in, for a tree of full size. The last is a flat picture
# (brook_files.py makes it); for the steps of geometry before it, what stays of them: the share of the leaves,
# the thinnest branch in metres, and the share of a fir's twigs.
FROM = [0, 25, 60, 150]
LEAVES = [.55, .32, .14]
THIN = [.009, .020, .036]
TWIGS = [1.0, 1.0, .70]
# The strips of a crown at each step, a share of them all, how much larger those are and how many pieces each has.
SPRAYS = [(1.0, 1.0, 2), (.62, 1.36, 1), (.26, 2.0, 1)]
# How many a broad crown has close by, for each square metre around it, and how long they are.
BROAD = {"Leaf": (8.0, .84), "Gold": (15.0, .60)}
# The part that shows them, for each kind of leaf.
SHOWS = {"Leaf": "Twig", "Gold": "Sprig", "Needle": "Bough"}
# The triangles of a whole tree at each step, a little under the budget of docs/plan/DRAWING.md, and of those
# what the wood may have (close by it takes what the leaves leave over).
TREE = [24000, 6400, 1490]
WOOD = [None, 1500, 420]
# Further off a branch has no more sides than this, and fewer rings.
WOOD_CLOSE = 7000
SIDES = [12, 6, 4]
TRUNKS = [24, 10, 6]
RINGS = [1, 4, 6]


def lighter(points, radius, step, trunk=False):
    """The rings of a branch at a step, and how many sides it may have. A side branch further off ends where it
    has grown too thin to be seen."""
    if step is None:
        return points, radius, 64
    thick = radius.max()
    if step == 0:
        if trunk:
            return points, radius, TRUNKS[0]
        return (*spare(points, radius, 1), 3 if thick < .012 else 4 if thick < .03 else 7 if thick < .1 else 12)
    if not trunk:
        many = max(2, int((radius >= THIN[step]).sum()) + 1)
        points, radius = points[:many], radius[:many]
    return (*spare(points, radius, RINGS[step]), (TRUNKS if trunk else SIDES)[step])


def thickest(branches, most):
    """The thickest branches that fit into `most` triangles."""
    order = sorted(range(len(branches)), key=lambda k: -branches[k][0])
    fits = np.searchsorted(np.cumsum([len(branches[k][4]) for k in order]), most, "right")
    return [branches[k] for k in sorted(order[:max(fits, 1)])]


def crowned(at, parent, carried, one, step, most):
    """The strips of a broad crown: they start on its thin branches and reach outwards. `most` triangles at most."""
    rng = np.random.default_rng(one["seed"] + 7)
    many, long = BROAD[one.get("crown", "Leaf")]
    thin = np.flatnonzero((carried < 14) & (at[:, 1] > one["clear"] * .7))
    low = min(one["clear"] * .7, at[thin, 1].min())
    middle = np.array([one["lean"][0] * one["tall"], one["clear"] + (one["tall"] - one["clear"]) * .35, one["lean"][1] * one["tall"]])
    half = [one["wide"], (one["tall"] - low) / 2, one["wide"]]
    total = int(many * 4 * np.pi * (np.prod(half) ** 1.6 / 3 * (1 / half[0] ** 1.6 + 1 / half[1] ** 1.6 + 1 / half[2] ** 1.6)) ** .625 * min(1, one.get("goals", 5200) / 5200))
    share, more, parts = SPRAYS[step]
    # The same strips at every step, only fewer, or the crown would jump.
    who = thin[rng.integers(0, len(thin), total)]
    out, way = unit(at[who] - middle), unit(at[who] - at[parent[who]])
    go = unit(way * .45 + out * .75 + rng.normal(size=(total, 3)) * .55 + UP * .05)
    up = unit(UP * .6 + out * .5 + rng.normal(size=(total, 3)) * .6)
    size, tone = long * one.get("leaf", 1.0) * rng.uniform(.75, 1.25, total), rng.random(total) * (.87 if one.get("crown", "Leaf") == "Leaf" else 1)
    deep = np.clip(np.linalg.norm((at[who] - middle) / [one["wide"], one["tall"] - middle[1], one["wide"]], axis=1), 0, 1)
    left = min(int(total * share), most // (2 * parts))
    more *= (total * share / left) ** .5
    k = slice(0, left)
    normal = unit(out + UP * .25)
    return sprays.strips(rng, (at[who] - go * .12)[k], go[k], up[k], size[k] * more, .95, normal[k], tone[k], deep[k], parts, .22)


def oak(one, each=11, step=None, single=False):
    """`step` picks one of the lighter versions; without it the tree has every leaf. `single`: a lighter version of
    single leaves, for the shadow."""
    rng = np.random.default_rng(one["seed"])
    at, parent = grow(rng, one)
    r, carried = thickness(at, parent, one)
    branches = []                                   # how thick, then the shape and its sway
    for k, (run, side) in enumerate(chains(parent, r)):
        points, radius = at[run].copy(), r[run].copy()
        if side and len(run) > 1:
            radius[0] = radius[1]          # a side branch starts inside its bough
        if run[0] == 0:
            points = np.concatenate([[points[0] - UP * .5], points])
            radius = np.concatenate([[radius[0]], radius])
        if len(points) < 2 or step is not None and side and radius.max() < THIN[step]:
            continue
        radius[-1] *= .35
        # Finer rings along the trunk, for its bumps.
        if run[0] == 0 and not step:
            t = np.arange(len(points)); f = np.linspace(0, len(points) - 1, len(points) * 3)
            points = np.stack([np.interp(f, t, points[:, i]) for i in range(3)], 1); radius = np.interp(f, t, radius)
        thick = radius.max()
        points, radius, most = lighter(points, radius, step, run[0] == 0)
        p, n, u, i = tube(points, radius, run[0] == 0, one["seed"] + k, step or 0, most)
        sway = np.clip(1 - np.repeat(radius, len(p) // len(points)) / .12, 0, 1) ** 2
        branches.append((np.inf if run[0] == 0 else thick, p, n, u, i, sway))
    for k, (points, radius) in enumerate(roots(rng, one)):
        if step and step > 1 or one["thick"] < .2:
            continue
        thick = radius.max()
        points, radius, most = lighter(points, radius, step)
        p, n, u, i = tube(points, radius, False, one["seed"] * 100 + k, step or 0, most)
        branches.append((thick, p, n, u, i, np.zeros(len(p))))
    if step is not None and not single:
        branches = thickest(branches, WOOD[step] or WOOD_CLOSE)
        crown_ = crowned(at, parent, carried, one, step, TREE[step] - sum(len(b[4]) for b in branches))
        return {one.get("bark", "Bark"): joined(branches), SHOWS[one.get("crown", "Leaf")]: crown_}
    lp, ln, lu, li, tone, depth = leaves(rng, at, parent, carried, one, one.get("leaves", each))
    leaf = dict(p=lp, n=ln, uv=lu, i=li, c=np.stack([tone, depth, np.zeros(len(tone)), np.ones(len(tone))], 1))
    if step is not None:
        # Close by the wood takes what the leaves leave over; further off it is the other way round.
        if step:
            branches = thickest(branches, WOOD[step])
        crown_ = fewer(leaf, 10, step, TREE[step] - (sum(len(b[4]) for b in branches) if step else 0))
        if not step:
            branches = thickest(branches, TREE[step] - len(crown_["i"]))
    bark = joined(branches)
    if step is not None:
        return {one.get("bark", "Bark"): bark, one.get("crown", "Leaf"): crown_}
    return {"Bark": bark, "Leaf": leaf, "Beard": beard(rng, at, r, one)}


def joined(branches):
    """The branches of a broad tree as one part."""
    first = np.cumsum([0] + [len(b[1]) for b in branches[:-1]])
    _, P, N, U, T, S = zip(*branches)
    p = np.concatenate(P)
    return dict(p=p, n=np.concatenate(N), uv=np.concatenate(U), i=np.concatenate([i + f for i, f in zip(T, first)]),
                c=np.stack([np.full(len(p), .5), np.zeros(len(p)), np.zeros(len(p)), np.concatenate(S) * .6], 1))


def comb(start, way, size, pairs, reach, rng):
    """Twigs of needles seen from close by, each a row of slim teeth to both sides: the corners
    (tooth, 3, 3), the twig of each tooth and how far out on it the tooth stands, 0 to 1. `reach`: metres of a needle."""
    who = np.repeat(np.arange(len(size)), pairs * 2)
    first = np.repeat(np.cumsum(pairs * 2) - pairs * 2, pairs * 2)
    k = np.arange(len(who)) - first
    t, sign = (k // 2) / pairs[who], np.where(k % 2, 1.0, -1.0)
    each = size[who] / pairs[who]
    side = unit(np.cross(UP, way))
    roll = rng.normal(0, .35, len(size))[:, None]
    side = (side * np.cos(roll) + np.cross(way, side) * np.sin(roll))[who]
    each = np.minimum(each, .034 + .10 * each)                             # slim, whatever the twig is long
    foot = start[who] + way[who] * (t * size[who])[:, None] - UP * (t ** 2 * size[who] * .14)[:, None]
    long = np.broadcast_to(reach, len(size))[who] * (1.1 - .55 * t) * rng.uniform(.75, 1.25, len(who))
    tip = foot + unit(way[who] * .85 + side * sign[:, None] + UP * rng.normal(.10, .16, len(who))[:, None]) * (long + each * .5)[:, None]
    return np.stack([foot, foot + way[who] * each[:, None] - UP * (each * .1)[:, None], tip], 1), who, t


def combed(start, way, size, step, most):
    """A fir's twigs from afar: combs close by, further off a pointed flat shape as wide as its needles.
    `most` triangles at most."""
    if step == 0:
        rng = np.random.default_rng(0)
        pairs = np.maximum(2, size / size.mean() * (most / len(size) / 2 - .55)).astype(int)
        pairs = np.minimum(pairs, 12)
        p, who, t = comb(start, way, size, pairs, .125, rng)
        normal = np.repeat(unit(UP * .8 + unit(p.mean(1) * [1, 0, 1]) * .6), 3, 0)
        deep = np.stack([.35 + .5 * t, .4 + .5 * t, np.ones(len(p))], 1).ravel()
        tone = np.repeat(rng.random(len(size))[who] * .8 + rng.random(len(who)) * .2, 3)
        p = p.reshape(-1, 3)
        return dict(p=p, n=normal, uv=np.tile([[.45, .9], [.55, .9], [.5, .1]], (len(who), 1)), i=np.arange(len(p)).reshape(-1, 3),
                    c=np.stack([tone, deep, np.zeros(len(p)), np.full(len(p), .7)], 1))
    rng = np.random.default_rng(step)
    pick = np.sort(rng.permutation(len(size))[:int(len(size) * TWIGS[step])])
    more = TWIGS[step] ** -.45
    # What one triangle each, or fewer twigs, would leave bare is made up: more in width than in length.
    was = (size[pick] * more).sum() * (1 if step == 1 else .88)
    if len(pick) > most:
        pick = spread(start, most)
    much = was / ((size[pick] * more).sum() * .88)
    long_, broad = much ** .3, much ** .7
    start, way, size = start[pick], way[pick], size[pick] * more * long_
    roll = rng.normal(0, .35, len(pick))[:, None]
    side = unit(np.cross(UP, way))
    side = side * np.cos(roll) + np.cross(way, side) * np.sin(roll)
    wide = .125 * more * broad
    tip = start + way * (1.12 * size)[:, None] - UP * (size * 1.12 * .14)[:, None]
    mid = start + (tip - start) * .12
    p = np.stack([start, mid + side * wide, tip, mid - side * wide], 1)
    many = len(p)
    normal = np.repeat(unit(UP * .8 + unit(p.mean(1) * [1, 0, 1]) * .6), 4, 0)
    tone, deep = np.repeat(rng.random(len(pick)), 4), np.tile([.35, .7, 1.0, .7], many)
    # One triangle: side, tip, side.
    p, normal, tone, deep = p[:, 1:].reshape(-1, 3), normal.reshape(-1, 4, 3)[:, 1:].reshape(-1, 3), tone.reshape(-1, 4)[:, 1:].ravel(), deep.reshape(-1, 4)[:, 1:].ravel()
    uv, i = np.tile([[.6, .5], [.5, .9], [.4, .5]], (many, 1)), np.arange(many * 3).reshape(-1, 3)[:, ::-1]
    return dict(p=p, n=normal, uv=uv, i=i, c=np.stack([tone, deep, np.zeros(len(p)), np.full(len(p), .7)], 1))


def boughs(one, paths, step, most, scale=1.0):
    """The strips of a fir: along each of its `paths` one that ends it and shorter ones to both sides. Every other hangs
    from the bough like a curtain; lying flat they would all be seen from the edge, and the tree would look like a pile of plates.
    `most` triangles at most; `scale`: how large the strips are, for young trees."""
    rng = np.random.default_rng(one["seed"] + 7)
    foot, way, up, size, deep = [], [], [], [], []
    for path, reach in paths:
        go = unit(np.gradient(path, axis=0))
        t = np.linspace(0, 1, len(path))
        at = lambda x, a: np.array([np.interp(x, t, a[:, i]) for i in range(3)])
        long = min(.95 * scale, .30 * scale + .55 * reach)
        for x, sign in [(max(0, 1 - long / max(reach, .1) * .72), 0)] + [(x, (-1) ** k) for k, x in enumerate(np.arange(.08, .92, .125 * scale / max(reach, .35 * scale)))]:
            w = at(x, go)
            side = unit(np.cross(UP, w)) * sign
            hangs = sign and rng.random() < .55
            foot.append(at(x, path))
            way.append(unit(w * rng.uniform(.6, .9) + side * rng.uniform(.5, .9) - UP * (rng.uniform(.45, .95) if hangs else rng.uniform(-.05, .2))) if sign else w)
            up.append(unit(UP * (.35 if hangs else 1) + side * rng.uniform(.2, 1.1) * (1 if hangs else .3) + rng.normal(size=3) * .22))
            size.append((long if not sign else (.24 * scale + .25 * reach * (1 - x) ** .6)) * rng.uniform(.85, 1.2))
            deep.append(.12 + .88 * x)
    foot, way, up, size, deep = (np.array(a) for a in (foot, way, up, size, deep))
    share, more, parts = SPRAYS[step]
    left = min(int(len(foot) * share), most // (2 * parts))
    more *= (len(foot) * share / left) ** .5
    pick = rng.permutation(len(foot))[:left]
    normal = unit(UP * .55 + unit((foot + way * size[:, None] * .5) * [1, 0, 1]) * .8)
    tone = rng.random(len(foot))
    # Longer more than wider, or the top would lose its point.
    slim = np.clip((one["tall"] - foot[:, 1]) / (3 * scale), .25, 1)
    # They grow inwards too, or the tree would get wider further off.
    foot = foot - way * (size * (more - 1) * slim * .75)[:, None]
    return sprays.strips(rng, foot[pick], way[pick], up[pick], (size * (1 + (more - 1) * slim))[pick], .88, normal[pick], tone[pick], deep[pick], parts, .16)


def fir(one, step=None, single=False):
    """A fir: whorls of hanging boughs, their twigs combed with needles. For `step` and `single` see `oak`."""
    rng = np.random.default_rng(one["seed"])
    tall = one["tall"]
    h = np.linspace(-.5, tall, 60)
    bend = np.stack([np.sin(h * .23 + one["seed"]) * .10 + h * one["lean"][0], h, np.cos(h * .31 + one["seed"]) * .10 + h * one["lean"][1]], 1)
    many = 0
    branches = []

    def wood(points, radius, seed, sway):
        nonlocal many
        if step is not None and sway and radius.max() < THIN[step] * .8:
            return
        thick = radius.max()
        points, radius, most = lighter(points, radius, step, not sway)
        p, n, u, i = tube(points, radius, False, seed, step or 0, most)
        branches.append((thick if sway else np.inf, p, n, u, i, np.full(len(p), sway)))
        many += len(p)                                                    # the seed of the next

    def wooden():
        kept = branches if step is None else thickest(branches, WOOD[step] or WOOD_CLOSE)
        first = np.cumsum([0] + [len(b[1]) for b in kept[:-1]])
        _, P, N, U, T, S = zip(*kept)
        bark = dict(p=np.concatenate(P), n=np.concatenate(N), uv=np.concatenate(U), i=np.concatenate([i + f for i, f in zip(T, first)]))
        bark["c"] = np.stack([np.full(len(bark["p"]), .5), np.zeros(len(bark["p"])), np.zeros(len(bark["p"])), np.concatenate(S)], 1)
        return bark

    wood(bend, one["thick"] * (1.02 - np.clip(h / tall, 0, 1)) ** .9 * (1 + .5 * np.exp(-np.maximum(h, 0) / .4)), one["seed"], 0.0)
    paths, twigs = [], []                                                 # start, way, up, length
    y, turn = one["clear"], 0.0
    while y < tall - .25:
        left = 1 - y / tall
        for k in range(rng.integers(5, 8)):
            turn += 2.399 + rng.normal() * .25
            reach = one["wide"] * left ** .90 * rng.uniform(.72, 1.1)
            dead = y < one["clear"] * 1.7 and rng.random() < .55
            out = np.array([np.cos(turn), 0, np.sin(turn)])
            t = np.linspace(0, 1, max(4, int(reach / .16)))
            drop = -.36 * left * reach * t ** 1.3 + .16 * reach * t ** 4 + (1 - left) * reach * .55 * t
            start = np.array([np.interp(y, h, bend[:, 0]), y + rng.normal() * .08, np.interp(y, h, bend[:, 2])])
            path = start + out * (t * reach)[:, None] + UP * drop[:, None] + np.cross(out, UP) * (np.sin(t * 5 + turn) * .05 * reach)[:, None]
            wood(path, (.007 + .017 * reach / one["wide"]) * (1.05 - t), one["seed"] + many, .25)
            if dead:
                continue
            paths.append((path, reach))
            way = unit(np.gradient(path, axis=0))
            for j in range(1, len(path)):
                size = reach * .36 * (1 - t[j]) ** .8 + .16
                for sign in (-1, 1):
                    side = np.cross(UP, way[j]) * sign
                    twigs.append((path[j] + way[j] * rng.normal() * .04, unit(way[j] * .75 + side * rng.uniform(.75, 1.05) + UP * rng.uniform(-.34, -.04)), size * rng.uniform(.8, 1.15)))
            twigs.append((path[-1], way[-1], .22))
        y += .17 + .30 * left
    start, way, size = (np.array(x) for x in zip(*twigs))
    if step is not None:
        bark = wooden()
        if not single:
            top = np.linspace(bend[-1] - UP * .9, bend[-1] + UP * .12, 4)
            return {"Pine": bark, "Bough": boughs(one, [*paths, (top, .6)], step, TREE[step] - len(bark["i"]))}
        return {"Pine": bark, "Needle": combed(start, way, size, step, TREE[step] - len(bark["i"]))}
    # Each twig is a comb: pairs of needles in small bunches, as thin triangles.
    pairs = np.maximum(3, (size / .036).astype(int))
    who = np.repeat(np.arange(len(size)), pairs)
    step = np.concatenate([np.arange(n) / n for n in pairs])
    root = start[who] + way[who] * (step * size[who])[:, None] - UP * (step ** 2 * size[who] * .16)[:, None]
    side = unit(np.cross(UP, way[who]))
    p, n, tri, tone, depth = [], [], [], [], []
    for k, (sign, lift) in enumerate(((-1, .10), (1, .10), (-1, .75), (1, .75))):
        grow_ = unit(way[who] * .85 + side * sign + UP * (lift + rng.normal(size=len(who)) * .12)[:, None])
        long = (.115 - .045 * step) * rng.uniform(.8, 1.2, len(who))
        wide = way[who] * .021
        p.append(np.stack([root - wide, root + wide, root + grow_ * long[:, None]], 1).reshape(-1, 3))
        n.append(np.repeat(unit(UP * .8 + unit(root * [1, 0, 1]) * .6 + grow_ * .3), 3, 0))
        tone.append(np.repeat(rng.random(len(who)), 3))
        depth.append(np.repeat(.25 + .75 * step, 3))
    p = np.concatenate(p)
    uv = np.tile([[.45, .9], [.55, .9], [.5, .1]], (len(p) // 3, 1))
    needles = dict(p=p, n=np.concatenate(n), uv=uv, i=np.arange(len(p)).reshape(-1, 3),
                   c=np.stack([np.concatenate(tone), np.concatenate(depth), np.zeros(len(p)), np.full(len(p), .7)], 1))
    return {"Pine": wooden(), "Needle": needles}


# ---- writing

def write(parts, path):
    """A glTF file with one mesh and one material for each part."""
    data, views, reads, prims = b"", [], [], []

    def put(a, kind, target, **more):
        nonlocal data
        views.append(dict(buffer=0, byteOffset=len(data), byteLength=a.nbytes, target=target))
        reads.append(dict(bufferView=len(views) - 1, count=len(a.reshape(-1)) if kind == "SCALAR" else len(a), type=kind,
                          componentType={"float32": 5126, "uint32": 5125, "uint16": 5123}[a.dtype.name], **more))
        data += a.tobytes() + b"\0" * (-a.nbytes % 4)
        return len(reads) - 1

    for m, part in enumerate(parts.values()):
        p = part["p"].astype("f4")
        prims.append(dict(material=m, indices=put(part["i"].astype("u4").reshape(-1), "SCALAR", 34963), attributes=dict(
            POSITION=put(p, "VEC3", 34962, min=p.min(0).tolist(), max=p.max(0).tolist()), NORMAL=put(part["n"].astype("f4"), "VEC3", 34962),
            TEXCOORD_0=put(part["uv"].astype("f4"), "VEC2", 34962),
            COLOR_0=put((part["c"] * 65535).round().astype("u2"), "VEC4", 34962, normalized=True))))
    name = Path(path).stem
    head = json.dumps(dict(asset=dict(version="2.0"), scene=0, scenes=[dict(nodes=[0])], nodes=[dict(mesh=0, name=name)],
                           meshes=[dict(name=name, primitives=prims)], materials=[dict(name=n, doubleSided=n not in ("Bark", "Pine", "Birch")) for n in parts],
                           buffers=[dict(byteLength=len(data))], bufferViews=views, accessors=reads)).encode()
    head += b" " * (-len(head) % 4)
    Path(path).write_bytes(struct.pack("<III", 0x46546C67, 2, 28 + len(head) + len(data)) + struct.pack("<II", len(head), 0x4E4F534A) + head
                           + struct.pack("<II", len(data), 0x004E4942) + data)
    return sum(len(p["i"]) for p in parts.values())


def make_leaf(path, size=512):
    """The picture of an oak leaf: rib, side veins, blotches. Grey-green, tinted by the material."""
    from PIL import Image
    y, x = np.mgrid[0:size, 0:size] / size
    z = 1 - y
    x = np.abs(x - .5)
    vein = np.exp(-(x / .006) ** 2)
    for start in np.linspace(.12, .86, 9):
        off = z - start - x * .75
        vein = np.maximum(vein, np.exp(-(off / .0055) ** 2) * np.clip(1 - x * 3.2, 0, 1) * .8)
    rng = np.random.default_rng(5)
    noise = np.zeros((size, size))
    for cells, much in ((9, .5), (27, .3), (90, .2)):
        a = Image.fromarray(rng.random((cells, cells)).astype("f4")).resize((size, size), Image.BICUBIC)
        noise += np.asarray(a) * much
    tone = .62 + (noise - .5) * .5 + vein * .28 - np.clip(x - .15, 0, 1) * .5
    colour = tone[..., None] * np.array([.78, .92, .50]) + vein[..., None] * np.array([.10, .07, .05])
    Image.fromarray((np.clip(colour, 0, 1) * 255).astype("u1")).save(path)


def make_birch(folder, size=1024):
    """The skin of a birch, a metre of it: white paper, dark dashes that lie across, cracks where it is old."""
    from PIL import Image
    from scipy.ndimage import gaussian_filter
    rng = np.random.default_rng(6)
    round_ = lambda a, s: gaussian_filter(a, s, mode="wrap")
    cloud = lambda *s: (lambda a: (a - a.min()) / (a.max() - a.min()))(round_(rng.random((size, size)), s))
    dash = np.zeros((size, size))
    y, x = np.mgrid[0:size, 0:size]
    for _ in range(420):
        cy, cx, long, high = rng.random() * size, rng.random() * size, rng.uniform(8, 60) * rng.uniform(.4, 1.6), rng.uniform(1.2, 4.0)
        dy, dx = (y - cy + size / 2) % size - size / 2, (x - cx + size / 2) % size - size / 2
        near = (abs(dy) < 3 * high) & (abs(dx) < 2 * long)
        dash[near] = np.maximum(dash[near], np.exp(-(dy[near] / high) ** 2 - (dx[near] / long) ** 4))
    old = np.clip((cloud(26, 60) - .66) * 6, 0, 1) * np.clip(cloud(3, 9) * 2.4 - .6, 0, 1)
    dark = np.clip(np.maximum(dash * .9, old), 0, 1)
    peel = cloud(2, 46)
    tone = (.74 + (cloud(30, 60) - .5) * .22 + (peel - .5) * .20)[..., None] * np.array([1.0, .95, .86])
    colour = tone * (1 - dark[..., None]) + np.array([.085, .070, .060]) * dark[..., None]
    high = round_(peel * .5 - dark, 1.0)
    slope = np.stack([-(np.roll(high, -1, 1) - np.roll(high, 1, 1)), np.roll(high, -1, 0) - np.roll(high, 1, 0), np.full(high.shape, .5)], -1)
    grey = lambda a: np.clip(a, 0, 1)
    for kind, a in (("colour", colour), ("normal", unit(slope) * .5 + .5), ("arm", np.stack([1 - dark * .4, .55 + dark * .35, dark * 0], -1))):
        Image.fromarray((grey(a) * 255).astype("u1")).save(Path(folder) / f"birch_{kind}.jpg", quality=93, subsampling=0)
    Image.fromarray((grey((high - high.min()) / (high.max() - high.min())) * 255).astype("u1")).save(Path(folder) / "birch_height.png")


if __name__ == "__main__":
    to = Path(sys.argv[1])
    to.mkdir(parents=True, exist_ok=True)
    make_leaf(to / "leaf.png")
    for kind, make, many in (("oak", oak, OAKS), ("fir", fir, FIRS), ("birch", oak, BIRCHES)):
        for n, one in enumerate(many, 1):
            print(f"{kind}_{n}: {write(make(one), to / f'{kind}_{n}.glb')} triangles")
