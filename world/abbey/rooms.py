"""Concept interiors of places on the three extraction maps. Each room is one list: its size, its doors and its
furniture. The models and the rough collision boxes both come from that list, so they can't drift apart. Every room has
two doors or more, so nobody is trapped in it. Loot stands on shelves and tables, where a searching player has to stop.

x east, y north, metres from the middle of the floor. `python rooms.py` walks every room from door to door and writes
rooms_boxes.json."""
import json
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import stage  # noqa: E402,F401  (finds the model kit)

from clutter import crate
from road import inn
from kit import box, beam, lathe, mark, pi, placed, turned
from shared import block, face, lantern
from stage import piece
from village import barrel, blob, sack, spar

DARK, PALE = "oak_dark", "oak"


def table(x, y, long, wide=.9, high=.8):
    for k in (-1, 0, 1):
        spar(PALE, (x - long / 2, y + k * wide / 3, high), (x + long / 2, y + k * wide / 3, high), wide / 3 - .008, .07, 0, .008)
    for s in (-1, 1):
        for t in (-1, 1):
            spar(DARK, (x + s * (long / 2 - .12), y + t * (wide / 2 - .1), 0), (x + s * (long / 2 - .12), y + t * (wide / 2 - .1), high - .03), .09, .09, 0, .008, out=(0, 1, 0))


def bench(x, y, long):
    spar(PALE, (x - long / 2, y, .45), (x + long / 2, y, .45), .3, .06, 0, .008)
    for s in (-1, 1):
        box(DARK, (.07, .28, .43), (x + s * (long / 2 - .15), y, .215), edge=.006)


def candle(x, y, z, watts=12):
    lathe("copper", [(0, 0), (.06, 0), (.07, .015), (.02, .02), (0, .02)], (x, y, z), sides=10)
    lathe("lime", [(.018, .02), (.017, .17), (0, .17)], (x, y, z), sides=8)
    box("amber", (.012, .012, .028), (x, y, z + .19), edge=0)
    mark("light", (x, y - .05, z + .28), glow="amber", watts=watts)


def mugs(x, y, z, n, seed):
    d = random.Random(seed)
    for _ in range(n):
        at = (x + d.uniform(-.8, .8), y + d.uniform(-.25, .25), z)
        if d.random() < .6:
            lathe("brick_fire", [(0, 0), (.05, 0), (.055, .12), (.045, .12), (.04, .02)], at, sides=10)
        else:
            lathe(PALE, [(0, 0), (.14, 0), (.15, .02), (.11, .02), (0, .012)], at, sides=14)
            blob("leather", (.14, .1, .07), (at[0], at[1], at[2] + .04), turned(0, 0, d.random() * 6), 1, square=1, sides=(8, 5))


def shelves(x, y, wide, rows, seed):
    """Shelves against a back wall whose face is at y."""
    d = random.Random(seed)
    for s in (-1, 1):
        spar(DARK, (x + s * wide / 2, y - .2, 0), (x + s * wide / 2, y - .2, .25 + .55 * rows), .08, .36, 0, .008, out=(0, 1, 0))
    for r in range(rows):
        z = .35 + .55 * r
        spar(PALE, (x - wide / 2, y - .2, z), (x + wide / 2, y - .2, z), .4, .05, 0, .006)
        u = x - wide / 2 + .2
        while u < x + wide / 2 - .2:
            what = d.randrange(4)
            if what == 0:
                lathe("brick_fire", [(0, 0), (.09, 0), (.13, .1), (.09, .23), (.05, .26), (.06, .29), (0, .29)], (u, y - .2, z + .025), sides=12)
            elif what == 1:
                box(PALE, (.3, .28, .2), (u, y - .2, z + .125), turned(0, 0, d.uniform(-.2, .2)), edge=.01)
            elif what == 2:
                blob("rope", (.3, .26, .24), (u, y - .2, z + .13), None, 1, square=.7, sides=(9, 6))
            else:
                for k in range(3):
                    box("leather", (.07, .2, .28 - .03 * k), (u - .08 + .08 * k, y - .2, z + .165 - .015 * k), edge=.006)
            u += d.uniform(.34, .5)


def hearth(x, y, wide=2.2):
    """A fireplace on a back wall whose face is at y."""
    for s in (-1, 1):
        block("ashlar", (x + s * wide / 2 - .18, y - .55, 0), (x + s * wide / 2 + .18, y, 1.35))
    block("stone_cut", (x - wide / 2 - .3, y - .65, 1.35), (x + wide / 2 + .3, y, 1.6))
    block("brick_fire", (x - wide / 2 + .35, y - .5, 1.6), (x + wide / 2 - .35, y, 3.2))
    face("iron_cast", (x - wide / 2 + .18, y - .02, 0), (x + wide / 2 - .18, y - .02, 0), (x + wide / 2 - .18, y - .02, 1.35), (x - wide / 2 + .18, y - .02, 1.35))
    block("stone_cut", (x - wide / 2 - .2, y - .85, 0), (x + wide / 2 + .2, y - .55, .08))
    for a in (-.4, .1, .45):
        beam(DARK, (x + a - .35, y - .3, .1), (x + a + .2, y - .25, .22), .13, edge=0)
    for a, h in ((-.25, .42), (0, .6), (.25, .36)):
        lathe("fire", [(.13, 0), (.09, h * .5), (0, h)], (x + a, y - .28, .15), sides=7)
    mark("light", (x, y - .8, .7), glow="amber", watts=130)
    lathe("iron_cast", [(0, 0), (.16, .03), (.21, .18), (.17, .3), (.19, .33)], (x + .1, y - .32, .55), sides=14)
    beam("iron_forged", (x + .1, y - .32, .9), (x + .1, y - .32, 1.35), .02, edge=0)


def bunk(x, y):
    """A bed of two floors, 2 x .9 m."""
    for s in (-1, 1):
        for t in (-1, 1):
            spar(DARK, (x + s * 1.0, y + t * .45, 0), (x + s * 1.0, y + t * .45, 1.95), .1, .1, 0, .01, out=(0, 1, 0))
    for z in (.4, 1.35):
        for t in (-1, 1):
            spar(PALE, (x - 1, y + t * .45, z), (x + 1, y + t * .45, z), .05, .2, 0, .006)
        box("rope", (1.9, .86, .14), (x, y, z + .05), edge=.04)
        box("leather", (1.2, .9, .07), (x + .3, y - .01, z + .14), edge=.02)
        blob("rope", (.4, .6, .16), (x - .72, y, z + .2), None, 1, square=.6, sides=(9, 5))


def lanterns(*places):
    for x, y, z in places:
        lantern((x, y, z), 0, watts=70)
        beam("iron_forged", (x, y, z + .24), (x, y, 3.15), .012, edge=0)


def counter(x, y, long):
    block(PALE, (x - long / 2, y - .3, 0), (x + long / 2, y + .3, 1.05))
    block(DARK, (x - long / 2 - .1, y - .4, 1.05), (x + long / 2 + .1, y + .4, 1.13))


def chest(x, y):
    box(DARK, (1.0, .6, .55), (x, y, .275), edge=.03)
    for a in (-.35, 0, .35):
        box("iron_forged", (.07, .63, .58), (x + a, y, .29), edge=.006)
    box("brass", (.12, .03, .14), (x, y - .32, .36), edge=.006)


def dial(x, y):
    """The clock on a wall whose face is at y, stopped at seven minutes to twelve."""
    lathe("bronze", [(1.0, 0), (1.0, .07), (.86, .07), (.86, 0)], (x, y - .02, 2.0), turned(pi / 2), sides=40)
    for k in range(12):
        a = k * pi / 6
        box("bronze", (.05, .04, .13), (x + .72 * math.sin(a), y - .07, 2.0 + .72 * math.cos(a)), turned(0, a), edge=0)
    for long, a in ((.7, -.73), (.45, -.06)):
        beam("iron_forged", (x, y - .1, 2.0), (x + long * math.sin(a), y - .1, 2.0 + long * math.cos(a)), .06, .02, edge=0)


def pages(x, y, spread):
    d = random.Random(6)
    for _ in range(30):
        box("lime", (.21, .28, .004), (x + d.uniform(-spread, spread), y + d.uniform(-spread, spread) * .5, .006 + d.random() * .01), turned(0, 0, d.random() * 6), edge=0)


def rail(x, y, n):
    for k in range(n):                                          # picks leaning on the west wall
        beam(PALE, (x, y + .45 * k, .1), (x - .2, y + .45 * k, 1.35), .045, edge=0)
        beam("iron_forged", (x - .2, y - .22 + .45 * k, 1.28), (x - .2, y + .22 + .45 * k, 1.36), .05, edge=0)


# What it takes up: (width, depth, height) of its box before turning; None stops nobody.
SIZES = {
    "table": lambda a: (a[0], a[1] if len(a) > 1 else .9, a[2] if len(a) > 2 else .84), "bench": lambda a: (a[0], .3, .48),
    "bunk": lambda a: (2.1, .95, 1.95), "shelves": lambda a: (a[0] + .1, .4, .35 + .55 * a[1]), "hearth": lambda a: (a[0] + .6, .85, 3.2),
    "counter": lambda a: (a[0] + .2, .8, 1.13), "barrel": lambda a: (2 * a[0], 2 * a[0], a[1]), "crate": lambda a: a, "sack": lambda a: a,
    "chest": lambda a: (1.1, .65, .6), "rail": lambda a: (.35, .45 * a[0], 1.4),
}

# size (inside), wall, floor, doors (side, where along it), furniture (kind, x, y, turn, numbers)
# A shelf or hearth is placed by the middle of its back, against the wall it stands on.
ROOMS = {
    "inn_taproom": ((10.6, 5.6), "lime", PALE, (("S", 0), ("N", 0)), [
        ("hearth", -5.3, 0, 90, (2.2,)), ("shelves", 5.3, .5, -90, (2.6, 4)), ("counter", 3.7, .5, 90, (2.6,)),
        ("table", -2.6, 1.3, 0, (2.2,)), ("bench", -2.6, .6, 0, (2.0,)), ("bench", -2.6, 2.0, 0, (2.0,)),
        ("table", -2.0, -1.4, 0, (2.4,)), ("bench", -2.0, -2.1, 0, (2.2,)), ("bench", -2.0, -.7, 0, (2.2,)),
        ("barrel", 4.8, -2.3, 0, (.38, .9)), ("barrel", 3.9, -2.35, 0, (.38, .9))]),
    "abbey_scriptorium": ((9.0, 6.0), "ashlar", "paving", (("S", 0), ("E", -1.6), ("W", -1.6)), [
        ("shelves", -2.9, 3.0, 0, (2.4, 4)), ("shelves", 2.9, 3.0, 0, (2.4, 4))]
        + [("table", x, y, 0, (1.3, .75, .94)) for x in (-2.6, 0, 2.6) for y in (-.9, 1.2) if not (x == 0 and y < 0)]
        + [("bench", x, y - .65, 0, (.8,)) for x in (-2.6, 0, 2.6) for y in (-.9, 1.2) if not (x == 0 and y < 0)]),
    "abbey_refectory": ((11.0, 6.0), "ashlar", "paving", (("S", -4.4), ("S", 4.4), ("W", 0)), [
        ("hearth", 3.3, 3.0, 0, (2.4,)), ("table", -.8, 1.1, 0, (6.0, 1.0)), ("bench", -.8, .35, 0, (5.8,)), ("bench", -.8, 1.85, 0, (5.8,)),
        ("table", -.3, -1.3, 0, (5.4, 1.0)), ("bench", -.3, -2.05, 0, (5.2,)), ("bench", -.3, -.55, 0, (5.2,)),
        ("barrel", -4.9, 2.5, 0, (.42, 1.0)), ("barrel", -3.95, 2.55, 0, (.42, 1.0))]),
    "mine_bunkroom": ((8.0, 5.0), "rubble", PALE, (("S", 1.0), ("E", .3)), [
        ("bunk", -2.8, 1.95, 0, ()), ("bunk", -.3, 1.95, 0, ()), ("bunk", 2.2, 1.95, 0, ()), ("table", -1.2, -.3, 0, (1.6, .8)),
        ("bench", -1.2, -.95, 0, (1.4,)), ("rail", -3.75, -.6, 0, (4,)), ("crate", -3.4, -1.9, 10, (.8, .6, .5)),
        ("crate", 3.45, -1.0, -15, (.8, .6, .9)), ("sack", 3.3, -1.9, 0, (.7, .45, .4))]),
    "mine_store": ((7.0, 5.0), "salt", PALE, (("S", .9), ("W", 1.0)), [
        ("shelves", -1.9, 2.5, 0, (2.4, 4)), ("shelves", .8, 2.5, 0, (2.4, 4)), ("table", .3, -.2, 0, (2.0, 1.0)),
        ("chest", 2.75, 1.9, 0, ()), ("barrel", -2.9, -.6, 0, (.33, .75)), ("barrel", -2.85, -1.45, 0, (.33, .75)),
        ("sack", 2.9, -.9, 90, (.75, .5, .45)), ("sack", 2.7, -1.8, 20, (.75, .5, .45))]),
}
MADE = {"table": table, "bench": bench, "bunk": bunk, "counter": counter, "chest": chest, "rail": rail, "shelves": shelves, "hearth": hearth}
DOOR, BODY = 1.6, .35


def boxes(name):
    """Rough collision boxes of a room's furniture: (kind, x0, y0, x1, y1, height)."""
    for kind, x, y, turn, numbers in ROOMS[name][4]:
        if kind not in SIZES:
            continue
        w, d, h = SIZES[kind](numbers)
        if kind in ("shelves", "hearth"):                       # placed by their back
            x, y = x + d / 2 * math.sin(math.radians(turn)), y - d / 2 * math.cos(math.radians(turn))
        a = math.radians(turn)
        w, d = abs(w * math.cos(a)) + abs(d * math.sin(a)), abs(w * math.sin(a)) + abs(d * math.cos(a))
        yield kind, round(x - w / 2, 2), round(y - d / 2, 2), round(x + w / 2, 2), round(y + d / 2, 2), round(h, 2)


def door_spot(name, side, along):
    w, d = ROOMS[name][0]
    m = BODY + .1
    return {"S": (along, -d / 2 + m), "N": (along, d / 2 - m), "W": (-w / 2 + m, along), "E": (w / 2 - m, along)}[side]


def walk(name, step=.1):
    """The doors that can't be reached from the first one by a body of 70 cm."""
    (w, d), *_, doors, _items = ROOMS[name]
    taken = [b[1:5] for b in boxes(name)]

    def free(i, j):
        x, y = -w / 2 + i * step, -d / 2 + j * step
        return abs(x) <= w / 2 - BODY + 1e-6 and abs(y) <= d / 2 - BODY + 1e-6 and not any(
            x0 - BODY < x < x1 + BODY and y0 - BODY < y < y1 + BODY for x0, y0, x1, y1 in taken)

    cell = lambda p: (round((p[0] + w / 2) / step), round((p[1] + d / 2) / step))
    spots = [cell(door_spot(name, *door)) for door in doors]
    seen, todo = {spots[0]}, [spots[0]] if free(*spots[0]) else []
    while todo:
        i, j = todo.pop()
        for n in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
            if n not in seen and free(*n):
                seen.add(n), todo.append(n)
    return [door for door, spot in zip(doors, spots) if spot not in seen or not free(*spot)]


def furnish(name):
    (w, d), wall, floor, doors, items = ROOMS[name]
    for k, (kind, x, y, turn, numbers) in enumerate(items):
        with placed((x, y, 0), turned(0, 0, math.radians(turn))):
            if kind == "barrel":
                barrel((0, 0, 0), 0, r=numbers[0], high=numbers[1], turn=k)
            elif kind == "crate":
                crate((0, 0, 0), numbers, 0, 0)
            elif kind == "sack":
                sack(numbers, (0, 0, numbers[2] / 2), turned(), 0)
            elif kind == "shelves":
                shelves(0, 0, numbers[0], numbers[1], k)
            elif kind == "hearth":
                hearth(0, 0, *numbers)
            else:
                MADE[kind](0, 0, *numbers)
        if kind == "table":
            top = SIZES[kind](numbers)[2]
            candle(x + .2, y + .1, top)
            if name in ("abbey_scriptorium",):
                box("lime", (.5, .36, .012), (x - .2, y, top + .006), turned(0, 0, .15 * x), edge=0)
                box("leather", (.26, .34, .09), (x + .42, y - .05, top + .045), turned(0, 0, -.3), edge=.008)
            else:
                mugs(x, y, top, int(numbers[0] * 2), k)
    if name == "abbey_scriptorium":
        dial(0, d / 2), pages(0, -1.0, 3.5)
    lanterns(*[(x, 0, 2.5) for x in (-w / 4, w / 4)])


def shell(name, high):
    """Floor and walls of a room that stands by itself, with a framed gap at every door; `high` under 2 m cuts it open."""
    (w, d), wall, floor, doors, _ = ROOMS[name]
    if floor == PALE:
        n = int(w / .4)
        for k in range(n):
            block(PALE, (-w / 2 + w * k / n, -d / 2, -.08), (-w / 2 + w * (k + 1) / n - .008, d / 2, 0))
    else:
        block(floor, (-w / 2, -d / 2, -.08), (w / 2, d / 2, 0))
    for side, long, turn, x, y in (("S", w, 0, 0, -d / 2 - .2), ("N", w, 180, 0, d / 2 + .2), ("E", d, 90, w / 2 + .2, 0), ("W", d, -90, -w / 2 - .2, 0)):
        sign = {0: 1, 180: -1, 90: 1, -90: -1}[turn]
        gaps = sorted(along * sign for s, along in doors if s == side)
        with placed((x, y, 0), turned(0, 0, math.radians(turn))):
            at = -long / 2 - .4
            for g in gaps + [None]:
                end = g - DOOR / 2 if g is not None else long / 2 + .4
                if end - at > .05:
                    block(wall, (at, -.2, 0), (end, .2, high))
                if g is not None:
                    for s in (-1, 1):
                        spar(DARK, (g + s * DOOR / 2, -.2, 0), (g + s * DOOR / 2, -.2, min(high, 2.4)), .18, .2, 0, .01, out=(0, 1, 0))
                    if high > 2.4:
                        block(wall, (g - DOOR / 2, -.2, 2.4), (g + DOOR / 2, .2, high))
                        spar(DARK, (g - DOOR / 2 - .2, -.2, 2.45), (g + DOOR / 2 + .2, -.2, 2.45), .2, .2, 0, .01)
                    at = g + DOOR / 2


def cut(name):
    """The picture piece: the room with its walls cut down to 1.4 m."""
    def make(level):
        shell(name, 1.4), furnish(name)
    make.__name__ = f"cut_{name}"
    return piece(tris=(200000, 200000, 200000, 200000))(make)


for one in ROOMS:
    cut(one)


@piece(tris=(200000, 200000, 200000, 200000))
def inn_furnished(level):
    """The road's inn with its taproom inside: walk in at the front door, out at the back."""
    inn(level)
    block(PALE, (-5.4, -2.9, -.05), (5.4, 2.9, .02))
    with placed((0, 0, .02)):
        furnish("inn_taproom")


if __name__ == "__main__":
    out, bad = {}, 0
    for name, ((w, d), _, _, doors, _) in ROOMS.items():
        lost = walk(name)
        bad += len(lost)
        print(f"{name}: {len(doors)} doors, " + (f"NOT REACHED {lost}" if lost else "all reached"))
        out[name] = {"inside": [w, d], "door_width": DOOR, "doors": doors, "boxes": list(boxes(name))}
    (Path(__file__).parent / "rooms_boxes.json").write_text(json.dumps(out, separators=(",", ":")) + "\n", "utf-8")
    sys.exit(bool(bad))
