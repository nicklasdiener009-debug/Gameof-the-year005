"""What opens the iris: four rams, two beams, one train of wheels, in the point of the arch over the ring.

How it runs: each of the four hearts pumps oil through a copper pipe, which climbs in the corner between the two orders of
the arch and comes down again to a ram. The two rams in the east press on one end of a beam and open the gate, the two
in the west press on the other and shut it; a beam rocks on the front and one on the back, on a common shaft. On that
shaft sits a wheel of 36 teeth on each side. It turns the pinions of 24 on the two long shafts left and right of it,
which go right through the gate. Each long shaft carries one great wheel of 84 teeth that stands in the toothed ring,
the western one in front, the eastern one behind: both rings turn as one.

    gate 0 to 1      blades 53.46 degrees, rings 3.56 the other way, long shafts 15.27, beams 10.18, rams 89 mm
"""
import kit
from kit import *
from hearth.drive import bent, hull
from parts.shared import flat as clean
from raid_gate.arch import CHANNEL, INNER, OFF, PEDESTAL, PEDESTAL_TOP, PIPE_AT, RHO, crown, spot
from raid_gate.iris import GEARS, HOOP, MIDDLE, MODULE, OPEN, RING, SILL, cap, cog, polar, stud
from raid_gate.common import lighten


GROUND = False
GREAT, SMALL, BEAM = 84, 24, 36
FAR = MODULE * (RING + GREAT) / 2       # the long shafts stand this far from the middle, 3.108
SX, SZ = FAR * math.sin(math.radians(7.5)), MIDDLE + FAR * math.cos(math.radians(7.5))
BZ = SZ + MODULE * (SMALL + BEAM) / 2 * math.sin(math.radians(15))      # the beam's shaft, on the axis
TURN = math.degrees(OPEN) / 15 * RING / GREAT           # of the long shafts
ROCK = TURN * SMALL / BEAM                              # of the beams
ARM = .50
STROKE = 2 * ARM * math.sin(math.radians(ROCK / 2))
TRAIN = (.137, .161)                    # faces of the small wheels
BEAM_AT = .196                          # middle of beam and rams, from the middle plane
RAM = (6.455, 6.705)                    # lower and upper end of a cylinder
PIPE = .026
SOOT = [((x, y, z), .30, .7) for x in (-SX, 0, SX) for y in (-.12, .12) for z in (SZ,)] + [((s * ARM, y, 6.45), .22, .8) for s in (-1, 1) for y in (-.2, .2)]


def facing(side):
    """As one who stands before this side sees it: x to the right, y up, z towards him."""
    return turned(0, 0, 0 if side > 0 else pi) @ X90


# ------------------------------------------------------------------------------------------------ the field over the ring

def arch_height(x, q):
    """Height of a line of the arch over x, from the middle of the ring."""
    return math.sqrt((RHO + q) ** 2 - (abs(x) + OFF) ** 2)


def field():
    """Leaded glass between hoop and arch, in front of and behind it a light frame that carries the bearings."""
    top = .285
    a0, n = math.radians(2), 60
    low = [polar(HOOP + .006, a0 + (pi - 2 * a0) * i / n).xy for i in range(n + 1)]
    high = []
    for s in (1, -1):
        line = [spot(s, top, a0 * .72 + (crown(top) - a0 * .72) * i / 24, 0) for i in range(25)]
        high += [(p.x, p.z - MIDDLE) for p in (line if s > 0 else line[-2::-1])]
    with placed((0, 0, MIDDLE), X90):
        plate("glass", clean(high + low[::-1]), .008, holes=[circle(.034, 16, (x, y - MIDDLE)) for x, y in ((-SX, SZ), (0, BZ), (SX, SZ))], edge=0)

        def upto(a):
            """How far out the field reaches at this angle."""
            c, s = abs(math.cos(a)), math.sin(a)
            r0, r1 = 3.0, 6.0
            for _ in range(30):
                r = (r0 + r1) / 2
                inside = (r * c + OFF) ** 2 + (r * s) ** 2 < (RHO + .24) ** 2
                r0, r1 = (r, r1) if inside else (r0, r)
            return r0
        flatbar = [(-.004, -.0075), (.004, -.0075), (.004, .0075), (-.004, .0075)]
        for i in range(1, 36):
            a = pi * i / 36
            out = upto(a)
            if out - HOOP > .16:
                if i == 18:                                    # the beam's shaft goes through this one
                    sweep("lead", [polar(HOOP, a), polar(BZ - MIDDLE - .038, a)], flatbar)
                    sweep("lead", [polar(BZ - MIDDLE + .038, a), polar(out, a)], flatbar)
                else:
                    sweep("lead", [polar(HOOP, a), polar(out, a)], flatbar)
        for k in range(1, 7):
            r = HOOP + .155 * k
            run = [pi * i / 144 for i in range(145) if upto(pi * i / 144) > r and not (k == 1 and abs(i - 72) < 1)]
            for part in ([a for a in run if a < pi / 2 + .001], [a for a in run if a > pi / 2 - .001]):
                if len(part) > 2 and (k > 3 or part[0] < 1.2):
                    sweep("lead", [polar(r, a) for a in part], flatbar)
    for side in (1, -1):
        with placed((0, 0, MIDDLE), facing(side)):
            z, thick = .036, .020
            # bar along the arch, bar on the hoop
            for s in (-1, 1):
                t0 = .02                                            # the bar starts outside the sweep of the blades
                while math.hypot((RHO - .035) * math.cos(t0) - OFF, (RHO - .035) * math.sin(t0)) < 3.0:
                    t0 += .01
                rows = [[(s * ((RHO + q) * math.cos(t) - OFF), (RHO + q) * math.sin(t)) for q in (-.035, .10)] for t in [t0 + (crown(-.035) - t0) * i / 26 for i in range(27)]]
                rows[-1] = [(0, arch_height(0, -.035)), (0, arch_height(0, .10))]
                plate("iron_forged", clean([r[0] for r in rows] + [r[1] for r in rows[::-1]])[::-s], thick, (0, 0, z), edge=.003, rounds=1)
            for a, b in ((.03, pi / 2 - .0002), (pi / 2 + .0002, pi - .03)):
                ring = [polar(HOOP + .002, a + (b - a) * i / 24).xy for i in range(25)] + [polar(HOOP + .042, b - (b - a) * i / 24).xy for i in range(25)]
                plate("iron_forged", ring[::-1], thick, (0, 0, z), edge=.003, rounds=1)
            # uprights with their eyes, a rail for the rams, two bows that brace them
            wide = .052
            for x, y in ((-SX, SZ), (0, BZ), (SX, SZ)):
                y -= MIDDLE
                foot, head = math.sqrt(HOOP ** 2 - x * x) + .03, arch_height(x, 0)
                line = hull([(x, y, .072)], 8)
                plate("iron_forged", [(x - wide / 2, foot), (x + wide / 2, foot), (x + wide / 2, head), (x - wide / 2, head)], thick * .9, (0, 0, z), edge=.003, rounds=1)
                plate("iron_forged", line, thick * 1.5, (0, 0, z), holes=[circle(.0305, 20, (x, y))], edge=.004, rounds=1)
                lathe("bronze", [(.046, 0), (.046, .010), (.043, .013), (.031, .013)], (x, y, z + thick * .75), sides=24)
                for q in range(4):
                    stud((x + .058 * math.cos(q * pi / 2 + pi / 4), y + .058 * math.sin(q * pi / 2 + pi / 4), z + thick * .75), None, .007)
            rail = 6.585 - MIDDLE
            reach = math.sqrt((RHO - .02) ** 2 - rail ** 2) - OFF
            plate("iron_forged", rect(2 * reach, .060), thick * .9, (0, rail, z + .0185), edge=.003, rounds=1)
            for x in (-SX, 0, SX):
                stud((x, rail, z + .028), None, .012)
            for s in (-1, 1):
                a, b = V((s * (reach + .10), rail - .30, z)), V((s * SX, 3.20, z))
                bow = [a.lerp(b, t) + V((s * .16, .16, 0)) * math.sin(pi * t) * .55 for t in [i / 14 for i in range(15)]]
                sweep("iron_forged", bow, rect(.030, thick * .8), edge=.002, rounds=1)
                for q in range(4):                                # round heads where the frame is held in the stone
                    t = .14 + q * .26
                    stud(((RHO + .03) * math.cos(t) * s - OFF * s, (RHO + .03) * math.sin(t), z + thick / 2), None, .015)


# ------------------------------------------------------------------------------------------------ the train

def beam():
    """A forged walking beam: deep in the middle, an eye at each end, two pointed openings on each side."""
    half = [(.0, .088), (.055, .080), (.11, .064), (.20, .056), (.32, .044), (.42, .034)]
    eye = [(ARM + .036 * math.cos(t), .036 * math.sin(t)) for t in [math.radians(110 - 220 * i / 12) for i in range(13)]]
    right = half + eye + [(x, -y) for x, y in half[::-1]]
    line = right + [(-x, y) for x, y in [(x, -y) for x, y in half][1:]] + [(-x, -y) for x, y in eye] + [(-x, y) for x, y in half[::-1]]
    holes = []
    for s in (-1, 1):
        for a, b, h in ((.115, .255, .036), (.275, .425, .024)):
            up = [(a + (b - a) * (1 - math.cos(pi * i / 16)) / 2, h * math.sin(pi * i / 16) ** .8 * (1 - .35 * i / 16)) for i in range(17)]
            hole = up + [(x, -y) for x, y in up[-2:0:-1]]
            holes.append([(s * x, y) for x, y in hole])
    plate("iron_forged", clean(line), .022, holes=holes + [circle(.030, 20), circle(.0135, 14, (ARM, 0)), circle(.0135, 14, (-ARM, 0))], edge=.003, rounds=1)
    lathe("bronze", [(.030, -.020), (.058, -.020), (.062, -.016), (.062, .016), (.058, .020), (.030, .020)], sides=28)


def train():
    for s, name in ((-1, "west"), (1, "east")):
        with moving("long_shaft_" + name, (s * SX, 0, SZ), motion="open", axis="y", amplitude=round(-TURN, 4)):
            rod("steel", (0, -.178, 0), (0, .178, 0), .030, 20, .002)
            for side in (1, -1):
                with placed(turn=facing(side)):
                    if s * side < 0:
                        cog("bronze", GREAT, GEARS[1] - GEARS[0], 12, .080, .030, GEARS[0], rim=2.2, phase=math.radians(277.5))
                        with placed((0, 0, GEARS[1])):              # a ring of pointed leaves round the hub
                            for k in range(12):
                                a = k * pi / 6
                                plate("brass", [polar(r, a + t).xy for r, t in ((.090, -.16), (.150, 0), (.090, .16))], .004, (0, 0, .001), edge=.001, rounds=1)
                        lathe("iron_forged", [(.030, GEARS[1] + .016), (.040, GEARS[1] + .016), (.040, TRAIN[0] - .003), (.030, TRAIN[0] - .003)], sides=20)
                    else:
                        lathe("iron_forged", [(.030, .070), (.042, .070), (.042, .080), (.038, .084), (.038, TRAIN[0] - .003), (.030, TRAIN[0] - .003)], sides=20)
                    cog("brass", SMALL, TRAIN[1] - TRAIN[0], 6, .052, .030, TRAIN[0], rim=1.6, ring=False)      # the rams' forks pass close
                    cap(.176, .028)
    with moving("beam_shaft", (0, 0, BZ), motion="open", axis="y", amplitude=round(ROCK, 4)):
        rod("steel", (0, -.222, 0), (0, .222, 0), .030, 20, .002)
        for side in (1, -1):
            with placed(turn=facing(side)):
                lathe("iron_forged", [(.030, .070), (.042, .070), (.042, .080), (.038, .084), (.038, TRAIN[0] - .003), (.030, TRAIN[0] - .003)], sides=20)
                cog("bronze", BEAM, TRAIN[1] - TRAIN[0], 6, .060, .030, TRAIN[0], rim=2.0)
                with placed((0, 0, BEAM_AT), turned(0, 0, side * math.radians(ROCK / 2))):
                    beam()
                cap(.216, .030)


def rams():
    """Cylinders of bronze, banded, hung from the rail; the rod ends in a fork with a pin through the eye of the beam."""
    for s, name in ((-1, "west"), (1, "east")):
        rest = BZ + s * ARM * math.sin(math.radians(ROCK / 2))          # the eye's height with the gate shut
        with moving("rams_" + name, (s * ARM, 0, rest), motion="open", axis="z", rise=round(-s * STROKE, 5)):
            for f in (-1, 1):
                with placed((0, f * BEAM_AT, 0)):
                    rod("steel", (0, 0, .055), (0, 0, RAM[0] + .15 - BZ), .0135, 16, 0)
                    lathe("iron_forged", [(0, .040), (.024, .040), (.026, .046), (.026, .058), (.020, .068), (.0135, .072)], sides=16)
                    for y in (-.0195, .0195):
                        plate("iron_forged", hull([(0, 0, .026), (0, .036, .022)], 5), .012, (0, y, 0), X90, edge=.002, rounds=1)
                    rod("steel", (0, -.034, 0), (0, .034, 0), .0125, 12, .001)
                    for y in (-1, 1):
                        lathe("iron_forged", [(.018, 0), (.018, .006), (.010, .009), (0, .009)], (0, y * .0258, 0), towards((0, y, 0)), 6)
        for f in (-1, 1):
            low, high = RAM
            with placed((s * ARM, f * BEAM_AT, 0)):
                r = .050
                lathe("bronze", [(.0145, low - .016), (.030, low - .016), (.034, low - .010), (.034, low), (r + .016, low), (r + .018, low + .003), (r + .018, low + .014), (r, low + .018), (r, low + .085), (r + .005, low + .090), (r + .005, low + .104), (r, low + .109),
                                 (r, high - .018), (r + .018, high - .014), (r + .018, high - .002), (r + .014, high), (.040, high + .006), (.034, high + .018), (.034, high + .034), (0, high + .034)], sides=28)
                for z, up in ((low, -1), (high - .001, 1)):
                    for a in range(6):
                        stud((r * 1.20 * math.cos(a * pi / 3 + .3), r * 1.20 * math.sin(a * pi / 3 + .3), z), turned(0 if up > 0 else pi), .0068)
                # band and arm to the rail
                z = 6.585
                tube("iron_forged", (0, 0, z - .017), (0, 0, z + .017), r + .0065, r - .001, 28, .0015)
                if s != f:
                    box("iron_forged", (.044, .085, .034), (0, -f * (r + .044), z), edge=.003, rounds=1)
                    box("iron_forged", (.100, .010, .070), (0, -f * (BEAM_AT - .068), z), edge=.003, rounds=1)
                    for x in (-.035, .035):
                        stud((x, -f * (BEAM_AT - .073), z), towards((0, f, 0)), .008)
                    continue
                # on this side the great wheel runs between ram and rail: the arm goes over it
                over = high + .040
                box("iron_forged", (.044, BEAM_AT - .050, .022), (0, -f * (BEAM_AT - .050) / 2, over), edge=.003, rounds=1)
                box("iron_forged", (.044, .012, over - z + .030), (0, -f * (BEAM_AT - .056), (over + z) / 2 - .005), edge=.003, rounds=1)
                stud((0, -f * (BEAM_AT - .063), z), towards((0, f, 0)), .008)


# ------------------------------------------------------------------------------------------------ the pipes

def ring_on(p, way, r=PIPE, kind="bronze"):
    lathe(kind, [(r - .001, -.020), (r + .006, -.019), (r + .009, -.014), (r + .006, -.008), (r + .005, .008), (r + .009, .014), (r + .006, .019), (r - .001, .020)], p, towards(way), 18)


def pipes():
    q, d = PIPE_AT
    for s in (-1, 1):
        for f in (-1, 1):
            x, y = s * (INNER + q), f * d
            start = V((s * PEDESTAL[0], f * (PEDESTAL[1] - .195), PEDESTAL_TOP + .062))
            up = SILL + .062
            low = bent([start, (start.x, f * 1.09, start.z), (start.x, f * 1.09, up), (x, f * .80, up), (x, y, up), (x, y, MIDDLE)], .075, 6)
            last = math.acos((.70 + OFF) / (RHO + q))
            n = 44
            climb = [spot(s, q, last * i / n, f * d) for i in range(n + 1)]
            p = climb[-1]
            way = (climb[-1] - climb[-2]).normalized()
            z = RAM[1] + .034
            top = bent([p, p + way * .115, (s * ARM, f * (d + .006), z + .20), (s * ARM, f * (d + .006), z + .055), (s * ARM, f * BEAM_AT, z + .055), (s * ARM, f * BEAM_AT, z - .01)], .040, 5)
            sweep("copper", low + climb[1:-1] + top, PIPE, round_=2)
            for k in range(1, 8):                               # joints, and clips that hold it in the corner
                i = round(n * k / 7.6)
                if i < n:
                    ring_on(climb[i], climb[i + 1] - climb[i - 1])
            for zz in (SILL + .42, SILL + .98):
                ring_on((x, y, zz), (0, 0, 1))
            for t in (.095, .42, .74, 1.02):
                p0 = spot(s, q, t, f * d)
                way = (spot(s, q, t + .01, 0) - spot(s, q, t - .01, 0)).normalized()
                out = V((0, f, 0))
                with placed(p0, Matrix((way.cross(out), way, out)).transposed().to_4x4()):
                    band_ = [((PIPE + .002) * math.cos(a), 0, (PIPE + .002) * math.sin(a)) for a in [pi * i / 8 for i in range(9)]]
                    sweep("iron_forged", band_, [(-.0025, -.014), (.0025, -.014), (.0025, .014), (-.0025, .014)])
            ring_on((s * ARM, f * BEAM_AT, z + .010), (0, 0, 1))
            ring_on(low[0] + V((0, -f * .03, 0)), (0, 1, 0))


def make():
    field()
    train()
    rams()
    pipes()
    mark("gate_1", (0, 0, MIDDLE), radius=2.41)
    lighten()
