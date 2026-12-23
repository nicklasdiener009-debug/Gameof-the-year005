"""The drive: one shaft from the west opening straight through to the east one, over the middle of the well and through the
ring of the wheel. Its two bronze pinions work in the teeth on the inside of the ring, at the ring's lowest place."""
from hearth import drive
from power.common import *
from water_intake import sizes as s

box, plate, lathe, tube, nail, bolt, rivet = drive.box, drive.plate, drive.lathe, drive.tube, drive.nail, drive.bolt, drive.rivet
END, YARD = 4.42, 2.96                  # the outer stands behind the couplings, the ones beside the well


def shaft():
    runs = sorted(t * x for t in (-1, 1) for x in (END, YARD, s.BEAM))
    with moving("shaft", (0, 0, s.SHAFT), spin="x", ratio=-1.0):
        edges = [-4.96] + [e for x in runs for e in (x - .0725, x + .0725)] + [4.96]
        for a, b in zip(edges[::2], edges[1::2]):       # forged with eight sides, round and bright only where it runs
            r = .0480
            lathe("iron_forged", [(0, a), (r - .003, a), (r, a + .004), (r, b - .004), (r - .003, b), (0, b)], turn=Y90 @ turned(0, 0, pi / 8), sides=8, edge=.0025)
        for x in runs:
            lathe("steel", [(.045, x - .0745), (.045, x + .0745)], turn=Y90, sides=32)
            for q in (-1, 1):
                if abs(x + q * .1) < 4.45:
                    drive.collar(x + q * .098, 0, 0, (1, 0, 0), .046, .028, .014)
        for q in (-1, 1):
            claws((q * 5, 0, 0), (q, 0, 0))
            with placed((q * s.TEETH, 0, 0), Y90):
                gear("bronze", s.PINION, s.MODULE, .070, spokes=0, bore=.044, hub=.105)
                for k in (-1, 1):                       # shrouds: the teeth stand between two forged discs
                    tube("iron_forged", (0, 0, k * .0355), (0, 0, k * .0435), .172, .060, 40, 0)
                    for i in range(6):
                        a = pi / 3 * i + .3
                        rivet((.140 * math.cos(a), .140 * math.sin(a), k * .0435), towards((0, 0, k)), .010)
                drive.wedge((.050, 0, -q * .072), (0, 1, 0), (1, 0, 0), .115, .020, .012)


def trestle(x, foot, clear, beam_=False):
    """A pointed arch of forged iron across the shaft, a bearing on its tip. foot: what it stands on."""
    top = s.SHAFT - .105
    sharp = 1.0
    rise = tip(clear, 0, sharp)
    spring = max(.02, top - foot - rise - .052)
    drive.arch_bar(clear, 0, spring, .048, .070, (x, 0, foot + .012), SIDE, sharp)
    # the seat: two leaves of the arch spread to carry the block
    plate("iron_forged", [(-.150, top), (-.150, top - .016), (-.060, top - .050), (0, top - .120), (.060, top - .050), (.150, top - .016), (.150, top)][::-1], .082, (x, 0, 0), SIDE, edge=.003)
    bearing((x, 0, s.SHAFT), "x", .045, .110, .105)
    # an eye of iron in the arch: a ring that stiffens it
    q = clear * .15
    z = foot + spring + rise * .52
    if not beam_:
        tube("iron_forged", (x - .016, 0, z), (x + .016, 0, z), q, q - .020, 32, .002)
        for t in (-1, 1):
            rivet((x + .017, t * (q - .010), z), towards((1, 0, 0)), .008)
        w = clear / 2 + .01
        box("iron_forged", (.030, clear + .02, .022), (x, 0, foot + spring - .02), edge=.003)
        rod("iron_forged", (x, 0, foot + spring - .02), (x, 0, z - q + .004), .009, 10, 0)
    for t in (-1, 1):
        y = t * (clear / 2 + .030)
        box("iron_forged", (.150, .170, .014), (x, y, foot + .007), edge=.003)
        for u in (-1, 1):
            for v in (-1, 1):
                if not beam_ or v == t:
                    bolt((x + u * .054, y + v * .062, foot + .014), None, .024)


def over_the_well(t):
    """An oak beam that lies on the coping on both sides of the wheel, strapped down, and bears the shaft beside its pinion."""
    x, z0, z1 = t * s.BEAM, s.KERB + .012, s.KERB + .222
    reach = math.sqrt(s.WALL ** 2 - (s.BEAM + .08) ** 2) - .02
    end = [(-reach, z1), (-reach, z1 - .085), (-reach + .012, z1 - .105), (-reach + .030, z1 - .110), (-reach + .060, z0 + .035), (-reach + .085, z0 + .006), (-reach + .11, z0)]
    plate("oak", (end + [(-p, q) for p, q in end[::-1]]), .150, (x, 0, 0), SIDE, edge=.006, grain=1)
    trestle(x, z1, .44, True)
    for q in (-1, 1):
        y = q * (math.sqrt(s.WELL ** 2 - s.BEAM ** 2) + .16)
        box("iron_forged", (.36, .10, .012), (x, y, s.KERB + .006), edge=.002)
        sweep("iron_forged", drive.bent([(x - .150, y, s.KERB + .016), (x - .082, y, s.KERB + .016), (x - .082, y, z1 + .005), (x + .082, y, z1 + .005), (x + .082, y, s.KERB + .016), (x + .150, y, s.KERB + .016)], .010, 3), rect(.060, .009), edge=.0015)
        for u in (-1, 1):
            bolt((x + u * .120, y, s.KERB + .021), None, .028)
        for u in (-1, 1):
            plate("iron_forged", rect(.055, .16), .006, (x + u * .078, q * (reach - .34), (z0 + z1) / 2), SIDE, edge=.001)


def outer_stand(t):
    """Stone, an oak sill, a post with two curved braces that meet as a pointed arch, and the bearing in a carved head."""
    with placed((t * END, 0, 0), None if t < 0 else turned(0, 0, pi)):
        with placed((4, 0, 0)):
            drive.stand(-4, 0)


def make():
    shaft()
    for t in (-1, 1):
        over_the_well(t)
        trestle(t * YARD, s.PAVE, .62)
        outer_stand(t)
