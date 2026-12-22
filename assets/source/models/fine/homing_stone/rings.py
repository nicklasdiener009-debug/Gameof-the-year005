"""Three rings of gold round the stone, hung one in the other: the inner one swings on two pins in the halves, the next on
pins in the inner one at right angles to them, the outer one again. The outer carries 96 fine teeth, the others stars.
In the gap the needle of lodestone, 60 cm long, on a stem from a small gimbal whose outer pins sit in the halves.

States: ready, the rings stand askew and the needle swings a little; used, the rings turn into one level plane in two
seconds and the needle stands still."""
from kit import *
from hearth.frame import loft
from homing_stone.plan import CENTRE, GAP, HANG, RADII, AXES, lean, width
from homing_stone.stone import star

HALF_WIDE, HALF_HIGH = .017, .013


def band(r):
    w, h = HALF_WIDE, HALF_HIGH
    lathe("gold", [(r - w, -h * .55), (r - w * .55, -h), (r + w * .55, -h), (r + w, -h * .55), (r + w, h * .55), (r + w * .55, h),
                   (r - w * .55, h), (r - w, h * .55), (r - w, -h * .55)], sides=96, edge=.0015)


def ring(i):
    """Ring i level, about its middle, with its own pins inwards."""
    r = RADII[i]
    band(r)
    inner = width(CENTRE) - .004 if i == 0 else RADII[i - 1] + HALF_WIDE * .6
    for s in (-1, 1):
        way = V((s, 0, 0)) if AXES[i] == "x" else V((0, s, 0))
        rod("steel", way * (inner - .010), way * (r - HALF_WIDE * .8), .0085, sides=14, edge=.001)
        lathe("gold", [(0, 0), (.021, 0), (.022, .006), (.013, .012), (.011, .020), (0, .020)], way * (r - HALF_WIDE - .016), towards(way), sides=16)
        lathe("gold", [(0, 0), (.015, 0), (.017, .005), (.012, .014), (.005, .020), (0, .021)], way * (r + HALF_WIDE - .003), towards(way), sides=16)
    if i == 2:
        outer = r + HALF_WIDE - .002
        line = [(q * math.cos(a), q * math.sin(a)) for k in range(96) for f, q in ((-.34, outer), (-.14, outer + .011), (.14, outer + .011), (.34, outer))
                for a in (2 * pi * (k + f) / 96,)]
        plate("gold", line, .008, holes=[circle(outer - .006, 96)], edge=0)
    count = (12, 24, 12)[i]
    for k in range(count):
        a = 2 * pi * (k + .5) / count
        place = (r * math.cos(a), r * math.sin(a), HALF_HIGH)
        if i == 1:
            lathe("steel", [(.006, -.001), (.0052, .003), (.003, .005), (0, .0055)], place, sides=10)
        else:
            star("steel", (place[0], place[1], HALF_HIGH + .001), turned(0, 0, a), .015, .3, 4, .003)


def needle():
    """About the pivot of the gimbal; the needle itself lies HANG - CENTRE below and points north (+y)."""
    low = CENTRE - HANG
    for s, surface in ((1, "iron_cast"), (-1, "iron_cast")):
        rings = []
        for y, w, h in ((0, .018, .024), (.055, .022, .022), (.150, .015, .016), (.210, .011, .012), (.345, .0008, .001)):
            rings.append([V((0, s * y, low + h)), V((w, s * y, low)), V((0, s * y, low - h)), V((-w, s * y, low))])
        loft(surface, rings, edge=.0012)
        sweep("gold", [V((0, s * y, low + h + .0008)) for y, h in ((.030, .023), (.055, .022), (.150, .016), (.210, .012))], .0028, round_=-1)
    # the north end wears gold and a small star, the south end a crescent
    loft("gold", [[V((0, y, low + h)), V((w, y, low)), V((0, y, low - h)), V((-w, y, low))] for y, w, h in ((.225, .0114, .0126), (.290, .0068, .0076), (.352, .0006, .0008))], edge=.0008)
    loft("gold", [[V((0, -y, low + h)), V((w, -y, low)), V((0, -y, low - h)), V((-w, -y, low))] for y, w, h in ((.235, .0108, .0118), (.290, .0068, .0076), (.352, .0006, .0008))], edge=.0008)
    star("gold", (0, .238, low + .0150), turned(0, 0, 0), .026, .30, 4, .004)
    moon = [(.036 * math.cos(a), .036 * math.sin(a)) for a in (pi * (.15 + 1.7 * k / 16) for k in range(17))]
    moon += [(.025 * math.cos(a), .013 + .025 * math.sin(a)) for a in (pi * (1.80 - 1.6 * k / 12) for k in range(13))]
    plate("gold", moon, .004, (0, -.262, low + .0090), edge=0)
    lathe("gold", [(0, -.026), (.012, -.022), (.022, -.008), (.022, .010), (.014, .022), (.008, .030), (0, .030)], (0, 0, low), sides=16, edge=0)
    rod("steel", (0, 0, low + .028), (0, 0, .010), .0045, sides=10, edge=0)
    lathe("gold", [(0, .008), (.014, .008), (.016, .013), (.008, .019), (0, .020)], sides=16)


def gimbal():
    """The part of the gimbal that stands still: the outer ring and its pins into the halves."""
    with placed((0, 0, HANG)):
        tube("gold", (0, 0, -.006), (0, 0, .006), .042, .034, sides=36, edge=.001)
        tube("gold", (0, 0, -.006), (0, 0, .006), .026, .018, sides=32, edge=.001)
        for s in (-1, 1):
            rod("steel", (s * .040, 0, 0), (s * (GAP + .004), 0, 0), .0055, sides=12, edge=.0008)
            lathe("gold", [(0, 0), (.020, 0), (.018, .005), (.009, .009), (0, .009)], (s * GAP, 0, 0), towards((-s, 0, 0)), sides=16)
            rod("steel", (0, s * .024, 0), (0, s * .036, 0), .0035, sides=8, edge=0)


def make():
    gimbal()
    for i in range(3):
        with moving(f"ring_ready_{i + 1}", (0, 0, CENTRE), lean(i, 1), state="ready"):
            ring(i)
        with moving(f"ring_used_{i + 1}", (0, 0, CENTRE), state="used", runs="state", once=True, level=i):
            ring(i)
    with moving("needle_ready", (0, 0, HANG), state="ready"):
        needle()
    with moving("needle_used", (0, 0, HANG), state="used"):
        needle()
