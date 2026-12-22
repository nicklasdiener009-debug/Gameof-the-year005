"""How the hearth moves beyond plain wheels: the dial that goes on step by step, its stopper, the buckets with their ore,
the chains, the flap. See moves.py above; T counts turns of the main shaft.

One turn: one bucket is tipped, one bar is cast, the dial goes on by a twelfth, in two halves, one for each half swing
of the pendulum. The stopper opens only while a mould stands under the spout.
"""
import math

import bpy
import bmesh  # only there once bpy is
import numpy as np
from mathutils import Matrix, Vector

import kit
from hearth import dial, lift
from moves import Row, moved

pi, rad = math.pi, math.radians
PERIOD = 3
HALF = (.12, .62)           # when a half step of the dial begins
TAKES = .11                 # how long it takes
BELT_IN, BELT_OUT = 1 / 3, .8       # metres a belt runs in one turn, for the film
STEP = 2 * pi / 12


def soft(t):
    t = min(1, max(0, t))
    return t * t * (3 - 2 * t)


def gone(u):
    """How far the dial has come in this step, 0 to 1. It stops hard and springs back a little."""
    out = 0
    for begin in HALF:
        t = (u - begin) / TAKES
        if t > 0:
            out += .5 * min(1, t * t * (1.6 - .6 * t)) if t < 1 else .5 + .035 * math.exp(-5 * (t - 1)) * math.sin(14 * (t - 1))
    return out


def shut(u):
    """The stopper and all that leads to it: 1 while the cam holds it shut."""
    f = gone(u)
    return soft(min(f, 1 - f) / .16)


def dial_place(rest, u, steps=0):
    return moved(rest, axis="y", angle=-(gone(u) + steps) * STEP)


def bar_place(rest, u, last, film):
    """A bar goes on with its mould. The last one comes to the lowest place, falls onto the belt and is carried off. In the
    game it is gone there, because the game itself draws what lies on a belt."""
    place = dial_place(rest, u)
    falls = HALF[1] + TAKES
    if last and u > falls:
        place = dial_place(rest, 1 - 1e-6)
        t = u - falls
        # The bar lies .5412 to .6070 from the axle; its lower side comes to lie on the belt.
        place = Matrix.Translation((0, BELT_OUT * max(0, t - .06), -min(1, (t / .06) ** 2) * (dial.Z - .607 - 1.0))) @ place
        return place, 1.0 if film or t < .06 else 0.0
    return place, 1.0


def cooled(rest, k, u):
    """Bars on the belt behind the hearth, for the film: number k after u of a turn."""
    y = dial.Y + BELT_OUT * (1 - HALF[1] - TAKES - .06 + k + u)
    place = rest.copy()
    place.translation.y = y
    return place


# ------------------------------------------------------------------------------------------------ the lift

LONG = lift.LOOP.long


def link(way, count):
    """The place of a link whose middle has come u of the way round."""
    half = way.long / count / 2

    def place(u):
        (a, _), (b, _) = way(u * way.long - half), way(u * way.long + half)
        t = math.atan2(b[1] - a[1], b[0] - a[0])
        return kit.at((0, (a[0] + b[0]) / 2, (a[1] + b[1]) / 2), kit.turned(t - pi / 2)), 1.0
    return place


TIPS, INSIDE = .478, .532       # share of the way at which the ore begins to slide, and is in the fire
BOOT = .955                     # and where the empty bucket goes down into the ore again


def bucket_place(u):
    return lift.bucket_place(u * LONG), 1.0


def ore_place(u):
    """Rides in its bucket, slides down the chute under the open flap, and lies in the bucket again below in the boot."""
    if u <= TIPS:
        return lift.bucket_place(u * LONG), 1.0
    if u >= INSIDE:
        return lift.bucket_place(u * LONG), 1.0 if u > BOOT else 0.0
    t = (u - TIPS) / (INSIDE - TIPS)
    start = lift.bucket_place(TIPS * LONG)
    y, z = start.translation.y, start.translation.z
    floor = [(y, z - .02), (-1.16, 4.36), (-1.06, 4.27), (-.955, 4.18), (-.80, 4.13), (-.62, 4.10)]
    far = t * t * .75 + t * .25
    long = [math.dist(a, b) for a, b in zip(floor, floor[1:])]
    left = far * sum(long)
    for (a, b), w in zip(zip(floor, floor[1:]), long):
        if left <= w:
            break
        left -= w
    k = min(1, left / w)
    place = kit.at((0, a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k), kit.turned(-.923 * 2 - .25 * t))
    return place, 1.0 + .35 * math.sin(pi * t) if t < .93 else 0.0


# The cam pushes the rod over the angle at which its roller lies.
TOWARDS = math.atan2(lift.CAM[1] - lift.PIN[1], lift.CAM[0] - lift.PIN[0])


def pushed(u):
    """Metres the cam has pushed the rod."""
    return lift.cam_radius(TOWARDS - 2 * pi * u - rad(95)) - .030


def flap_angle(way):
    return lift.TILT - math.asin(max(-1, min(1, math.sin(lift.TILT) - way / lift.ARM)))


# ------------------------------------------------------------------------------------------------ all of it

def special(name, does, rest, film=True):
    def row(turns, place, phase=0.0, key=name):
        return Row(key, turns, place, phase)
    if name == "mould_wheel":
        return row(12, lambda u: (dial_place(rest, u * 12 % 1, math.floor(u * 12)), 1.0))      # its numerals come round after twelve
    if name.startswith("bar_out"):
        k = int(name.rsplit("_", 1)[1]) if name != "bar_out" else 0
        return row(1, lambda u: (cooled(rest, k, u), 1.0))
    if name.startswith("bar_"):
        return row(1, lambda u: bar_place(rest, u, name == "bar_5", film))
    if name in ("anchor", "pendulum", "heart_balance"):
        return row(1, lambda u: (moved(rest, axis=does["swing"], angle=rad(does["amount"]) * math.sin(2 * pi * u)), 1.0))
    if name in ("follower", "stopper_lever"):
        return row(1, lambda u: (moved(rest, axis="y", angle=rad(does["amount"]) * shut(u)), 1.0))
    if name in ("push_rod", "stopper_weight", "stopper_rod"):
        return row(1, lambda u: (moved(rest, z=does["amount"] * shut(u)), 1.0))
    if name == "click":                 # lifted by each tooth of the ratchet, two in a step
        return row(1, lambda u: (moved(rest, axis="y", angle=rad(does["amount"]) * ((gone(u) * 2) % 1 if .001 < gone(u) < .999 else 0)), 1.0))
    if name == "stream":                # falls from the lip, and its end falls after it
        return row(1, lambda u: (rest, soft(1 - (u - .06) / .05) if u < .5 else soft((u - .76) / .06)))
    if name == "flap":
        return row(1, lambda u: (moved(rest, axis="x", angle=flap_angle(pushed(u))), 1.0))
    if name == "flap_rod":
        return row(1, lambda u: (moved(rest, y=-pushed(u)), 1.0))
    if name.startswith("bucket_"):
        return row(lift.COUNT / lift.EVERY, bucket_place, does["share"], "bucket")
    if name.startswith("ore_") and does.get("way") == "lift":
        return row(lift.COUNT / lift.EVERY, ore_place, does["share"], "ore")
    if "way" not in does:               # slag cart and air valve: moved by hand
        return None
    # What follows runs with the belts. In the game only their last bit belongs to the hearth, one slat for an eighth of a turn.
    if not film:
        if "radius" in does and "pitch" not in does:
            return row(1, lambda u: (moved(rest, axis="x", angle=does["way"] * 2 * pi * u), 1.0))
        way = .1 * does["way"]
        return row(1 / 8, (lambda u: (moved(rest, axis="x", angle=way / does["radius"] * u), 1.0)) if "radius" in does else (lambda u: (moved(rest, y=way * u), 1.0)))
    speed = BELT_IN if rest.translation.y < 0 else BELT_OUT
    if name.startswith("ore_"):
        return row(1, lambda u: (moved(rest, y=.326 * u), 1.0))
    if "radius" in does:
        angle = does["way"] / does["radius"]
        if "pitch" in does:             # the slats round the drum look the same after each of them
            return row(3, lambda u: (moved(rest, axis="x", angle=angle * (3 * u * speed % does["pitch"])), 1.0))
        return row(3, lambda u: (moved(rest, axis="x", angle=angle * 3 * u * speed), 1.0))
    if "pitch" in does:
        return row(3, lambda u: (moved(rest, y=does["way"] * (3 * u * speed % does["pitch"])), 1.0))
    return None


def split(thing, film=True):
    """A chain as its single links; and a load of ore for each of the eleven buckets, also for those that come up empty now."""
    name = thing.name.split(".")[0]
    if thing.get("load") and name in ("ore_5", "ore_6"):
        out, count = [], lift.COUNT // lift.EVERY
        for i in range(5, count + 1) if name == "ore_5" else ():
            new = thing.copy()
            new.data = thing.data.copy()
            new.name, new["share"] = f"ore_{i}", (thing["share"] + (i - 5) / count) % 1
            bpy.context.scene.collection.objects.link(new)
            out.append((new, special(new.name, dict(new.items()), thing.matrix_world, film)))
        bpy.data.objects.remove(thing)
        return out
    if "links" not in thing:
        return None
    count = thing["links"]
    way = {"lift_chain": lift.LOOP, "drive_chain_1": lift.drive_ways()[0], "drive_chain_2": lift.drive_ways()[1]}[name]
    teeth = {"lift_chain": 16, "drive_chain_1": 24, "drive_chain_2": 16}[name]          # links that go by in one turn
    mesh, place = thing.data, link(way, count)
    piece = np.empty(len(mesh.loops) * 2, "f4")
    mesh.uv_layers["piece"].data.foreach_get("uv", piece)
    start = np.empty(len(mesh.polygons), "i4")
    mesh.polygons.foreach_get("loop_start", start)
    middle = np.empty(len(mesh.polygons) * 3, "f4")
    mesh.polygons.foreach_get("center", middle)
    _, part = np.unique(np.round(piece[::2][start].astype("f8") * 2 ** 22).astype("i8"), return_inverse=True)
    weight = np.bincount(part)
    middle = np.stack([np.bincount(part, middle[a::3]) / weight for a in range(3)], -1)
    shares = (np.arange(count) + .5) / count
    spots = np.array([place(s)[0].translation[:] for s in shares])
    # Two chains lie side by side; both belong to one link.
    nearest = np.argmin(((middle[:, None, 1:] - spots[None, :, 1:]) ** 2).sum(-1), 1)[part]
    out = []
    for i in range(count):
        new = thing.copy()
        new.data = kept(mesh, nearest == i)
        new.name = f"{name}_{i + 1}"
        for key in list(new.keys()):
            del new[key]
        back = place(shares[i])[0].inverted() @ thing.matrix_world
        new.data.transform(back)
        new.matrix_world = place(shares[i])[0]
        bpy.context.scene.collection.objects.link(new)
        out.append((new, Row(name, count / teeth, place, shares[i])))
    bpy.data.objects.remove(thing)
    if not film:            # made simpler, equal links came out unlike each other: all take the shape of the middling one
        for kind in (out[::2], out[1::2]):
            like = sorted((new.data for new, _ in kind if len(new.data.polygons)), key=lambda m: len(m.polygons))
            like = like[len(like) // 2].copy()
            for new, _ in kind:
                new.data = like.copy()
    return out


def kept(mesh, keep):
    new, shape = mesh.copy(), bmesh.new()
    shape.from_mesh(new)
    shape.faces.ensure_lookup_table()
    bmesh.ops.delete(shape, geom=[shape.faces[i] for i in np.nonzero(~keep)[0]], context="FACES")
    shape.to_mesh(new)
    shape.free()
    return new
