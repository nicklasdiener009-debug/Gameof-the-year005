#!/usr/bin/env python3
"""Shape list of the stage 1 and 2 machines, made from the content data, with a check of every connection point.

    python3 docs/plan/world-art/shapes/shapes.py            writes SHAPES.md next to this file
    python3 docs/plan/world-art/shapes/shapes.py --check    exit code 1 while the content data breaks a rule

Axes: x east, y up, z north, whole centimetres from the middle of the machine's floor.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
CONTENT = HERE.parents[3] / "content" / "data"
STAGES = (1, 2)
GRID = 50            # placement grid; every connection point lies on it
BELT_GAP = 200       # two belts side by side need this much between their middles
HALF_BELT = 50       # a belt may not stick out past the machine's side
HEIGHT = {"belt": 100, "shaft": 150, "pipe": 250}

# id: (roof or colour group, outline seen from far, what moves while it runs, what you hear)
LOOK = {
    "hearth": ("slate", "tapered brick chimney", "bellows pump, fire in the mouth, poured metal", "bellows breath"),
    "shaping_bench": ("green", "low open shed", "saw blade up and down, plank sliding", "saw stroke"),
    "mill": ("clay", "stone drum with a hopper", "millstone turns, hopper shakes", "low grinding"),
    "kiln": ("slate", "round beehive of brick", "fire holes glow, damper swings", "soft roar"),
    "joiner_bench": ("clay", "long shed, crane arm", "mallets on a cam shaft, crane arm", "three mallet knocks"),
    "weaving_shed": ("green", "long shed, window row", "loom frames, shuttle, cloth roll", "loom clack"),
    "mine_head_1": ("straw", "wooden tower with a wheel", "wheel, rope, bucket", "rope creak, bucket thud"),
    "foresters_lodge": ("straw", "hut beside a log pile", "saw horse, log chute", "axe strokes"),
    "farmstead": ("straw", "thatched barn", "carts between field strips, flail", "flail beat"),
    "horse_mill": ("straw", "wide ring under a cone roof", "horses walk round, big crown gear", "hooves in a ring"),
    "water_wheel": ("none", "big wheel", "wheel, water", "water splash"),
    "chest": ("none", "iron-bound box", "lid", "lid thump on use"),
    "storehouse": ("clay", "steep barn with a hoist beam", "hoist", "hoist chain"),
    "market_hall": ("clay", "open hall with a bell roof", "scales, awnings", "voices"),
    "wall_store": ("clay", "small stone tower", "level of the store sinks", "stones dropping in"),
    "expedition_gate": ("none", "free-standing stone arch", "light between the pillars", "low hum"),
    "crucible": ("slate", "two chimneys, tilting pot", "pot tilts, fire, bellows pair", "roar and pour"),
    "boiling_vat": ("slate", "row of round vats, steam", "stirring paddles, steam", "bubbling"),
    "cooperage": ("green", "shed with stacked barrels", "hoop press, turning barrel", "hammer round the hoop"),
    "grand_workshop": ("clay", "very long hall, three gables", "line shaft with four gears, trip hammers", "slow four-beat"),
    "mine_head_2": ("straw", "braced tower, two wheels", "two wheels, two buckets", "double creak"),
    "pasture": ("straw", "fenced field, open barn", "sheep, shears wheel", "sheep"),
    "water_intake": ("straw", "timber pier with a scoop wheel", "scoop wheel", "scoops emptying"),
    "windmill": ("none", "tall mill with four sails", "sails, cap turns to the wind", "sail whoosh"),
    "coal_engine": ("slate", "tall boiler house, rocking beam", "beam, flywheel, piston", "slow heavy puff"),
    "cistern": ("none", "round tank on posts", "water level rod", "drip"),
    "cart_stop": ("clay", "roofed platform", "loading arm, horses waiting", "harness, wheels"),
}


def on_grid(value):
    """Nearest grid point, halves away from the middle, so both sides stay mirrored."""
    return (1 if value >= 0 else -1) * ((abs(value) + GRID // 2) // GRID * GRID)


def machines():
    for stage in STAGES:
        for machine in json.loads((CONTENT / "machines" / f"stage_{stage}.json").read_text()):
            yield stage, machine


def problems(machine):
    """Rules for the connection points as they are in the content data now."""
    name, (width, _, depth), ports = machine["id"], machine["size_cm"], machine["ports"]
    found = [f"{name}: size {machine['size_cm']} is not in whole metres"] if any(s % 100 for s in machine["size_cm"]) else []
    for port in ports:
        x, y, z = port["pos_cm"]
        if x % GRID or z % GRID:
            found.append(f"{name}.{port['id']}: ({x}, {z}) is off the {GRID} cm grid, use ({on_grid(x)}, {on_grid(z)})")
        if y != HEIGHT[port["kind"]]:
            found.append(f"{name}.{port['id']}: height {y}, expected {HEIGHT[port['kind']]}")
        side = {"south": z == -depth / 2, "north": z == depth / 2, "west": x == -width / 2, "east": x == width / 2}
        if not side[port["facing"]]:
            found.append(f"{name}.{port['id']}: does not lie on the {port['facing']} side")
        if port["facing"] in ("north", "south") and abs(on_grid(x)) + HALF_BELT > width / 2:
            found.append(f"{name}.{port['id']}: sticks out past the side")
    for side in ("north", "south"):
        row = sorted(on_grid(p["pos_cm"][0]) for p in ports if p["kind"] == "belt" and p["facing"] == side)
        found += [f"{name}: belts at {a} and {b} on the {side} side are too close" for a, b in zip(row, row[1:]) if b - a < BELT_GAP]
    if name not in LOOK:
        found.append(f"{name}: has no line in LOOK")
    return found


def places(machine, flow):
    marks = {"belt": "", "pipe": " pipe"}
    return ", ".join(f"{on_grid(p['pos_cm'][0]) / 100:+g}{marks[p['kind']]}".replace("+0", "0") for p in machine["ports"]
                     if p["flow"] == flow and p["kind"] in marks) or "–"


def page():
    rows = ["| Machine | Stage | Wide × deep × high, m | In, south side | Out, north side | Shaft | Roof | Outline | Moves while running | Sound |", "|---|---|---|---|---|---|---|---|---|---|"]
    for stage, machine in machines():
        width, height, depth = (s // 100 for s in machine["size_cm"])
        shaft = next(({"in": "takes", "out": "gives"}[p["flow"]] for p in machine["ports"] if p["kind"] == "shaft"), "–")
        rows.append(f"| {machine['name']} | {stage} | {width} × {depth} × {height} | {places(machine, 'in')} | {places(machine, 'out')} | {shaft} | " + " | ".join(LOOK[machine["id"]]) + " |")
    return (HERE / "intro.md").read_text().rstrip() + "\n\n" + "\n".join(rows) + "\n"


if __name__ == "__main__":
    wrong = [line for _, machine in machines() for line in problems(machine)]
    print("\n".join(wrong) or "Every connection point follows the rules.")
    if "--check" in sys.argv:
        sys.exit(bool(wrong))
    (HERE / "SHAPES.md").write_text(page())
