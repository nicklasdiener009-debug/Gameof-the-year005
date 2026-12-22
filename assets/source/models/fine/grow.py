"""Concept pictures of an upgraded machine: the built machine, made taller and with larger wheels.

    python grow.py OUT PICTURE.jpg --lift 4.7 1.2 --swell rope_wheel 1.25 1 1.25 --on 0 0 3 --eye -12 -11 6
                   AREA... [--plus AREA...]

lift Z BY: everything above the height Z goes up by BY metres, so posts, ropes and rods that cross it get longer.
swell NODE X Y Z: that moving part grows about its own axle. Areas after --plus are added as they are.
Only straight members get longer; wheels, weights and curves keep their shape.
This is for pictures and films only. The movement is worked out again for the mine head, the shaping bench
and the hearth.
"""
import argparse
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import make  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402  only there once bpy is


def painted(things, plus, paint):
    """(old, new, z): every face of the old surface above z gets the new one, such as a better roof."""
    for thing in things:
        if thing.type != "MESH" or thing in plus:
            continue
        for old, new, above in paint:
            for slot, material in enumerate(list(thing.data.materials)):
                if material and material.name.split(".")[0] == old:
                    other = make.bpy.data.materials.get(new) or make.bpy.data.materials.new(new)
                    thing.data.materials.append(other)
                    last = len(thing.data.materials) - 1
                    for face in thing.data.polygons:
                        if face.material_index == slot and (thing.matrix_world @ face.center).z > above:
                            face.material_index = last
    return things


def islands(mesh):
    """The loose pieces of a mesh, as lists of vertex numbers."""
    root = list(range(len(mesh.vertices)))

    def find(i):
        while root[i] != i:
            root[i] = root[root[i]]
            i = root[i]
        return i

    for edge in mesh.edges:
        a, b = map(find, edge.vertices)
        root[a] = b
    out = {}
    for i in range(len(root)):
        out.setdefault(find(i), []).append(i)
    return out


def taller_mine_head(things, up):
    """The Timber Mine Head's movement on the grown frame: the wheel sits higher, the rod is longer and the shaft deeper.

    A smaller pinion on the wheel's axle makes the same rack turn it further, so the crank stays as it is.
    """
    from mine_head_1 import laws as L
    more = (L.LIFT + up) / L.LIFT
    L.AXLE += up
    L.ROD += up
    L.LIFT += up
    L.LOW = L.TOP - L.LIFT
    L.RACK_R /= more
    L.BELL = (L.BELL[0], L.BELL[1], L.BELL[2] + up)
    L.CLAP += up
    for thing in things:
        if thing.name.startswith("rope_") and "length" in thing.keys():
            thing.data.transform(Matrix.Diagonal((1, 1, more * 1.05, 1)))
            thing["length"] *= more * 1.05
            thing["above"] *= more * 1.05


def taller_bench(things, up):
    """The Shaping Bench's movement on the grown frame: the crank goes up and both rods are longer. The wheels that carry
    the force up to it are part of the level's own area, see shaping_bench/raised.py.
    """
    from shaping_bench import laws as L
    old_feed = L.FEED_ROD
    L.CRANK += up
    L.ROD += up
    L.FEED_ROD = math.sqrt(L.MID ** 2 + (L.CRANK - L.AXLE) ** 2 - L.ARM ** 2)
    L.LOW = max(L._all, key=L.rocker) - 2 * math.pi
    L.HIGH = min(L._all, key=L.rocker)
    L.ENGAGED = L.rocker(L.HIGH) + math.pi / 3
    longer = {"connecting_rod": (up, -.36), "feed_rod": (L.FEED_ROD - old_feed, -.5)}
    for thing in things:
        name = thing.name.split(".")[0]
        if name in longer:                  # the far end and its eye move down, the middle gets longer
            by, beyond = longer[name]
            for v in thing.data.vertices:
                if v.co.z < beyond:
                    v.co.z -= by
        if name in longer or name == "crank":
            thing.matrix_world = Matrix.Translation((0, 0, up)) @ thing.matrix_world


def tall_hearth(things, level):
    """The Smelting Hearth's lift on the grown frame. Static parts are grown like the rest; the chains, buckets and ore
    come from the level's own lift area, and the wheels, flap and cam at the top move up with it.
    """
    from hearth import raised
    from hearth import lift as L
    old = L.LOOP.long
    up = raised.raise_lift(level)
    from hearth import moves as M
    M.TIPS = (M.TIPS * old + up) / L.LOOP.long
    M.INSIDE = (M.INSIDE * old + up) / L.LOOP.long
    M.BOOT = 1 - (1 - M.BOOT) * old / L.LOOP.long
    M.LONG, M.RAISED = L.LOOP.long, up
    for thing in things:
        if thing.name.split(".")[0] in ("lift_snub", "lift_head", "flap", "flap_cam", "flap_rod"):
            thing.matrix_world = Matrix.Translation((0, 0, up)) @ thing.matrix_world


CHAINS = ("lift_chain", "drive_chain_2", "bucket_", "ore_")


def grown(things, plus, lift, swell, film=False):
    """Longer only where a straight member crosses the height; everything else keeps its shape and moves whole.

    Rungs, links and other small pieces that repeat up a member are repeated into the new stretch.
    """
    for thing in things:
        if thing.type != "MESH" or thing in plus:
            continue
        name = thing.name.split(".")[0]
        if film and len(thing.keys()) and name != "rod":      # the movement places these
            continue
        here, back = thing.matrix_world.copy(), thing.matrix_world.inverted()
        axle = here.translation
        by = swell.get(name)
        at = [here @ v.co for v in thing.data.vertices]
        if by:
            at = [axle + Vector([(p[i] - axle[i]) * by[i] for i in range(3)]) for p in at]
        pieces = islands(thing.data)
        piece_of = {i: key for key, members in pieces.items() for i in members}
        crossing = {key: [] for key in pieces}
        for edge in thing.data.edges:
            crossing[piece_of[edge.vertices[0]]].append(tuple(edge.vertices))
        repeat = []
        for z, up in sorted(lift, reverse=True):
            series = {}
            for key, members in pieces.items():
                low, high = min(at[i].z for i in members), max(at[i].z for i in members)
                middle = axle.z if by else (low + high) / 2
                crosses = [(at[a], at[b]) for a, b in crossing[key] if (at[a].z - z) * (at[b].z - z) < 0]
                straight = not by and high - low > 1.0 and crosses and all(abs(a.z - b.z) > .85 * (a - b).length for a, b in crosses)
                if straight:
                    for i in members:
                        if at[i].z > z:
                            at[i] = at[i] + Vector((0, 0, up))
                    continue
                if not by and high - low < .25:
                    x = sum(at[i].x for i in members) / len(members)
                    y = sum(at[i].y for i in members) / len(members)
                    series.setdefault((len(members), round(x, 1), round(y, 1)), []).append((middle, key))
                if middle > z:
                    for i in members:
                        at[i] = at[i] + Vector((0, 0, up))
            for found in series.values():
                heights = sorted(m for m, _ in found)
                if len(found) >= 5 and heights[0] < z < heights[-1]:
                    repeat += [(key, up) for m, key in found if z - up < m <= z]
        for v, p in zip(thing.data.vertices, at):
            v.co = back @ p
        if repeat:
            copy_up(thing, [(pieces[key], up) for key, up in repeat], back.to_3x3() @ Vector((0, 0, 1)))
    return things


def copy_up(thing, chosen, way):
    """Adds a second copy of these pieces, moved along `way`."""
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(thing.data)
    bm.verts.ensure_lookup_table()
    jobs = [([bm.verts[i] for i in members], up) for members, up in chosen]
    for verts, up in jobs:
        faces = list({f for v in verts for f in v.link_faces})
        made = bmesh.ops.duplicate(bm, geom=faces)["geom"]
        bmesh.ops.translate(bm, verts=[g for g in made if isinstance(g, bmesh.types.BMVert)], vec=way * up)
    bm.to_mesh(thing.data)
    bm.free()


def main():
    ask = argparse.ArgumentParser()
    ask.add_argument("out", type=Path)
    ask.add_argument("picture", type=Path)
    ask.add_argument("areas", nargs="+")
    ask.add_argument("--plus", nargs="+", default=[])
    ask.add_argument("--lift", nargs=2, type=float, action="append", default=[])
    ask.add_argument("--swell", nargs=4, action="append", default=[])
    ask.add_argument("--paint", nargs=3, action="append", default=[])
    ask.add_argument("--film", nargs=2, type=float, metavar=("FRAMES", "TURNS"), help="PICTURE is then a folder")
    ask.add_argument("--eye", nargs=3, type=float, required=True)
    ask.add_argument("--on", nargs=3, type=float, required=True)
    a = ask.parse_args()
    plain = make.fetch

    def fetch(out, areas):
        # one call, because every call empties the scene; the added areas are told apart by their count of parts
        parts = 0
        for area in a.plus:
            with make.bpy.data.libraries.load(str(out / (area.replace("/", "-") + ".blend"))) as (source, _):
                parts += len(source.objects)
        things = plain(out, a.areas + a.plus)
        split = len(things) - parts
        base, extra = things[:split], things[split:]
        base = painted(base, extra, [(o, n, float(z)) for o, n, z in a.paint])
        bench = "shaping_bench/frame" in a.areas
        level = next((n for n in (2, 3) if f"hearth/lift{n}" in a.plus), None)
        lift_by = a.lift
        if level:
            # keep the chains of the level's lift and drop the built ones
            last = 0
            with make.bpy.data.libraries.load(str(a.out / f"hearth-lift{level}.blend")) as (source, _):
                last = len(source.objects)
            chain = lambda t: t.name.startswith(CHAINS)
            old = [t for t in base if chain(t)] + [t for t in extra[-last:] if not chain(t)]
            base = [t for t in base if t not in old]
            extra = [t for t in extra if t not in old]
            for thing in old:
                make.bpy.data.objects.remove(thing)
            tall_hearth(base, level)
            from hearth import moves as M
            lift_by = [(z, M.RAISED) for z, _ in a.lift]
        out = grown(base, extra, lift_by, {n: [float(v) for v in f] for n, *f in a.swell}, bool(a.film) or bench or bool(level)) + extra
        if a.lift and bench:
            taller_bench(base, a.lift[0][1])
        elif a.film and a.lift and not level:
            taller_mine_head(out, a.lift[0][1])
        return out

    make.fetch = fetch
    film = a.film and (0, int(a.film[0]), a.film[1])
    make.look(a.out, a.picture, a.areas, a.eye, a.on, 38, (600, 840) if film else (1000, 900), False, 8 if film else 16, False, None, 0.0, film)


if __name__ == "__main__":
    main()
