"""Pelvis, chest, neck, helm and winding key. The hips hang on one axle under a waist sleeve; above it the spine carries
the chest, and between the two the clockwork shows: two springs, two rods and wheels. In the pierced breast the heart
glows in its small cage. The helm is closed and pointed, with one pointed slit. The key in the back turns once while the
shaft of the world turns four times."""
from kit import *
from clockwork_guard.armour import *


def pelvis():
    z0 = HIP[2] - 1.02
    rod("iron_forged", (-HIP[0], 0, z0), (HIP[0], 0, z0), .022, sides=12)
    for s in (-1, 1):
        lathe("gold", [(0, 0), (.040, 0), (.042, .008), (.030, .016), (0, .017)], (s * .045, 0, z0), towards((s, 0, 0)), sides=20)
    lathe("iron_forged", [(0, -.05), (.055, -.045), (.075, 0), (.070, .045), (.040, .060), (.036, .095), (0, .095)], (0, 0, .0), sides=20)
    # the fauld: three lames that widen downwards, then two pointed tassets and a tail
    for i, (z, rx, ry) in enumerate(((.038, .130, .100), (.000, .146, .112), (-.038, .160, .122))):
        shell([(0, rx + .008, ry + .006, 0), (1, rx - .010, ry - .008, 0)], lambda a, z=z: z - .010 * abs(math.cos(math.radians(a))) ** 6,
              z + .042, flutes=0, rows=2, trim=.0034)
    for s in (-1, 1):
        mid = 36 * s
        shell([(0, .176, .146, 0), (.55, .174, .140, 0), (1, .162, .126, 0)], lambda a, mid=mid: -.190 + .085 * (abs(a - mid) / 26) ** 1.5, -.032,
              mid - 26, mid + 26, flutes=4, rows=6)
        diamond((.178 * math.sin(math.radians(mid)), -.146 * math.cos(math.radians(mid)), -.095), (math.sin(math.radians(mid)), -math.cos(math.radians(mid)), 0), .022)
    shell([(0, .172, .140, 0), (1, .160, .124, 0)], lambda a: -.150 + .070 * (abs(a - 180) / 42) ** 1.4, -.032, 138, 222, flutes=4, rows=4)
    wheel((0, -.098, -.052), (0, -1, 0), 24, .040)


def chest():
    base = WAIST
    # spine and the open middle
    for k in range(5):
        lathe("steel", [(0, 0), (.026, 0), (.036, .008), (.036, .018), (.026, .026), (0, .026)], (0, .030, .004 + k * .033), sides=16)
    rod("iron_forged", (0, .030, -.02), (0, .030, .36), .016, sides=12)
    for s in (-1, 1):
        spring((s * .082, -.030, .022), (s * .112, -.042, .165), .020, .0042, 7)
        piston((s * .060, .062, .012), (s * .120, .050, .200))
        rod("gold", (s * .082, -.030, .000), (s * .082, -.030, .020), .012, sides=12)
    wheel((0, -.045, .072), (0, -1, 0), 24, .052)
    wheel((.050, -.028, .133), (0, -1, 0), 12, .030, surface="steel")
    wheel((-.052, -.012, .112), (0, -1, 0), 12, .026, surface="steel")
    rod("steel", (0, -.050, .072), (0, .030, .072), .007, sides=10, edge=0)
    # the waist rim of the breast
    low = lambda a: .158 - .045 * max(0, math.cos(math.radians(a))) ** 8
    body = [(0, .128, .100, 0), (.40, .165, .130, -.004), (.72, .182, .132, -.002), (1, .130, .092, .004)]
    top = lambda a: .418 + .014 * max(0, math.cos(math.radians(a))) ** 4
    front = shell(body, low, top, -96, 96, flutes=10, rows=16, per=6, ridge=.004, thick=.006)
    # the pierced window: a pointed arch with the heart behind it
    wide, sill, spring_ = .108, .222, .292
    hole = [(-wide / 2, sill), (wide / 2, sill)] + pointed(wide, spring_, 10, .9)[::-1]
    tool = plate("steel", hole, .14, (0, -.130, 0), X90, edge=0)
    cut(front, tool)

    def on_breast(x, z):
        s = (z - low(0)) / (top(0) - low(0))
        rx, ry, cy = mix(body, s)
        return V((x, cy - math.sqrt(max(0, 1 - (x / (rx + .004)) ** 2)) * ry - .0065, z))
    edge = [(x, z) for x, z in hole]
    frame_ = []
    for (ax, az), (bx, bz) in zip(edge, edge[1:] + edge[:1]):
        frame_ += [on_breast(ax + (bx - ax) * i / 4, az + (bz - az) * i / 4) for i in range(4 if math.dist((ax, az), (bx, bz)) > .02 else 1)]
    sweep("gold", frame_, .0058, closed=True, round_=0)
    for x in (-.018, .018):     # two mullions bent like the window
        sweep("gold", [on_breast(x * f, z) for f, z in ((1, sill), (1, .262), (1, .292), (.65, .322), (0, .345))], .0026, round_=-1)
    # the heart
    with placed((0, -.072, .272)):
        lathe("heart", [(0, -.040), (.020, -.031), (.033, -.010), (.034, .006), (.027, .022), (.012, .034), (.005, .046), (0, .050)], sides=20)
        for k in range(6):
            a = math.pi / 3 * k
            sweep("bronze", [(r * math.cos(a), r * math.sin(a), z) for r, z in ((.012, -.052), (.040, -.028), (.045, .004), (.036, .030), (.010, .060))], .0028, round_=-1)
        for z, r in ((-.052, .022), (.060, .013)):
            lathe("gold", [(0, -.005), (r, -.004), (r, .004), (0, .005)], (0, 0, z), sides=16)
        for z in (-.012, .018):
            tube("bronze", (0, 0, z - .0025), (0, 0, z + .0025), .048, .043, sides=28, edge=0)
        wheel((0, .048, 0), (0, -1, 0), 24, .066, surface="bronze")
        mark("light_1", (0, -.02, 0))
    # sides: ribs that hold front and back apart
    for s in (-1, 1):
        for z, r in ((.200, .148), (.245, .164), (.290, .170)):
            sweep("iron_forged", [(s * r * math.sin(math.radians(a)), -r * .76 * math.cos(math.radians(a)), z + .008 * math.sin(math.radians(a * 2))) for a in range(84, 118, 8)], .0055, round_=-1)
        spring((s * .150, .006, .175), (s * .158, .004, .290), .012, .003, 8)
    # the backplate with its bush for the key
    shell(body, lambda a: .160 - .040 * max(0, -math.cos(math.radians(a))) ** 8, top, 108, 252, flutes=6, rows=12, thick=.006)
    zk = KEY[2] - base
    lathe("gold", [(0, 0), (.058, 0), (.060, .008), (.048, .016), (.026, .020), (.022, .034), (0, .034)], (0, .128, zk), towards((0, 1, 0)), sides=24, edge=.001)
    for k in range(12):
        a = math.pi / 6 * k
        rivet((.044 * math.cos(a), .146, zk + .044 * math.sin(a)), towards((0, 1, 0)), .0048, "bronze")
    # collar and shoulder axle
    shell([(0, .132, .094, .004), (.6, .095, .074, .006), (1, .068, .064, .006)], .412, .458, flutes=0, rows=4, thick=.006)
    z = SHOULDER[2] - base
    rod("iron_forged", (-.19, 0, z), (.19, 0, z), .018, sides=12)
    for s in (-1, 1):
        lathe("gold", [(0, 0), (.046, 0), (.048, .010), (.036, .022), (0, .022)], (s * .150, 0, z), towards((s, 0, 0)), sides=20)


def neck():
    lathe("iron_forged", [(0, -.012), (.040, -.006), (.034, .006), (.030, .060), (.042, .072), (0, .080)], sides=16)
    for k, (z, r) in enumerate(((.004, .056), (.022, .052), (.040, .050))):
        shell([(0, r, r * .95, 0), (1, r - .007, r * .95 - .007, 0)], z, z + .022, rows=2, trim=.0022)
    for s in (-1, 1):
        piston((s * .048, .028, -.012), (s * .040, .030, .074), .0065)


HELM = [(0, .092, .096, .0), (.12, .100, .106, -.002), (.40, .108, .116, .0), (.58, .099, .108, .002), (.74, .076, .082, .004),
        (.88, .043, .047, .006), (.96, .018, .020, .007), (1, .006, .006, .008)]


def helm_point(a, z, out=.006):
    rx, ry, cy = mix(HELM, (z + .012) / .272)
    t = math.radians(a)
    return V(((rx + out) * math.sin(t), cy - (ry + out) * math.cos(t), z))


def head():
    lathe("iron_forged", [(0, -.014), (.030, -.008), (.030, .040), (0, .05)], sides=12)
    dome = shell(HELM, -.012, .260, flutes=16, rows=24, per=6, ridge=.0032, trim=0, thick=.006)
    # one pointed slit
    half, zlow, ztip, zhigh = .016, .050, .096, .172
    line = [(0, zlow), (half * .7, zlow + .022), (half, ztip), (half * .7, ztip + .040), (0, zhigh)]
    hole = line + [(-x, z) for x, z in line[-2:0:-1]]
    tool = plate("steel", hole, .10, (0, -.11, 0), X90, edge=0)
    cut(dome, tool)
    sweep("gold", [helm_point(math.degrees(math.asin(max(-1, min(1, x / .11)))), z, .0045) for x, z in hole], .0046, closed=True, round_=-1)
    lathe("iron_forged", [(0, .02), (.070, .03), (.074, .10), (.070, .17), (0, .19)], sides=20)       # dark inside
    for z, r in ((-.010, .0058), (.028, .0032)):
        sweep("gold", [helm_point(a, z, .0045) for a in range(0, 360, 12)], r, closed=True, round_=-1)
    # the chin plate, drawn to a point
    shell([(0, .075, .100, -.008), (.45, .104, .116, -.004), (1, .103, .110, -.002)], lambda a: -.052 + .052 * min(1, abs(a) / 70) ** .8,
          lambda a: .036 - .010 * max(0, 1 - abs(a) / 60), -105, 105, flutes=6, rows=5, ridge=.0022, trim=.0036)
    brow = [helm_point(a, .176 - .030 * (abs(a) / 90), .0055) for a in range(-105, 106, 10)]
    sweep("gold", brow, .0048, round_=-1)
    # a low comb from the brow over the point, and a wheel where the visor turns
    for a in (0, 180):
        sweep("gold", [helm_point(a, z, .006) for z in (.178, .200, .222, .242, .258)], .0042, round_=-1)
    lathe("gold", [(.010, 0), (.008, .008), (.011, .016), (.004, .030), (.0012, .046), (0, .047)], (0, .008, .256), sides=12)
    for s in (-1, 1):
        wheel((s * .114, 0, .078), (s, 0, 0), 24, .034, .007, "gold")


def key():
    """About the arbor: it looks north (+y) out of the back."""
    rod("iron_forged", (0, -.060, 0), (0, .030, 0), .015, sides=12)
    lathe("gold", [(0, 0), (.022, 0), (.024, .008), (.017, .016), (.020, .024), (.030, .032), (.030, .046), (.018, .056), (.008, .064), (0, .066)],
          (0, .022, 0), towards((0, 1, 0)), sides=20, edge=.001)
    for s in (-1, 1):       # two wings like lancet windows, lying
        outline = [(.020, -.030), (.062, -.066), (.104, -.070), (.142, -.052), (.176, 0), (.142, .052), (.104, .070), (.062, .066), (.020, .030)]
        holes = [[(.050, -.012), (.060, -.040), (.100, -.046), (.124, -.030), (.146, -.006), (.100, -.006)],
                 [(.050, .012), (.100, .006), (.146, .006), (.124, .030), (.100, .046), (.060, .040)]]
        plate("gold", [(s * x, z) for x, z in outline][::s], .016, (0, .052, 0), X90, holes=[[(s * x, z) for x, z in h] for h in holes], edge=.003)
        lathe("gold", [(0, -.012), (.009, -.008), (.012, 0), (.009, .008), (0, .012)], (s * .180, .052, 0), Y90, sides=12)
    wheel((0, .002, 0), (0, 1, 0), 24, .040)


def make():
    with moving("pelvis", (0, 0, 1.02)):
        pelvis()
    with moving("chest", (0, 0, WAIST)):
        chest()
    with moving("neck", (0, 0, NECK)):
        neck()
    with moving("head", (0, 0, HEAD)):
        head()
    with moving("key", KEY, spin="y", ratio=.25):
        key()
