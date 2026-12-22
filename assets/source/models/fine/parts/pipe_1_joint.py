"""The ball over the bend of a copper pipe, its middle at 0. Pipes may leave it in any direction."""
from parts.shared import *

R = .278


def make():
    ball = [(R * math.cos(t), R * math.sin(t)) for t in (pi / 2 * (2 * k / 24 - 1) for k in range(25))]
    lathe("copper_old", [(0, -R)] + ball[1:-1] + [(0, R)], sides=48)
    # Four forged straps between the four main directions, held by a cap above and below.
    for k in range(4):
        a = pi / 4 + pi / 2 * k
        path = [((R + .003) * math.cos(t) * math.cos(a), (R + .003) * math.cos(t) * math.sin(a), (R + .003) * math.sin(t)) for t in (1.42 * (2 * i / 20 - 1) for i in range(21))]
        sweep("iron_forged", path, rect(.034, .007), edge=.0015)
        for t in (-.95, -.32, .32, .95):
            way = V((math.cos(t) * math.cos(a), math.cos(t) * math.sin(a), math.sin(t)))
            rivet(way * (R + .006), towards(way), .010, "bronze")
    lathe("iron_forged", [(0, -R - .016), (.040, -R - .016), (.062, -R - .008), (.068, -R + .004), (.068, -R + .014)], sides=32)
    lathe("iron_forged", [(.068, R - .014), (.068, R - .004), (.062, R + .008), (.040, R + .016), (0, R + .016)], sides=32)
    # a small cock lets the air out when the pipe fills
    lathe("bronze", [(.026, R + .014), (.026, R + .022), (.013, R + .028), (.012, R + .046), (.019, R + .052), (.019, R + .070), (.012, R + .076), (0, R + .078)], sides=20)
    sweep("bronze", [(-.048, 0, R + .066), (-.036, 0, R + .062), (0, 0, R + .061), (.036, 0, R + .062), (.048, 0, R + .066)], rect(.012, .008), edge=.002)
