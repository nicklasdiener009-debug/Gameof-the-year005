"""What the horse wears and pulls: a padded collar with hames, a back pad with its girth, a strap over the croup, two traces
and the swingletree, which hangs by a short link from the hook of the sweep. It all goes round with the sweep."""
from hearth import drive
from hearth import frame as smith
from horse_mill import horse
from horse_mill.sizes import *
from parts.shared import *

HOOK = V((WALK, BEHIND, 1.045))
HANG = V((WALK, BEHIND - .200, .985))                   # middle of the swingletree
HALF = .285                                             # half its length
NECK, LEAN = (-.665, 1.205), .42                        # middle of the collar (y, z), how far it leans back
tugs = {}                                               # where the traces begin, found by `collar`
PULL = (.232, -.640, 1.090)                             # where a trace leaves the hames


def collar_line(more, sides=40, thin=1.0):
    """An egg with its narrow end up, round the neck: (point, way out)."""
    out = []
    for i in range(sides):
        a = 2 * pi * i / sides
        c, s = math.cos(a), math.sin(a)
        w = (.205 - .045 * s) + more
        h = .335 + more
        out.append(V((c * w, NECK[0] + s * h * math.sin(LEAN), NECK[1] + s * h * math.cos(LEAN))))
    return out


def collar():
    """Straw in leather, thick below, thin at the top; two hames of ash with bronze buds lie in its groove."""
    front = V((0, -math.cos(LEAN), math.sin(LEAN)))
    line, n = collar_line(.022), 40
    for part, surface, off in ((0, "leather", 0), (1, "leather", 1)):
        rings = []
        for i, p in enumerate(line):
            a = 2 * pi * i / n
            thick = (.056 - .016 * math.sin(a)) if part == 0 else (.026 - .004 * math.sin(a))
            out = (p - V((0, *NECK))).normalized()
            mid = p + out * (.010 if part == 0 else .012) + front * (-.004 if part == 0 else .048)
            rings.append([mid + out * thick * math.cos(b) + front * thick * .92 * math.sin(b) for b in (2 * pi * q / 12 for q in range(12))])
        smith.loft(surface, rings, closed=True, edge=0, grain=1)
    for s in (-1, 1):                                   # hames
        line = [p for p in collar_line(.079, 60) if p.x * s > .035]
        line.sort(key=lambda p: p.z)
        path = [p + front * .022 for p in line]
        path += [path[-1] + V((s * .012, .012, .045)), path[-1] + V((s * .032, .030, .100))]
        rings = []
        for i, p in enumerate(path):
            way = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized()
            t = i / (len(path) - 1)
            w, h = .018 * (1 - .35 * abs(2 * t - 1) ** 3), .013 * (1 - .3 * t)
            out = way.cross(front).normalized()
            rings.append([p + front * w * x + out * h * y for x, y in smith.eight(2, 2, .35)])
        smith.loft("oak_dark", rings, edge=0, grain=2)
        end = path[-1]
        lathe("bronze", [(.007, -.006), (.012, -.004), (.012, .002), (.008, .006), (.017, .020), (.014, .034), (0, .044)], end, towards(path[-1] - path[-2]), sides=14)
        p = V((s * PULL[0], PULL[1], PULL[2]))          # a forged strap round the hame, with the hook for the trace
        near = min(path, key=lambda q: (q - p).length)
        plate("iron_forged", [(-.014, -.055), (.014, -.055), (.020, 0), (.014, .055), (-.014, .055), (-.020, 0)], .006, near + V((s * .016, 0, 0)), towards(V((s, -.15, 0)), 0) , edge=.0012, rounds=1)
        sweep("iron_forged", [near + V((s * .014, 0, 0)) + V((s * .020 * math.sin(t), .022 * (1 - math.cos(t)), 0)) for t in (2 * pi * i / 12 for i in range(12))], .0045, closed=True, round_=0)
        tugs[s] = near + V((s * .016, .040, 0))
    for z in (0, 1):                                    # the straps that tie the hames, below and above
        ends = [min((p for p in collar_line(.079, 60) if p.x * s > .035), key=lambda p: p.z if z == 0 else -p.z) + front * .022 for s in (-1, 1)]
        sweep("leather", [ends[0], (ends[0] + ends[1]) / 2 + V((0, 0, (.012 if z else -.012))), ends[1]], rect(.022, .007), edge=0)
        lathe("bronze", [(.010, -.002), (.015, -.002), (.015, .002), (.010, .002), (.010, -.002)], (ends[0] + ends[1]) / 2 + front * .013 + V((0, 0, .012 if z else -.012)), towards(front), sides=14)


def round_strap(y, wide, lean=0.0, part=(0, 28), more=.006, surface="leather", thick=.007):
    """A strap that lies on the trunk at y, over the given share of the round."""
    line = [V(p) for p in horse.ring(y, more, 28, lean)]
    whole = part == (0, 28)
    line = line if whole else [line[i % 28] for i in range(part[0], part[1] + 1)]
    rings, n = [], len(line)
    z = horse.trunk(y)[0]
    for i, p in enumerate(line):
        out = V((p.x, 0, p.z - z)).normalized()
        along = V((0, 1, 0))
        rings.append([p + along * a * wide / 2 + out * b * thick / 2 for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    smith.loft(surface, rings, closed=whole, edge=0, grain=2)
    return line


def trace_line(s):
    """From the hame past the flank to the end of the swingletree."""
    a, b = tugs[s], HANG - V((WALK, 0, 0)) + V((s * HALF, -.040, 0))
    line = [a]
    for i in range(1, 12):
        t = i / 12
        p = a.lerp(b, t)
        if p.y < .86:
            z, w, h = horse.trunk(p.y)
            q = max(-1, min(1, (p.z - z) / h))
            skin = w * math.sqrt(1 - q * q) + .020
            p.x = s * max(abs(p.x), skin)
        line.append(p)
    return line + [b]


def straps():
    back = round_strap(-.20, .050, more=.008)
    round_strap(-.20, .115, part=(3, 11), more=.018, thick=.026)                 # the pad on the back
    top = back[7]
    for s in (-1, 1):                                   # rings for the reins on the pad
        p = back[7 + s * 2]
        out = V((p.x, 0, p.z - horse.trunk(-.20)[0])).normalized()
        sweep("bronze", [p + out * (.044 + .017 * math.sin(t)) + V((0, .017 * math.cos(t), 0)) for t in (2 * pi * i / 12 for i in range(12))], .0035, closed=True, round_=0)
    lathe("bronze", [(.017, 0), (.012, .010), (.006, .020), (.010, .030), (0, .040)], top + V((0, 0, .022)), sides=12)
    round_strap(.50, .034, part=(1, 13), more=.006)                              # over the croup, down to the traces
    # along the back from the pad to the croup
    line = [V((0, y, horse.trunk(y)[0] + horse.trunk(y)[2] + .011)) for y in (-.62 + .08 * i for i in range(15))]
    sweep("leather", line, rect(.030, .006), edge=0)


def traces():
    for s in (-1, 1):
        line = trace_line(s)
        sweep("leather", line, rect(.009, .042), edge=.0015, rounds=1)
        for i in (0, -1):
            p, q = line[i], line[1 if i == 0 else -2]
            way = (q - p).normalized()
            box("iron_forged", (.016, .060, .050), p + way * .045, towards(way) @ turned(pi / 2, 0, 0), edge=.002, rounds=1)
        # tugs: short loops from the girth and from the croup strap hold the trace up
        for y in (-.20, .50):
            p = min((a.lerp(b, k / 12) for a, b in zip(line, line[1:]) for k in range(13)), key=lambda p: abs(p.y - y))
            box("leather", (.020, .046, .064), p, edge=.003, rounds=1)
            lathe("bronze", [(.0, 0), (.011, 0), (.009, .004), (0, .006)], p + V((s * .010, 0, .0)), towards((s, 0, 0)), sides=10)


def swingletree():
    """An ash bar, thick in the middle; forged ferrules with hooks at its ends, an eye in the middle."""
    with placed(HANG - V((WALK, 0, 0))):
        rows = [(-HALF - .020, .017), (-HALF + .03, .020), (-.10, .031), (.10, .031), (HALF - .03, .020), (HALF + .020, .017)]
        lathe("oak", [(0, rows[0][0])] + [(r, z) for z, r in rows] + [(0, rows[-1][0])], turn=Y90, sides=14, edge=.003, rounds=1)
        for s in (-1, 1):
            lathe("iron_forged", [(.018, -.018), (.0245, -.016), (.0235, .016), (.017, .018)], (s * HALF, 0, 0), Y90 if s > 0 else towards((-1, 0, 0)), sides=16)
            sweep("iron_forged", [(s * HALF, -.020, 0), (s * HALF, -.040, 0), (s * HALF, -.056, .012), (s * HALF, -.050, .028)], .006, round_=0)
        for x in (-.024, .024):
            lathe("iron_forged", [(.030, -.009), (.037, -.008), (.037, .008), (.030, .009)], (x, 0, 0), Y90, sides=18)
        plate("iron_forged", drive.hull([(0, 0, .036), (0, .062, .020)], 8), .016, (0, 0, 0), Matrix(((0, 0, 1, 0), (0, 1, 0, 0), (-1, 0, 0, 0), (0, 0, 0, 1))), holes=[circle(.0305, 20), circle(.010, 12, (0, .062))], edge=.002, rounds=1)
    # hook on the sweep's end and the link between
    here = HOOK - V((WALK, 0, 0))
    a, b = HANG - V((WALK, 0, 0)) + V((0, .062, 0)), here + V((0, -.066, -.004))
    way = (b - a).normalized()
    up = V((1, 0, 0)).cross(way)
    oval = [a.lerp(b, .5) + way * (.5 * (b - a).length - .004) * (1 if math.cos(t) > 0 else -1) + way * .014 * math.cos(t) + up * .014 * math.sin(t) for t in (2 * pi * (i + .5) / 16 for i in range(16))]
    sweep("iron_forged", oval, .0062, closed=True, round_=0)


def lead():
    """The rope from the pole to the ring of the hames, slack."""
    pole = V((2.98 * math.cos(math.atan2(1.62, 2.50)) - WALK, -2.98 * math.sin(math.atan2(1.62, 2.50)), 1.598))
    end = collar_line(.079, 60)[24] + V((-.01, -.05, .02))
    line = [pole.lerp(end, t) + V((0, 0, -.42 * t * (1 - t))) for t in (i / 12 for i in range(13))]
    sweep("rope", line, .0085, round_=0)
    for p in (pole, end):
        lathe("rope", [(0, -.018), (.014, -.012), (.017, 0), (.014, .012), (0, .018)], p, sides=8)


def make():
    with moving("harness", spin="z", ratio=RATIO), placed((0, 0, 0), turned(0, 0, STAND)), placed((WALK, 0, 0)):
        collar()
        straps()
        traces()
        swingletree()
        lead()
