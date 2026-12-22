"""How the Great Blast Works moves beyond plain wheels. T counts turns of the drive shafts; see common.py.

The beam, its rod, both pistons and their links follow the crank exactly. The buckets go round their chains once in
48 turns and carry ore only on the way up. The table steps a twelfth in every fourth turn; in between the ladle rides
from the tap to the mould, tips, and rides back.
"""
import math

from mathutils import Matrix, Vector

from blast_works import feed
from blast_works.common import *
from blast_works.engine import theta, beam_point, link_foot, REST_CRANK
from moves import Row, moved
from parts.machine import belt_moves

PERIOD = 48
pi = math.pi


def soft(t):
    t = min(1, max(0, t))
    return t * t * (3 - 2 * t)


def table_angle(T):
    n, f = divmod(T, 4)
    return (n + soft((f - 3.0) / .9)) * pi / 6


def ride(u):
    """One visit of the ladle in u 0..1: how far round (0 at the tap, 1 at the mould) and how far tipped."""
    go = soft((u - .36) / .16) * (1 - soft((u - .76) / .2))
    tip = soft((u - .52) / .08) * (1 - soft((u - .68) / .08))
    return go, tip


def about_table(angle):
    c = Matrix.Translation(Vector(TABLE))
    return c @ Matrix.Rotation(angle, 4, "Z") @ c.inverted()


def special(name, does, rest, film=True):
    row = belt_moves(name, does, rest, film)
    if row:
        return row
    crank = lambda u: REST_CRANK + 2 * pi * u          # one turn of the great wheel: four of the shaft
    kind = does.get("engine")
    if kind == "beam":
        t0 = theta(REST_CRANK)
        return Row("beam", 4, lambda u: (moved(rest, axis="x", angle=theta(crank(u)) - t0), 1.0))
    if kind in ("piston", "link"):
        end = does["end"]
        h0 = link_foot(theta(REST_CRANK), end)

        def place(u, kind=kind):
            t = theta(crank(u))
            h = link_foot(t, end)
            if kind == "piston":
                return Matrix.Translation((0, 0, h - h0)) @ rest, 1.0
            t0 = theta(REST_CRANK)
            y0, z0 = beam_point(t0, end)
            y, z = beam_point(t, end)
            turn = -(math.atan2(y - end, z - h) - math.atan2(y0 - end, z0 - h0))
            return moved(Matrix.Translation((0, 0, h - h0)) @ rest, axis="x", angle=turn), 1.0
        return Row(f"{kind}_{end}", 4, place)
    if kind == "con":
        def pins(u):
            a, t = crank(u), theta(crank(u))
            y, z = beam_point(t, -PIN_A)
            return Vector((0, CRANK_Y + THROW * math.cos(a), CRANK_Z + THROW * math.sin(a))), Vector((0, y, z))
        p0, q0 = pins(0)
        a0 = math.atan2((q0 - p0).z, (q0 - p0).y)

        def place(u):
            p, q = pins(u)
            turn = math.atan2((q - p).z, (q - p).y) - a0
            here = Vector((rest.translation.x, p.y, p.z))
            return Matrix.Translation(here) @ Matrix.Rotation(turn, 4, "X") @ Matrix.Translation(-rest.translation) @ rest, 1.0
        return Row("con", 4, place)
    if name == "table":
        return Row(name, PERIOD, lambda u: (moved(rest, axis="z", angle=table_angle(u * PERIOD)), 1.0))
    if "ladle" in does:
        def place(u, part=does["ladle"]):
            go, tip = ride(u)
            here = about_table(go * pi / 3) @ rest
            if part == "pot":
                here = moved(here, axis="x", angle=0) @ Matrix.Rotation(-1.0 * tip, 4, "X")
            return here, 1.0
        return Row(name, 4, place)
    if "stream" in does:
        def place(u, which=does["stream"]):
            go, tip = ride(u)
            on = soft(u / .05) * (1 - soft((u - .3) / .05)) if which == "tap" else soft((tip - .6) / .4)
            return rest, on
        return Row(name, 4, place)
    if "bucket" in does or "load" in does:
        s = does.get("bucket", does.get("load"))
        L = feed.length(s)
        far0 = L * does["number"] / feed.COUNT

        def place(u, load="load" in does):
            far = far0 + L * u
            p = feed.path(s, far)
            here = Matrix.Translation(p) @ rest.to_3x3().to_4x4()
            return here, (1.0 if not load or feed.full(far) else 0.0)
        return Row(name, PERIOD, place)
    return None


def split(thing, film=True):
    return None
