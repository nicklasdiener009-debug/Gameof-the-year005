"""Wheels and rivets of the bell's works with single round edges: there are many of them, and few stand at eye height."""
import functools
import sys

import kit
import make
from kit import *

MERGE = {"oak_dark": "oak", "brass": "gold", "lime": "stone_cut", "leather": "rope", "glass_gold": "fire", "lead": "iron_forged"}            # near twins are one surface


def gear(surface, teeth, module, *what, **more):
    """As in the kit. Fine teeth (under .0108 module) have sharp edges, their hubs and hoops keep the round ones."""
    plain = kit.plate
    if module < .0108:
        kit.plate = lambda *a, **b: plain(*a, **{**b, "edge": 0})
    try:
        return kit.gear(surface, teeth, module, *what, **{"rounds": 1, **more})
    finally:
        kit.plate = plain


def rivet(place, turn=None, radius=.014, surface="iron_forged"):
    kit._repeat(("low rivet", radius, surface), lambda: lathe(surface, [(radius, 0), (radius * .85, radius * .45), (radius * .45, radius * .76), (0, radius * .84)], sides=10), at(place, turn))


def chain(surface, a, b, link=.05, wire=.006):
    long, turn = kit._along(a, b)
    count = max(1, round(long / (link * .74)))
    w, h = link * .27, link * .23
    oval = [(w * math.cos(t), 0, h + w * math.sin(t)) for t in (pi * i / 4 for i in range(5))]
    oval += [(-x, 0, -z) for x, _, z in oval]
    for i in range(count):
        kit._repeat(("low link", link, wire, surface), lambda: sweep(surface, oval, circle(wire, 5), closed=True), at(V(a) + (V(b) - V(a)) * (i + .5) / count, turn @ turned(0, 0, pi / 2 * (i % 2))))


def each(key, build, places):
    """One small shape at many places, every one a part of its own."""
    for place in places:
        kit._repeat((key,), build, place)


def slim(grid=.20, merge=MERGE, sharp_under=.07, sides=1.0):
    """Over an area's make(): fewer triangles and surfaces. Round edges get one face, very small parts none; turned parts and
    swept rods get as many sides as their size asks for; near-twin surfaces are one; the points for the shade on long faces
    (make.GRID) lie further apart while this area is built."""
    merge = merge or {}

    def wrap(build):
        @functools.wraps(build)
        def run():
            finish, lathe, sweep, joined_grid, masks = kit.finish, kit.lathe, kit.sweep, make.GRID, make.masks

            def fewer_finish(mesh, surface, place=None, edge=.004, rounds=2, *more, **also):
                if edge and len(mesh.vertices):
                    spans = [max(v.co[i] for v in mesh.vertices) - min(v.co[i] for v in mesh.vertices) for i in range(3)]
                    if max(spans) < sharp_under or edge < .0016:
                        edge = 0
                return finish(mesh, merge.get(surface, surface), place, edge, 1, *more, **also)

            def count(radius, asked):
                most = 8 if radius < .03 else 12 if radius < .08 else 18 if radius < .2 else 28 if radius < .6 else 48 if radius < 1.2 else 72
                return min(asked, max(6, round(most * sides)))

            def fewer_lathe(surface, profile, place=(0, 0, 0), turn=None, sides=48, edge=0, start=0, end=2 * kit.pi, **more):
                part = (end - start) / (2 * kit.pi)
                sides = max(3, round(count(max(r for r, _ in profile), round(sides / max(part, .05))) * part))
                return lathe(surface, profile, place, turn, sides, edge, start, end, **more)

            def fewer_sweep(surface, path, section, place=(0, 0, 0), turn=None, closed=False, edge=0, round_=6, **more):
                if not isinstance(section, list):
                    round_ = min(round_, 0 if section < .025 else 1 if section < .08 else round_)
                return sweep(surface, path, section, place, turn, closed, edge, round_, **more)

            swapped = []
            for old, new in ((finish, fewer_finish), (lathe, fewer_lathe), (sweep, fewer_sweep)):
                for module in list(sys.modules.values()):
                    name = old.__name__
                    if module is not None and getattr(module, "__dict__", {}).get(name) is old:
                        setattr(module, name, new)
                        swapped.append((module, name, old))

            def plain_again(*args, **named):            # the grid is used after make(), so it goes back only here
                make.GRID, make.masks = joined_grid, masks
                return masks(*args, **named)
            make.GRID, make.masks = grid, plain_again
            try:
                build()
            finally:
                for module, name, old in swapped:
                    setattr(module, name, old)
        return run
    return wrap
