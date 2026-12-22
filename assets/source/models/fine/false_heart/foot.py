"""The foot of the False Key Part: a low eight-sided casting of bronze with a blue enamel band, four pierced webs under
pointed arches, a ring of 48 gilded teeth round its neck, and on two forged posts a split clamp that holds the cage by
the waist under its dish. A screw with a tommy bar draws the front jaw shut; the hinge is on the west."""
from kit import *
from false_heart.heart import HEIGHT, STATES

WAIST = HEIGHT - .272                   # the narrow of the cage's lower point
EIGHTH = turned(0, 0, pi / 8)


def base():
    lathe("bronze", [(0, 0), (.380, 0), (.386, .006), (.386, .022), (.374, .030), (.352, .033), (.344, .040), (.340, .052), (.326, .056), (0, .056)],
          turn=EIGHTH, sides=8, edge=.003)
    lathe("enamel_blue", [(.318, .055), (.314, .066), (.150, .086), (.146, .084)], turn=EIGHTH, sides=8, edge=0)
    for r, z in ((.318, .065), (.150, .087)):   # gilded fillets that close the enamel
        ring = [(r * math.cos(pi / 4 * k + pi / 8), r * math.sin(pi / 4 * k + pi / 8), z) for k in range(8)]
        sweep("gold", ring, .005, closed=True, round_=0)
    for k in range(8):                          # a ray on every ridge and a small star between
        a = pi / 4 * k + pi / 8
        sweep("gold", [(r * math.cos(a), r * math.sin(a), z) for r, z in ((.314, .067), (.150, .087))], .0028, round_=-1)
        b, r, z = a + pi / 8, .220, .0735
        star = [(q * math.cos(pi / 4 * j), q * math.sin(pi / 4 * j)) for j in range(8) for q in (.022 if j % 2 == 0 else .006,)]
        tilt = math.atan2(.020, .164)
        plate("gold", star, .003, (r * math.cos(b), r * math.sin(b), z + .0015), turned(0, 0, b) @ turned(0, tilt, 0), edge=0)
    # the neck: a turned stem with a socket for the point of the cage
    lathe("bronze", [(.150, .082), (.142, .098), (.112, .104), (.084, .114), (.066, .128), (.058, .148), (.058, .162), (.072, .172),
                     (.076, .182), (.070, .194), (.046, .198), (.040, .192), (.030, .186), (0, .186)], sides=48, edge=.001)
    with placed((0, 0, .108)):
        teeth = [(q * math.cos(a), q * math.sin(a)) for i in range(48) for f, q in ((-.3, .112), (0, .124), (.3, .112))
                 for a in (2 * pi * (i + f) / 48,)]
        plate("gold", teeth, .007, holes=[circle(.090, 48)], edge=.0006)
    for k in range(4):                          # webs under pointed arches, from the neck to the corners
        a = pi / 2 * k + pi / 8 * 3
        line = [(.075, .060), (.340, .052), (.344, .066), (.300, .072), (.220, .088), (.150, .108), (.100, .134), (.078, .168), (.062, .168)]
        hole = arch_hole(.160, .068, .040)
        with placed(turn=turned(0, 0, a) @ X90):
            plate("bronze", line, .014, holes=[hole], edge=.002)
        rivet((.318 * math.cos(a), .318 * math.sin(a), .072), None, .008, "brass")


def arch_hole(x, low, wide):
    return [(x - wide / 2, low), (x + wide / 2, low), (x + wide / 2, low + .010), (x, low + .030), (x - wide / 2, low + .010)]


def jaw(side):
    """One half of the clamp ring, side -1 the front one."""
    a0 = 0 if side > 0 else pi
    ring = [(.034 * math.cos(a0 + pi * i / 12), .034 * math.sin(a0 + pi * i / 12)) for i in range(13)]
    inner = [(.0225 * math.cos(a0 + pi * i / 12), .0225 * math.sin(a0 + pi * i / 12)) for i in range(12, -1, -1)]
    y = .0008 * side
    ears_r = [(.058, y), (.058, .012 * side), (.038, .014 * side)]
    ears_l = [(-.038, .014 * side), (-.058, .012 * side), (-.058, y)]
    first, last = (ears_r, ears_l) if side > 0 else (ears_l, ears_r)
    shape = first + ring[2:11] + last + [(x, y or q) for x, q in ((inner[0][0], y),)] + inner[1:-1] + [(inner[-1][0], y)]
    plate("iron_forged", shape, .010, (0, 0, WAIST), edge=.0018)


def posts():
    jaw(1)
    for s in (-1, 1):       # two posts that grow out of the neck and carry the ears
        line = [(.070, .165), (.100, .185), (.108, .215), (.094, .245), (.072, .262), (.056, WAIST - .008)]
        sweep("iron_forged", [(s * x, .006, z) for x, z in line], rect(.010, .012), edge=.0015)
        sweep("iron_forged", [(s * (.108 + .016 * math.sin(t) * (1 - t / 9)), .006, .215 + .016 * (1 - math.cos(t)) * (1 - t / 9) - .004) for t in [i * .45 for i in range(11)]],
              .0035, round_=0)
        bolt((s * .066, -.001, .176), towards((0, -1, 0)), .010)


def screw():
    x = .050
    rod("steel", (x, -.040, WAIST), (x, .018, WAIST), .0038, sides=10, edge=0)
    lathe("brass", [(0, 0), (.009, 0), (.009, .008), (.006, .011), (0, .011)], (x, -.012, WAIST), towards((0, -1, 0)), sides=6, edge=.0006)
    lathe("iron_forged", [(0, 0), (.006, 0), (.0075, .006), (.006, .012), (0, .012)], (x, -.040, WAIST), towards((0, -1, 0)), sides=12)
    rod("steel", (x, -.046, WAIST - .026), (x, -.046, WAIST + .026), .0028, sides=8, edge=0)
    for z in (-.028, .028):
        lathe("brass", [(0, -.0045), (.0045, 0), (0, .0045)], (x, -.046, WAIST + z), sides=10)


def make():
    base()
    posts()
    rod("steel", (-.050, 0, WAIST - .013), (-.050, 0, WAIST + .013), .0045, sides=10, edge=.0006)      # hinge pin
    with moving("jaw_ready", (-.050, 0, 0), state="ready", states=STATES):
        with placed((.050, 0, 0)):
            jaw(-1)
            screw()
    with moving("jaw_used", (-.050, 0, 0), turned(0, 0, -math.radians(78)), state="used"):
        with placed((.050, 0, 0)):
            jaw(-1)
