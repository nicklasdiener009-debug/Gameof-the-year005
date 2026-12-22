"""Plain pieces for whatever can be built in the first two stages and has no finished model yet, so
that nothing in the running game is invisible. Every size and opening comes from content/data. A
finished model with the same id takes the place of its piece here without any other change.

A machine is a workshop: stone foot, oak frame with plaster between, a roof, and a dark doorway at
each opening, through which the goods go in and come out. Nothing here moves. Places are metres,
east, up, north from the middle of the floor, as in the content.
"""
import json
import math

STAGES = ("settlement", "walls")
# Metres that one picture covers, see metres_per_picture in assets/style/looks.json.
WIDE = {"oak": 1.6, "dark_oak": 1.6, "pale_oak": 1.6, "black_wood": 1.6, "clay_tile": 1.6, "green_shingle": 1.6,
        "stone": 1.8, "brick": 1.8, "slate": 1.8, "ore": 1.8, "coal": 1.8,
        "iron": 0.9, "bronze": 0.9, "plaster": 2.4, "leather": 0.8, "straw": 0.5, "white_cloth": 0.5}
ROOFS = {"extractor": "clay_tile", "generator": "green_shingle"}
FACING = {"north": (0, 1), "south": (0, -1), "east": (1, 0), "west": (-1, 0)}
# What lies on belts, by the category of an item.
LIES_AS = {"ore": "lump", "by_product": "lump", "crop": "sack", "material": "box", "alchemy": "sack", "treatment": "sack",
           "metal": "bar", "wood": "log", "textile": "roll", "barrel": "barrel"}


class Piece:
    """Corners and triangles per material, in the form that bake.write takes."""

    def __init__(self):
        self.out = {}

    def face(self, material, corners, shade=1.0):
        """A flat face; its corners go round against the clock, seen from outside."""
        # The other name keeps them apart from scanned pictures that a finished model brings along.
        m = self.out.setdefault("plain_" + material, {"at": [], "normal": [], "tangent": [], "colour": [], "index": [],
                                           "uv": [[] for _ in range(7)]})
        # From east, up, north to the axes of the file, see bake.turned.
        p = [(n, u, e) for e, u, n in corners]
        a, b = ([p[i][k] - p[0][k] for k in range(3)] for i in (1, 2))
        normal = [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]
        size = math.hypot(*normal)
        normal = tuple(v / size for v in normal)
        # The picture lies level on walls. On floors it runs north.
        flat = math.hypot(normal[0], normal[2])
        along = (normal[2] / flat, 0.0, -normal[0] / flat) if flat > 0.1 else (1.0, 0.0, 0.0)
        across = (normal[1] * along[2] - normal[2] * along[1], normal[2] * along[0] - normal[0] * along[2],
                  normal[0] * along[1] - normal[1] * along[0])
        first, wide = len(m["at"]), WIDE[material]
        for c in p:
            m["at"].append(c)
            m["normal"].append(normal)
            m["tangent"].append((*along, 1.0))
            m["colour"].append((shade, shade, shade, 1.0))
            here = [sum(x * y for x, y in zip(c, way)) / wide for way in (along, across)]
            for i, uv in enumerate(m["uv"]):
                uv.append((here[0], -here[1]) if i == 0 else (0.0, 0.0))
        for i in range(1, len(p) - 1):
            m["index"] += [first, first + i, first + i + 1]

    def solid(self, material, low, high, shade=1.0):
        """Between two rings with the same number of corners, going round against the clock seen from above."""
        count = len(low)
        for i in range(count):
            j = (i + 1) % count
            self.face(material, [low[i], low[j], high[j], high[i]], shade)
        self.face(material, high, shade)
        self.face(material, low[::-1], shade)

    def box(self, material, low, high, shade=1.0):
        (a, b, c), (d, e, f) = low, high
        self.solid(material, *([(a, u, c), (d, u, c), (d, u, f), (a, u, f)] for u in (b, e)), shade)

    def rod(self, material, start, end, radius, sides=8, shade=1.0):
        """Round, along east, up or north."""
        way = next(k for k in range(3) if abs(end[k] - start[k]) > 1e-6)
        # Two directions across, so that the ring goes round against the clock seen from its end.
        one, other = [(2, 1), (0, 2), (1, 0)][way]
        if end[way] < start[way]:
            start, end = end, start

        def ring(at):
            out = []
            for i in range(sides):
                p, turn = list(at), math.tau * i / sides
                p[one] += radius * math.cos(turn)
                p[other] += radius * math.sin(turn)
                out.append(tuple(p))
            return out
        self.solid(material, ring(start), ring(end), shade)


def metres(cm):
    return [v / 100.0 for v in cm]


def shade_of(number):
    """No two boards are quite alike."""
    return 0.86 + 0.14 * ((number * 37 % 11) / 10.0)


def spread(low, high, apart):
    """Places from one end to the other, not further apart than that."""
    count = max(1, math.ceil((high - low) / apart - 1e-6))
    return [low + (high - low) * i / count for i in range(count + 1)]


def workshop(size, ports, kind, level):
    """`level` 0 is the finest, 3 only a body with a roof."""
    p, (w, h, d) = Piece(), size
    x, z = w / 2 - 0.35, d / 2 - 0.35
    foot, eaves = min(0.4, h * 0.1), h * 0.62
    p.box("stone", (-x - 0.1, 0.0, -z - 0.1), (x + 0.1, foot, z + 0.1))
    p.box("plaster", (-x + 0.12, foot, -z + 0.12), (x - 0.12, eaves, z - 0.12))
    roof(p, ROOFS.get(kind, "slate"), x + 0.3, z + 0.3, eaves, h, level)
    if level < 3:
        thick = 0.13
        for at in spread(-x + thick, x - thick, 3.0 if level < 2 else 99.0):
            for side in (-z + thick, z - thick):
                p.box("dark_oak", (at - thick, foot, side - thick), (at + thick, eaves, side + thick))
        for at in spread(-z + thick, z - thick, 3.0 if level < 2 else 99.0)[1:-1]:
            for side in (-x + thick, x - thick):
                p.box("dark_oak", (side - thick, foot, at - thick), (side + thick, eaves, at + thick))
    if level < 2:
        for up in (foot, eaves - 0.24, *([(foot + eaves) / 2 + 0.6] if eaves > 3.5 else [])):
            for side in (-1, 1):
                a, b = sorted((side * (z - 0.03), side * (z - 0.22)))
                p.box("oak", (-x + 0.27, up, a), (x - 0.27, up + 0.22, b))
                a, b = sorted((side * (x - 0.03), side * (x - 0.22)))
                p.box("oak", (a, up, -z + 0.27), (b, up + 0.22, z - 0.27))
    for port in ports:
        opening(p, port, level)
    return p


def roof(p, material, x, z, eaves, top, level):
    """Four slopes with a ridge along the longer side."""
    ridge = max(x, z) - min(x, z) * 0.75
    ends = ((0.0, ridge), (ridge, 0.0))[x >= z]
    board = 0.14 if level < 2 else 0.0
    if board:
        p.box("dark_oak", (-x, eaves, -z), (x, eaves + board, z))
    up = eaves + board
    a, b, c, d = (-x, up, -z), (x, up, -z), (x, up, z), (-x, up, z)
    if x >= z:
        west, east = (-ends[0], top, 0.0), (ends[0], top, 0.0)
        faces = [[a, b, east, west], [b, c, east], [c, d, west, east], [d, a, west]]
    else:
        south, north = (0.0, top, -ends[1]), (0.0, top, ends[1])
        faces = [[a, b, south], [b, c, north, south], [c, d, north], [d, a, south, north]]
    for face in faces:
        p.face(material, face)
    p.face("dark_oak", [d, c, b, a])


def opening(p, port, level, porch=True):
    """A doorway with a dark inside where a belt arrives, an iron collar for a shaft or a pipe."""
    x, y, z = metres(port["pos_cm"])
    out_x, out_z = FACING[port["facing"]]

    def box(material, across, up, depth):
        """`across` and `up` from the opening, `depth` inwards from its outer edge."""
        a = [(x - out_x * f + out_z * s, z - out_z * f - out_x * s) for f, s in zip(depth, across)]
        (e0, e1), (n0, n1) = (sorted(v) for v in zip(*a))
        p.box(material, (e0, y + up[0], n0), (e1, y + up[1], n1))
    if port["kind"] != "belt":
        if level < 3:
            radius = 0.28 if port["kind"] == "shaft" else 0.38
            p.rod("iron" if port["kind"] == "shaft" else "bronze", (x, y, z), (x - out_x * 0.6, y, z - out_z * 0.6), radius, 8 if level < 2 else 4)
        return
    if not porch:
        box("black_wood", (-0.55, 0.55), (-0.15, 0.6), (0.11, 0.3))
        if level < 3:
            box("dark_oak", (-0.65, 0.65), (0.6, 0.72), (0.06, 0.3))
        return
    box("black_wood", (-0.62, 0.62), (-0.2, 0.85), (0.2, 0.7))
    if level < 3:
        for side in (-1, 1):
            box("oak", sorted((side * 0.6, side * 0.8)), (-y, 0.85), (0.1, 0.6))
        box("oak", (-0.95, 0.95), (0.85, 1.07), (0.04, 0.66))
        box("oak", (-0.62, 0.62), (-0.42, -0.16), (0.06, 0.6))


def coffer(size, ports, level):
    """A bound box, for what is not higher than a person can reach."""
    p, (w, h, d) = Piece(), size
    x, z = w / 2 - 0.15, d / 2 - 0.15
    p.box("oak", (-x, 0.1, -z), (x, h - 0.15, z))
    if level < 3:
        p.box("dark_oak", (-x - 0.06, h - 0.15, -z - 0.06), (x + 0.06, h, z + 0.06))
        p.box("dark_oak", (-x - 0.06, 0.0, -z - 0.06), (x + 0.06, 0.16, z + 0.06))
        for at in spread(-x + 0.25, x - 0.25, 1.2) if level < 2 else ():
            p.box("iron", (at - 0.05, 0.16, -z - 0.03), (at + 0.05, h - 0.15, z + 0.03))
    for port in ports:
        opening(p, port, level, False)
    return p


def structure(one, level):
    """Exactly what stops a body: its boxes, or the whole of it."""
    p, (w, h, d) = Piece(), metres(one["size_cm"])
    stony = one["id"].startswith(("stone", "brick"))
    body, frame = ("brick" if one["id"].startswith("brick") else "stone", "stone") if stony else ("oak", "dark_oak")
    boxes = [(metres(b["from"]), metres(b["to"])) for b in one.get("boxes_cm", ())]
    if boxes:
        if level == 3 and len(boxes) > 8:  # far away two steps are one, as high as the lower of them
            boxes = [(tuple(map(min, a[0], b[0])), (max(a[1][0], b[1][0]), min(a[1][1], b[1][1]), max(a[1][2], b[1][2])))
                     for a, b in zip(boxes[::2], boxes[1::2] + boxes[-1:])]
        for i, (low, high) in enumerate(boxes):
            p.box(body, low, high, shade_of(i))
    elif level > 1 or stony or one["kind"] not in ("floor", "wall"):
        p.box(body, (-w / 2, 0.0, -d / 2), (w / 2, h, d / 2))
    elif one["kind"] == "floor":
        places = spread(-w / 2, w / 2, 0.29)
        for i, (a, b) in enumerate(zip(places, places[1:])):
            p.box(body, (a + 0.004, 0.0, -d / 2), (b - 0.004, h, d / 2), shade_of(i))
    else:
        places = spread(-w / 2, w / 2, 0.29)
        for i, (a, b) in enumerate(zip(places, places[1:])):
            p.box(body, (a + 0.004, 0.0, -d / 2 + 0.05), (b - 0.004, h, d / 2 - 0.05), shade_of(i))
        for up in (0.15, h / 2 - 0.1, h - 0.35):
            p.box(frame, (-w / 2, up, -d / 2), (w / 2, up + 0.2, d / 2))
    return p


def line(kind, level):
    """One metre of it, along north from 0 to 1."""
    p = Piece()
    if kind in ("belt", "lift"):
        p.box("leather", (-0.36, -0.06, 0.0), (0.36, 0.0, 1.0))
        for side in (-1, 1):
            a, b = sorted((side * 0.36, side * 0.48))
            p.box("oak", (a, -0.22, 0.0), (b, 0.09, 1.0))
    else:
        p.rod("iron" if kind == "shaft" else "bronze", (0.0, 0.0, 0.0), (0.0, 0.0, 1.0), 0.09 if kind == "shaft" else 0.2,
              (12, 8, 6, 4)[level])
    return p


def good(shape, level):
    p, sides = Piece(), (12, 8, 6, 4)[level]
    if shape == "lump":
        for i, (x, z, r) in enumerate(((-0.1, -0.08, 0.15), (0.12, -0.04, 0.13), (0.0, 0.12, 0.14), (0.02, 0.0, 0.17))[:4 if level < 2 else 1]):
            low = [(x + r * math.cos(k * math.tau / 5 + i), 0.0, z + r * math.sin(k * math.tau / 5 + i)) for k in range(5)]
            high = [(x + 0.55 * (e - x), r * (1.3 + 0.2 * (i % 3)), z + 0.55 * (n - z)) for e, _, n in low]
            p.solid("stone", low, high, shade_of(i))
    elif shape == "bar":
        for x in (-0.14, 0.02) if level < 2 else (-0.14,):
            low = [(x, 0.0, -0.24), (x + 0.14, 0.0, -0.24), (x + 0.14, 0.0, 0.24), (x, 0.0, 0.24)]
            high = [(x + 0.03, 0.09, -0.21), (x + 0.11, 0.09, -0.21), (x + 0.11, 0.09, 0.21), (x + 0.03, 0.09, 0.21)]
            p.solid("iron", low, high)
    elif shape == "log":
        p.rod("oak", (0.0, 0.16, -0.27), (0.0, 0.16, 0.27), 0.16, sides)
    elif shape == "roll":
        p.rod("white_cloth", (-0.26, 0.15, 0.0), (0.26, 0.15, 0.0), 0.15, sides)
    elif shape == "barrel":
        p.rod("oak", (0.0, 0.0, 0.0), (0.0, 0.5, 0.0), 0.2, sides)
        for up in (0.08, 0.36) if level < 2 else ():
            p.rod("iron", (0.0, up, 0.0), (0.0, up + 0.05, 0.0), 0.212, sides)
    elif shape == "sack":
        low, middle, top = ([(r * math.cos(k * math.tau / sides), up, 0.8 * r * math.sin(k * math.tau / sides)) for k in range(sides)]
                            for up, r in ((0.0, 0.2), (0.16, 0.25), (0.36, 0.1)))
        p.solid("white_cloth", low, middle)
        p.solid("white_cloth", middle, top)
    else:
        p.box("pale_oak", (-0.2, 0.0, -0.2), (0.2, 0.32, 0.2))
        for up in (0.0, 0.27) if level < 2 else ():
            p.box("oak", (-0.215, up, -0.215), (0.215, up + 0.06, 0.215))
    return p


def crossing(kind, level):
    """A two metre cube that shares goods out or brings them together. Ports as in crates/content/src/load.rs."""
    def port(facing, what="belt"):
        x, z = FACING[facing]
        return {"kind": what, "pos_cm": [x * 100, 100, z * 100], "facing": facing}
    if kind == "gearbox":
        ports = [port(f, "shaft") for f in FACING]
    else:
        ports = [port(f) for f in FACING]
    return coffer((2.0, 2.0, 2.0), ports, level)


def read(data, folder):
    """All of one kind that can be built in the stages above."""
    return [one for file in sorted((data / folder).glob("*.json")) for one in json.loads(file.read_text("utf-8"))
            if one["stage"] in STAGES]


def outside(data, name, baked, slack=0.15):
    """The first corner of a structure that stands out of what stops a body, or None. Stairs that rise
    the wrong way would be walked against, not up."""
    one = next((s for file in sorted((data / "structures").glob("*.json")) for s in json.loads(file.read_text("utf-8"))
                if s["id"] == name), None)
    if not one:
        return None
    w, h, d = metres(one["size_cm"])
    # The leaves of a door fill the way through; whether they are open is nothing the boxes say.
    parts = one.get("boxes_cm", ()) if one["kind"] != "gate" else ()
    boxes = [(metres(b["from"]), metres(b["to"])) for b in parts] or [((-w / 2, 0.0, -d / 2), (w / 2, h, d / 2))]
    for m in baked.values():
        for north, up, east in m["at"]:
            if not any(all(low[k] - slack <= v <= high[k] + slack for k, v in enumerate((east, up, north))) for low, high in boxes):
                return east, up, north
    return None


def marks_of(ports):
    """The openings for belts, as crates/drawing/src/marks.rs reads them. Without a way in between,
    goods go through the middle, where the walls hide them."""
    counts, lines = {}, []
    for port in ports:
        if port["kind"] == "belt":
            counts[port["flow"]] = counts.get(port["flow"], 0) + 1
            x, y, z = metres(port["pos_cm"])
            lines.append(f"port_belt_{port['flow']}_{counts[port['flow']]} {x:.4f} {y:.4f} {z:.4f}")
    return lines


def all_of(data, finished):
    """What `finished` lacks. Pieces: {id: (four levels, its marks)}. Same: {id: id of what is drawn in
    its place}. Goods: {item: id of its piece}."""
    pieces, same, goods = {}, {}, {}

    def add(name, make, marks=()):
        if name not in finished:
            pieces[name] = ([make(n).out for n in range(4)], list(marks))

    for one in read(data, "machines"):
        size, ports = metres(one["size_cm"]), one["ports"]
        if size[1] <= 4.0:
            add(one["id"], lambda n, s=size, p=ports: coffer(s, p, n), marks_of(ports))
        else:
            add(one["id"], lambda n, s=size, p=ports, k=one["kind"]: workshop(s, p, k, n), marks_of(ports))
    for one in read(data, "structures"):
        add(one["id"], lambda n, o=one: structure(o, n))
    first = {}
    for one in read(data, "transports"):
        kind = one["kind"]
        if kind in ("belt", "lift", "shaft", "pipe"):
            # A better belt looks like the first one until it has its own model.
            drawn = first.setdefault("belt" if kind == "lift" else kind, one["id"])
            if drawn == one["id"]:
                add(drawn, lambda n, k=kind: line(k, n))
            elif one["id"] not in finished:
                same[one["id"]] = drawn
        elif kind in ("splitter", "merger", "sorter", "gearbox"):
            what = "gearbox" if kind == "gearbox" else "crossing"
            drawn = first.setdefault(what, one["id"])
            if drawn == one["id"]:
                add(drawn, lambda n, k=kind: crossing(k, n))
            elif one["id"] not in finished:
                same[one["id"]] = drawn
    for file in sorted((data / "items").glob("*.json")):
        for one in json.loads(file.read_text("utf-8")):
            if one["form"] == "solid" and "item_" + one["id"] not in finished:
                goods[one["id"]] = "item_any_" + LIES_AS.get(one["category"], "box")
    for name in sorted(set(goods.values())):
        add(name, lambda n, s=name.removeprefix("item_any_"): good(s, n))
    return pieces, same, goods
