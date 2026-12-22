"""Makes a model lighter without making it look different: takes away what nobody can see, then points whose
absence moves the surface by less than an allowed distance. Works on one joined mesh with its masks.
"""
import bpy
import bmesh  # only there once bpy is
import meshoptimizer
import numpy as np


def arrays(mesh):
    """points, triangles, material of each, places in the scan, masks and piece number of each corner."""
    mesh.calc_loop_triangles()
    count = len(mesh.loop_triangles)
    points, of, loops, surface = np.empty(len(mesh.vertices) * 3, "f4"), np.empty(count * 3, "i4"), np.empty(count * 3, "i4"), np.empty(count, "i4")
    mesh.vertices.foreach_get("co", points)
    mesh.loop_triangles.foreach_get("vertices", of)
    mesh.loop_triangles.foreach_get("loops", loops)
    mesh.loop_triangles.foreach_get("material_index", surface)
    places, piece, masks = np.empty(len(mesh.loops) * 2, "f4"), np.empty(len(mesh.loops) * 2, "f4"), np.empty(len(mesh.loops) * 4, "f4")
    mesh.uv_layers["UVMap"].data.foreach_get("uv", places)
    mesh.uv_layers["piece"].data.foreach_get("uv", piece)
    mesh.color_attributes["masks"].data.foreach_get("color", masks)
    corner = loops.reshape(-1, 3)
    return (points.reshape(-1, 3), of.reshape(-1, 3), surface, places.reshape(-1, 2)[corner], masks.reshape(-1, 4)[corner], piece.reshape(-1, 2)[corner, 0])


def lighter(thing, error, target=0, hidden=.97, smallest=0.0, keep=()):
    """A new thing like this one. error: metres a surface may move. target: not below this many triangles.
    smallest: separate parts smaller than this are left out. keep: materials whose hidden faces stay."""
    mesh = thing.data
    points, tris, surface, places, masks, piece = arrays(mesh)
    glows = np.isin(surface, [i for i, m in enumerate(mesh.materials) if m.name.split(".")[0] in keep])
    # One number for each part, kept apart even where two touch: a part never melts into its neighbour.
    _, part = np.unique(np.round(piece[:, 0] * 2 ** 22).astype("i8"), return_inverse=True)
    seen = (masks[:, :, 1].min(1) < hidden) | glows
    if smallest and len(tris):
        size = np.zeros(part.max() + 1)
        low, high = np.full((len(size), 3), 1e9), np.full((len(size), 3), -1e9)
        for c in range(3):
            np.minimum.at(low, part, points[tris[:, c]])
            np.maximum.at(high, part, points[tris[:, c]])
        size = np.linalg.norm(high - low, axis=1)
        seen &= size[part] >= smallest
    order = np.nonzero(seen)[0]
    if not len(order):
        return None
    tris, surface, places, masks, piece, part = (a[order] for a in (tris, surface, places, masks, piece, part))
    key = np.concatenate([np.round(points[tris].reshape(-1, 3) * 1e5).astype("i8"), np.repeat(part, 3)[:, None]], 1)
    _, first, index = np.unique(key, axis=0, return_index=True, return_inverse=True)
    index = index.reshape(-1).astype("u4")
    small = points[tris].reshape(-1, 3)[first].astype("f4").copy()
    index = index.reshape(-1, 3)
    index = index[(index[:, 0] != index[:, 1]) & (index[:, 1] != index[:, 2]) & (index[:, 0] != index[:, 2])].reshape(-1)
    out = np.zeros(len(index), "u4")
    options = meshoptimizer.SIMPLIFY_ERROR_ABSOLUTE | meshoptimizer.SIMPLIFY_PRUNE
    got = meshoptimizer.simplify(out, np.ascontiguousarray(index), small, target_index_count=target * 3, target_error=error, options=options)
    new = out[:got].reshape(-1, 3)
    # Material, places and masks come from the nearest old triangle, seen from the middle of each new one.
    old = points[tris]
    normal = np.cross(old[:, 1] - old[:, 0], old[:, 2] - old[:, 0])
    whole = np.linalg.norm(normal, axis=1) > 1e-12
    pick = np.nonzero(whole)[0]
    part_of_point = np.repeat(part, 3)[first]
    by = {}
    for i in pick:
        by.setdefault(part[i], []).append(i)
    made = bpy.data.meshes.new(mesh.name)
    corners = small[new]
    face_normal = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])
    long = np.linalg.norm(face_normal, axis=1)
    good = long > 1e-10
    if not good.any():
        return None
    new, corners, face_normal = new[good], corners[good], face_normal[good] / long[good][:, None]
    source = np.empty(len(new), "i4")
    unit = normal / np.maximum(np.linalg.norm(normal, axis=1), 1e-12)[:, None]
    middle = corners.mean(1)
    owner = part_of_point[new[:, 0]]
    sort = np.argsort(owner, kind="stable")
    cuts = np.nonzero(np.diff(owner[sort]))[0] + 1
    for group in np.split(sort, cuts):
        mine = np.array(by[owner[group[0]]])
        centre = old[mine].mean(1)
        for some in np.array_split(group, max(1, len(group) * len(mine) // 4_000_000)):
            # near, and looking the same way
            far = ((middle[some][:, None] - centre[None]) ** 2).sum(-1)
            away = 1 - face_normal[some] @ unit[mine].T
            source[some] = mine[np.argmin(far + away * .02 * (1 + far.mean(1, keepdims=True)), 1)]
    a, b, c = old[source, 0], old[source, 1], old[source, 2]
    e1, e2 = b - a, c - a
    d11, d12, d22 = (e1 * e1).sum(-1), (e1 * e2).sum(-1), (e2 * e2).sum(-1)
    under = np.maximum(d11 * d22 - d12 * d12, 1e-18)
    share = np.empty((len(new), 3, 3), "f4")
    for q in range(3):
        d = corners[:, q] - a
        p1, p2 = (d * e1).sum(-1), (d * e2).sum(-1)
        v, w = (d22 * p1 - d12 * p2) / under, (d11 * p2 - d12 * p1) / under
        share[:, q] = np.stack([1 - v - w, v, w], -1)
    new_places = np.einsum("nqk,nkd->nqd", share, places[source])
    # Masks: from the nearest old point of the same part, not stretched.
    made.from_pydata([], [], [])
    made.vertices.add(len(small))
    made.vertices.foreach_set("co", small.ravel())
    made.loops.add(len(new) * 3)
    made.loops.foreach_set("vertex_index", new.astype("i4").ravel())
    made.polygons.add(len(new))
    made.polygons.foreach_set("loop_start", np.arange(0, len(new) * 3, 3, dtype="i4"))
    made.polygons.foreach_set("material_index", surface[source])
    for material in mesh.materials:
        made.materials.append(material)
    layer = made.uv_layers.new(name="UVMap")
    layer.data.foreach_set("uv", new_places.astype("f4").ravel())
    second = made.uv_layers.new(name="piece")
    each = np.repeat(piece[source, 0], 3)
    second.data.foreach_set("uv", np.stack([each, np.zeros_like(each)], -1).astype("f4").ravel())
    kept = np.zeros((len(small), 4), "f8")
    np.add.at(kept, index_all(key, first), masks.reshape(-1, 4))
    kept /= np.maximum(np.bincount(index_all(key, first), minlength=len(small)), 1)[:, None]
    wear = made.color_attributes.new("masks", "FLOAT_COLOR", "CORNER")
    wear.data.foreach_set("color", kept[new].astype("f4").ravel())
    made.update()
    made.validate()
    shape = bmesh.new()
    shape.from_mesh(made)
    bmesh.ops.delete(shape, geom=[v for v in shape.verts if not v.link_faces], context="VERTS")
    shape.to_mesh(made)
    shape.free()
    made.uv_layers.active = made.uv_layers["UVMap"]
    made.color_attributes.active_color = made.color_attributes["masks"]
    other = bpy.data.objects.new(thing.name, made)
    other.matrix_world = thing.matrix_world
    for name in thing.keys():
        other[name] = thing[name]
    return other


_last = {}


def index_all(key, first):
    if _last.get("key") is not key:
        _last["key"], _last["index"] = key, np.unique(key, axis=0, return_inverse=True)[1].reshape(-1)
    return _last["index"]
