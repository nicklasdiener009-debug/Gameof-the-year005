#!/usr/bin/env python3
"""Writes the piece by the brook for Unreal: shapes, pictures, places, fine ground, water, views.

    python3 world/unreal/brook_files.py      after make_files.py and scans.py; about ten seconds

Into unreal/Data/Made/brook, which stays out of git. unreal/Make/brook.py builds the level from it.
Shapes are written x north, y up, z east, in metres, so that Unreal reads them as X, Y, Z in cm.
"""
import json
import shutil
import struct
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

import guild
import patch
import plants
import trees

HERE = Path(__file__).resolve().parent
SCANS = HERE / "scans"
OUT = HERE.parents[1] / "unreal/Data/Made/brook"
sys.path.insert(0, str(HERE.parents[1] / "unreal/Make"))
import calm  # noqa: E402
import land_numbers as numbers  # noqa: E402
import stage  # noqa: E402  the reader of glTF tables, of the shared Unreal project
from preview_views import VIEWS  # noqa: E402

QUARTER = np.array([[0, 0, -1], [0, 1, 0], [1, 0, 0]], float)     # x east, y up, z south to x north, y up, z east
# The layers of the ground, from the meadow up: FFCover.h's, damp left out.
SOIL = ["forrest_ground_01", "forest_leaves_02", "mud_forest", "ganges_river_pebbles", "rock_face_03", "snow_02"]
BARK, PINE, STONE = "jolcham_oak_bark_01", "pine_bark", "mossy_rock"
CENTRED = ("rock", "bark", "dead", "dry", "tree")


def scanned(name):
    """The parts of a scan, each around its own foot: {part: (points, normals, uv, triangles)}."""
    file = next((SCANS / name).glob("*.gltf"))
    head = json.loads(file.read_text("utf-8"))
    body = (file.parent / head["buffers"][0]["uri"]).read_bytes()
    out = {}
    for node in head["nodes"]:
        if "mesh" not in node:
            continue
        turn = QUARTER @ stage.matrix(node)[:3, :3]
        part = head["meshes"][node["mesh"]]["primitives"][0]
        p, n, uv = (stage.table(head, body, part["attributes"][k]).astype(float) for k in ("POSITION", "NORMAL", "TEXCOORD_0"))
        p, n = p @ turn.T, n @ np.linalg.inv(turn)
        if name.startswith(CENTRED):
            p = p - [p[:, 0].mean(), p[:, 1].min(), p[:, 2].mean()]
        out[node["name"].replace("_LOD0", "")] = (p, trees.unit(n), uv, stage.table(head, body, part["indices"]).reshape(-1, 3).astype(int))
    return out


def soil_pictures(name, to):
    """Two pictures instead of four, or the ground reads two dozen at every point: the colour with
    its hollows darkened, and the relief's two directions with the height."""
    folder = SCANS / name
    open_ = lambda file: np.asarray(Image.open(folder / file))
    colour, normal, arm = calm.calm(name, *(open_(f"{kind}.jpg") for kind in ("colour", "normal", "arm")))
    colour, normal, arm, high = (a.astype("f4") for a in (colour, normal, arm, open_("height.png")))
    high = high if high.ndim == 2 else high[..., 0]
    low, top = np.percentile(high, (.5, 99.5))
    high = np.clip((high - low) / (top - low), 0, 1) * 255
    if name == "snow_02":                   # Its few dark cracks would show where the picture repeats.
        colour = np.maximum(colour, np.median(colour) * .96)
    for kind, a in (("a", colour * (.25 + .75 * arm[..., :1] / 255)), ("b", np.dstack([normal[..., :2], high]))):
        Image.fromarray(a.round().astype("u1")).save(to / f"soil_{name}_{kind}.jpg", quality=92, subsampling=0)


def pictures(name, to):
    """colour, normal, orm of a scan; where leaves are cut out, the cut goes in the colour's alpha."""
    folder = SCANS / name
    if (folder / "colour.jpg").exists():
        colour, normal, arm = calm.calm(name, *(np.asarray(Image.open(folder / f"{kind}.jpg").convert("RGB")) for kind in ("colour", "normal", "arm")))
        for kind, a in (("colour", colour), ("arm", arm)):
            Image.fromarray(a).save(to / f"{name}_{kind}.jpg", quality=93, subsampling=0)
        # These come with green down, those of the models with green up; Unreal is told that all are green up.
        red, green, blue = Image.fromarray(normal).split()
        Image.merge("RGB", (red, green.point(lambda v: 255 - v), blue)).save(to / f"{name}_normal.jpg", quality=93, subsampling=0)
        # 16 bits are more than the blend of two layers needs.
        high = np.asarray(Image.open(folder / "height.png")).astype("f4")
        high = (high - high.min()) / (high.max() - high.min())
        Image.fromarray((high * 255).astype("u1")).save(to / f"{name}_height.png")
        return False
    find = lambda *ends: next(f for end in ends for f in (folder / "textures").glob(f"*_{end}_*.jpg"))
    colour, cut = Image.open(find("diff")).convert("RGB"), folder / "textures/alpha.png"
    if cut.exists():
        mask = Image.fromarray((np.asarray(Image.open(cut)).astype("f4") / 257).astype("u1"))
        colour = spread(colour, np.asarray(mask))
        colour.putalpha(mask)
    colour.save(to / f"{name}_colour.png")
    shutil.copyfile(find("nor_gl"), to / f"{name}_normal.jpg")
    rough = find("arm", "rough")
    if "_arm_" in rough.name:
        shutil.copyfile(rough, to / f"{name}_arm.jpg")
    else:
        grey = Image.open(rough).convert("L")
        Image.merge("RGB", (Image.new("L", grey.size, 255), grey, Image.new("L", grey.size, 0))).save(to / f"{name}_arm.jpg", quality=95)
    return cut.exists()


def spread(colour, mask):
    """Fills what is cut away with the colour next to it, or leaves get a dark rim from afar."""
    from scipy.ndimage import distance_transform_edt
    a = np.asarray(colour)
    _, (i, j) = distance_transform_edt(mask < 200, return_indices=True)
    return Image.fromarray(a[i, j])


def sheet(up, step, start, keep, colour):
    """A grid of heights as one shape: rows run north, columns east; `start` is its first corner."""
    rows, cols = up.shape
    n, e = np.meshgrid(start[0] + np.arange(rows) * step, start[1] + np.arange(cols) * step, indexing="ij")
    dn, de = np.gradient(up, step)
    q = (np.arange(rows - 1)[:, None] * cols + np.arange(cols - 1))[keep]
    # Seen from above; x north, y up, z east is a right-handed set.
    tri = np.concatenate([np.stack([q, q + 1, q + cols], 1), np.stack([q + 1, q + cols + 1, q + cols], 1)])
    p = np.stack([n, up, e], -1).reshape(-1, 3)
    used, tri = np.unique(tri, return_inverse=True)
    normal = trees.unit(np.stack([-dn, np.ones_like(up), -de], -1).reshape(-1, 3))
    return dict(p=p[used], n=normal[used], uv=p[used][:, [2, 0]] * [1, -1], i=tri.reshape(-1, 3), c=colour.reshape(-1, 4)[used])


def places(data, file):
    """things.bin of version 2, see FFThingsFile.h. The old oak's shape is heavy and stands only once."""
    kinds = {k[2:]: list(data[k]) for k in data.files if k.startswith("s_")}
    for kind, shapes, size in ((k, *numbers.LAND[k][:2]) for k in ("oak", "birch", "pine")):
        for i, (n, e, up, yaw, s) in enumerate(data["t_" + kind]):
            mine = np.hypot(n - data["oak"][0], e - data["oak"][1]) < .1
            kinds.setdefault("oak_1" if mine else shapes[i % len(shapes)], []).append(
                [n, e, up - (0 if mine else .15), np.radians(yaw) + (2.2 if mine else 0), 1.0 if mine else size * min(s, 1.6), 0, 0])
    out = b"FFTH" + struct.pack("<II", 2, len(kinds))
    rng = np.random.default_rng(3)
    for name, rows in sorted(kinds.items()):
        r = np.asarray(rows, "f4")
        a = np.zeros(len(r), np.dtype([("p", "<f4", 5), ("t", "u1", 4), ("lean", "<f4", 2)]))
        a["p"] = np.stack([r[:, 0] * 100, r[:, 1] * 100, r[:, 2] * 100, np.degrees(r[:, 3]) % 360, r[:, 4]], 1)
        a["p"][:, 3] %= 360
        a["t"][:, :3] = rng.integers(170, 256, (len(r), 1))
        a["lean"] = np.degrees(r[:, 5:7])
        out += struct.pack("<I", len(name)) + name.encode() + struct.pack("<I", len(r)) + a.tobytes()
    file.write_bytes(out)
    return {k: len(v) for k, v in sorted(kinds.items())}


KINDS = {"oak": (trees.oak, trees.OAKS), "fir": (trees.fir, trees.FIRS), "birch": (trees.oak, trees.BIRCHES), "dead_oak": (trees.oak, trees.DEAD)}


def tree(kind, which, step, to):
    make, many = KINDS[kind]
    parts = make(many[which], step=step)
    if kind == "dead_oak":                  # its bark and lichen only
        parts = {part: parts[part] for part in ("Bark", "Beard")}
    return trees.write(parts, to)


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    for folder in ("shapes", "pictures"):
        (OUT / folder).mkdir(parents=True)
    patch.main(OUT)
    data = np.load(OUT / "patch.npz")
    about = {"scans": {}, "shapes": {}, "cut": [], "steps": {}, "from": trees.FROM}
    for name in (BARK, PINE, STONE):
        pictures(name, OUT / "pictures")
    for name in SOIL:
        soil_pictures(name, OUT / "pictures")
    trees.make_leaf(OUT / "pictures/leaf.png")
    trees.make_birch(OUT / "pictures")
    grown = plants.main(OUT / "shapes", scanned)
    for name, (many, scan) in grown.items():
        about["shapes"][name] = many
        if scan:
            about["scans"][name] = scan
            if scan not in about["cut"] and pictures(scan, OUT / "pictures"):
                about["cut"].append(scan)
    about["growth"] = plants.SHAPES
    wanted = {k[2:] for k in data.files if k.startswith("s_")} | {name for many in plants.SHAPES.values() for name in many} - set(grown)
    for scan in sorted(json.loads((HERE / "scans.json").read_text("utf-8"))):
        if (SCANS / scan / "colour.jpg").exists():      # a material, no shape
            continue
        parts = {name: part for name, part in scanned(scan).items() if name in wanted}
        for name, (p, n, uv, i) in parts.items():
            c = np.ones((len(p), 4))
            about["shapes"][name] = trees.write({"Scan": dict(p=p, n=n, uv=uv, i=i, c=c)}, OUT / f"shapes/{name}.glb")
            about["scans"][name] = scan
            wanted.discard(name)
        if parts and scan not in about["cut"] and pictures(scan, OUT / "pictures"):
            about["cut"].append(scan)
    leaf, uv, tri = trees.leaf_shape()
    about["shapes"]["fallen_leaf"] = trees.write({"Dead": dict(p=leaf, n=np.tile([0., 1, 0], (len(leaf), 1)), uv=uv, i=tri, c=np.ones((len(leaf), 4)))},
                                                 OUT / "shapes/fallen_leaf.glb")
    for name, make in guild.SHAPES.items():
        about["shapes"][name] = trees.write({"Guild": make()}, OUT / f"shapes/{name}.glb")
    # Growing trees takes most of the time, so all cores do it at once.
    with ProcessPoolExecutor() as pool:
        jobs = {}
        for kind, many in ((kind, one[1]) for kind, one in KINDS.items()):
            for k in range(len(many)):
                name = f"{kind}_{k + 1}"
                # The great oak stands only once and has no lighter versions; bare wood is left to Nanite.
                every = [None] if name == "oak_1" or kind == "dead_oak" else range(len(trees.FROM))
                jobs[name] = [pool.submit(tree, kind, k, step, OUT / f"shapes/{name}{f'_far{step}' if step else ''}.glb") for step in every]
        for name, many in jobs.items():
            many = [job.result() for job in many]
            about["shapes"][name] = many[0]
            if len(many) > 1:
                about["steps"][name] = many

    wanted -= set(about["shapes"]) | {f"{name}_far{k}" for name, many in about["steps"].items() for k in range(1, len(many))}
    assert not wanted, f"no shape for {wanted}"

    # The ground: every ten centimetres in the piece, every metre around it.
    up, shore, layers = data["g_up"][::2, ::2], data["g_shore"][::2, ::2], data["g_layers"][::2, ::2]
    # Wet earth is dark at the edge. Under water the water itself takes the light, so the bed stays lighter.
    damp = (1 - patch.smooth(shore, .05, .75)) * (.3 + .7 * patch.smooth(shore, -.6, -.05))
    start = (patch.MIDDLE[0] - patch.SIDE / 2, patch.MIDDLE[1] - patch.SIDE / 2)
    colour = np.concatenate([layers[..., 1:], damp[..., None]], -1)
    every = np.ones((up.shape[0] - 1, up.shape[1] - 1), bool)
    trees.write({"Soil": sheet(up, .1, start, every, colour)}, OUT / "shapes/ground.glb")
    wet = (shore < .9)[:-1, :-1]
    trees.write({"Water": sheet(np.full_like(up, patch.WATER), .1, start, wet, np.ones(up.shape + (4,)))}, OUT / "shapes/water.glb")
    far = np.arange(-280, 281, 1.0)
    n, e = np.meshgrid(patch.MIDDLE[0] + far, patch.MIDDLE[1] + far, indexing="ij")
    high = patch.height_at(patch.heights(), n, e) - .03
    away = np.maximum(abs(n - patch.MIDDLE[0] + .5), abs(e - patch.MIDDLE[1] + .5))[:-1, :-1] > patch.SIDE / 2 - 1.5
    cover = np.concatenate([patch.Around().layers(n, e), np.zeros(n.shape + (1,))], -1)
    trees.write({"Soil": sheet(high, 1.0, (n[0, 0], e[0, 0]), away, cover)}, OUT / "shapes/far.glb")

    about["things"] = places(data, OUT / "things.bin")
    about["soil"], about["bark"], about["stone"] = SOIL, {"Bark": BARK, "Pine": PINE, "Birch": "birch"}, STONE
    (OUT / "patch.npz").unlink()
    # The views, for unreal/Source/FFLook's stage: x east, y up, z south.
    see = lambda v: [v[1], v[2] + 114, -v[0]]
    views = [{"name": name, "eye": see(eye), "on": see(on), "wide": round(2 * np.degrees(np.arctan(18 / lens)), 1)} for name, (eye, on, lens) in VIEWS.items()]
    (OUT / "stage.json").write_text(json.dumps({"things": [], "effects": [], "lamps": [], "views": views}, indent=1), "utf-8")
    light = json.loads((HERE.parents[1] / "unreal/Data/light.json").read_text("utf-8"))
    # From the west-north-west, as in preview.py: from the side, through the wood, and into the haze.
    light["sun"].update(height=20, colour=[1.0, .72, .46], **{"from": 292})
    light["sky"]["light"] *= 1.9
    light["fog"].update(colour=[.60, .56, .48], density=light["fog"]["density"] * 4.5, start=10)
    (OUT / "light.json").write_text(json.dumps(light, indent=1), "utf-8")
    (OUT / "brook.json").write_text(json.dumps(about, indent=1), "utf-8")
    size = sum(f.stat().st_size for f in OUT.rglob("*") if f.is_file())
    print(f"{OUT.name}: {size / 1e6:.0f} MB, {sum(about['things'].values())} things of {len(about['things'])} shapes")


if __name__ == "__main__":
    main()
