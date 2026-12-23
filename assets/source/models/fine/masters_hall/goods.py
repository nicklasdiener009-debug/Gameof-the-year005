"""What comes in, goes out and brings the force: the four belts of the aisles (the outer two bend on turning tables), the
belt that leaves through the great door, the varnish pipe and its vat, the shafts from west and east with their bevel
pinions, and the key part in its cage at the south front."""
from hearth.drive import bevel as bevel_wheel
from masters_hall.common import *
from masters_hall.floor import BM, DX, PX
from parts import belt_end

spare(globals(), FINE)

PIPE = .2
WOOD = "oak"


def run(name, a, b, trestles=4.0):
    """A belt from a, where it joins, to its drum before b."""
    a, b = V((a[0], a[1], 0)), V((b[0], b[1], 0))
    way = b - a
    long = .45 + .1 * int((way.length - .155 - .45) / .1 + 1e-6)
    with placed(a, turned(0, 0, -math.atan2(way.x, way.y))):
        belt_end.make(name, WOOD, long)
        y = .15
        while y < long - .2:
            with placed((0, y, 0)):
                belt_trestle.make()
            y += trestles


def belts():
    for number, (start, bend, _) in AISLES.items():
        station = STATIONS[number]
        if not bend:
            run(f"belt_in_{number}", start, station)
            continue
        b, s = V((*bend, 0)), V((*station, 0))
        way = (s - b).normalized()
        run(f"belt_in_{number}", start, (bend[0], bend[1] - .55))
        run(f"belt_bend_{number}", b + way * .66, s)
        with moving(f"table_{number}", (bend[0], bend[1], 0), spin="z", way=1 if number == 1 else -1, radius=.60114):   # 244 sixths of a turn in the 192 of the hall: no jump at the loop
            lathe("oak", [(0, .99), (.6, .99), (.6, 1.012), (0, 1.012)], sides=32)
            tube("iron_forged", (0, 0, .95), (0, 0, 1.016), .63, .59, 32, .004)
            for i in range(6):
                a = pi / 3 * i
                beam("iron_forged", (0, 0, 1.012), (.6 * math.cos(a), .6 * math.sin(a), 1.012), .035, .01, edge=0)
            lathe("bronze", [(.09, 1.01), (.07, 1.05), (0, 1.07)], sides=12)
            rod("iron_forged", (0, 0, .2), (0, 0, .99), .06, 8)
        lathe("stone_cut", [(0, 0), (.45, 0), (.45, .12), (.3, .2), (.14, .3), (.1, .8), (0, .8)], (bend[0], bend[1], 0), sides=8, edge=.01)
    belt_out("belt_out_1", 0, 15.0, 4.35, WOOD)
    with placed((0, 13.0, 0)):
        belt_trestle.make()
    mark("way_out_1_1", (0, 10.5, 1.0), at=1.0)
    mark("way_out_1_2", (0, 15.0, 1.0))


def pipe(points, ends=()):
    pts = bent([V((x, y, z)) for x, y, z in points], .5, 8)
    sweep("copper", pts, PIPE, round_=2)
    for a, b in zip(points, points[1:]):
        a, b = V(a), V(b)
        long = (b - a).length
        for i in range(int(long / 2.4)):
            p = a.lerp(b, (i + .5) / int(long / 2.4))
            way = (b - a).normalized()
            tube("iron_forged", p - way * .06, p + way * .06, PIPE + .03, PIPE - .01, 20, .006)
            if p.z > 2.4 and abs(way.z) < .1:          # a post under the collar
                if abs(p.y + 3.5) > 1.6:
                    beam("iron_forged", (p.x, p.y, 0), (p.x, p.y, p.z - PIPE), .09, .09, edge=.008)
                    lathe("stone_cut", [(0, 0), (.2, 0), (.14, .2), (0, .2)], (p.x, p.y, 0), sides=8)
    for p, way in ends:
        way, p = V(way), V(p)
        tube("iron_forged", p - way * .06, p, PIPE + .05, PIPE - .01, 24, .008)


def varnish():
    pipe([(-9.5, -15, 2.5), (-9.5, .9, 2.5), (-8.65, 1.25, 2.5), (-8.65, 1.25, 1.1)], [((-9.5, -15, 2.5), (0, -1, 0))])
    pipe([(-9.2, 2.6, .55), (-9.5, 3.4, .55), (-9.5, 4.4, 2.5), (-9.5, 15, 2.5)], [((-9.5, 15, 2.5), (0, 1, 0))])
    x, y = -8.6, 2.0
    lathe("copper", [(0, .28), (.55, .3), (.82, .5), (.9, 1.02), (.97, 1.05), (.97, 1.1), (.86, 1.1), (.8, .95), (0, .95)], (x, y, 0), sides=32)
    lathe("liquid", [(0, .98), (.82, .98)], (x, y, 0), sides=32)
    for z in (.55, .95):
        r = .84 if z < .8 else .9
        lathe("iron_forged", [(r, z - .04), (r + .05, z - .02), (r + .05, z + .02), (r, z + .04)], (x, y, 0), sides=32)
    for i in range(4):
        a = pi / 4 + pi / 2 * i
        beam("iron_forged", (x + .95 * math.cos(a), y + .95 * math.sin(a), 0), (x + .6 * math.cos(a), y + .6 * math.sin(a), .5), .1, .1, edge=.01)
    mark("way_in_5_1", (-9.5, -15, 2.5), wait=True)


def shafts():
    for side in (-1, 1):
        start = side * (PX - .25)
        with moving("main_shaft_west" if side < 0 else "main_shaft_east", (0, 0, SHAFT), spin="x", ratio=-1.0):
            lathe("iron_forged", [(0, min(start, side * 18.96)), (.045, min(start, side * 18.96)), (.045, max(start, side * 18.96)), (0, max(start, side * 18.96))], turn=Y90, sides=8)
            coupling(side, 19)
            bevel_wheel("bronze", 16, 128, BM, (side * DX, 0, 0), (-1, 0, 0), (0, 0, -1), gap=True, bore=.045, share=.12)
            for x in (6.6, 10.0, 14.0, 18.6):
                for t in (-1, 1):
                    collar(side * x + t * .12, 0, 0, (1, 0, 0), .045, .035, .018)
        for x in (6.6, 10.0, 14.0, 18.6):
            stand(side * x, 0, braced=False, sign=x > 18)
    mark("port_drive", (-19, 0, SHAFT))


def key_cage():
    x, y = 0, -9.45
    with placed((x, y, 0)):
        lathe("stone_cut", [(0, 0), (.46, 0), (.46, .16), (.34, .26), (.2, .4), (.16, 1.05), (.26, 1.2), (.34, 1.3), (.34, 1.38), (0, 1.38)], sides=8, edge=.012)
        lathe("gold", [(.3, 1.38), (.27, 1.44), (0, 1.44)], sides=12)
        for i in range(8):
            a = pi / 4 * i
            sweep("iron_forged", [(r * math.cos(a), r * math.sin(a), z) for r, z in ((.24, 1.42), (.31, 1.62), (.29, 1.86), (.18, 2.02), (.05, 2.12))], .014, round_=1)
        for r, z in ((.31, 1.62), (.18, 2.02)):
            sweep("gold", [(r * math.cos(2 * pi * i / 24), r * math.sin(2 * pi * i / 24), z) for i in range(24)], .016, closed=True, round_=1)
        turned_part("gold", [(0, 2.08), (.08, 2.14), (.02, 2.2), (.06, 2.27), (0, 2.42)], sides=8)
        lathe("heart", [(0, 1.56), (.11, 1.64), (.17, 1.76), (.12, 1.87), (0, 1.84)], sides=16)
        mark("slot_key_part", (0, 0, 1.72))
        mark("light_1", (0, 0, 1.75))


def make():
    belts()
    varnish()
    shafts()
    key_cage()
    light()
