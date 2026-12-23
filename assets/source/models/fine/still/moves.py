"""How the still moves beyond plain wheels: the dial that steps, its flasks, the hoists' buckets, the fire iron, the balls
of the pump, bubbles and drops. See moves.py above; T counts turns of the main shaft.

Two turns are one step of the dial; one flask is filled and one is tipped in that time. After 24 the dial is round.
"""
import math

from mathutils import Matrix, Vector

import kit
from moves import Row, moved
from still import dial, feed, rake
from still.common import TOWER, bell_r, on_bell

pi, rad = math.pi, math.radians
PERIOD = 24
ROUND = 2 / 1 * dial.N                  # turns of the main shaft for one round of the dial
BELT_IN, BELT_OUT = 1 / 3, .8           # metres a belt runs in one turn, for the film


def soft(t):
    t = min(1, max(0, t))
    return t * t * (3 - 2 * t)


def bubble(u):
    """Swells slowly, bursts, and then there is none for a while."""
    if u < .62:
        return .04 + .96 * soft(u / .62) ** .8
    return max(0, 1 - (u - .62) / .03) if u < .65 else 0.0


def full(T):
    """How full a flask is that stood under the worm at T 0."""
    half = ROUND / 2
    if T > ROUND - .5:
        return T - ROUND + .5
    if T < .5:
        return .5 + T
    return 1.0 if T < half - .75 else 1 - soft((T - half + .75) / .8)


def special(name, does, rest, film=True):
    def row(turns, place, phase=0.0, key=name):
        return Row(key, turns, place, phase)
    here = Matrix.Translation(TOWER)
    if name == "dial":
        return row(ROUND, lambda u: (moved(rest, axis="z", angle=dial.WAY * dial.stepped(u * ROUND) * 2 * pi / dial.N), 1.0))
    if name.startswith("dial_roller"):
        far = does["ratio"] * ROUND / dial.N
        return row(ROUND, lambda u: (moved(rest, axis="z", angle=2 * pi * far * dial.stepped(u * ROUND)), 1.0))
    if name.startswith("flask_"):
        return row(ROUND, lambda u: (here @ dial.flask_place(dial.stepped(u * ROUND)), 1.0), does["step"] / dial.N, "flask")
    if name.startswith("fill_"):
        return row(ROUND, lambda u: (here @ dial.flask_place(dial.stepped(u * ROUND)) @ Matrix.Translation((0, 0, -.425)), full(u * ROUND)), does["step"] / dial.N, "fill")
    if name == "drop":                  # three fall while a flask stands below, none while the dial moves
        def place(u):
            t = ((u * 2 + .42) % 2) / .28
            k = t % 1
            if t >= 3:
                return rest, 0.0
            return moved(rest, z=-does["fall"] * max(0, (k - .45) / .55) ** 2), soft(k / .40) if k < .97 else 0.0
        return row(2, place)
    if name == "pour":
        def run(u):
            T = u * 2
            return rest, soft((T - 1.30) / .15) * (1 - soft((T - 1.88) / .12)) if T > 1.3 else 0.0
        return row(2, run)
    if name.startswith("bubble_"):
        return row(3, lambda u: (rest, bubble(u)), does["share"])
    if name.startswith("rise_"):
        a = does["climb"]
        def climb(u):
            z = 3.55 + 1.44 * u
            return Matrix.Translation(Vector((-1.4, -3.1, 0)) + on_bell(a + .010 * math.sin(9 * u), z, -.17)), soft(u * 8) * soft((1 - u) * 14)
        return row(4, climb, does["share"])
    if name.startswith(("bucket_", "load_")):
        hoist = feed.HOISTS[does["hoist"]]
        turns = hoist.long / hoist.speed
        kind = name.split("_")[0]
        if kind == "bucket":
            return row(turns, lambda u: (hoist.bucket_place(u * hoist.long), 1.0), does["share"], f"bucket {does['hoist']}")
        return row(turns, lambda u: hoist.load_place(u * hoist.long), does["share"], f"load {does['hoist']}")
    if name.startswith("flap_") and "swing" in does and "hoist" in does:
        beat = feed.HOISTS[does["hoist"]]
        return row(beat.gap / beat.speed, lambda u: (moved(rest, axis="x", angle=rad(does["swing"]) * beat.knock(u)), 1.0))
    if name == "rake" or name.startswith("rake_blade"):
        way = Vector(rake.ALONG)
        def pull(u):
            return Matrix.Translation(way * (rake.stroke(u) - rake.stroke(0))) @ rest
        if "tooth" in does:
            return row(1 / abs(rake.CRANK), lambda u: (moved(pull(u), axis="x", angle=rad(does["tooth"]) * rake.lifted(u)), 1.0))
        return row(1 / abs(rake.CRANK), lambda u: (pull(u), 1.0))
    if name == "pump_balls":
        return row(does["pitch"] / does["per"], lambda u: (moved(rest, z=does["way"] * does["pitch"] * u), 1.0))
    if "way" not in does:
        return None
    # what follows runs with the belts, as at the hearth
    if not film:
        if "radius" in does and "pitch" not in does:
            return row(1, lambda u: (moved(rest, axis="x", angle=does["way"] * 2 * pi * u), 1.0))
        way = .1 * does["way"]
        return row(1 / 8, (lambda u: (moved(rest, axis="x", angle=way / does["radius"] * u), 1.0)) if "radius" in does else (lambda u: (moved(rest, y=way * u), 1.0)))
    speed = BELT_IN if rest.translation.y < 0 else BELT_OUT
    if "radius" in does:
        angle = does["way"] / does["radius"]
        if "pitch" in does:
            return row(3, lambda u: (moved(rest, axis="x", angle=angle * (3 * u * speed % does["pitch"])), 1.0))
        return row(3, lambda u: (moved(rest, axis="x", angle=angle * 3 * u * speed), 1.0))
    if "pitch" in does:
        return row(3, lambda u: (moved(rest, y=does["way"] * (3 * u * speed % does["pitch"])), 1.0))
    return None


def split(thing, film=True):
    return None
