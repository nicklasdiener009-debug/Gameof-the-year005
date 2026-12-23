"""The four pumped hearts of the raid gate, each in its cage on a pedestal at a foot of the arch.

The heart and its cage are those of the hearth (hearth/frame.py): the same core, wheels and balance. What makes it a
pumped heart is the ring of six small pumps below. The arbor of the heart ends in a crank under the cage, which leads the
pin of a round plate; the plate sits on a ball, so it does not turn but nods round in a circle. Each of the six pistons
hangs on its rim by a ball and so pumps a sixth of a turn after its neighbour. The pumps press into one ring of copper,
from which the pipe goes up to a ram of drive.py."""
import kit
from kit import *
from hearth import frame
from hearth.dial import forged
from raid_gate.arch import PEDESTAL, PEDESTAL_TOP
from raid_gate.iris import stud
from raid_gate.common import lighten


GROUND = False
HEIGHT = 1.700                          # of the middle of a heart
ROUND = .172                            # radius of the ring of pumps
NOD = math.radians(4.4)
PLATE = PEDESTAL_TOP + .345             # height of the ball
SOOT = [((s * PEDESTAL[0], f * PEDESTAL[1], PEDESTAL_TOP + .08), .30, .5) for s in (-1, 1) for f in (-1, 1)]
CAGE = 32                               # parts of the cage in frame.key_cage; what follows there are arms to the hearth's post


def heart(i, x, y):
    """The hearth's own, at another place and under another name, without the arms that hang it to a post."""
    frame.KEY = (x, y, HEIGHT)
    before, points = len(parts), len(marks)
    frame.key_cage()
    for thing, _ in parts[before + CAGE:]:
        bpy.data.objects.remove(thing)
    del parts[before + CAGE:]
    del marks[points:]
    plain = frame.moving
    frame.moving = lambda name, *a, **more: plain(name.replace("heart", f"heart_{i}"), *a, **more)
    try:
        frame.key_clock()
    finally:
        frame.moving = plain


def pumps(i, x, y):
    top = PEDESTAL_TOP
    with placed((x, y, top)):
        lathe("bronze", [(0, 0), (.330, 0), (.336, .006), (.336, .016), (.322, .024), (.300, .028), (.292, .036), (.262, .040), (.250, .034), (0, .034)], sides=48)
        for a in range(12):
            q = a * pi / 6 + pi / 12
            stud((.312 * math.cos(q), .312 * math.sin(q), .025), None, .010, "iron_forged")
        ring = [((ROUND + .063) * math.cos(a), (ROUND + .063) * math.sin(a), .062) for a in [2 * pi * k / 40 for k in range(40)]]
        sweep("copper", ring, .0165, closed=True, round_=1)
        # stem with the ball, its foot carved like a small capital turned over
        lathe("iron_forged", [(0, .034), (.070, .034), (.072, .046), (.052, .060), (.030, .082), (.021, .110), (.019, .220), (.024, .232), (.024, .244), (.017, .250), (.017, .300), (0, .300)], sides=20)
        lathe("steel", [(0, .345 - .024)] + [(.024 * math.cos(t), .345 + .024 * math.sin(t)) for t in [-1.2 + 2.5 * k / 8 for k in range(9)]], sides=16)
        for k in range(6):
            a = k * pi / 3 + pi / 6
            u = V((math.cos(a), math.sin(a), 0))
            with placed(u * ROUND):
                lathe("bronze", [(0, .034), (.036, .034), (.036, .044), (.029, .050), (.026, .056), (.026, .108), (.029, .112), (.029, .120), (.026, .124), (.026, .178), (.033, .184), (.033, .198), (.028, .203), (.013, .205), (.013, .212), (.0085, .212)], sides=18)
            sweep("copper", [u * (ROUND + .020) + V((0, 0, .074)), u * (ROUND + .042) + V((0, 0, .073)), u * (ROUND + .063) + V((0, 0, .064))], .0095, round_=0)
    # three bows from the bronze foot to the dish of the cage, outside the pumps
    for k in range(3):
        a = k * 2 * pi / 3 + (pi / 2 if y > 0 else -pi / 2) + pi / 3
        u = V((math.cos(a), math.sin(a), 0))
        line = [(.286, .036), (.292, .060), (.300, .120), (.292, .220), (.262, .330), (.215, .425), (.172, .495), (.152, .545)]
        smooth_ = []
        for q in range(len(line) - 1):
            p0, p1, p2, p3 = (V(line[max(0, min(len(line) - 1, q + d))]) for d in (-1, 0, 1, 2))
            smooth_ += [((p1 * 2) + (p2 - p0) * t + (p0 * 2 - p1 * 5 + p2 * 4 - p3) * t * t + (p1 * 3 - p0 - p2 * 3 + p3) * t ** 3) / 2 for t in (0, .25, .5, .75)]
        smooth_.append(V(line[-1]))
        with placed((x, y, top)):
            forged("iron_forged", [u * p.x + V((0, 0, p.y)) for p in smooth_], .024, .009, across=V((-u.y, u.x, 0)), ends=("flare", "cut"), step=.03)
            curl_ = [(.300 + .030 - .030 * math.cos(t) * (1 - t / 9), .150 + .030 * math.sin(t) * (1 - t / 9)) for t in [i_ * .5 for i_ in range(11)]]
            sweep("iron_forged", [u * p + V((0, 0, q)) for p, q in curl_], .0055, round_=0)
            stud(u * .296 + V((0, 0, .052)) , towards(u), .009)
    with moving(f"heart_{i}_plate", (x, y, PLATE), wobble=round(math.degrees(NOD), 3), turns=1):
        # drawn level; it leans towards the south at the start, see moves.py
        with placed(turn=Matrix.Rotation(NOD, 4, (1, 0, 0))):
            r = ROUND
            lathe("brass", [(r - .013, -.004), (r + .013, -.004), (r + .015, -.002), (r + .015, .003), (r + .012, .006), (r + .006, .0045), (r - .006, .0045), (r - .012, .006), (r - .015, .003), (r - .015, -.002), (r - .013, -.004)], sides=48)
            for k in range(3):
                a = k * 2 * pi / 3
                sweep("brass", [(.026 * math.cos(a), .026 * math.sin(a), 0), ((r - .012) * math.cos(a), (r - .012) * math.sin(a), 0)], rect(.012, .007), edge=.001, rounds=1)
            tube("bronze", (0, 0, -.012), (0, 0, .012), .036, .0235, 24, .002)
            for k in range(6):
                a = k * pi / 3 + pi / 6
                lathe("steel", [(0, -.012), (.006, -.0105), (.011, -.004), (.011, .004), (.006, .0105), (0, .012)], (r * math.cos(a), r * math.sin(a), .002), sides=12)
            rod("steel", (0, 0, .012), (0, 0, .060), .0065, 10, 0)     # its pin, led round by the crank
    with moving(f"heart_{i}_crank", (x, y, PLATE), spin="z", ratio=1):
        lean = V((0, -math.sin(NOD), math.cos(NOD)))
        p = lean * .052
        tube("bronze", p - lean * .007, p + lean * .007, .014, .0065, 16, .001)
        plate("iron_forged", [(-.020, -.030), (.020, -.030), (.012, .022), (-.012, .022)], .007, (0, .004, .0665), edge=.0015, rounds=1)
        rod("iron_forged", (0, 0, .066), (0, 0, .102), .008, 12, 0)
    for k in range(6):
        a = k * pi / 3 + pi / 6
        off = ROUND * math.tan(NOD) * math.sin(a)
        with moving(f"heart_{i}_piston_{k + 1}", (x + ROUND * math.cos(a), y + ROUND * math.sin(a), PLATE + off), slide="z", amount=round(ROUND * math.tan(NOD), 5), ratio=-1, phase=round(a / 2 / pi, 6)):
            rod("steel", (0, 0, -.165), (0, 0, -.008), .0080, 10, 0)
            lathe("iron_forged", [(.008, -.034), (.0125, -.030), (.0125, -.018), (.008, -.012)], sides=12)


def make():
    x, y = PEDESTAL
    for i, (s, f) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1)), 1):
        heart(i, s * x, f * y)
        pumps(i, s * x, f * y)
    mark("light_1", (-x, -y, HEIGHT))
    mark("light_2", (x, -y, HEIGHT))
    mark("slot_key_part", (-x, -y, HEIGHT))
    lighten()
