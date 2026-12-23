"""How the farmstead moves, see ../moves.py. T counts turns of the main shaft; the beam's round takes 24 of them."""
import math

from mathutils import Matrix

from farmstead import plan as p
from moves import Row, moved
from parts.machine import belt_moves

PERIOD = p.ROUND
pi = math.pi


def soft(t):
    t = min(1, max(0, t))
    return t * t * (3 - 2 * t)


def filled(u):
    """How much lies in the tray: it fills on the way south and slides out as the tray tips."""
    s = u * p.LINKS
    south = p.RUN + p.TEETH / 4                 # links after which the beam turns in the south
    if s < south:
        return soft((s - 4) / (south - 4)) * .92 + .08 if s > 4 else 0.0
    return 1 - soft((p.beam_y(u) - (p.LAST - p.TIPS * .85)) / (p.TIPS * .75))


def falls(u):
    """Ears that drop from the end of the lift on the drum and go under its hood."""
    a = p.SLOPE
    top = (p.HIGH[0] - (p.LIFT_R + .05) * math.sin(a), p.HIGH[1] + (p.LIFT_R + .05) * math.cos(a))
    r, t0, t1 = p.DRUM_R + .035, 2.35, 1.0      # then round the drum, from this angle to that
    end = (p.DRUM[0] + r * math.cos(t0), p.DRUM[1] + r * math.sin(t0))
    if u < .30:
        t = u / .30
        return p.at((0, top[0] + (end[0] - top[0]) * t, top[1] + (end[1] - top[1]) * t + .10 * 4 * t * (1 - t) * .5), p.turned(a - .9 * t)), 1.0
    if u < .55:
        t = t0 + (t1 - t0) * (u - .30) / .25
        return p.at((0, p.DRUM[0] + r * math.cos(t), p.DRUM[1] + r * math.sin(t)), p.turned(t - pi / 2)), 1.0
    return p.at((0, p.DRUM[0], p.DRUM[1])), 0.0


def slides(u):
    """Threshed ears on the chute, down to the belt."""
    (ya, za), (yb, zb) = p.CHUTE
    t = u * u * .6 + u * .4
    return p.at((0, ya + (yb - .10 - ya) * t, za + (zb + .058 - za) * t + .03), p.turned(math.atan2(zb - za, yb - ya))), 1.0 if u < .97 else 0.0


def special(name, does, rest, film=True):
    def row(turns, place):
        return Row(name, turns, place)
    if "run" in does:
        run, step = does["run"], p.ROUND / p.LINKS
        if run == "top":
            return row(step, lambda u: (moved(rest, y=-p.PITCH * u), 1.0))
        if run == "low":
            return row(step, lambda u: (moved(rest, y=p.PITCH * u), 1.0))
        if run == "bend":
            return row(step, lambda u: (moved(rest, axis="x", angle=2 * pi / p.TEETH * u), 1.0))
        if run == "screw":
            return row(1 / p.SCREW_TURNS, lambda u: (moved(rest, x=-does["side"] * p.SCREW_PITCH * u), 1.0))
        if run == "lift":                       # rest is turned along the slope
            return row(1, lambda u: (moved(rest, y=does["way"] * p.STEP * u), 1.0))
        if run == "lift_bend":
            return row(1, lambda u: (moved(rest, axis="x", angle=-pi * u), 1.0))
        if run == "pin":
            def pin(u):
                y, z, a = p.way(u * p.LINKS)
                return Matrix.Translation((rest.translation.x, y, z)) @ p.turned(a - pi), 1.0
            return row(p.ROUND, pin)
        if run == "falls":
            return row(1, falls)
        if run == "slides":
            return row(1, slides)
    if "beam" in does:                          # all that goes with the beam
        kind = does["beam"]
        far = lambda u: p.beam_y(u) - p.START
        rolls = lambda u: -far(u) / p.WHEEL
        if kind == "frame":
            return row(p.ROUND, lambda u: (moved(rest, y=far(u)), 1.0))
        if kind == "rolls":
            return row(p.ROUND, lambda u: (moved(rest, y=far(u), axis="x", angle=rolls(u)), 1.0))
        if kind == "knife":
            return row(p.ROUND, lambda u: (moved(rest, x=p.STROKE * math.sin(p.WAVES * rolls(u)), y=far(u)), 1.0))
        if kind == "lever":
            return row(p.ROUND, lambda u: (moved(rest, y=far(u), axis="y", angle=math.asin(p.STROKE * math.sin(p.WAVES * rolls(u)) / does["up"])), 1.0))
        tray = lambda u: Matrix.Translation((0, p.beam_y(u) + p.HINGE[0], p.HINGE[1])) @ p.turned(p.tips(p.beam_y(u)))
        if kind == "tray":
            return row(p.ROUND, lambda u: (tray(u), 1.0))
        if kind == "load":
            return row(p.ROUND, lambda u: (tray(u), filled(u)))
    return belt_moves(name, does, rest, film)


def split(thing, film=True):
    return None
