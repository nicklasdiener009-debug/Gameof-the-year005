"""Fewer triangles and surfaces for this machine seen as a concept: `lighten` goes over each area's make()."""
import functools
import sys

import kit
import make

GRID = .8                                 # points for the shade on long faces lie this far apart
MERGE = {"iron_cast": "iron_forged", "steel": "iron_forged", "lead": "iron_forged", "slate": "iron_forged", "oak_dark": "oak", "rope": "oak", "leather": "oak",
         "gold": "bronze", "lime": "stone_cut", "enamel_white": "stone_cut", "hot_red": "fire", "heart": "fire", "glass_gold": "fire"}


def slim(grid=GRID, merge=None, sharp_under=.09, sides=1.0):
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


def flatten():
    """Faces that lie nearly in one plane become one: worked stones keep their outline and lose their inner points.
    Curved sheets (the coil, the bell's panes, the pan) stay as they are."""
    for thing, _ in kit.parts:
        name = thing.name.split(".")[0]
        if len(thing.data.vertices) > 24 and name not in ("glass_clear", "liquid", "copper", "copper_old"):
            flat = thing.modifiers.new("flat", "DECIMATE")
            flat.decimate_type, flat.angle_limit = "DISSOLVE", .40 if name in ("stone_cut", "fire") else .25


def lighten(build):
    @functools.wraps(build)
    def run():
        build()
        flatten()
    return slim(merge=MERGE, sharp_under=.45, sides=.55)(run)
