"""The shaft with its two portals, and on its upper part everything that makes the loom go: four pairs of cams for the
frames and two tracks for the sley. The levers that lie on the cams belong here too."""
from parts.shared import SIDE, FRONT, many
from weaving_shed.plan import *
from weaving_shed.shapes import *
from workshops.portal import lifted_shaft
from workshops.shared import *
from hearth.drive import smooth

YZ = drive.YZ
STEPS = 72


def cam(k, side):
    """A bronze plate cut exactly to the way of its roller; pointed openings where it is broad."""
    way = pitch(lambda u: lever_roller(k, u), STEPS)
    line = offset(way, -ROLLER)
    x = side * CAM_X[k]
    holes = []
    if k < 3:
        # the lobe looks to where the roller stands in the raised half turn
        m = sum((V(p) for p in line), V((0, 0))) / STEPS
        a = math.atan2(m.y, m.x)
        far = max(V(p).length for p in line)
        for d in (-.50, 0, .50):
            r0, r1 = .098, far - .042 - abs(d) * .03
            if r1 - r0 > .035:
                w = .030
                bud = [(r0, -w * .6), (r0 + (r1 - r0) * .55, -w), (r1, 0), (r0 + (r1 - r0) * .55, w), (r0, w * .6)]
                holes.append([(p * math.cos(a + d) - q * math.sin(a + d), p * math.sin(a + d) + q * math.cos(a + d)) for p, q in bud])
    uncut(plate("bronze", line, .034, (x, 0, 0), YZ, holes=[circle(.044, 24)] + holes, edge=.0025, rounds=1, sharp=50))
    lathe("bronze", [(.044, -.042), (.068, -.042), (.074, -.036), (.074, .036), (.068, .042), (.044, .042), (.044, -.042)], (x, 0, 0), Y90, sides=28)
    wedge((x, .051 * math.cos(1.2 * k), .051 * math.sin(1.2 * k)), (1, 0, 0), (0, math.cos(1.2 * k), math.sin(1.2 * k)), .108, .018, .012)


def track(side):
    """Two forged rails on a pierced ring; the roller of the sword runs between them."""
    way = pitch(track_roller, 96)
    x = side * TRACK_X
    gap = TRACK_ROLL + .004
    ring_out, ring_in = offset(way, gap + .020), offset(way, -gap - .020)
    uncut(plate("iron_forged", ring_out, .014, (x, 0, 0), YZ, holes=[ring_in[::-1]], edge=.002, rounds=1, sharp=60))
    for by in (gap + .008, -gap - .008):
        line = offset(way, by)
        uncut(sweep("iron_forged", [(x - side * .026, y, z) for y, z in line], rect(.040, .014), closed=True, edge=.0015, rounds=1))
    # rivets that hold the rails on the ring
    for i in range(0, 96, 8):
        for by in (gap + .008, -gap - .008):
            y, z = offset(way, by)[i]
            rivet((x + side * .007, y, z), towards((side, 0, 0)), .0085)
    # hub with arms bent like a sickle, their feet riveted to the ring
    lathe("iron_forged", [(.044, -.040), (.070, -.040), (.078, -.032), (.078, .032), (.070, .040), (.044, .040), (.044, -.040)], (x, 0, 0), Y90, sides=28)
    wedge((x, 0, .053), (1, 0, 0), (0, 0, 1), .10, .020, .012)
    for i in range(6):
        a = 2 * pi * i / 6
        j = min(range(len(ring_in)), key=lambda q: abs((math.atan2(ring_in[q][1], ring_in[q][0]) - a - .45 + pi) % (2 * pi) - pi))
        b = V(ring_in[j]) * 1.03
        s = V((math.cos(a), math.sin(a))) * .070
        mid = s.lerp(b, .55) + V((math.sin(a), -math.cos(a))) * .035
        line = [s * (1 - t) ** 2 + mid * 2 * t * (1 - t) + b * t * t for t in (q / 8 for q in range(9))]
        forged([(x, p.x, p.y) for p in line], (1, 0, 0), lambda t: .024 + .014 * abs(2 * t - 1) ** 3, lambda t: .020 + .022 * abs(2 * t - 1) ** 3)


def carried():
    for s in (-1, 1):
        for k in range(4):
            cam(k, s)
        track(s)
        for x in (LX - .098, LX + .098):
            collar(s * x, 0, 0, (1, 0, 0), .046, .024, .013)


def levers():
    """A forged beam for each cam, its roller in a fork; the tip carries the rod of the frame."""
    for k in range(4):
        long = NEAR - FRAMES[k]
        with moving(f"lever_{k}", (0, *LEVER), swings="x"):
            for s in (-1, 1):
                x, h = s * CAM_X[k], SEAT[k]
                # two cheeks that pass the cam on both sides, one bar from there to the tip
                end = NEAR + max(math.hypot(*lever_roller(k, u / 60)) for u in range(60)) - ROLLER + .030
                hh = h * (long - end) / (long - NEAR)
                for d in (-.030, .030):
                    uncut(plate("iron_forged", drive.hull([(0, 0, .034), (-NEAR * .5, h * .5, .034), (-NEAR, h, .030), (-end, hh, .015)], 4), .010, (x + d, 0, 0), YZ, holes=[circle(.0165, 12)], edge=.002, rounds=1))
                lathe("iron_forged", [(0, -.037), (.009, -.037), (.009, .037), (0, .037)], (x, -end, hh), Y90, sides=8)
                forged([(x, -end + .02, hh), (x, -end - .03, hh), (x, (-end - long) / 2, hh * .4), (x, -long, 0)], (1, 0, 0), lambda t: .048 - .026 * smooth(0, .5, t), lambda t: .026 - .006 * t)
                # roller with its pin
                lathe("steel", [(.010, -.021), (ROLLER - .002, -.021), (ROLLER, -.018), (ROLLER, .018), (ROLLER - .002, .021), (.010, .021)], (x, -NEAR, h), Y90, sides=28)
                rod("iron_forged", (x - .044, -NEAR, h), (x + .044, -NEAR, h), .0105, 10, 0)
                for d in (-.022, .022):
                    y = -NEAR * .30
                    rod("iron_forged", (x - .036, y, h * .3), (x + .036, y, h * .3), .008, 8, 0)
                tube("bronze", (x - .040, 0, 0), (x + .040, 0, 0), .0245, .0165, 18, .0015, rounds=1)
    # the still bar on which all turn
    rod("iron_forged", (-LX - .075, *LEVER), (LX + .075, *LEVER), .016, 16, .002)
    for s in (-1, 1):
        nut((s * (LX + .052), *LEVER), towards((s, 0, 0)), .030)
        for k in range(4):
            for d in (-.052, .052):
                tube("iron_forged", (s * CAM_X[k] + d - .007, *LEVER), (s * CAM_X[k] + d + .007, *LEVER), .023, .0155, 14, 0)


def make():
    lifted_shaft(4.5, HIGH, PORTAL, bearings=(-LX, LX), carried=carried)
    levers()
    # the heart
    heart((-LX, FORE - .075, 1.62), pi / 2)
    spare(wide=2)
    lean()
