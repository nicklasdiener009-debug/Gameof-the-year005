#!/usr/bin/env python3
"""Builds the land of the first extraction map, the Sunken Abbey.

    python3 world/build_abbey.py OUT.ffmap      a few seconds; OUT.ffblocks is its buildings alone

The plan is docs/plan/world-art/map/expedition.json; this gives it ground, water, paths and
trees, in the same map pack as the big world. The valley is closed all round by cliffs. Nobody
can be below the land, so the crypt lies as an open hall beside the valley, far out of sight:
stairs take a body from `stairs` number n to `stairs_down` number n. Its roof is one of the blocks.
"""
import argparse
import json
import pathlib
import sys

import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra, minimum_spanning_tree

import abbey_blocks
import build_map as land
import pack
from build_map import CELL, GROUND, PROP, Noise, discs, index, nearest, outside, resampled_line, smooth

SIZE, SEED = 1536, 71
# Where the cliffs begin, and how far the crypt lies south of what it is under.
RIM, ASIDE = 298, -480
GROUND_LEVEL, CRYPT_FLOOR = 40.0, 20.0
# From the spring to where the water leaves the valley: through the mill bridge, and to the east ford.
BROOKS = [[(-196, 318), (-199, 262), (-205, 200), (-240, 150), (-243, 95), (-256, 40), (-286, -20), (-316, -40)],
          [(158, 78), (196, 70), (232, 44), (262, 18), (282, 10), (316, 4)]]


def box(place, more=0.0):
    """West, north, east, south as `outside` wants it: rows count to the north here, so only the order matters."""
    w, d = place["width_m"] / 2 + more, place["depth_m"] / 2 + more
    return [place["x"] - w, place["z"] - d, place["x"] + w, place["z"] + d]


def doors(place):
    """Six metres in front of each door."""
    w, d = place["width_m"] / 2 + 6, place["depth_m"] / 2 + 6
    way = {"N": (0, d), "S": (0, -d), "E": (w, 0), "W": (-w, 0)}
    return [(place["x"] + way[one][0], place["z"] + way[one][1]) for one in place["doors"]]


def paths(plan, h, wet, noise):
    """Trodden ways: every door, way in and way out joined to its neighbours, round the houses and over the fords."""
    step = 2
    n = len(h) // step
    axis = np.arange(n) * step * CELL - SIZE / 2
    x, z = axis[None, :], axis[:, None]
    dear = 1 + .9 * np.abs(noise[::step, ::step]) + 6 * wet[::step, ::step]
    for place in plan["buildings"]:
        dear = np.where(outside(box(place, 3), x, z) == 0, 1e4, dear)
    dear = np.where(np.hypot(x, z) > RIM + 6, 1e4, dear)
    at = np.arange(n * n).reshape(n, n)
    i, j, cost = [], [], []
    for a, b in ((0, 1), (1, 0), (1, 1), (1, -1)):
        one = np.s_[:n - a, max(0, -b):n - max(0, b)]
        two = np.s_[a:, max(0, b):n - max(0, -b)]
        i.append(at[one].ravel()), j.append(at[two].ravel())
        cost.append(((dear[one] + dear[two]) * np.hypot(a, b) + 25 * np.abs(h[::step, ::step][one] - h[::step, ::step][two])).ravel())
    i, j, cost = map(np.concatenate, (i, j, cost))
    net = coo_matrix((np.r_[cost, cost], (np.r_[i, j], np.r_[j, i])), shape=(n * n,) * 2).tocsr()
    ends = [door for place in plan["buildings"] for door in doors(place)]
    ends += [(p["x"], p["z"]) for p in plan["exits"] + plan["entrances"]]
    node = [int(at[round((q + SIZE / 2) / CELL / step), round((p + SIZE / 2) / CELL / step)]) for p, q in ends]
    far, before = dijkstra(net, indices=node, return_predecessors=True)
    between = far[:, node]
    tree = minimum_spanning_tree(np.triu(between + 1e-3, 1)).toarray() > 0
    # A few more than needed, so that there is always a second way.
    for k in range(len(node)):
        tree[k, np.argsort(between[k])[1:3]] = True
    lines = []
    for a, b in zip(*np.nonzero(tree)):
        way, now = [], node[b]
        while now != node[a] and now >= 0:
            way.append((now % n * step * CELL - SIZE / 2, now // n * step * CELL - SIZE / 2))
            now = before[a, now]
        if len(way) > 1:
            lines.append(resampled_line([*way, ends[a]], 1, 5))
    return lines


def build(plan):
    land.measure(SIZE)
    n = SIZE // CELL
    noise = Noise(SEED)
    axis = np.arange(n, dtype=np.float32) * CELL - SIZE / 2
    x, z = axis[None, :], axis[:, None]
    r = np.hypot(x, z)
    broad, small = noise(70), noise(24)

    # A low hill with the abbey on it, rolling ground around, cliffs at the rim.
    h = GROUND_LEVEL + 7 * (1 - smooth(70, 250, r)) + 2.6 * broad * smooth(60, 200, r) + .35 * small
    edge = r + 7 * noise(38) * smooth(250, 330, r)
    h = h + 38 * smooth(RIM + 6, RIM + 32, edge) + 20 * smooth(RIM + 40, RIM + 170, edge) + 5 * broad * smooth(RIM + 20, RIM + 90, r)
    # At each way out a cleft in the cliff, closed at its end.
    for way in plan["exits"]:
        long = np.hypot(way["x"], way["z"])
        ahead = (x * way["x"] + z * way["z"]) / long
        aside = np.abs(x * way["z"] - z * way["x"]) / long
        inside = (1 - smooth(5, 13, aside + 1.2 * small)) * smooth(long - 60, long - 30, ahead) * (1 - smooth(long + 24, long + 36, ahead))
        rr, cc = index([(way["x"], way["z"])])
        h = h * (1 - inside) + np.minimum(h, GROUND_LEVEL + 1 + .35 * small) * inside

    # Level ground under every building, with a gentle foot.
    for place in plan["buildings"]:
        d = outside(box(place, 5), x, z)
        w = 1 - smooth(0, 16, d)
        h = h * (1 - w) + np.median(h[d == 0]) * w

    # The brooks: banks that rise gently from water to the knee.
    water = np.full((n, n), np.nan, np.float32)
    brook = np.full((n, n), land.FAR, np.float32)
    for points in BROOKS:
        line = resampled_line(points, 1, 8)
        rr, cc = index(line)
        level = np.minimum.accumulate(gaussian_filter1d(np.minimum(h[rr, cc], GROUND_LEVEL + 3), 15) - .6)
        d, at = nearest(line, level, 60)
        beside, d = d, np.where(r < RIM + 8, d, land.FAR)       # it comes out of the rock and goes back into it
        w = 1 - smooth(4, 26, d)
        h = np.where(d < 60, h * (1 - w) + np.minimum(h, at + .35 + np.maximum(0, d - 3) * .10) * w, h)
        h = np.where(beside < 60, np.maximum(h, at + .30 - 10 * (d < 3.5) - .3 * np.maximum(0, beside - 13)), h)
        h = np.where(d < 4, np.minimum(h, at - .5 + .8 * smooth(1.2, 3.8, d)), h)
        h = np.where(d < 4, np.maximum(h, at - .5), h)
        water = np.where(d < 13, at, water)
        brook = np.minimum(brook, d)

    # Trodden paths follow the ground and only smooth it.
    lines = paths(plan, h, brook < 5, small)
    points = np.concatenate(lines)
    trodden, _ = nearest(points, np.zeros(len(points)), 20)

    # The crypt: halls with a level floor in solid rock.
    crypt = np.full((n, n), land.FAR, np.float32)
    for hall in plan["crypt"]:
        crypt = np.minimum(crypt, outside(box({**hall, "z": hall["z"] + ASIDE}), x, z))
    h = np.where(crypt < 60, np.maximum(h, CRYPT_FLOOR + 40), h)
    h = np.where(crypt == 0, CRYPT_FLOOR, h)
    tunnel = plan["crypt"][1]
    river = outside([-5, tunnel["z"] + ASIDE - 88, 5, tunnel["z"] + ASIDE + 40], x, z)
    h = np.where(river < 4, CRYPT_FLOOR - .7 * (1 - smooth(0, 4, river)), h)
    water = np.where(river < 6, CRYPT_FLOOR - .1, water)

    # What the ground is made of.
    gz, gx = np.gradient(h, CELL)
    steep = np.hypot(gx, gz) + .06 * small
    wood = smooth(120, 235, r + 22 * broad)
    ground = np.where(wood > .55, GROUND["forest"], GROUND["grass"]).astype(np.uint8)
    ground[(r < 230) & (noise(40) > 1.1)] = GROUND["flowers"]
    ground[(outside(box(next(p for p in plan["buildings"] if "harcoal" in p["name"]), 8), x, z) == 0)] = GROUND["heath"]      # the charcoal burners' clearing
    ground[steep > .7] = GROUND["rock"]
    ground[(trodden < 1.7 + .5 * small) & (r < RIM + 30)] = GROUND["road"]
    for place in plan["buildings"]:
        ground[outside(box(place, 2.5 + .8 * small), x, z) == 0] = GROUND["road"]
    ground[crypt == 0] = GROUND["pale_rock"]
    wet = h < np.nan_to_num(water, nan=-1e9)
    ground[wet] = GROUND["bed"]

    # Trees and rocks: a dark wood at the rim, single old trees by the abbey, none where people fight in doors.
    rng = np.random.default_rng(SEED + 1)
    grid = 5 / CELL
    m = int(n / grid)
    pz, px = np.meshgrid(np.arange(m), np.arange(m), indexing="ij")
    tz, tx = (((p + rng.uniform(.1, .9, (m, m))) * grid).ravel() for p in (pz, px))
    iz, ix = np.minimum(tz.astype(int), n - 1), np.minimum(tx.astype(int), n - 1)
    ways = [(p["x"], p["z"]) for p in plan["entrances"] + plan["exits"]]
    free = ~wet & (r < RIM + 180) & (trodden > 3.5) & (brook > 4.5) & (crypt > 20) & ~discs(ways, 9)
    for place in plan["buildings"]:
        free &= outside(box(place, 7), x, z) > 0
        # Nothing hides a door: they are in the middle of the sides.
        w, d = place["width_m"] / 2 + 7, place["depth_m"] / 2 + 7
        free &= ~discs([(place["x"] + a, place["z"] + b) for a, b in ((w, 0), (-w, 0), (0, d), (0, -d))], 12)
    chance = np.where(steep < .75, .02 + .20 * wood, .10 * (steep < 1.6))
    stony = .012 + .05 * smooth(.35, .8, steep)
    u, v, w = rng.random((3, m * m))
    ok = free[iz, ix]
    tree, rock = ok & (u < chance[iz, ix]), ok & (u > 1 - stony[iz, ix])
    kind = np.where(v < .45 + .4 * (steep[iz, ix] > .6), PROP["pine"], np.where(w < .15, PROP["birch"], np.where(w < .27, PROP["dead_tree"], PROP["oak"])))
    kind = np.where(rock, np.where(v < .4, PROP["boulder"], PROP["stone"]), kind)
    use = np.flatnonzero(tree | rock)
    props = np.stack([kind[use], np.round(tx[use] * CELL * 100), np.round(tz[use] * CELL * 100),
                      rng.integers(0, 256, len(use)), rng.integers(85, 170, len(use))], 1).astype(np.int64)
    # As in the great wood of the big map: tall trees far apart, or nobody sees a blade coming.
    props[:, 4] = np.where(tree[use], props[:, 4] * 1.5, props[:, 4])
    level = np.where(np.isfinite(water), water, -land.FAR)
    first = plan["entrances"][0]
    props = props[~land.closes_the_way(h, level, props, (first["x"], first["z"]))]

    mm = lambda p, aside=0: (p["x"] * 1000, (p["z"] + aside) * 1000)
    places = [("entrance", *mm(p)) for p in plan["entrances"]] + [("exit", *mm(p)) for p in plan["exits"]]
    places += [("deep_exit", *mm(plan["deep_exit"], ASIDE))]
    places += [("stairs", *mm(p)) for p in plan["stairs"]] + [("stairs_down", *mm(p, ASIDE)) for p in plan["stairs"]]
    places += [(p["name"].lower().replace("'", "").replace(" ", "_"), *mm(p)) for p in plan["buildings"]]
    places += [(p["name"].lower().replace(" ", "_"), *mm(p, ASIDE)) for p in plan["crypt"]]
    # Whoever looks at the map without a round begins on the green before the church's north door.
    head = {
        "regions": ["greatwood"], "resources": [], "site_kinds": ["expedition"],
        "sites": [("sunken_abbey", 0, 1, 0, 0, RIM), ("green", 0, 1, 45_000, 100_000, 10)], "starts": [1], "deposits": [], "places": places,
        "roads": [[(round(a * 1000), round(b * 1000)) for a, b in line[::5]] for line in lines],
    }
    coarse = water[::4, ::4]
    levels = np.where(np.isfinite(coarse), np.round(np.nan_to_num(coarse) * 100), pack.DRY).astype(np.int32)
    return head, np.round(h * 100).astype(np.int32), ground, np.ones((n // 8, n // 8), np.uint8), levels, props


def main():
    a = argparse.ArgumentParser()
    a.add_argument("out", type=pathlib.Path)
    plan = json.load(open(land.ROOT / "docs/plan/world-art/map/expedition.json"))
    head, heights, *rest = build(plan)
    out = a.parse_args().out
    at = lambda x, z: float(heights[round((z + SIZE / 2) / CELL), round((x + SIZE / 2) / CELL)]) / 100
    blocks, boxes, spots = abbey_blocks.build(plan, at, CRYPT_FLOOR, ASIDE)
    data = pack.write(head, heights, *rest) + blocks
    out.write_bytes(data)
    out.with_suffix(".ffblocks").write_bytes(blocks)
    print(json.dumps({"bytes": len(data), "sha256": pack.sha256(data), "blocks": len(boxes), "spots": len(spots)}))


if __name__ == "__main__":
    sys.exit(main())
