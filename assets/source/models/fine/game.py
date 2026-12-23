"""The game files of machines, from their scripts in one go: builds the areas, merges surfaces down to the limit,
makes the four levels and checks that the importer takes them.

    python game.py WORK TO ID...          WORK keeps the built areas and can be thrown away; TO gets TO/<id>/

FF_SURFACES as for make.py. A machine without a far_shapes.py of its own gets one made from its size.
The areas of a machine are its files with a `make()`, without the higher levels and the stand-ins for pictures.
"""
import ast
import importlib
import subprocess
import sys
import types
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
NOT_AREAS = ("tier2", "tier3", "raised", "stand_in")
SURFACES_NEAR, TRIANGLES_NEAR = 8, 100_000
# Surfaces so alike that one can stand for the other, the usual one of each kind first.
KIN = (("oak", "oak_dark", "oak_grey", "oak_green", "bark"), ("iron_forged", "iron_cast", "steel"),
       ("bronze", "brass", "copper_old", "copper"), ("stone_cut", "lime", "cobble", "slate", "earth"),
       ("brick_fire", "brick_laid"), ("tile_laid", "tile_clay", "shingle_laid", "thatch", "slate"),
       ("rope", "leather", "linen", "wool", "straw"), ("hot", "fire", "hot_red", "heart"),
       ("glass_clear", "glass", "glass_gold", "glass_blue", "glass_red", "glass_green"), ("enamel_blue", "enamel_white"))


def areas(machine):
    found = []
    for file in sorted((HERE / machine).glob("*.py")):
        tree = ast.parse(file.read_text("utf-8"))
        if file.stem not in NOT_AREAS and any(isinstance(n, ast.FunctionDef) and n.name == "make" for n in tree.body):
            found.append(f"{machine}/{file.stem}")
    return found


def merged(count, most=SURFACES_NEAR):
    """{surface: the one that stands for it}, so that at most `most` are left. count: {surface: faces}."""
    count, to = dict(count), {}
    while len(count) > most:
        pairs = [(count[a], a, max(others, key=count.get)) for kin in KIN for a in kin if a in count
                 if (others := [b for b in kin if b != a and b in count])]
        if pairs:
            _, gone, stays = min(pairs)
        else:       # nothing alike is left: the least seen goes into the most seen wood, stone or iron
            gone = min(count, key=count.get)
            stays = max((s for s in count if s != gone), key=count.get)
        count[stays] += count.pop(gone)
        to = {k: stays if v == gone else v for k, v in to.items()}
        to[gone] = stays
    return to


def far_child(work, to, machine, coarse):
    """In a process of its own, as bpy keeps what it once loaded."""
    sys.path.insert(0, str(HERE))
    import bpy
    import far
    import moves  # noqa: F401
    from parts import auto_far

    fetch = far.make.fetch

    def fetched(out, names):
        things = fetch(out, names)
        meshes = [t.data for t in things if t.type == "MESH"]
        count = {}
        for mesh in meshes:
            for face in mesh.polygons:
                name = mesh.materials[face.material_index].name.split(".")[0]
                count[name] = count.get(name, 0) + 1
        change = merged(count)
        if change:
            print("merged surfaces:", change, flush=True)
        for mesh in meshes:
            for slot, material in enumerate(mesh.materials):
                name = material.name.split(".")[0]
                if name in change:
                    mesh.materials[slot] = bpy.data.materials.get(change[name]) or next(
                        m for m in bpy.data.materials if m.name.split(".")[0] == change[name])
        return things
    far.make.fetch = fetched

    if not (HERE / machine / "far_shapes.py").exists():
        things = fetch(work, areas(machine))
        points = [t.matrix_world @ far.Vector(c) for t in things if t.type == "MESH" for c in t.bound_box]
        low, high = ([f(p[i] for p in points) for i in range(3)] for f in (min, max))
        middle = (low[2] + high[2]) / 2
        boxes = [(tuple(low), (high[0], high[1], middle)),
                 (tuple(low[i] * .7 + high[i] * .3 for i in (0, 1)) + (middle,), tuple(low[i] * .3 + high[i] * .7 for i in (0, 1)) + (high[2],))]

        class Marks(dict):
            def get(self, name, default=None):
                return name if name.startswith(("port_", "way_", "slot_", "fire_", "smoke_", "steam_", "sparks_", "dust_", "light_", "gauge_")) else default
        shapes = types.ModuleType(machine + ".far_shapes")
        shapes.__dict__.update(SIZE=auto_far.SIZE, GRID=auto_far.GRID, OWN={}, INSIDE={}, POINTS={}, MARKS=Marks(), near=auto_far.near,
                               LEVELS=auto_far.levels(*boxes))
        importlib.import_module(machine)
        sys.modules[shapes.__name__] = shapes

    # Coarser near by if asked, see main().
    near = far.near

    def coarser(full, seen, area_of, shapes_of):
        own = shapes_of.near
        shapes_of.near = lambda *a: (error := own(*a)) and error * coarse
        try:
            return near(full, seen, area_of, shapes_of)
        finally:
            shapes_of.near = own
    far.near = coarser
    far.far(work, areas(machine), machine, to, True)


def near_triangles(glb):
    sys.path.insert(0, str(ROOT / "unreal/Make/factory_parts"))
    import bake
    file = bake.Glb(glb)
    of = file.json
    nodes, meshes = of["nodes"], of["meshes"]

    def below(node):
        own = meshes[node["mesh"]]["primitives"] if "mesh" in node else []
        return sum(of["accessors"][p["indices"]]["count"] // 3 for p in own) + sum(below(nodes[c]) for c in node.get("children", ()))
    return below(next(n for n in nodes if n.get("name", "").endswith("_lod0")))


def run(args, log):
    with open(log, "a", encoding="utf-8") as file:
        return subprocess.run([sys.executable, *map(str, args)], cwd=HERE, stdout=file, stderr=subprocess.STDOUT).returncode == 0


def main():
    if sys.argv[1] == "--far":
        return far_child(Path(sys.argv[2]), Path(sys.argv[3]), sys.argv[4], int(sys.argv[5]))
    work, to, failed = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), []
    for machine in sys.argv[3:]:
        out, folder, log = work / machine, to / machine, work / f"{machine}.log"
        out.mkdir(parents=True, exist_ok=True)
        log.write_text("")
        good = all(run(["make.py", "build", out, area], log) for area in areas(machine))
        for coarse in (1, 2, 4, 8):     # coarser near by until it is within the limit, each time in a new process
            good = good and run(["game.py", "--far", out, folder, machine, coarse], log)
            if not good or (triangles := near_triangles(folder / f"{machine}.glb")) <= TRIANGLES_NEAR:
                break
            print(f"{machine}: near level has {triangles} triangles with {coarse} times the error", flush=True)
        print(machine, "ok" if good else f"FAILED, see {log}", flush=True)
        failed += [] if good else [machine]
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
