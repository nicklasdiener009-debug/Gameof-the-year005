"""The numbers of the printing house that several areas share, how its parts run, and the way of the drying line.

T counts turns of the main shaft. A press prints one sheet in two of them; the east press runs half a round behind the
west one, so one sheet is finished in every turn. The drying line moves one metre in a turn, which is one clip.

In a round of a press (u from 0 to 1):
    .00 .. .14      the ink rollers go over the type and back, the bed stands outside in the south
    .15 .. .26      the feed frame turns a sheet over from the pile onto the type, like a page
    .30 .. .40      the bed goes in under the platen
    .41 .. .55      the star wheel swings, the platen comes down, holds, goes up
    .56 .. .66      the bed goes out behind the press
    .67 .. .76      the lifting frame takes the sheet off and holds it upright into a clip of the line
    .80 .. .98      the bed goes back to the south
"""
import math
from functools import lru_cache

import bpy  # noqa: F401  mathutils is only there once bpy is
from mathutils import Matrix, Vector

pi, V = math.pi, Vector

# ------------------------------------------------------------------------------------------------ house
RIBS = (-4.4, -2.2, 0.0, 2.2, 4.4)      # five ribs of oak under the five raised bands of the spine
WALL_IN, WALL_OUT = 5.27, 5.63
FLOOR = .10

# The upper side of the cover, half of it: out from the spine, gently round, with a small lift at the edge.
LEAF = [(.44, 8.36), (1.4, 7.76), (2.7, 6.62), (4.0, 5.22), (5.1, 4.00), (5.95, 3.42)]
BOARD = .13                             # slates, battens and boards together


def _spline(points, steps):
    p = [V(points[0]) * 2 - V(points[1])] + [V(q) for q in points] + [V(points[-1]) * 2 - V(points[-2])]
    out = []
    for i in range(1, len(p) - 2):
        a, b, c, d = p[i - 1:i + 3]
        for k in range(steps):
            t = k / steps
            out.append(((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3) / 2)
    return out + [p[-2]]


@lru_cache(None)
def leaf(deep=0.0, pieces=60):
    """Points of the leaf's line, evenly spaced, `deep` metres under its upper side."""
    fine = _spline(LEAF, 40)
    line = []
    for i, p in enumerate(fine):
        d = (fine[min(i + 1, len(fine) - 1)] - fine[max(i - 1, 0)]).normalized()
        line.append(V((p.x + d.y * deep, p.y - d.x * deep)))
    run = [0]
    for a, b in zip(line, line[1:]):
        run.append(run[-1] + (b - a).length)
    out, k = [], 0
    for i in range(pieces + 1):
        s = run[-1] * i / pieces
        while k < len(run) - 2 and run[k + 1] < s:
            k += 1
        out.append(line[k].lerp(line[k + 1], (s - run[k]) / (run[k + 1] - run[k])))
    return out


def roof_at(x, deep=0.0):
    """Height of that line over x."""
    line = leaf(deep)
    x = abs(x)
    for a, b in zip(line, line[1:]):
        if a.x <= x <= b.x:
            return a.y + (b.y - a.y) * (x - a.x) / (b.x - a.x)
    return line[0].y if x < line[0].x else line[-1].y


# ------------------------------------------------------------------------------------------------ line and stations
LINK, EACH = .125, 8                    # a link of the chain; so many carry one clip
R = 24 * LINK / (2 * pi)                # the wheels at the corners: 24 teeth
Y0 = -R                                 # the line behind the presses; its west wheel stands over the main shaft
LOW = 2.10                              # height of the chain there
SHEET = (.62, .80)                      # a sheet, width and height
HANG = .075                             # from the chain down to the edge of a sheet
GAP = .115                              # from the axle of a frame to the edge of the sheet it holds
HALF = GAP + SHEET[1] / 2               # and to the sheet's middle

PRESS = 3.0                             # x of the presses, west and east
LIFT_AXLE = (Y0, LOW - HANG - SHEET[1] - GAP)       # y, z of the lifting frame
NORTH = Y0 - HALF                       # the three places of the bed
STEP = 1.50
UNDER, SOUTH = NORTH - STEP, NORTH - 2 * STEP
TYPE = LIFT_AXLE[1] - .012              # height of the type's face
FEED_AXLE = (SOUTH - HALF, LIFT_AXLE[1])
PILE = FEED_AXLE[0] - HALF              # middle of the pile of paper
BED = (.90, .94)                        # the bed, x and y

SHAFT, LAY = 1.5, 1.5 - .0244 * 36      # main shaft and the lay shaft under it, both along x at y 0
TEETH, M = (24, 48), .0244              # the spur wheels between them


def soft(t):
    t = min(1, max(0, t))
    return t * t * t * (10 - 15 * t + 6 * t * t)


def law(u, *knots):
    """Goes from knot to knot (u, value) and rests wherever two of them have the same value."""
    u %= 1
    for (a, p), (b, q) in zip(knots, knots[1:]):
        if u <= b:
            return p + (q - p) * soft((u - a) / (b - a)) if u > a else p
    return knots[-1][1]


def round_of(side, T):
    """How far the press on this side is in its round. side: -1 west, 1 east."""
    return (T / 2 + (0 if side < 0 else .5)) % 1


def bed_y(u):
    return law(u, (0, SOUTH), (.30, SOUTH), (.40, UNDER), (.56, UNDER), (.66, NORTH), (.79, NORTH), (.97, SOUTH), (1, SOUTH))


SWING = math.radians(80)                # of the star wheel
DROP = .070                             # so far comes the platen down
LEAD = DROP * 2 * pi / SWING


def pressed(u):
    """1 while the platen lies on the sheet."""
    return law(u, (0, 0), (.41, 0), (.465, 1), (.50, 1), (.55, 0), (1, 0))


INK = (UNDER - .72, SOUTH - .33)        # where the rollers wait, and how far they go


def ink_y(u):
    return law(u, (0, INK[0]), (.07, INK[1]), (.14, INK[0]), (1, INK[0]))


def feed_angle(u):
    """0: the frame lies on the type, half a turn: on the pile."""
    return law(u, (0, pi), (.15, pi), (.26, 0), (.275, 0), (.37, pi), (1, pi))


def lift_angle(u):
    """0: lies on the type, a quarter turn: upright. It waits leaning over."""
    lean = math.radians(58)
    return law(u, (0, lean), (.655, lean), (.69, 0), (.70, 0), (.755, pi / 2), (.772, pi / 2), (.82, lean), (1, lean))


TAKEN = .762                            # here the clip closes


# The way of the line in plan. A corner is a quarter of a round with radius R.
CX, WX, EX, Y1, YN = 4.12, -2.70, 1.90, 1.22, 5.02
Z1, Z2, Z3, TOP_ = 3.05, 4.32, 4.92, 5.52


def _corners(ys):
    """Points where the way turns, each with whether it goes round there."""
    a = R
    return [(CX + a, Y0), (CX + a, Y1), (WX - a, Y1), (WX - a, ys), (EX + a, ys), (EX + a, YN), (-CX - a, YN), (-CX - a, Y0)]


STEPS = .01


def _way(ys):
    """[(x, y, z, heading)] every centimetre of the plan, from the west wheel on; z before it is made round."""
    pts = _corners(ys)
    here, out, plan = V((-CX, Y0)), [], []
    heading = 0.0
    n = len(pts)
    marks_ = {}
    long = 0.0
    turns = (1,) * 8
    for i, c in enumerate(pts):
        c = V(c)
        d = V((round(math.cos(heading)), round(math.sin(heading))))
        run = (c - here).dot(d) - R
        plan.append((long, run, here.copy(), heading, 0))
        long += run
        here = here + d * run
        marks_[f"in{i}"] = long
        plan.append((long, R * pi / 2, here.copy(), heading, turns[i]))
        long += R * pi / 2
        side = V((-d.y, d.x)) * turns[i]
        here = here + d * R + side * R
        heading += turns[i] * pi / 2
        marks_[f"out{i}"] = long
    knots = [(0, LOW), (CX + 3.30, LOW), (marks_["out0"] - R * pi / 4, LOW + .545), (marks_["out1"], Z1), (marks_["in2"] - .3, Z2), (marks_["out2"] + .3, Z2), (marks_["in3"] - .3, Z3), (marks_["out3"] + .2, Z3), (marks_["in4"] - .3, TOP_),
             (marks_["out4"] + 3.4, TOP_), (marks_["in5"] - .35, LOW), (long, LOW)]

    def level(h):
        h = min(long, max(0, h))
        for (a, p), (b, q) in zip(knots, knots[1:]):
            if h <= b:
                return p + (q - p) * (h - a) / (b - a)
        return LOW
    count = round(long / STEPS)
    for k in range(count):
        h = long * k / count
        z = sum(level(h + .3 * (q / 6 - 1)) for q in range(13)) / 13
        for a, run, p, head, turn in reversed(plan):
            if h >= a - 1e-9:
                break
        t = h - a
        if turn == 0:
            q, w = p + V((math.cos(head), math.sin(head))) * t, head
        else:
            w = head + turn * t / R
            m = p + V((-math.sin(head), math.cos(head))) * turn * R
            q = m + V((math.sin(w), -math.cos(w))) * turn * R
        out.append((q.x, q.y, z, w))
    return out


def _measured(ys):
    line = _way(ys)
    run = [0.0]
    for a, b in zip(line, line[1:] + line[:1]):
        run.append(run[-1] + math.dist(a[:3], b[:3]))
    return line, run


@lru_cache(None)
def _track():
    """The way, set so that it takes a whole and even number of clips."""
    low, high = -3.75, -2.75
    goal = 50.0
    for _ in range(40):
        middle = (low + high) / 2
        if _measured(middle)[1][-1] > goal:
            low = middle
        else:
            high = middle
    return (*_measured(middle), middle)


CLIPS = 50


def Y2():
    return _track()[2]


def spot(s):
    """(place, heading, climb) of the chain after s metres."""
    line, run, _ = _track()
    s %= run[-1]
    k = min(len(line) - 1, int(s / run[-1] * len(line)))
    while run[k] > s:
        k -= 1
    while run[k + 1] < s:
        k += 1
    a, b = line[k], line[(k + 1) % len(line)]
    t = (s - run[k]) / (run[k + 1] - run[k])
    turn = (b[3] - a[3] + pi) % (2 * pi) - pi
    p = V(a[:3]).lerp(V(b[:3]), t)
    d = V(b[:3]) - V(a[:3])
    return p, a[3] + turn * t, math.atan2(d.z, d.xy.length)


def link_place(s):
    """A link lies along the way: x forwards, z up."""
    p, w, c = spot(s)
    return Matrix.Translation(p) @ Matrix.Rotation(w, 4, "Z") @ Matrix.Rotation(-c, 4, "Y")


S_WEST = CX - PRESS                     # where the presses hand over their sheets
S_EAST = S_WEST + 2 * PRESS


@lru_cache(None)
def S_DOWN():
    """Here, at x 0 in the north, the sheets are taken off."""
    line, run, _ = _track()
    k = min((k for k in range(len(line)) if abs(line[k][1] - YN) < .01), key=lambda k: abs(line[k][0]))
    return run[k]


def clip_run(k, T):
    """Metres that clip k has come round at turn T. Even clips fetch from the west press."""
    return S_WEST + k + T - 2 * TAKEN


def pitch_at(s):
    """How far clip and sheet must tip along the way, as a slope, so that the sheet's upper corners stay under the chain
    where the way climbs: as little as will do."""
    p = spot(s)[0]
    low, high = -9.0, 9.0
    for i in (-4, -3, -2, -1, 1, 2, 3, 4):
        q = spot(s + i * .09)[0]
        d = math.copysign(math.dist(q[:2], p[:2]), i)
        if abs(d) > SHEET[0] / 2 + .06 or not d:
            continue
        most = (q.z - p.z + .052) / d
        low, high = (low, min(high, most)) if d > 0 else (max(low, most), high)
    return (low + high) / 2 if low > high else min(high, max(low, 0.0))


def clip_place(s, lean=0.0):
    """A clip and its sheet hang straight down and swing a little; on a climb they tip with the way (pitch_at)."""
    p, w, _ = spot(s)
    return Matrix.Translation(p) @ Matrix.Rotation(w, 4, "Z") @ Matrix.Rotation(-math.atan(pitch_at(s)), 4, "Y") @ Matrix.Rotation(lean, 4, "X")


def lean(s):
    """Outwards in a corner, and a slow swaying on the way, still where the sheets are taken and given."""
    before, after = spot(s - .25)[1], spot(s + .25)[1]
    bend = (after - before + pi) % (2 * pi) - pi
    calm = min(1, abs(s % CLIPS - S_WEST) / 1.2, abs(s % CLIPS - S_EAST) / 1.2, abs(s % CLIPS - S_DOWN()) / 1.2)
    return soft(calm) * (.10 * bend + .035 * math.sin(2 * pi * s * 17 / CLIPS) + .02 * math.sin(2 * pi * s * 31 / CLIPS))


FIRST_DOWN = 0.0                        # set below: the turn at which a clip stands before the laying frame


def down_phase(T):
    """How far the laying frame is in its turn: 0 when a sheet stands before it."""
    return (T - FIRST_DOWN) % 1


def down_angle(v):
    """A quarter turn: upright; 0: lies on the finished pile in the north."""
    return law(v, (0, pi / 2), (.02, pi / 2), (.30, 0), (.36, 0), (.62, pi / 2), (1, pi / 2))


DOWN_AXLE = (YN, LIFT_AXLE[1])
DONE = YN + HALF                        # middle of the pile of printed sheets
BUNDLE = 6                              # sheets, and turns, until the pile is pushed on

# ------------------------------------------------------------------------------------------------ cams
# A rod with a fork rides on the cam's own shaft; its roller runs in a groove, so its other end goes as the groove tells.
STAR_Z, PIN = 3.45, .34                 # the star wheel over the press and the pin that the rod holds
ROD_Z = (3.385, 3.525)                  # the two great cams on the upright shaft, west and east


def star_angle(u):
    return -SWING * pressed(u)


def star_pin(side, u):
    """x, y of the star wheel's pin."""
    c = V((side * PRESS, UNDER))
    out = -c.normalized()
    side_ = V((-out.y, out.x)) * -side
    a = SWING * (pressed(u) - .5) * side
    d = side_ * math.cos(a) + V((-side_.y, side_.x)) * math.sin(a)
    return c + d * PIN


def star_turn(side, u):
    """Angle of the star wheel round z against its rest."""
    return SWING * pressed(u) * side


STAR_ROD = math.hypot(PRESS, UNDER) - PIN * math.sin(SWING / 2) - .165


INKPIVOT = ((INK[0] + INK[1]) / 2, .40)
INK_TOP = 1.30                          # height of the pin that pushes the carriage


def ink_lean(u):
    return math.atan2(ink_y(u) - INKPIVOT[0], INK_TOP - INKPIVOT[1])


def ink_pin(u):
    """Where the rod at the height of the lay shaft holds the lever: in a slot, so it stays level."""
    return V((INKPIVOT[0] + (LAY - INKPIVOT[1]) * math.tan(ink_lean(u)), LAY))


FEED_WHEEL = (FEED_AXLE[0], FEED_AXLE[1] - .37)     # wheel of 48 on a pinion of 12, over the rack of the feed rod
FEED_M, RACK_M = .74 / 72, .010
RACK = .060


def feed_way(u):
    """Metres the rack has gone north against the lying frame."""
    return -(feed_angle(u) / 2) * RACK


LEVER = .10                             # short lever on the axle of the lifting frame


def lift_pin(u):
    a = lift_angle(u) + pi + math.radians(20)
    return V((LIFT_AXLE[0] - LEVER * math.cos(a), LIFT_AXLE[1] + LEVER * math.sin(a)))


DOWN_SHAFT = (4.62, LAY)


def down_pin(v):
    a = down_angle(v) + pi + math.radians(20)
    return V((DOWN_AXLE[0] + LEVER * math.cos(a), DOWN_AXLE[1] + LEVER * math.sin(a)))


# The bed: a toothed sector swings, its pinion turns the drum, two leather girths draw the bed.
DRUM = (-1.62 + Y0 + .45, .50)
DRUM_R = .335
IDLER = (DRUM[0], DRUM[1] + .30)        # over the drum, two equal wheels between them; its pinion meets the sector
SECTOR = (IDLER[0] + .85, .18)
PINION = .055
SECTOR_R = math.dist(IDLER, SECTOR) - PINION
ARM = .68


def drum_turn(u):
    """Radians round x since the bed stood in the south."""
    return -(bed_y(u) - SOUTH) / DRUM_R


def sector_turn(u):
    """The sector swings the same way as the drum, slower."""
    return drum_turn(u) * PINION / SECTOR_R


ARM0 = math.atan2(LAY - SECTOR[1], -SECTOR[0]) + math.radians(5) - sector_turn(.7)


def sector_pin(u):
    a = ARM0 + sector_turn(u)
    return V((SECTOR[0] + ARM * math.cos(a), SECTOR[1] + ARM * math.sin(a)))


def groove(where, turn, steps=144):
    """The middle line of a groove as drawn on its cam. where(u): place of the roller from the axle, turn(u): how far the
    cam has turned."""
    out = []
    for i in range(steps):
        u = i / steps
        p, a = where(u), -turn(u)
        out.append((p[0] * math.cos(a) - p[1] * math.sin(a), p[0] * math.sin(a) + p[1] * math.cos(a)))
    return out


def on_rod(pin, axle, long):
    """Roller of a rod that starts at `pin` and points to the axle."""
    d = V(pin) - V(axle)
    return d.normalized() * (d.length - long)


FIRST_DOWN = S_DOWN() - S_WEST + 2 * TAKEN
