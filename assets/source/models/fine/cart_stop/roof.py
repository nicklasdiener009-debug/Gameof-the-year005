"""Cart Yard, the roof: two tiled roofs that cross at the same height. The long one runs south to north over the two loading
platforms, the short one west to east over the drive. x east, y north, z up, metres.

Why the drive looks as it does: a cart at a stop has the middle of the yard as the end of its road (crates/animals), and
is drawn 3.2 m behind it (crates/drawing/src/moving.rs). So one that comes from the west rests with its horse at x -1.5 and
its axle at x -5.2, one from the east the other way round. One that goes back where it came from turns on the spot and
then needs 3.41 m to each side. Hence nothing stands or hangs below 2.6 m within WIDE of the middle line, and the short
roof has no posts of its own: its ends are carried out from the posts of the hall.
"""
from parts.house import *

WIDE = 3.50                         # half the free width of the drive
PITCH = 36
T = math.radians(PITCH)
RIDGE = 5.83
HALL, DRIVE = 4.20, 3.60            # half the span of the long roof and of the short one
EAVES, HIGH = RIDGE - HALL * math.tan(T), RIDGE - DRIVE * math.tan(T)
OVER = .40
UNDER = (BOARD + RAFTER) / math.cos(T)              # from the top of the boards to the underside of the rafters, upright
SOUTH, NORTH, OUT_ = -7.80, 5.60, 5.00              # the last frames: of the hall, and of the short roof on both sides
POST_X, POST_Y = 4.10, 3.60
NORTH_X = 4.02                      # the posts on the northern platform stand a little further in
FRAMES = (SOUTH, -5.70, -POST_Y, POST_Y, NORTH)     # y of the posts of the hall
LONG, MIDDLE = NORTH - SOUTH, (NORTH + SOUTH) / 2
VALLEY = DRIVE + OVER * math.cos(T)                 # the valleys run from here at 45 degrees to the middle
HALL_TURN = turned(0, 0, pi / 2)                    # x of the long roof runs north, its y west


def under_rafters(away, wide, eaves):
    """Height of the underside of the rafters, `away` from the ridge."""
    return eaves - UNDER + (wide - abs(away)) * math.tan(T)


def arch_line(reach, foot, top, steps=12):
    """One half of a flat pointed arch: from (reach, foot) at the post to (0, top)."""
    return [(reach - x, z + top) for x, z in quarter(reach, top - foot, steps)[0]]


def low_line(reach, foot, top, steps=12, bow=.20):
    """The same for a wide low opening: nearly straight, so that it follows the roof."""
    long = math.hypot(reach, top - foot)
    out = []
    for i in range(steps + 1):
        t = i / steps
        b = bow * 4 * t * (1 - t)
        out.append((reach * (1 - t) + b * (top - foot) / long, foot + (top - foot) * t + b * reach / long))
    return out


def arched_frame(inner, band_=.17, thick=.13):
    """Two curved timbers that meet in a point, standing in x, z, with the pegs of their joint. inner: one of the lines above."""
    (reach, foot), top = inner[0], inner[-1][1]
    for s in (-1, 1):
        outer = outward(inner, -band_)
        outer = [(max(x, .0012), z) for x, z in outer]
        outer[0] = (reach + band_ * .25, foot)
        ring = flat([(s * max(x, .0012), z) for x, z in inner + [(.0012, outer[-1][1] + .02)] + outer[::-1]])
        plate("oak", ring if area(ring) > 0 else ring[::-1], thick, turn=X90, edge=.007, rounds=1, grain=0)
        for q in (3, 9):
            x, z = ((a + b) / 2 for a, b in zip(inner[q], outer[q]))
            for f in (-1, 1):
                peg((s * x, f * thick / 2, z), (0, f, 0), .014)
    plate("oak_dark", [(-.085, top + .02), (0, top - .13), (.085, top + .02), (.085, top + .15), (0, top + .22), (-.085, top + .15)], thick + .03, turn=X90, edge=.006, rounds=1, grain=1)


def plain(build, *some, **more):
    """Boards and rafters under a roof need no points in between."""
    count = len(kit.parts)
    out = build(*some, **more)
    for thing, _ in kit.parts[count:]:
        coarse(thing)
    return out


def tiles():
    v = lambda x: (HALL - x) / math.cos(T)
    hole = [(y - MIDDLE, z) for y, z in ((-VALLEY, -.6), (VALLEY, -.6), (VALLEY, v(VALLEY)), (0, v(0) + .001), (-VALLEY, v(VALLEY)))]
    with placed((0, MIDDLE, 0), HALL_TURN):
        plain(gable_roof, "tile", LONG, 2 * HALL, EAVES, PITCH, OVER, .40, holes=[(-1, hole), (1, hole)], step=.66)
    up, end = DRIVE / math.cos(T), OUT_ + .38
    for side in (-1, 1):
        plane = slope_plane(side * DRIVE, HIGH, PITCH, side)
        for shape in ([(-end, -OVER), (-VALLEY, -OVER), (0, up), (-end, up)], [(VALLEY, -OVER), (end, -OVER), (end, up), (0, up)]):
            cover("tile", plane, shape, seed=4 + side)
            plain(under_roof, plane, shape, step=.66)
    for s in (-1, 1):
        verge(s * end, 2 * DRIVE, HIGH + .03, PITCH, OVER)
        half_round("tile_clay", (0, 0, RIDGE + .035), (s * end, 0, RIDGE + .035))
        lead = .10                                          # lead in the valleys, it covers the cut tiles
        for q in (-1, 1):
            a, b = V((s * VALLEY, q * VALLEY, RIDGE - VALLEY * math.tan(T) + .052)), V((s * .16, q * .16, RIDGE - .16 * math.tan(T) + .052))
            across = V((s, -q, 0)).normalized() * lead
            lift = V((0, 0, lead / math.sqrt(2) * math.tan(T)))
            sheet("iron_forged", [a + across + lift, a, a - across + lift, b + across + lift, b, b - across + lift], [(0, 1, 4, 3), (1, 2, 5, 4)] if s * q < 0 else [(3, 4, 1, 0), (4, 5, 2, 1)])


def timbers():
    """What carries the rafters: ridge beams, one purlin on each slope, a rafter in every valley, a carved boss."""
    low = RIDGE - UNDER
    beam("oak", (0, SOUTH - .36, low - .09), (0, NORTH + .36, low - .09), .12, .18, rounds=1)
    for s in (-1, 1):
        beam("oak", (s * .07, 0, low - .09), (s * (OUT_ + .34), 0, low - .09), .12, .18, rounds=1)
        x = 2.05
        z = under_rafters(x, HALL, EAVES) - .085
        for a, b in ((SOUTH - .36, -x - .02), (x + .02, NORTH + .36)):
            beam("oak", (s * x, a, z), (s * x, b, z), .12, .16, rounds=1)
        for q in (-1, 1):
            y = 1.90
            z = under_rafters(y, DRIVE, HIGH) - .085
            beam("oak", (s * (y + .02), q * y, z), (s * (OUT_ + .34), q * y, z), .12, .16, rounds=1)
            beam("oak", (s * DRIVE, q * DRIVE, HIGH - UNDER - .085), (s * .08, q * .08, low - .10), .13, .19, rounds=1)
    lathe("oak_dark", [(0, low - .62), (.022, low - .60), (.040, low - .56), (.028, low - .52), (.075, low - .46), (.105, low - .38), (.085, low - .32), (.115, low - .28), (.115, low - .05), (0, low - .05)], sides=16, edge=0)


def gables():
    """Boards above the arches at the four ends."""
    def end(x, face, line, wide, eaves, low):
        hole = [(a - .07, z + .10) if a > .07 else (0, z + .10) for a, z in line]
        reach = hole[0][0]
        hole = flat([(reach, low - 1)] + hole + [(-a, z) for a, z in hole[::-1]] + [(-reach, low - 1)])
        plain(gable, x, 2 * wide, eaves, PITCH, face, low, holes=[hole if area(hole) > 0 else hole[::-1]], each=.19)
    with placed((0, MIDDLE, 0), HALL_TURN):
        end(-LONG / 2 - .10, -1, ARCH_S, HALL - .02, EAVES, EAVES - .30)
        end(LONG / 2 + .10, 1, ARCH_S, HALL - .02, EAVES, EAVES - .30)
    for s in (-1, 1):
        end(s * (OUT_ + .10), s, ARCH_D, DRIVE - .02, HIGH, HIGH - .30)
        with placed((s * OUT_, 0, 0), turned(0, 0, pi / 2)):
            arched_frame(ARCH_D)
        horseshoe(s)
    for y in (SOUTH, -5.70, NORTH):
        with placed((0, y, 0)):
            arched_frame(ARCH_S if y < 0 else ARCH_N, thick=.14)
            box("oak", (2 * 1.75, .12, .16), (0, 0, under_rafters(1.75, HALL, EAVES) - .10), edge=.006, rounds=1)
            for s in (-1, 1):
                beam("oak", (s * (HALL - .22), 0, under_rafters(HALL - .22, HALL, EAVES) - .075), (s * .07, 0, RIDGE - UNDER - .08), .14, .14, rounds=1)
    for s in (-1, 1):
        for q in (-1, 1):
            beam("oak", (s * OUT_, q * (DRIVE - .10), under_rafters(DRIVE - .10, DRIVE, HIGH) - .075), (s * OUT_, q * .07, RIDGE - UNDER - .08), .14, .14, rounds=1)


ARCH_S = arch_line(4.0, 1.42, 4.25)          # arches of the hall
ARCH_N = arch_line(3.92, 1.60, 4.25)
ARCH_D = low_line(3.50, 2.66, 4.32)          # and over the ways into the drive


def horseshoe(s):
    """The sign of the yard over both ways in."""
    ring = [(r * math.sin(a), r * 1.12 * math.cos(a)) for r, sweep_ in ((.20, 1), (.125, -1)) for a in (sweep_ * 2.55 * (1 - 2 * i / 16) for i in range(17))]
    with placed((s * (OUT_ + .10), 0, 5.00), turned(0, 0, s * pi / 2) @ X90):
        plate("bronze", ring if area(ring) > 0 else ring[::-1], .022, (0, 0, .011), edge=.005, rounds=1)
        for a in (-2.0, -1.4, -.8, .8, 1.4, 2.0):
            nail((.163 * math.sin(a), .182 * math.cos(a), .022), (0, 0, 1), .018)


def make():
    tiles()
    timbers()
    gables()
