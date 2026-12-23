"""Keeps the large late machines light: fewer sides on round parts, simpler gears, no round edges where nobody sees them
and few surfaces. Used by the late machines' own areas; no shared file is changed.

After the imports of an area: `spare(globals(), fine)`; at the end of its make(): `diet(...)`.
`fine` scales the number of sides: 1 for a building of 30 m, more for a machine seen from close by.
"""
import bmesh  # noqa: F401  (bpy must be there)
import bpy
from mathutils import Vector

import kit
import make as builder

pi = kit.pi


def sides(radius, fine=1.0, most=64):
    return min(most, max(6, int(20 * fine * max(radius, 0) ** .5)))


def spare(space, fine=1.0):
    """Puts thrifty forms of the round shapes into a module's names."""
    lathe0, sweep0 = space.get("lathe", kit.lathe), space.get("sweep", kit.sweep)

    def lathe(surface, profile, place=(0, 0, 0), turn=None, sides_=None, edge=0, **more):
        asked = more.pop("sides", sides_ or 48)
        r = max(p[0] for p in profile)
        return lathe0(surface, profile, place, turn, min(asked, sides(r, fine)), edge, **more)

    def lathe_(surface, profile, place=(0, 0, 0), turn=None, sides=48, edge=0, **more):
        return lathe(surface, profile, place, turn, sides, edge, **more)

    def rod(surface, a, b, radius, sides=24, edge=.002, **more):
        long, turn = kit._along(a, b)
        return lathe_(surface, [(0, 0), (radius, 0), (radius, long), (0, long)], a, turn, sides, edge, **more)

    def tube(surface, a, b, outer, inner, sides=32, edge=.002, **more):
        long, turn = kit._along(a, b)
        return lathe_(surface, [(inner, 0), (outer, 0), (outer, long), (inner, long), (inner, 0)], a, turn, sides, edge, **more)

    def sweep(surface, path, section, place=(0, 0, 0), turn=None, closed=False, edge=0, round_=6, **more):
        path = [Vector(p) for p in path]
        if not isinstance(section, list):
            round_ = min(round_, -2 if section < .045 / fine else -1 if section < .09 / fine else 0 if section < .2 / fine else 2)
        if len(path) >= 16 and (not closed or len(path) % 2 == 0):
            path = path[::2] + ([path[-1]] if not closed and len(path) % 2 == 0 else [])
        return sweep0(surface, path, section, place, turn, closed, edge, round_, **more)

    def gear(surface, teeth, module, thick, place=(0, 0, 0), turn=None, spokes=6, hub=None, bore=.03, rim=None, phase=0, hub_surface=None, **more):
        """kit.gear with four points to a tooth and no raised rim on small wheels."""
        r = teeth * module / 2
        top, root = r + module, r - 1.25 * module
        flank = ((-.6, root), (-.27, top), (.27, top), (.6, root))
        outline = [(q * kit.math.cos(a), q * kit.math.sin(a)) for i in range(teeth) for f, q in flank
                   for a in (2 * pi * i / teeth + phase + pi / teeth * f,)]
        hub, rim = hub or max(r * .22, bore * 1.6), rim or module * 2.2
        inner, holes = root - rim, []
        if spokes and inner - hub > .04:
            low, wide = hub * 1.15, max(.012, r * .075)
            d1, d0 = kit.math.asin(wide / 2 / inner), kit.math.asin(min(.9, wide / 2 / low))
            steps = max(3, int(48 * min(1, r ** .5) / spokes))
            for i in range(spokes):
                a, b = 2 * pi * i / spokes, 2 * pi * (i + 1) / spokes
                hole = [(inner * kit.math.cos(q), inner * kit.math.sin(q)) for j in range(steps + 1) for q in (a + d1 + (b - a - 2 * d1) * j / steps,)]
                for q, s in ((b - d0 * 1.1, 1.25), ((a + b) / 2, 1.05), (a + d0 * 1.1, 1.25)):
                    hole.append((low * s * kit.math.cos(q), low * s * kit.math.sin(q)))
                holes.append(hole)
        with kit.placed(place, turn):
            half = thick / 2
            wheel = kit.plate(surface, outline, thick, holes=holes or [kit.circle(bore, sides(bore, fine * 2))], edge=min(.003, module * .12), **more)
            lathe_(hub_surface or surface, [(bore, -half * 1.7), (hub * .85, -half * 1.7), (hub, -half * 1.35), (hub, half * 1.35), (hub * .85, half * 1.7), (bore, half * 1.7), (bore, -half * 1.7)], sides=40)
            if holes and r > .9:
                for s in (-1, 1):
                    tube(surface, (0, 0, s * half - .003), (0, 0, s * half + .003), inner + rim * .6, inner + rim * .08, sides=96, edge=0)
        return wheel

    space.update(lathe=lathe_, rod=rod, tube=tube, sweep=sweep, gear=gear)


def diet(same=None, small=.5, thin=.008, grid=None):
    """Call at the end of an area's make(). `same`: surfaces that are drawn as another one. Round edges go from parts
    smaller than `small` and from edges narrower than `thin`, the rest get one step. `grid`: the builder's points for
    shade are this far apart for this area only."""
    for thing, _ in kit.parts:
        name = thing.name.split(".")[0]
        other = (same or {}).get(name)
        if other:
            bpy.data.materials.get(other) or bpy.data.materials.new(other)
            thing.name = other
        for m in list(thing.modifiers):
            if m.type == "BEVEL":
                if m.width < thin or max(thing.dimensions) < small:
                    thing.modifiers.remove(m)
                else:
                    m.segments = 1
    if grid:
        usual, masks = builder.GRID, builder.masks
        builder.GRID = grid

        def once(*a, **more):
            builder.GRID, builder.masks = usual, masks
            return masks(*a, **more)
        builder.masks = once
