"""Thighs, shins and feet. Every leg is a rod from ball to pin with a spring and a push rod behind, and fluted plates
before it; at the knee a wheel of 24 teeth shows on the outer side, the feet end in pointed lames."""
from kit import *
from clockwork_guard.armour import *


def thigh(side, long):
    ball((0, 0, 0), .040)
    lean = V((side * (KNEE[0] - HIP[0]), 0, -long))
    rod("steel", (0, 0, -.02), lean * .93, .017, sides=12)
    spring(lean * .12 + V((0, .030, 0)), lean * .52 + V((0, .030, 0)), .018, .004, 9)
    piston(lean * .40 + V((0, .042, 0)), lean * .90 + V((0, .036, 0)))
    for s in (-1, 1):       # the fork that holds the knee pin
        plate("iron_forged", [(-.016, 0), (.016, 0), (.020, .060), (.008, .100), (-.008, .100), (-.020, .060)], .008, lean + V((s * .030, 0, 0)), turned(0, 0, math.pi / 2) @ X90, edge=.0015)
    with placed((side * (KNEE[0] - HIP[0]) * .55, 0, 0)):
        shell([(0, .056, .060, -.004), (.55, .074, .076, -.004), (1, .076, .074, 0)], lambda a: -long + .085 - .024 * math.cos(math.radians(a)) ** 8,
              lambda a: -.075 + .022 * math.cos(math.radians(a * .9)) ** 2, -125, 125, flutes=10, rows=10)
        shell([(0, .058, .056, .004), (1, .070, .066, .002)], -long + .130, -.150, 150, 210, flutes=2, rows=4, trim=.003)
    diamond((side * .012, -.081, -.135), (0, -1, 0), .022)


def shin(side, long):
    end = V((side * (ANKLE[0] - KNEE[0]), 0, -long))
    rod("iron_forged", (-.040, 0, 0), (.040, 0, 0), .012, sides=12)
    lathe("steel", [(0, -.022), (.024, -.022), (.026, -.012), (.026, .012), (.024, .022), (0, .022)], turn=Y90, sides=20, edge=.001)
    wheel((side * .050, 0, 0), (side, 0, 0), 24, .040, .009, "gold")
    lathe("gold", [(0, 0), (.020, 0), (.016, .008), (0, .009)], (-side * .038, 0, 0), towards((-side, 0, 0)), sides=16)
    # the knee cop: a pointed boss
    shell([(0, .036, .058, 0), (.5, .050, .066, -.002), (1, .030, .056, 0)], lambda a: -.050 - .030 * max(0, 1 - abs(a) / 55),
          lambda a: .046 + .034 * max(0, 1 - abs(a) / 55), -82, 82, flutes=4, rows=6)
    rod("steel", (0, 0, -.02), end * .96, .014, sides=12)
    spring(end * .30 + V((0, .036, 0)), end * .62 + V((0, .034, 0)), .016, .0036, 9)
    piston(V((0, .040, -.050)), end * .34 + V((0, .040, 0)), .008)
    piston(end * .58 + V((0, .034, 0)), end * .92 + V((0, .028, 0)), .0075)
    with placed((side * (ANKLE[0] - KNEE[0]) * .6, 0, 0)):
        shell([(0, .036, .042, 0), (.18, .034, .040, -.002), (.66, .058, .064, -.002), (1, .051, .055, 0)], lambda a: -long + .040 + .018 * math.cos(math.radians(a)) ** 2,
              lambda a: -.070 + .014 * max(0, 1 - abs(a) / 40), -130, 130, flutes=8, rows=12)
    sweep("gold", [(side * .004, -y, z) for y, z in ((.068, -.085), (.073, -.160), (.066, -.240), (.050, -.340), (.047, -long + .066))], .0045, round_=-1)
    lathe("iron_forged", [(0, -.012), (.020, -.008), (.020, .008), (0, .012)], end, sides=14)


def foot():
    ball((0, 0, 0), .030)
    low = -ANKLE[2]
    sole = [(-.052, .050), (-.040, .072), (.040, .072), (.052, .050), (.058, -.050), (.046, -.125), (.022, -.175), (0, -.205), (-.022, -.175), (-.046, -.125), (-.058, -.050)]
    plate("iron_forged", sole, .020, (0, 0, low + .010), edge=.004)
    lathe("iron_forged", [(0, low + .02), (.030, low + .03), (.022, -.045), (.026, -.022), (0, -.02)], sides=14)

    def lame(y0, y1, w0, w1, h0, h1, point=0):
        """An arched lame from y0 (back) to y1: half widths and heights over the sole."""
        n = 12
        rings = []
        for d in (0, .005):
            for y, w, h, tip_ in ((y0, w0, h0, 0), (y1, w1, h1, point)):
                rings.append([V(((w - d) * math.cos(math.pi * i / n), y - tip_ * math.sin(math.pi * i / n) ** 4, low + .018 + (h - d) * math.sin(math.pi * i / n))) for i in range(n + 1)])
        k = n + 1
        points = [p for r in rings for p in r]
        faces = []
        for i in range(n):
            faces += [(i, i + 1, k + i + 1, k + i), (2 * k + i, 3 * k + i, 3 * k + i + 1, 2 * k + i + 1), (i, 2 * k + i, 2 * k + i + 1, i + 1), (k + i, k + i + 1, 3 * k + i + 1, 3 * k + i)]
        faces += [(0, k, 3 * k, 2 * k), (n, 2 * k + n, 3 * k + n, k + n)]
        finish(raw(points, faces), "steel", None, .001, rounds=1)
        sweep("gold", rings[1], .0032, round_=-1)
    lame(.070, .008, .050, .055, .060, .070)
    lame(.030, -.038, .058, .060, .076, .064)
    lame(-.022, -.084, .060, .057, .058, .048)
    lame(-.072, -.128, .055, .046, .044, .034, .012)
    lame(-.118, -.196, .046, .006, .031, .010)
    for s in (-1, 1):
        wheel((s * .046, .006, -.004), (s, 0, 0), 12, .020, .006, "gold")


def make():
    for side, end in ((1, "l"), (-1, "r")):
        with moving(f"thigh_{end}", (side * HIP[0], 0, HIP[2])):
            thigh(side, HIP[2] - KNEE[2])
        with moving(f"shin_{end}", (side * KNEE[0], 0, KNEE[2])):
            shin(side, KNEE[2] - ANKLE[2])
        with moving(f"foot_{end}", (side * ANKLE[0], 0, ANKLE[2])):
            foot()
