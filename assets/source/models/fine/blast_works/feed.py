"""How the goods get in: three belts from the south. The middle one runs straight under the front arch into the fire.
The outer two tip into chains of hanging buckets that climb to iron chutes high in the furnace's shoulder. The buckets
hang from their pins and stay level all the way round."""
from blast_works.common import *
from kit import *

spare(globals())

A_ = V((9.9, -7.75, 1.45))
B_ = V((4.15, -4.3, 8.6))
WHEEL_R = .38
COUNT = 20
HALF = .34                      # from the middle of a hoist to each chain


def path(s, far):
    """The loop of a chain's pins, `far` along it: up on the upper side, back on the lower."""
    a, b = V((s * A_.x, A_.y, A_.z)), V((s * B_.x, B_.y, B_.z))
    d = b - a
    long = d.length
    d.normalize()
    n = V((0, 0, 1)) - d * d.z
    n.normalize()
    around = pi * WHEEL_R
    far %= 2 * long + 2 * around
    if far < long:
        return a + d * far + n * WHEEL_R
    far -= long
    if far < around:
        q = far / WHEEL_R
        return b + (n * math.cos(q) + d * math.sin(q)) * WHEEL_R
    far -= around
    if far < long:
        return b - d * far - n * WHEEL_R
    q = (far - long) / WHEEL_R
    return a + (-n * math.cos(q) - d * math.sin(q)) * WHEEL_R


def length(s):
    return 2 * (B_ - A_).length + 2 * pi * WHEEL_R


def full(far):
    return far % length(1) < (B_ - A_).length


def hoist(s):
    name = "w" if s < 0 else "e"
    a, b = V((s * A_.x, A_.y, A_.z)), V((s * B_.x, B_.y, B_.z))
    d = (b - a).normalized()
    across = V((-d.y, d.x, 0)).normalized()
    heading = math.atan2(across.y, across.x)
    loop = [path(s, length(s) * i / 120) for i in range(120)]
    for t in (-HALF, HALF):
        sweep("iron_forged", [p + across * t for p in loop], .025, closed=True, round_=1)
        beam("iron_cast", a + across * t * 1.5, b + across * t * 1.5, .07, .22)
    for f in (.33, .68):              # two slim legs with a pointed brace
        p = a.lerp(b, f)
        for t in (-1, 1):
            foot = V((p.x, p.y, 0)) + across * t * .95
            rod("iron_cast", foot, p + across * t * .52, .08, sides=10)
            stack("stone_cut", [(0, 0), (0, .2), (.04, .28)], .4, .4, foot)
            low = V((p.x, p.y, max(.3, p.z - 3.2))) + across * t * (.52 + .43 * min(1, 3.2 / p.z))
            mid = V((p.x, p.y, p.z - .8)) + across * t * .45
            sweep("iron_forged", [low.lerp(mid, u).lerp(mid.lerp(p - V((0, 0, .5)) + across * t * .52, u), u) for u in (i / 8 for i in range(9))], .035, round_=1)
    for k, p in enumerate((a, b)):
        with moving(f"sprocket_{name}_{k + 1}", p, turn=turned(0, 0, heading), spin="x", ratio=-round(length(s) / (2 * pi * WHEEL_R) * 6) / 6 / 48):   # whole sixths of a turn: the loop is seamless
            for t in (-HALF, HALF):
                rod("steel", (t, 0, 0), (t * 1.75, 0, 0), .06, sides=12)
                gear("bronze", 24, .029, .045, (t, 0, 0), Y90, spokes=6, bore=.06)
    step = length(s) / COUNT
    for k in range(COUNT):
        p = path(s, k * step)
        with moving(f"bucket_{name}_{k + 1}", p, turn=turned(0, 0, heading), bucket=s, number=k):
            rod("steel", (-HALF - .04, 0, 0), (HALF + .04, 0, 0), .025, sides=8)
            for t in (-.27, .27):
                plate("iron_forged", [(-.035, .04), (.035, .04), (.2, -.26), (-.2, -.26)], .025, (t, 0, 0), SIDE)
            body = [(-.19, -.24), (.19, -.24), (.24, -.3), (.15, -.52), (-.15, -.52), (-.24, -.3)]
            for t in (-.255, .255):
                plate("iron_cast", body, .02, (t, 0, 0), SIDE)
            for u, v in zip(body[1:], body[2:] + body[:1]):
                beam("iron_cast", (0, u[0], u[1]), (0, v[0], v[1]), .49, .022, edge=0)
            beam("bronze", (-.27, .245, -.3), (.27, .245, -.3), .03, .03)
        with moving(f"load_{name}_{k + 1}", p, turn=turned(0, 0, heading), load=s, number=k):
            rnd = dice()
            for i in range(5):
                box("iron_cast" if i % 3 else "stone_cut", (.14, .12, .1), (rnd.uniform(-.14, .14), rnd.uniform(-.09, .09), -.3 + rnd.random() * .05), turned(rnd.random(), rnd.random(), rnd.random()), edge=.03)
    # the chute from the head of the hoist into the furnace, with a gilded pointed mouth
    head = b - V((0, 0, 1.15))
    into = V((s * 2.7, -2.85, 7.0))
    for t in (-.34, .34):
        beam("iron_forged", head + across * t, into + across * t, .05, .3)
    beam("iron_cast", head - V((0, 0, .13)), into - V((0, 0, .13)), .7, .05)
    mark(f"way_in_{1 if s < 0 else 3}_1", (s * 10.0, -13.0, 1.0))
    mark(f"way_in_{1 if s < 0 else 3}_2", (a.x, a.y, a.z), wait=1)
    mark(f"way_in_{1 if s < 0 else 3}_3", (b.x, b.y, b.z), at=0)


def make():
    for s, k in ((-1, 1), (1, 3)):
        belt_in(f"belt_in_{k}", s * 10.0, -13.0, 4.45)
        hoist(s)
    belt_in("belt_in_2", 0, -13.0, 8.35)
    for y in (-10.6, -8.4, -6.4):
        with placed((0, y, 0)):
            belt_trestle.make()
    mark("way_in_2_1", (0, -13.0, 1.0))
    mark("way_in_2_2", (0, -4.6, 1.0), hot=.6)
    for s, k in ((-1, 1), (1, 2)):
        mark(f"way_out_{k}_1", (s * 3.4, 8.95, 1.0), hot=.5)
        mark(f"way_out_{k}_2", (s * 7.5, 8.95, 1.0))
        mark(f"way_out_{k}_3", (s * 7.5, 13.0, 1.0))
    light()
