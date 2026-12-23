"""The beam engines that blow the furnace, one in each house. The shaft comes in from the side; its pinion of 24 teeth
turns a great wheel of 96 on the crank, one turn in four. The connecting rod rocks the carved iron beam on its pair of
pillars, and the two ends of the beam, through short links, push and pull the pistons of two tall cylinders. Their air
leaves at the top into the flying pipes (buttress.py)."""
from blast_works.common import *
from kit import *
from parts.machine import coupling, stand, collar

spare(globals())

PINION, WHEEL, MODULE = 24, 96, .06
CYL_R = .9


def theta(crank):
    """Tilt of the beam (about x, positive lifts the north end) with the crank at this angle from +y towards +z."""
    py, pz = CRANK_Y + THROW * math.cos(crank), CRANK_Z + THROW * math.sin(crank)
    lo, hi = -.6, .6
    for _ in range(40):
        t = (lo + hi) / 2
        far = math.hypot(-PIN_A * math.cos(t) - py, PIVOT - PIN_A * math.sin(t) - pz) - ROD
        lo, hi = (lo, t) if far < 0 else (t, hi)     # a positive tilt lowers the south pin, the rod gets shorter
    return lo


REST_CRANK = pi / 2


def beam_point(t, along):
    return along * math.cos(t), PIVOT + along * math.sin(t)


def link_foot(t, end):
    """Height of the piston rod's head under the end of the beam that stands at y = end."""
    y, z = beam_point(t, end)
    return z - math.sqrt(LINK ** 2 - (y - end) ** 2)


def great_beam(s, t):
    """The beam: two cheeks pierced with lancets, gilded edge strips, bosses at the four pins."""
    top = [(-4.6, .22), (-3.6, .38), (-1.6, .66), (-.5, .82), (0, .95), (.5, .82), (1.6, .66), (3.6, .38), (4.6, .22)]
    outline = top + [(y, -z) for y, z in top[::-1]]
    holes = []
    for a, b, h in ((-3.9, -2.75, .2), (-1.7, -.6, .36), (.6, 1.7, .36), (1.9, 3.0, .28), (3.15, 4.0, .18)):
        holes.append([(a, 0), (a + .25, -h * .75), ((a + b) / 2, -h), (b - .25, -h * .75), (b, 0), (b - .25, h * .75), ((a + b) / 2, h), (a + .25, h * .75)])
    for x in (-.17, .17):
        plate("iron_cast", outline, .08, (x, 0, 0), SIDE, holes=holes, edge=.015)
        out = .06 if x > 0 else -.06
        for sign in (-1, 1):
            sweep("gold", [(x + out * .6, y, z * sign * .99) for y, z in top], .03, round_=1)
    for y in (-4.4, -3.2, -2.85, -.3, .3, 1.8, 3.05, 4.1):
        rod("iron_forged", (-.17, y, 0), (.17, y, 0), .05, sides=8)
    for y, r in ((0, .24), (-PIN_A, .14), (-END_A, .12), (END_A, .12)):
        rod("bronze", (-.3, y, 0), (.3, y, 0), r, sides=20)
        for x in (-.31, .31):
            ring_at = lathe("gold", [(r * .45, 0), (r * .9, 0), (r * .75, .05), (r * .45, .06)], (x, y, 0), Y90 if x > 0 else turned(0, -pi / 2, 0), 20)


def cylinder(x, y):
    with placed((x, y, 0)):
        stack("stone_cut", [(0, 0), (0, .3), (.06, .42), (.06, .6)], 2.1, 2.1)
        lathe("iron_cast", [(1.0, .6), (1.04, .75), (CYL_R, .85), (CYL_R, CYL_TOP - .25), (1.04, CYL_TOP - .15), (1.04, CYL_TOP), (.3, CYL_TOP + .14), (.16, CYL_TOP + .14), (.16, CYL_TOP + .3), (.085, CYL_TOP + .3)], sides=40)
        for z, w in ((1.5, .14), (3.4, .3), (5.3, .14)):
            ring("bronze", CYL_R + .02, z, .07, w, 40)
        for k in range(12):                    # slim flutes between the hoops, joined in points
            a = k * pi / 6
            p = polar(CYL_R + .01, a)
            rod("iron_forged", p + V((0, 0, .85)), p + V((0, 0, CYL_TOP - .3)), .035, sides=6)
        with placed((0, -CYL_R - .03, 3.55)):  # a gilded pointed plate to the front
            pointed_frame("gold", .42, .3, .06, .05, (0, 0, -.45), X90, steps=8)


def engine(s):
    name = "west" if s < 0 else "east"
    x = s * BEAM_X
    t = theta(REST_CRANK)
    # the two pillars of the beam: a pointed arch of iron across the beam, one on each side of it
    for dx in (-.62, .62):
        for side in (-1, 1):
            path = [(x + dx, side * (1.55 - 1.25 * (i / 12) ** 1.7), .2 + (PIVOT - .25) * i / 12) for i in range(13)]
            sweep("iron_cast", path, rect(.2, .2), edge=.02)
            stack("stone_cut", [(0, 0), (0, .35), (.08, .55)], .6, .6, (x + dx, side * 1.55, 0))
        for z, half in ((3.0, 1.45), (6.6, 1.05)):
            line = [(y, z + h) for y, h in pointed(2 * half, -half * 1.1, 10)]
            sweep("iron_forged", [(x + dx, y, h) for y, h in line], .06, round_=1)
            beam("iron_forged", (x + dx, -half, z - half * 1.1), (x + dx, half, z - half * 1.1), .08, .1)
        box("bronze", (.24, .8, .5), (x + dx, 0, PIVOT - .12), edge=.04)
        lathe("gold", [(.1, 0), (.19, .05), (0, .12)], (x + dx * 1.2, 0, PIVOT), turned(0, pi / 2 * (1 if dx > 0 else -1), 0), 16)
    rod("steel", (x - .75, 0, PIVOT), (x + .75, 0, PIVOT), .13, sides=20)
    with moving(f"beam_{name}", (x, 0, PIVOT), engine="beam"):
        with placed((0, 0, 0), turned(t, 0, 0)):
            great_beam(s, t)
    # pistons: rod in the gland of the cylinder, and a short link up to the end of the beam
    for k, end in enumerate((-END_A, END_A)):
        cylinder(x, end)
        head = link_foot(t, end)
        with moving(f"piston_{name}_{k + 1}", (x, end, head), engine="piston", end=end):
            rod("steel", (0, 0, -(head - CYL_TOP + 1.7)), (0, 0, 0), .075, sides=16)
            box("bronze", (.42, .24, .26), (0, 0, 0), edge=.05)
            rod("iron_forged", (-.34, 0, 0), (.34, 0, 0), .06, sides=12)
        y, z = beam_point(t, end)
        with moving(f"link_{name}_{k + 1}", (x, end, head), engine="link", end=end):
            tilt = math.atan2(y - end, z - head)
            with placed((0, 0, 0), turned(-tilt, 0, 0)):
                for dx in (-.29, .29):
                    plate("iron_forged", [(-.09, 0), (-.05, .3), (-.05, LINK - .3), (-.09, LINK), (0, LINK + .1), (.09, LINK), (.05, LINK - .3), (.05, .3), (.09, 0), (0, -.1)], .05, (dx, 0, 0), SIDE)
    # connecting rod: pin of the beam down to the crank
    py, pz = CRANK_Y + THROW * math.cos(REST_CRANK), CRANK_Z + THROW * math.sin(REST_CRANK)
    by, bz = beam_point(t, -PIN_A)
    with moving(f"con_{name}", (x, py, pz), engine="con"):
        d = V((0, by - py, bz - pz))
        with placed((0, 0, 0), d.to_track_quat("Z", "Y").to_matrix().to_4x4()):
            long = d.length
            lathe("iron_forged", [(.09, .2), (.15, .5), (.11, .7), (.13, long / 2), (.09, long - .6), (.11, long - .4), (.08, long - .2)], sides=8)
            ring("gold", .13, long / 2, .04, .1, 8)
            for z in (0, long):
                tube("bronze", (-.12, 0, z), (.12, 0, z), .25, .15, sides=24)
    # crank and great wheel on their own axle, outside the beam
    contact = math.atan2(-CRANK_Y, CRANK_Z - SHAFT)     # towards the pinion, in the wheel's plane (local x looks down)
    with moving(f"wheel_{name}", (s * WHEEL_X, CRANK_Y, CRANK_Z), engine="wheel", spin="x", ratio=.25):
        gear("iron_cast", WHEEL, MODULE, .2, turn=Y90, spokes=12, hub=.34, bore=.14, rim=.24, phase=contact % (2 * pi / WHEEL), hub_surface="bronze")
        for r, thick in ((2.45, .06), (1.25, .045)):
            for dx in (-.12, .12):
                sweep("gold" if r > 2 else "bronze", [(dx, r * math.cos(q), r * math.sin(q)) for q in (2 * pi * i / 72 for i in range(72))], thick / 2, closed=True, round_=1)
        for k in range(12):
            a = k * pi / 6 + pi / 12
            sweep("iron_forged", [(0, r * math.cos(a + d), r * math.sin(a + d)) for r, d in ((1.25, 0), (1.75, .17), (2.45, 0), (1.75, -.17))], .035, closed=True, round_=1)
        # axle to the plane of the beam, the crank web and its pin
        inner = x - s * WHEEL_X
        rod("steel", (s * .45, 0, 0), (inner + s * .5, 0, 0), .14, sides=20)
        cy, cz = THROW * math.cos(REST_CRANK), THROW * math.sin(REST_CRANK)
        with placed((inner + s * .36, 0, 0), turned(REST_CRANK - pi / 2, 0, 0)):
            plate("iron_forged", [(-.3, -.2), (0, -.42), (.3, -.2), (.2, THROW), (0, THROW + .24), (-.2, THROW)], .2, (0, 0, 0), SIDE, edge=.03)
        rod("steel", (inner + s * .4, cy, cz), (inner - s * .24, cy, cz), .14, sides=20)
        lathe("gold", [(0, 0), (.19, 0), (.15, .06), (0, .1)], (inner - s * .24, cy, cz), turned(0, -s * pi / 2, 0), 16)
    for bx in (s * (WHEEL_X - .55), s * (WHEEL_X + .55)):      # the two bearings of the crank axle
        stack("stone_cut", [(0, 0), (0, .3), (.05, .42)], .55, .9, (bx, CRANK_Y, 0))
        for side in (-1, 1):
            sweep("iron_cast", [(bx, CRANK_Y + side * (.62 - .42 * (i / 8) ** .7), .4 + (CRANK_Z - .5) * i / 8) for i in range(9)], rect(.16, .16), edge=.015)
        tube("bronze", (bx - .13, CRANK_Y, CRANK_Z), (bx + .13, CRANK_Y, CRANK_Z), .26, .145, sides=28)
    # the main shaft from the side port, its pinion and stands
    with moving(f"main_shaft_{name}", (s * 12.0, 0, SHAFT), spin="x", ratio=-1.0):
        rod("iron_forged", (-s * 2.6, 0, 0), (s * 2.93, 0, 0), .075, sides=8)
        gear("bronze", PINION, MODULE, .26, (s * (WHEEL_X - 12.0), 0, 0), Y90, spokes=6, bore=.07, hub=.16,
             phase=(math.atan2(CRANK_Y, -(CRANK_Z - SHAFT)) + pi / PINION) % (2 * pi / PINION))
        for dx in (s * .9, -s * 2.3, s * 2.4):
            lathe("iron_forged", [(.075, -.09), (.13, -.06), (.13, .06), (.075, .09)], (dx, 0, 0), Y90, 16)
    with placed((s * 12.0, 0, 0)):
        coupling(s, 3.0)
    for bx in (s * 14.55, s * 12.75, s * 9.75):
        stand(bx, 0, braced=True)


def make():
    for s in SIDES:
        engine(s)
    light()
