"""Wheels and rivets of the bell's works with single round edges: there are many of them, and few stand at eye height."""
import kit
from kit import *


def gear(surface, teeth, module, *what, **more):
    """As in the kit. Fine teeth (under .0108 module) have sharp edges, their hubs and hoops keep the round ones."""
    plain = kit.plate
    if module < .0108:
        kit.plate = lambda *a, **b: plain(*a, **{**b, "edge": 0})
    try:
        return kit.gear(surface, teeth, module, *what, **{"rounds": 1, **more})
    finally:
        kit.plate = plain


def rivet(place, turn=None, radius=.014, surface="iron_forged"):
    kit._repeat(("low rivet", radius, surface), lambda: lathe(surface, [(radius, 0), (radius * .85, radius * .45), (radius * .45, radius * .76), (0, radius * .84)], sides=10), at(place, turn))


def chain(surface, a, b, link=.05, wire=.006):
    long, turn = kit._along(a, b)
    count = max(1, round(long / (link * .74)))
    w, h = link * .27, link * .23
    oval = [(w * math.cos(t), 0, h + w * math.sin(t)) for t in (pi * i / 4 for i in range(5))]
    oval += [(-x, 0, -z) for x, _, z in oval]
    for i in range(count):
        kit._repeat(("low link", link, wire, surface), lambda: sweep(surface, oval, circle(wire, 5), closed=True), at(V(a) + (V(b) - V(a)) * (i + .5) / count, turn @ turned(0, 0, pi / 2 * (i % 2))))


def each(key, build, places):
    """One small shape at many places, every one a part of its own."""
    for place in places:
        kit._repeat((key,), build, place)
