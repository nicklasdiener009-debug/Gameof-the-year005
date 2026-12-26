"""The caves of the big map: passages and chambers inside a hill of great rocks, with chests, things to
pick up and a few lamps. Called by places_blocks.py for the places of the kind "cave".

The land has one height at a place, so a cave stands on level ground and its hill is built round it.
Rock is a box of the kind "crag", which the game draws as one of the land's own rocks. Inside each wall
and ceiling lies a plain box of stone, so that nothing is seen through between two rocks.
"""

# Metres along one square of a plan, and how high one can stand under the rock.
CELL = 2.4
LOW, HIGH = 2.8, 4.4

# Rows from north to south, the way in at the south. # rock, . passage, o chamber, p a pillar of rock,
# L a lamp, C a chest, D the chest at the far end, m mushrooms, i iron, c copper, s stones.
PLANS = (
    ("#############",
     "#DoLoo#m...s#",
     "#ooLoo#.###.#",
     "#opoop...#i.#",
     "#ooooo###..L#",
     "###.######.##",
     "#mL.#ooooo..#",
     "#.#.#opLpo#.#",
     "#.#..ooooo#.#",
     "#C##.opopo#c#",
     "#..#LoooCo###",
     "##...##.#####",
     "####.L..#####",
     "######.######"),
    ("#############",
     "#.Ls..#ooDo##",
     "#.###.#oLooo#",
     "#.#m#.#opopo#",
     "#.#.L...oooo#",
     "#i#.###.#####",
     "###..L#.....#",
     "#Coo#.####.##",
     "#oLoo.oo#L.c#",
     "#opoopoo#.###",
     "#oooooLo#.#C#",
     "##.ooooo....#",
     "#m...#.######",
     "######.######"),
)
# The square that lies on the place itself, and that of the way in.
MIDDLE = (6, 8)
DOOR = 6
# Level ground and no trees this far from the place.
REACH = 28

OPEN = ".oLCDmics"
FINDS = {"m": "mushrooms", "i": "iron_bits", "c": "copper_bits", "s": "stones"}


def plan_of(seed, mirrored):
    rows = PLANS[seed % len(PLANS)]
    return tuple(row[::-1] for row in rows) if mirrored else rows


def middle(col, row):
    """Metres east and north of the place to the middle of a square."""
    return (col - MIDDLE[0]) * CELL, (MIDDLE[1] - row) * CELL


def cave(t):
    number = int(t.name.rsplit("_", 1)[1])
    # Caves come at every sixth place of the planning map, so the plan is taken from the number divided by six.
    # The way in stays in the south: a plan is mirrored west to east only.
    rows = plan_of(number // 6, number // 6 // len(PLANS) % 2 == 1)
    wide, deep = len(rows[0]), len(rows)
    at = {(c, r): rows[r][c] for r in range(deep) for c in range(wide)}

    def height(c, r):
        """How high the hollow is at a square, 0 where it is rock."""
        one = at.get((c, r), "#")
        if one not in OPEN:
            return 0
        near = [at.get((c + a, r + b), "#") for a, b in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1))]
        return HIGH if one == "o" or near.count("o") >= 2 else LOW

    def rock(x, z, size_x, size_z, low, high, jitter):
        """A great rock, a little out of line with its neighbours."""
        x += t.rng.uniform(-jitter, jitter)
        z += t.rng.uniform(-jitter, jitter)
        t.box("crag", x - size_x / 2, z - size_z / 2, x + size_x / 2, z + size_z / 2, low, high)

    def core(x, z, side, low, high):
        t.box("stone", x - side / 2, z - side / 2, x + side / 2, z + side / 2, low, high)

    for (c, r), one in at.items():
        x, z = middle(c, r)
        here = height(c, r)
        around = [height(c + a, r + b) for a in (-1, 0, 1) for b in (-1, 0, 1)]
        outer = c in (0, wide - 1) or r in (0, deep - 1)
        if not here:
            # A wall, or a pillar in a chamber: two rocks on each other.
            top = max(around) or LOW
            if one == "p":
                core(x, z, .8, 0, top)
                rock(x, z, 1.7, 1.7, 0, top * .6, .1)
                rock(x, z, 1.5, 1.5, top * .45, top + .3, .1)
            else:
                # At the edge of the hill the plain box stands further back, so that only rock is seen from outside.
                core(x, z, 1.4 if outer else 2.0, 0, top if outer else top + .4)
                rock(x, z, CELL, CELL, 0, top * t.rng.uniform(.55, .7), .12)
                rock(x, z, CELL * 1.05, CELL * 1.05, top * .45, top + t.rng.uniform(.4, 1.1), .12)
        ceiling = here or max(around) or LOW
        # The ceiling, and the hill on it: higher further in.
        inward = min(c, wide - 1 - c, r, deep - 1 - r)
        cap = ceiling + 1.1 + t.rng.uniform(0, .5)
        core(x, z, 1.4 if outer else CELL, ceiling + .45, cap - (.4 if outer else 0))
        rock(x, z, CELL * 1.2, CELL * 1.2, ceiling, cap + t.rng.uniform(.1, .7), .15)
        if inward >= 1 and (c + 2 * r) % 3 == 0:
            side = t.rng.uniform(3.6, 5.6)
            rock(x, z, side, side * t.rng.uniform(.8, 1.1), cap - .3, cap + min(inward, 5) * t.rng.uniform(.9, 1.4), .6)
        if outer and not (r == deep - 1 and abs(c - DOOR) <= 1):
            # Fallen rock round the foot of the hill.
            out_x = -1 if c == 0 else 1 if c == wide - 1 else 0
            out_z = 1 if r == 0 else -1 if r == deep - 1 else 0
            side = t.rng.uniform(1.8, 3.2)
            rock(x + out_x * 2.1, z + out_z * 2.1, side, side, 0, side * t.rng.uniform(.6, 1.2), .5)
        if here:
            # A floor just under the ground: nothing grows in here.
            t.box("floor", x - CELL / 2, z - CELL / 2, x + CELL / 2, z + CELL / 2, -.6, -.2)

    fill(t, rows, at, number)
    # Two great rocks frame the way in.
    x, z = middle(DOOR, deep - 1)
    for side in (-1, 1):
        rock(x + side * 2.3, z - 1.4, 2.0, 2.0, 0, 4.2, .15)
    core(x, z, 1.9, LOW + .45, LOW + 1.4)
    rock(x, z - .9, 4.4, 1.8, LOW, LOW + 1.9, .1)


def fill(t, rows, at, number):
    """What one finds inside."""
    name, tier = t.name, t.tier
    for (c, r), one in sorted(at.items(), key=lambda item: (item[0][1], item[0][0])):
        x, z = middle(c, r)
        walls = [(a, b) for a, b in ((0, -1), (1, 0), (-1, 0), (0, 1)) if at.get((c + a, r + b), "#") == "#"]
        a, b = walls[0] if walls else (0, -1)
        if one == "C":
            t.cache(x, z)
        elif one == "D":
            # The far chest holds better things than the others (content/source/caches.json).
            t.name, t.tier = f"deepcave_{number}", min(5, tier + 1)
            t.cache(x, z)
            t.name, t.tier = name, tier
        elif one == "L":
            # A torch on a post by the wall, or in the middle of a room with none, beside the way.
            px, pz = (x + a * .85, z - b * .85) if walls else (x + .8, z + .8)
            t.at("timber", px, pz, .14, .14, 0, 2.1)
            t.lamp(px, pz, 2.35)
        elif one in FINDS:
            px, pz = x + a * .5, z - b * .5
            y = t.ground(t.x + px, t.z + pz)
            t.spots.append(("forage", f"{FINDS[one]}_{900000 + number * 100 + r * len(rows[0]) + c}", 1,
                            [round(v * 1000) for v in (t.x + px, y, t.z + pz)]))
