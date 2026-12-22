"""Concept only: what a better tier adds round a machine, as content/OVERVIEW.md names them (geared, pumped, striking,
star). TIER (2 to 5) and BOX ("x0 y0 x1 y1 top", metres) come from the environment, see power/tiers.py."""
import os

import math

from kit import *

TIER = int(os.environ.get("TIER", 2))
X0, Y0, X1, Y1, TOP = (float(v) for v in os.environ.get("BOX", "-3 -3 3 3 6").split())


def make():
    wide, deep = X1 - X0 + 1.0, Y1 - Y0 + 1.0
    mx, my = (X0 + X1) / 2, (Y0 + Y1) / 2
    size = max(wide, deep)
    post = min(max(TOP * .55, 3.0), 16.0)
    thick = .22 + size * .012
    wall = {2: "brick_laid", 3: "stone_cut", 4: "stone_cut", 5: "enamel"}[TIER]
    metal = {2: "iron_forged", 3: "bronze", 4: "brass", 5: "brass"}[TIER]
    # a curb round the ground it stands on, open in the middle of each side for belts and shafts
    for x, y, long, along in ((mx, my - deep / 2, wide, True), (mx, my + deep / 2, wide, True), (mx - wide / 2, my, deep, False), (mx + wide / 2, my, deep, False)):
        for side in (-1, 1):
            half = long / 2 - 1.4
            at_ = side * (1.4 + half / 2)
            p = (x + at_, y, .3) if along else (x, y + at_, .3)
            box(wall, (half, thick * 2, .6) if along else (thick * 2, half, .6), p, edge=.05)
            box(metal, (half, thick * .5, .08) if along else (thick * .5, half, .08), (p[0], p[1], .66), edge=.015)
    corners = [(mx + sx * wide / 2, my + sy * deep / 2) for sx in (-1, 1) for sy in (-1, 1)]
    for x, y in corners:
        box(wall, (thick * 3, thick * 3, .9), (x, y, .45), edge=.06)
        if TIER == 2:
            box("oak", (thick * 1.6, thick * 1.6, post * .6), (x, y, .9 + post * .3), edge=.04)
            for k in range(3):
                box("iron_forged", (thick * 1.8, thick * 1.8, .12), (x, y, 1.1 + post * .22 * k), edge=.01)
            lathe("iron_forged", [(thick, .9 + post * .6), (0, 1.3 + post * .6)], (x, y, 0), sides=4)
        else:
            lathe(wall, [(thick * 1.3, .9), (thick * 1.05, post * .75), (thick * 1.35, post * .75 + .2), (thick * 1.35, post * .75 + .45)], (x, y, 0), sides=8)
            lathe(metal, [(thick * 1.2, post * .75 + .45), (thick * .5, post), (thick * .65, post + .2), (0, post + thick * 5)], (x, y, 0), sides=8)
    if TIER >= 3:                                  # pipes of bronze or gilding from pillar to pillar
        for y in (my - deep / 2, my + deep / 2):
            rod(metal, (mx - wide / 2, y, post * .72), (mx + wide / 2, y, post * .72), thick * .28, 12)
    if TIER >= 4:                                  # pointed arches with stained glass along the long ends
        for y in (my - deep / 2, my + deep / 2):
            span = wide * .9
            for sharp, w in ((.85, thick * .7),):
                curve = pointed(span, 0, 24, sharp)
                line = [(mx + x, y, post * .72 + z) for x, z in curve]
                sweep(metal, line, rect(w, w), edge=.02)
                peak = max(z for _, _, z in line)
                for k in range(6):                  # panes that fill the upper half of the arch, leaded apart
                    part = curve[(len(curve) - 1) * k // 6: (len(curve) - 1) * (k + 1) // 6 + 1]
                    base = (peak - post * .72) * .45
                    pane = [(part[0][0], base)] + [(x, max(z, base)) for x, z in part] + [(part[-1][0], base)]
                    colour = ("glass_red", "glass_blue", "glass_gold")[k % 3]
                    plate(colour, pane, .05, (mx, y, post * .72), X90, edge=0)
                    rod(metal, (mx + part[0][0], y, post * .72), (mx + part[0][0], y, post * .72 + max(part[0][1], base)), thick * .16, 8)
                beam(metal, (mx - span * .4, y, post * .72 + (peak - post * .72) * .45), (mx + span * .4, y, post * .72 + (peak - post * .72) * .45), thick * .5, edge=.01)
                lathe(metal, [(0, -thick), (thick, 0), (0, thick * 3)], (mx, y, peak + thick), sides=8)
    if TIER == 5:                                  # planets going round above it
        z = post * 1.25 + size * .12
        rod("brass", (mx, my - deep / 2, z - size * .05), (mx, my + deep / 2, z - size * .05), thick * .45, 12)
        for y in (my - deep / 2, my + deep / 2):
            rod("brass", (mx, y, post * .72), (mx, y, z - size * .05), thick * .3, 10)
        rod("brass", (mx, my, z - size * .05), (mx, my, z), thick * .4, 12)
        lathe("glass_gold", [(0, -size * .035), (size * .03, -size * .018), (size * .035, 0), (size * .03, size * .018), (0, size * .035)], (mx, my, z), sides=16)
        for n, (r, a, speed) in enumerate(((size * .13, .3, .25), (size * .2, 2.6, .17), (size * .28, 4.3, .1))):
            with moving(f"planet_{n + 1}", (mx, my, z - .2 - .15 * n), spin="z", ratio=speed):
                tube("brass", (0, 0, -.04), (0, 0, .04), r + thick * .18, r - thick * .18, 72, .008)
                rod("brass", (0, 0, 0), (r * math.cos(a), r * math.sin(a), 0), thick * .15, 8)
                p = size * (.014 + .004 * n)
                lathe(("enamel", "bronze", "glass_blue")[n], [(0, -p), (p * .87, -p * .5), (p, 0), (p * .87, p * .5), (0, p)], (r * math.cos(a), r * math.sin(a), 0), sides=16)
