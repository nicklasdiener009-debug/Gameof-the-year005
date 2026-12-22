"""How the printing house moves beyond plain wheels, see ../moves.py. Everything follows the laws in plan.py: the beds,
the star wheels and their screws, the ink carriages, the frames that turn the sheets, the rods and levers that drive them,
and the drying line with its clips and sheets. T counts turns of the main shaft.
"""
import math

from kit import V, X90, at, turned
from moves import Row
from printing_house import plan as P

pi = math.pi
PERIOD = 300                    # the line comes round once in 50 turns, the beds in 2, the bundles in 6
ON, OFF = 1.0, 0.0


def bed(side, T):
    return at((side * P.PRESS, P.bed_y(P.round_of(side, T)), 0))


def star(side, T):
    return at((side * P.PRESS, P.UNDER, P.STAR_Z), turned(0, 0, P.star_turn(side, P.round_of(side, T))))


def spindle(side, T):
    p = P.pressed(P.round_of(side, T))
    return at((side * P.PRESS, P.UNDER, -P.DROP * p), turned(0, 0, P.star_turn(side, P.round_of(side, T))))


def platen(side, T):
    return at((side * P.PRESS, P.UNDER, -P.DROP * P.pressed(P.round_of(side, T))))


def star_rod(side, T):
    """Lies from the pin of the star wheel towards the upright shaft: x along it."""
    p = P.star_pin(side, P.round_of(side, T))
    return at((p.x, p.y, P.ROD_Z[side > 0]), turned(0, 0, math.atan2(-p.y, -p.x)))


def ink_carriage(side, T):
    return at((side * P.PRESS, P.ink_y(P.round_of(side, T)), 0))


INK_R = .055


def ink_roller(side, T, k):
    y = P.ink_y(P.round_of(side, T))
    return at((side * P.PRESS, y + k * .085, P.TYPE + INK_R), turned(-(y - P.INK[0]) / INK_R))


def ink_lever(side, T):
    return at((side * P.PRESS, *P.INKPIVOT), turned(-P.ink_lean(P.round_of(side, T))))


def ink_rod(side, T):
    return at((side * P.PRESS, *P.ink_pin(P.round_of(side, T))))


def feed_frame(side, T):
    """Frames lie along y from their axle, seen lying to the north; turned upwards round the axle."""
    return at((side * P.PRESS, *P.FEED_AXLE), turned(P.feed_angle(P.round_of(side, T))))


def feed_wheel(side, T):
    return at((side * P.PRESS, *P.FEED_WHEEL), turned(-P.feed_angle(P.round_of(side, T)) / 2))


def feed_rod(side, T):
    return at((side * P.PRESS, P.FEED_WHEEL[0] + P.feed_way(P.round_of(side, T)), P.LAY))


def lift_frame(side, T):
    return at((side * P.PRESS, *P.LIFT_AXLE), turned(pi - P.lift_angle(P.round_of(side, T))))


def rod_to(pin, axle, x):
    """A rod in y, z that starts at its pin and points to the axle: its y runs along it."""
    d = V(axle) - V(pin)
    return at((x, pin[0], pin[1]), turned(math.atan2(d.y, d.x)))


def lift_rod(side, T):
    return rod_to(P.lift_pin(P.round_of(side, T)), (0, P.LAY), side * P.PRESS)


def sector(side, T):
    return at((side * P.PRESS, *P.SECTOR), turned(P.sector_turn(P.round_of(side, T))))


def drum(side, T):
    return at((side * P.PRESS, *P.DRUM), turned(P.drum_turn(P.round_of(side, T))))


def idler(side, T):
    return at((side * P.PRESS, *P.IDLER), turned(-P.drum_turn(P.round_of(side, T))))


def down_frame(_, T):
    return at((0, *P.DOWN_AXLE), turned(P.down_angle(P.down_phase(T))))


def down_rod(_, T):
    return rod_to(P.down_pin(P.down_phase(T)), P.DOWN_SHAFT, 0)


def paper(side, T):
    """The sheet of a round: on the pile, turned over with the feed frame, under the platen, out behind the press, lifted."""
    u = P.round_of(side, T)
    x = side * P.PRESS
    if u < .275:
        a = P.feed_angle(u)
        return at((x, *P.FEED_AXLE), turned(a)) @ at((0, P.HALF, -.006 * math.cos(a)), turned(pi))
    if u < .70:
        return at((x, P.bed_y(u), P.TYPE + .0008 + .002 * (1 - P.pressed(u))), turned(pi))
    if u <= P.TAKEN:
        return at((x, *P.LIFT_AXLE), turned(pi - P.lift_angle(u))) @ at((0, P.HALF, .006))
    return at((x, P.PILE, P.TYPE + .006))


def paper_seen(side, T):
    u = P.round_of(side, T)
    return OFF if P.TAKEN < u < .86 else ON


def print_seen(side, T):
    return ON if .47 < P.round_of(side, T) <= P.TAKEN else OFF


def down_sheet(_, T):
    v = P.down_phase(T)
    a = P.down_angle(v) if v < .33 else 0
    return at((0, *P.DOWN_AXLE), turned(a)) @ at((0, P.HALF, -.006), turned(0, pi, 0))


def down_seen(_, T):
    return ON if P.down_phase(T) < .33 else OFF


TABLE = 1.040                   # the table of the finished pile
PUSHED = .42                    # share of a turn after which the full pile is pushed, and how long that takes
PUSH = .40


def bundle_of(T):
    """Turns since the last sheet of a pile came down before the laying frame."""
    return (T - P.FIRST_DOWN) % P.BUNDLE


def pusher(_, T):
    t = bundle_of(T)
    way = P.law(t / P.BUNDLE, (0, 0), (PUSHED / 6, 0), ((PUSHED + PUSH) / 6, 1), ((PUSHED + PUSH + .5) / 6, 0), (1, 0))
    return at((0, .86 * way, 0))


PUSHER = (P.DOWN_SHAFT[0], 1.040 - .095 - .100)       # the wheel under the pusher's rack


def pushwheel(_, T):
    return at((0, *PUSHER), turned(pusher(0, T).translation.y / .100))


def bundle(k, T, film=True):
    """k 0: the pile that grows. k 1: the full one, pushed on to the belt. Later ones ride on the belt, for the film."""
    t = bundle_of(T)
    if k == 0:
        lying = 5 if t < .30 else 6 if t < PUSHED else math.floor(t - .30)
        return at((0, P.DONE, TABLE)), lying / 6
    t = t + (k - 1) * P.BUNDLE
    if t < PUSHED or t > PUSHED + PUSH + .25:          # at the port the belt of the world takes it over
        return at((0, P.DONE, TABLE)), OFF
    way = P.soft((t - PUSHED) / PUSH) * .86 if t < PUSHED + PUSH else .86 + .8 * (t - PUSHED - PUSH)
    down = P.soft((way - .52) / .30) * (TABLE - 1.0)
    return at((0, P.DONE + way, TABLE - down), turned(-.10 * math.sin(pi * min(1, max(0, (way - .42) / .45))))), ON if film or t < PUSHED + PUSH else OFF


def sheet(k, T):
    s = P.clip_run(k, T)
    return P.clip_place(s, P.lean(s))


def sheet_seen(k, T):
    s = P.clip_run(k, T) % P.CLIPS
    start = P.S_WEST if k % 2 == 0 else P.S_EAST
    return ON if start - .002 <= s < P.S_DOWN() - .001 else OFF


ROUND = {"bed": bed, "star": star, "spindle": spindle, "platen": platen, "starrod": star_rod, "inkcar": ink_carriage, "inklever": ink_lever, "inkrod": ink_rod,
         "feedframe": feed_frame, "feedwheel": feed_wheel, "feedrod": feed_rod, "liftframe": lift_frame, "liftrod": lift_rod, "sector": sector, "drum": drum, "idler": idler,
         "inkroll1": lambda s, T: ink_roller(s, T, -1), "inkroll2": lambda s, T: ink_roller(s, T, 1)}


def named(name):
    """Parts of a press are called bed_w, bed_e ..."""
    word, _, end = name.partition("_")
    return word, {"w": -1, "e": 1}.get(end)


def special(name, does, rest, film=True):
    word, side = named(name)

    def row(turns, place, seen=None, key=name, phase=0.0):
        return Row(key, turns, lambda u: (place(u * turns), seen(u * turns) if seen else 1.0), phase)
    if side and word in ROUND:
        return row(2, lambda T: ROUND[word](side, T))
    if side and word == "paper":
        return row(2, lambda T: paper(side, T), lambda T: paper_seen(side, T))
    if side and word == "print":
        return row(2, lambda T: paper(side, T), lambda T: print_seen(side, T))
    if name == "down_frame":
        return row(1, lambda T: down_frame(0, T))
    if name == "down_rod":
        return row(1, lambda T: down_rod(0, T))
    if name == "down_sheet":
        return row(1, lambda T: down_sheet(0, T), lambda T: down_seen(0, T))
    if name == "pusher":
        return row(P.BUNDLE, lambda T: pusher(0, T))
    if name == "pushwheel":
        return row(P.BUNDLE, lambda T: pushwheel(0, T))
    if word == "bundle":
        k = int(name.split("_")[1])
        return Row(name, P.BUNDLE, lambda u: bundle(k, u * P.BUNDLE, film))
    if word in ("sheet", "clip"):
        k = int(name.split("_")[1])
        phase = (k / P.CLIPS) % 1 if word == "clip" else ((k - k % 2) / P.CLIPS) % 1
        if word == "clip":
            return row(P.CLIPS, lambda T: sheet(0, T), key="clip", phase=phase)
        return row(P.CLIPS, lambda T: sheet(k % 2, T), lambda T: sheet_seen(k % 2, T), key=f"sheet_{k % 2}", phase=phase)
    if word == "run":                   # a stretch of the chain goes on by one link and is where the next link was
        s = does["middle"]
        back = P.link_place(s).inverted()
        return row(P.LINK, lambda T: P.link_place(s + T) @ back @ rest)
    if name == "heart_balance":
        return row(1, lambda T: rest @ turned(0, 0, math.radians(does["amount"]) * math.sin(2 * pi * T)))
    if "way" not in does:
        return None
    # the belts, as at the hearth
    from hearth.moves import special as as_there
    return as_there(name, does, rest, film)


def split(thing, film=True):
    return None
