#!/usr/bin/env python3
"""Grows our trees: branches reach for points in the crown, as real ones reach for light.

    python3 world/unreal/trees.py <folder>    writes oak_<n>.glb and fir_<n>.glb

Written x north, y up, z east, in metres. Parts: Bark (one picture of bark covers a metre)
and Leaf, Needle or Beard (each is a cut shape, never a picture with holes; leaf.png is of make_leaf). The colour of a
corner holds: red a tone for each leaf, green how far out in the crown, alpha the sway.
"""
import json
import struct
import sys
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

UP = np.array([0.0, 1.0, 0.0])

OAKS = [
    # seed, height, half width of the crown, thickness of the trunk, start of the crown, lean
    dict(seed=11, tall=13.0, wide=8.4, thick=.80, clear=2.5, lean=(.10, -.06), wild=.75, beard=1.0, leaves=17),
    dict(seed=23, tall=15.0, wide=6.6, thick=.52, clear=4.2, lean=(-.04, .06), wild=.55, beard=.5),
    dict(seed=37, tall=11.0, wide=5.4, thick=.40, clear=2.8, lean=(.09, -.05), wild=.6, beard=.5),
]

FIRS = [
    dict(seed=5, tall=19.0, wide=3.3, thick=.27, clear=1.6, lean=(.004, .0)),
    dict(seed=8, tall=15.0, wide=2.9, thick=.21, clear=1.1, lean=(.0, .012)),
    dict(seed=13, tall=22.0, wide=3.6, thick=.33, clear=3.4, lean=(-.006, .004)),
]


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


# ---- growing

def crown(rng, one, many):
    """Points that the branches grow towards: thick at the outside, with hollows between the boughs."""
    p = unit(rng.normal(size=(many * 6, 3))) * rng.random((many * 6, 1)) ** .42
    p[:, 1] = np.where(p[:, 1] < 0, p[:, 1] * .62, p[:, 1])
    knobs = unit(rng.normal(size=(19, 3)) * [1, .75, 1]) * rng.uniform(.52, .8, (19, 1))
    p = p[cKDTree(knobs).query(p)[0] < rng.uniform(.34, .50, len(p))][:many]
    middle = one["clear"] + (one["tall"] - one["clear"]) * .40
    half = (one["tall"] - middle)
    return p * [one["wide"], half, one["wide"]] + [one["lean"][0] * one["tall"], middle, one["lean"][1] * one["tall"]]


def grow(rng, one):
    """Nodes and, for each, its parent."""
    step = .22
    goals = crown(rng, one, 5200)
    at, parent = [np.zeros(3)], [-1]
    way = unit(np.array([one["lean"][0], 1.0, one["lean"][1]]))
    while at[-1][1] < one["clear"]:
        # An old trunk is never straight.
        way = unit(way + rng.normal(size=3) * [.20, .0, .20] + UP * .10)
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


def tube(points, radius, trunk, seed, step=0):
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
    m = max(3, m >> step)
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


def fewer(part, corners, step):
    """The same crown with fewer, larger leaves: two triangles close by, one further off."""
    many = len(part["p"]) // corners
    pick = np.sort(np.random.default_rng(step).permutation(many)[:int(many * LEAVES[step])])
    of = np.array([0, 3, 5, 8] if step == 0 else [2, 5, 8])       # foot, right, tip, left; every leaf starts at its foot
    tri = np.array([(0, 3, 1), (3, 2, 1)] if step == 0 else [(2, 1, 0)])
    a = pick[:, None] * corners + of
    foot = part["p"][pick * corners][:, None]
    # A little less than the area that went, or the crown closes up.
    p = foot + (part["p"][a] - foot) * LEAVES[step] ** -.42 * (1.0 if step == 0 else 1.7)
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
    size = rng.uniform(.10, .155, len(who))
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


# From how many metres on the lighter versions stand in, for a tree of full size, and what stays of them:
# the share of the leaves, the thinnest branch in metres, and the share of a fir's twigs.
FROM = [0, 25, 60, 140]
LEAVES = [.55, .32, .14, .08]
THIN = [.009, .020, .036, .09]
TWIGS = [1.0, 1.0, .70, .24]


def oak(one, each=11, step=None):
    """`step` picks one of the lighter versions; without it the tree has every leaf."""
    rng = np.random.default_rng(one["seed"])
    at, parent = grow(rng, one)
    r, carried = thickness(at, parent, one)
    P, N, U, T, S = [], [], [], [], []
    many = 0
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
        if run[0] == 0:
            t = np.arange(len(points)); f = np.linspace(0, len(points) - 1, len(points) * 3)
            points = np.stack([np.interp(f, t, points[:, i]) for i in range(3)], 1); radius = np.interp(f, t, radius)
        points, radius = spare(points, radius, step)
        p, n, u, i = tube(points, radius, run[0] == 0, one["seed"] + k, step or 0)
        P.append(p); N.append(n); U.append(u); T.append(i + many); many += len(p)
        S.append(np.clip(1 - np.repeat(radius, len(p) // len(points)) / .12, 0, 1) ** 2)
    for k, (points, radius) in enumerate(roots(rng, one)):
        if step and step > 1:
            continue
        points, radius = spare(points, radius, step)
        p, n, u, i = tube(points, radius, False, one["seed"] * 100 + k, step or 0)
        P.append(p); N.append(n); U.append(u); T.append(i + many); S.append(np.zeros(len(p))); many += len(p)
    p = np.concatenate(P)
    bark = dict(p=p, n=np.concatenate(N), uv=np.concatenate(U), i=np.concatenate(T),
                c=np.stack([np.full(len(p), .5), np.zeros(len(p)), np.zeros(len(p)), np.concatenate(S) * .6], 1))
    lp, ln, lu, li, tone, depth = leaves(rng, at, parent, carried, one, one.get("leaves", each))
    leaf = dict(p=lp, n=ln, uv=lu, i=li, c=np.stack([tone, depth, np.zeros(len(tone)), np.ones(len(tone))], 1))
    if step is not None:
        return {"Bark": bark, "Leaf": fewer(leaf, 10, step)}
    return {"Bark": bark, "Leaf": leaf, "Beard": beard(rng, at, r, one)}


def sprays(start, way, size, step):
    """A fir's twigs from afar, each a pointed flat shape as wide as its needles: three close by, one further off."""
    rng = np.random.default_rng(step)
    pick = np.sort(rng.permutation(len(size))[:int(len(size) * TWIGS[step])])
    more = TWIGS[step] ** -.45
    start, way, size = start[pick], way[pick], size[pick] * more
    roll = rng.normal(0, .35, len(pick))[:, None]
    side = unit(np.cross(UP, way))
    side = side * np.cos(roll) + np.cross(way, side) * np.sin(roll)
    p = []
    for at, long, wide in ((0, .50, .100), (.28, .48, .088), (.60, .48, .070)) if step == 0 else ((0, 1.12, .125 * more),):
        foot = start + way * (at * size)[:, None]
        tip = foot + way * (long * size)[:, None] - UP * (size * long * .14)[:, None]
        mid = foot + (tip - foot) * (.42 if step < 2 else .12)
        p.append(np.stack([foot, mid + side * wide, tip, mid - side * wide], 1))
    p = np.stack(p, 1)
    tufts = p.shape[1]
    p = p.reshape(-1, 4, 3)
    many = len(p)
    normal = np.repeat(unit(UP * .8 + unit(p.mean(1) * [1, 0, 1]) * .6), 4, 0)
    tone, deep = np.repeat(rng.random(len(pick)), 4 * tufts), np.tile([.35, .7, 1.0, .7], many)
    uv, tri = np.tile([[.5, .1], [.6, .5], [.5, .9], [.4, .5]], (many, 1)), np.array([(0, 3, 1), (3, 2, 1)])
    p = p.reshape(-1, 3)
    if step > 1:
        keep = np.arange(len(p)) % 4 > 0                  # one triangle: side, tip, side
        p, normal, tone, deep, uv, tri = p[keep], normal[keep], tone[keep], deep[keep], uv[keep], np.array([(2, 1, 0)])
    i = tri[None] + np.arange(many)[:, None, None] * (len(p) // many)
    return dict(p=p, n=normal, uv=uv, i=i.reshape(-1, 3), c=np.stack([tone, deep, np.zeros(len(p)), np.full(len(p), .7)], 1))


def fir(one, step=None):
    """A fir: whorls of hanging boughs, their twigs combed with needles."""
    rng = np.random.default_rng(one["seed"])
    tall = one["tall"]
    h = np.linspace(-.5, tall, 60)
    bend = np.stack([np.sin(h * .23 + one["seed"]) * .10 + h * one["lean"][0], h, np.cos(h * .31 + one["seed"]) * .10 + h * one["lean"][1]], 1)
    P, N, U, T, S = [], [], [], [], []
    many = 0

    def wood(points, radius, seed, sway):
        nonlocal many
        if step is not None and sway and radius.max() < THIN[step] * .8:
            return
        points, radius = spare(points, radius, step)
        p, n, u, i = tube(points, radius, False, seed, step or 0)
        P.append(p); N.append(n); U.append(u); T.append(i + many); S.append(np.full(len(p), sway))
        many += len(p)

    def wooden():
        bark = dict(p=np.concatenate(P), n=np.concatenate(N), uv=np.concatenate(U), i=np.concatenate(T))
        bark["c"] = np.stack([np.full(len(bark["p"]), .5), np.zeros(len(bark["p"])), np.zeros(len(bark["p"])), np.concatenate(S)], 1)
        return bark

    wood(bend, one["thick"] * (1.02 - np.clip(h / tall, 0, 1)) ** .9 * (1 + .5 * np.exp(-np.maximum(h, 0) / .4)), one["seed"], 0.0)
    twigs = []                                                            # start, way, up, length
    y, turn = one["clear"], 0.0
    while y < tall - .25:
        left = 1 - y / tall
        for k in range(rng.integers(5, 8)):
            turn += 2.399 + rng.normal() * .25
            reach = one["wide"] * left ** .78 * rng.uniform(.72, 1.1)
            dead = y < one["clear"] * 1.7 and rng.random() < .55
            out = np.array([np.cos(turn), 0, np.sin(turn)])
            t = np.linspace(0, 1, max(4, int(reach / .16)))
            drop = -.36 * left * reach * t ** 1.3 + .16 * reach * t ** 4 + (1 - left) * reach * .55 * t
            start = np.array([np.interp(y, h, bend[:, 0]), y + rng.normal() * .08, np.interp(y, h, bend[:, 2])])
            path = start + out * (t * reach)[:, None] + UP * drop[:, None] + np.cross(out, UP) * (np.sin(t * 5 + turn) * .05 * reach)[:, None]
            wood(path, (.007 + .017 * reach / one["wide"]) * (1.05 - t), one["seed"] + many, .25)
            if dead:
                continue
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
        return {"Bark": wooden(), "Needle": sprays(start, way, size, step)}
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
    return {"Bark": wooden(), "Needle": needles}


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
                           meshes=[dict(name=name, primitives=prims)], materials=[dict(name=n, doubleSided=n != "Bark") for n in parts],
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


if __name__ == "__main__":
    to = Path(sys.argv[1])
    to.mkdir(parents=True, exist_ok=True)
    make_leaf(to / "leaf.png")
    for kind, make, many in (("oak", oak, OAKS), ("fir", fir, FIRS)):
        for n, one in enumerate(many, 1):
            print(f"{kind}_{n}: {write(make(one), to / f'{kind}_{n}.glb')} triangles")
