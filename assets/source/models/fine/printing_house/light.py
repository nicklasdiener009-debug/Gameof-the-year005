"""Fewer triangles and surfaces in the printing house: `@slim()` over an area's make()."""
import functools
import sys

import bpy

import kit
import make

# near twins and small amounts are one surface, nine are left (the walls keep their red brick)
MERGE = {"iron_cast": "iron_forged", "liquid": "iron_forged", "brass": "bronze", "copper": "bronze", "copper_old": "bronze",
         "lead": "slate", "marble": "paper", "lime": "paper", "brick_fire": "brick_laid",
         "oak_dark": "oak", "leather": "oak", "rope": "oak", "glass": "glass_gold", "glass_red": "glass_gold",
         "glass_blue": "glass_gold", "heart": "glass_gold", "hot": "glass_gold"}


def thinned(points, within, closed):
    """The same line with the points left out that stand less than `within` off the straight line of their neighbours."""
    points = [kit.V(p) for p in points]
    least = 6 if closed else 2
    keep, i = list(points), 1
    gone = []                                           # points left out since the last one kept
    while i < len(keep) - (0 if closed else 1) and len(keep) > least:
        a, b, c = keep[i - 1], keep[i], keep[(i + 1) % len(keep)]
        line = c - a
        off = max((p - a - line * max(0, min(1, (p - a).dot(line) / line.length_squared))).length if line.length_squared else (p - a).length for p in gone + [b])
        if off < within:
            gone.append(b)
            del keep[i]
        else:
            gone = []
            i += 1
    return [tuple(p) for p in keep]


def slim(grid=1.2, merge=MERGE, sharp_under=1.5, sides=.6, tidy=.007, high=2.2):
    """Round edges get one face, very small parts none; turned parts and swept rods get as many sides as their size asks for;
    near-twin surfaces are one; the points for the shade on long faces (make.GRID) lie further apart while this area is built. Outlines and swept paths lose points that bend them by less than
    `tidy` metres, and rivets and pins too small to see above `high` are left out."""
    merge = merge or {}

    def wrap(build):
        @functools.wraps(build)
        def run():
            finish, lathe, sweep, circle, plate, joined_grid, masks = kit.finish, kit.lathe, kit.sweep, kit.circle, kit.plate, make.GRID, make.masks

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
                if len(path) > 4 and sys._getframe(1).f_code.co_name != "drawn":     # drawn() counts the points
                    path = thinned(list(path), tidy * 1.5, closed)
                return sweep(surface, path, section, place, turn, closed, edge, round_, **more)

            def fewer_circle(radius, sides=48, middle=(0, 0), start=0):
                return circle(radius, count(radius, sides), middle, start)

            def fewer_plate(surface, outline, thick, place=(0, 0, 0), turn=None, holes=(), edge=.003, **more):
                outline = thinned(list(outline), tidy, True)
                holes = [thinned(list(h), tidy, True) for h in holes]
                return plate(surface, outline, thick, place, turn, holes, edge, **more)

            swapped = []
            for old, new in ((finish, fewer_finish), (lathe, fewer_lathe), (sweep, fewer_sweep), (circle, fewer_circle), (plate, fewer_plate)):
                for module in list(sys.modules.values()):
                    name = old.__name__
                    if module is not None and getattr(module, "__dict__", {}).get(name) is old:
                        setattr(module, name, new)
                        swapped.append((module, name, old))

            def plain_again(*args, **named):            # the grid is used after make(), so it goes back only here
                make.GRID, make.masks = joined_grid, masks
                return masks(*args, **named)
            make.GRID, make.masks = grid, plain_again
            first = len(kit.parts)
            try:
                build()
                bpy.context.view_layer.update()
                for i in range(len(kit.parts) - 1, first - 1, -1):
                    thing = kit.parts[i][0]
                    if max(thing.dimensions) < .045 and thing.matrix_world.translation.z > high:
                        del kit.parts[i]
                        bpy.data.objects.remove(thing)
            finally:
                for module, name, old in swapped:
                    setattr(module, name, old)
        return run
    return wrap
