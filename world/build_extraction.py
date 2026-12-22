#!/usr/bin/env python3
"""Draft terrain layouts of the three extraction maps, 2 x 2 km each.

    python3 world/build_extraction.py OUT_FOLDER [--picture FILE] [--only abbey,salt_mine,kings_road]

Writes per map a picture, the heights (cm, .npz) and the layout (.json), and one picture of all three.
Each map is a description below: land features, places, starts, ways out. The same code turns any
of them into land, paths, cover and loot, and then checks on a grid of half a metre that a body on
foot gets from every start to every place, way out and loot spot. These are drafts to look at:
no map pack is written and nothing here is read by the game. Needs numpy, scipy and Pillow.
"""
import argparse
import json
import math
import pathlib
import sys
import zlib

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy.ndimage import binary_dilation, gaussian_filter, gaussian_filter1d, label
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra, minimum_spanning_tree
from scipy.spatial import cKDTree

import build_map as land
from build_map import CELL, Noise, index, nearest, resampled_line, smooth

SIZE = 2048
HALF = SIZE / 2
FINE = .5                       # metres between the points that the walking check looks at
STEP = .5                       # a step is this long and rises less than this: below 45 degrees
WADE = 1.05                     # deeper water stops a body, as in build_map.Walks

# Name: half width, half depth, height (metres), stops a body, colour in the picture.
THINGS = {
    "oak": (.4, .4, 7, True, (52, 82, 40)), "pine": (.35, .35, 10, True, (34, 66, 44)),
    "dead_tree": (.35, .35, 5, True, (105, 92, 74)), "bush": (1.3, 1.1, 1.8, False, (86, 112, 52)),
    "boulder": (1.3, 1.1, 1.6, True, (128, 124, 116)), "crag": (3.5, 2.6, 4, True, (112, 108, 102)),
    "broken_wall": (4.5, .5, 1.4, True, (88, 74, 66)), "fence": (6, .25, 1.2, True, (122, 94, 58)),
    "hedge": (7, .9, 2.0, True, (66, 92, 38)), "cart": (1.7, .9, 1.5, True, (130, 82, 40)),
    "barrels": (1.1, 1.0, 1.2, True, (112, 70, 38)), "woodpile": (2.4, .9, 1.5, True, (140, 108, 66)),
    "way_stone": (.4, .4, 2.0, True, (170, 166, 152)), "salt_heap": (2.6, 2.6, 2.4, True, (214, 208, 196)),
    "wall": (0, 0, 3.2, True, (58, 46, 40)), "landmark": (0, 0, 20, True, (28, 20, 18)),
}


def place(name, x, z, tier, kind, sign, story="", r=None):
    return {"name": name, "x": x, "z": z, "tier": tier, "kind": kind, "seen_from_far": sign, "story": story,
            "r": r or {"abbey": 75, "village": 80, "farm": 55, "works": 50, "camp": 34, "ruin": 40, "tower": 24,
                       "chapel": 32, "yard": 45, "stones": 30, "quarry": 45}[kind]}


def spread(*xz):
    return [{"x": x, "z": z} for x, z in xz]


# Twelve starts round the edge, as in the plan: solo all, duo and squad a subset.
STARTS = spread((250, 935), (690, 790), (935, 330), (940, -270), (720, -790), (260, -940),
                (-260, -935), (-710, -780), (-935, -300), (-930, 290), (-700, 795), (-270, 930))
STARTS_USED = {"solo": list(range(12)), "duo": [0, 2, 4, 6, 8, 10], "squad": [0, 3, 6, 9]}


def exits(*named):
    return [{"name": n, "x": x, "z": z} for n, x, z in named]


ABBEY = {
    "name": "The Sunken Abbey", "seed": 71, "base": 30, "spacing": 14,
    "rows": [("landmark", (-150, 700), (230, 675), 24, 13), ("way_stone", (-20, 900), (-40, 390), 45, 2)],
    "note": "A wooded valley between two ridges. The river has drowned the abbey meadows; the clock tower leans in the water.",
    # Long hills: points, height, half width.
    "ridges": [([(-1024, 700), (-690, 420), (-600, 60), (-720, -340), (-520, -720), (-640, -1024)], 48, 260),
               ([(640, 1024), (560, 640), (710, 280), (590, -120), (700, -520), (980, -720)], 44, 250),
               ([(-330, 640), (-120, 560), (90, 590)], 20, 120),
               ([(120, -600), (340, -500), (460, -330)], 22, 130),
               ([(-480, -260), (-330, -350), (-170, -380)], 16, 100)],
    "domes": [(-40, -40, 210, 190, 9), (-420, 260, 130, 110, 14), (380, 330, 150, 120, 17), (-340, -600, 170, 130, 13),
              (880, 620, 200, 200, 25), (-880, -620, 220, 200, 25)],
    # Points, level at the start and end, half width.
    "rivers": [([(-200, 1024), (-160, 740), (-260, 500), (-190, 270), (-250, 80), (-120, -130), (60, -250),
                 (20, -500), (150, -740), (90, -1024)], 31, 24, 11),
               ([(1024, 140), (760, 90), (520, 20), (360, -80), (180, -190), (60, -250)], 34, 26.8, 6)],
    "lakes": [(175, 90, 175, 135, 30.2), (-430, -480, 80, 60, 31)],
    "pits": [], "rim": 34, "crags": 14,
    "places": [
        place("Abbey church", -40, 0, 4, "abbey", "the broken nave and its west front", "monks who kept winding the clock as it flooded", 85),
        place("Leaning clock tower", 190, 95, 4, "tower", "a leaning tower in the water, stopped at 11:53", "the last keeper's room, gears half repaired", 30),
        place("Cloister", -55, -125, 3, "ruin", "a ring of arches", "beds still made", 48),
        place("Infirmary", 140, -60, 4, "works", "a tall chimney", "stretchers left at the door"),
        place("Bell tower", -135, 75, 4, "tower", "a square tower with the bell still hung", "a rope worn through"),
        place("Workshop", -175, -110, 3, "works", "a crane arm over the roof", "a clock hand half cast"),
        place("Brewhouse", 120, -250, 3, "works", "two round vents", "vats split by frost"),
        place("Village", 20, -420, 3, "village", "a well gantry and smoke", "washing left on the line"),
        place("Graveyard", -40, 320, 3, "stones", "a stone cross on the rise", "one grave dug and not filled", 55),
        place("Mill", -300, 400, 2, "works", "the water wheel", "flour sacks under a tarp"),
        place("Farm", 370, 340, 2, "farm", "a hay barn on the hill", "the table laid for supper"),
        place("Charcoal camp", -430, -90, 1, "camp", "columns of smoke", "one kiln still tended"),
        place("Hunter's lodge", 430, -130, 2, "farm", "antlers on a high pole", "traps laid out to mend", 40),
        place("Broken aqueduct", 30, 690, 3, "ruin", "arches across the valley", "every arch patched by a different owner", 60),
        place("Quarry", -520, -500, 2, "quarry", "a pale cut face", "a block half split"),
        place("Pilgrim chapel", 470, 640, 2, "chapel", "a white gable", "candle stubs by the hundred"),
        place("Old tithe barn", -520, 560, 2, "farm", "a long roof ridge", "grain spilled by rats"),
        place("Watch cairn", -640, 160, 2, "stones", "a cairn on the west ridge", "a lookout's cold fire"),
        place("Fish weirs", 280, -640, 1, "camp", "drying racks", "nets full and rotting"),
        place("Lime kilns", 500, -460, 2, "quarry", "three kiln mouths", "a cart tipped over"),
        place("Shepherds' fold", 620, 440, 1, "camp", "a flag on a crook", "sheep gone, gate tied shut"),
        place("Drowned hamlet", -330, -310, 2, "village", "roofs above the reeds", "a boat tied to a chimney", 55),
        place("Gate lodge", 300, 590, 1, "chapel", "two tall gate posts", "the ledger of who came in"),
        place("Nun's well", -250, -640, 1, "stones", "a ring of birches and a winch", "a bucket with coins"),
        place("Bee garden", 360, -290, 1, "camp", "a row of straw hives", "smoker still warm"),
        place("Hermit's cell", 720, -40, 2, "chapel", "a lantern on the east ridge", "tally marks on the wall"),
    ],
    "exits": exits(("North road", -20, 985), ("Mill bridge", -640, 750), ("Farm gate", 760, 670), ("West ford", -985, 20),
                   ("East ford", 985, 140), ("South road", -40, -985), ("Quarry path", -760, -640), ("Forest path", 780, -640)),
    "roads": [],
    "mix": {"oak": 30, "pine": 14, "bush": 24, "boulder": 7, "broken_wall": 8, "dead_tree": 5, "fence": 4, "cart": 2, "woodpile": 3, "way_stone": 2},
    "colour": {"low": (98, 112, 66), "high": (128, 122, 86)},
}

MINE = {
    "name": "The Drowned Salt Mine", "seed": 72, "base": 52, "spacing": 17,
    "rows": [("way_stone", (60, 900), (0, 440), 42, 2), ("barrels", (0, 440), (0, 335), 12, 1.2)],
    "note": "Pale upland with an open working in three benches. Water rises: the deep level at minute 15, the middle one at 21.",
    "ridges": [([(-1024, 380), (-700, 500), (-430, 760), (-380, 1024)], 30, 220),
               ([(420, 1024), (520, 720), (800, 520), (1024, 470)], 34, 230),
               ([(-1024, -420), (-700, -520), (-420, -760), (-460, -1024)], 28, 210),
               ([(400, -1024), (480, -690), (760, -540), (1024, -600)], 32, 220),
               ([(-620, -130), (-560, 130), (-600, 310)], 17, 100),
               ([(560, -260), (620, 20), (560, 220)], 17, 100)],
    "domes": [(-470, 420, 90, 80, 22), (-350, 520, 70, 70, 16), (430, 420, 80, 90, 20), (500, -370, 110, 90, 24),
              (-430, -430, 80, 100, 19), (90, 650, 130, 80, 10), (-60, -700, 150, 90, 12)],
    "rivers": [([(-1024, 80), (-800, 40), (-640, -40), (-470, -30), (-330, 0)], 50, 33, 6),
               ([(120, -1024), (180, -760), (90, -560), (60, -370)], 46, 40, 5)],
    "lakes": [(640, 660, 110, 90, 57), (-690, -240, 120, 90, 45)],
    # Middle, then rings from outside in: radius x, radius z, how far below the upland.
    "pits": [(0, 0, [(400, 350, 11), (265, 225, 12), (135, 115, 13)])],
    "rim": 26, "crags": 11,
    "places": [
        place("Shaft foot", 0, 0, 5, "works", "the headframe over the deep shaft", "tools dropped mid-shift when the water came", 48),
        place("Salt cathedral", 62, 58, 5, "ruin", "white pillars", "carved saints, half finished", 30),
        place("Master's strongroom", -62, -50, 5, "tower", "an iron door in a pale pier", "a key broken in the lock"),
        place("Crystal cave", -70, 60, 4, "stones", "glittering spoil", "a lamp left burning"),
        place("Drowned gallery", 66, -55, 4, "quarry", "timber props in brine", "boots in a row", 28),
        place("Brine works", 0, 170, 3, "works", "steaming pans", "salt crusted over a meal"),
        place("Lamp room", 185, 75, 3, "chapel", "a lantern mast", "twelve hooks, three lamps"),
        place("Pick store", 180, -90, 3, "chapel", "a red roof on the bench", "picks stacked for a shift that never came"),
        place("Old face", 0, -170, 4, "quarry", "a tall cut face", "a fuse never lit", 34),
        place("Pump room", -185, -80, 4, "works", "the pump beam", "the pump stopped mid-stroke"),
        place("Cart junction", -185, 80, 3, "yard", "a signal post", "carts coupled and abandoned", 34),
        place("Winding hall", 0, 290, 2, "works", "the great winding wheel", "rope coiled for a new cage", 45),
        place("Stables", 250, 190, 2, "farm", "a hay hoist", "harness on the pegs", 42),
        place("Smithy", 330, -20, 3, "works", "a black chimney", "iron cold on the anvil", 40),
        place("Tally office", 210, -240, 3, "chapel", "a clock gable", "wages never paid", 36),
        place("Chapel", -230, -230, 3, "chapel", "a bell-cote", "names chalked of those below", 36),
        place("Rope store", -325, 115, 2, "farm", "coils on a gantry", "a ladder pulled up", 36),
        place("Bunkhouse", -220, 225, 2, "farm", "a long smoking roof", "bedrolls tied, ready to flee", 40),
        place("Miners' village", -350, 640, 2, "village", "smoke and a water tower", "doors left open"),
        place("Salt road inn", 560, 330, 2, "farm", "a painted sign on a pole", "the till emptied in a hurry"),
        place("Carters' camp", -760, -60, 1, "camp", "a ring of wagons", "fires still warm"),
        place("Boiling sheds", 330, -560, 2, "works", "a row of chimneys", "fuel half stacked"),
        place("Graduation tower", -260, -600, 3, "tower", "a long dripping frame on the sky", "thorn bundles renewed once"),
        place("Surveyor's lookout", 470, -180, 2, "tower", "a tripod on the east rise", "a survey map under a stone"),
        place("Salt lake jetty", 500, 620, 1, "camp", "a mast and boat", "sacks gone to stone"),
        place("Sinkhole farm", -560, -560, 1, "farm", "a leaning barn", "the yard half swallowed"),
        place("North adit", 120, 760, 2, "quarry", "a timbered mouth", "a canary cage"),
        place("Powder house", 740, 120, 3, "chapel", "a lone stone hut with a red flag", "the door barred from outside"),
        place("Toll hut", 80, -790, 1, "camp", "a barrier pole", "coins in the mud"),
    ],
    "exits": exits(("Adit 1", 60, 985), ("Adit 3", 790, 560), ("Adit 4", 985, -150), ("Adit 6", 620, -780),
                   ("Adit 7", -120, -985), ("Adit 9", -780, -640), ("Adit 10", -985, 200), ("Adit 12", -600, 800),
                   ("Cage (45 s winch)", 30, -30)),
    # Ramps down the benches, two ways at each, so that one blocked ramp shuts nobody in.
    "roads": [[(0, 440), (-90, 350), (-70, 250), (30, 205), (110, 150), (60, 95), (10, 40)],
              [(0, -440), (110, -350), (90, -245), (-30, -205), (-110, -150), (-60, -100), (-15, -45)],
              [(490, 20), (370, 90), (280, 110), (190, 20), (110, -10), (30, 0)],
              [(-490, -20), (-370, -120), (-270, -110), (-190, -10), (-110, 20), (-30, 0)]],
    "flood": [("deep level under water at minute 15", 2), ("middle level under water at minute 21", 1)],
    "mix": {"dead_tree": 11, "pine": 8, "bush": 14, "boulder": 19, "salt_heap": 15, "broken_wall": 7, "cart": 8, "barrels": 6, "woodpile": 7, "fence": 5},
    "colour": {"low": (112, 100, 90), "high": (188, 180, 162)},
}

ROAD = [(-1024, 110), (-860, 95), (-640, -30), (-440, -55), (-230, -50), (-60, 20), (130, 90), (330, 75),
        (500, 80), (640, -20), (790, 30), (900, 0), (1024, -20)]

KINGS = {
    "name": "The King's Road", "seed": 73, "base": 34, "spacing": 23,
    "rows": [("way_stone", (-960, 118), (-660, -8), 30, 2), ("way_stone", (-200, -30), (110, 98), 30, 2), ("way_stone", (520, 98), (880, 18), 30, 2)],
    "note": "Open rolling country, long views from the heights. Three wagons cross from west to east; hedges, swells and woods give the ambushes.",
    "ridges": [([(-1024, 520), (-640, 470), (-330, 600), (40, 500), (380, 640), (700, 500), (1024, 560)], 34, 250),
               ([(-1024, -520), (-700, -600), (-380, -480), (0, -610), (330, -500), (640, -640), (1024, -500)], 36, 250),
               ([(-620, 230), (-520, 300), (-420, 280)], 15, 100),
               ([(20, -250), (150, -310), (290, -280)], 18, 110),
               ([(560, 280), (650, 340), (770, 330)], 17, 110)],
    "domes": [(-700, 150, 130, 100, 11), (-420, -250, 150, 110, 14), (-60, 230, 130, 120, 12), (200, 300, 140, 100, 13),
              (430, -170, 120, 130, 15), (720, -240, 150, 110, 12), (-150, -720, 160, 140, 16), (80, 790, 180, 120, 15)],
    "rivers": [([(-200, 1024), (-280, 700), (-180, 430), (-250, 180), (-230, -50), (-330, -270), (-260, -560), (-340, -1024)], 33, 25, 10),
               ([(520, -1024), (560, -700), (470, -400), (560, -180), (1024, -240)], 31, 27, 5)],
    "lakes": [(-850, 300, 90, 65, 36), (260, -450, 80, 60, 33)],
    "pits": [(150, -640, [(110, 90, 7), (60, 48, 7)])],
    "rim": 24, "crags": 9,
    "places": [
        place("Ferry", -860, 110, 1, "camp", "a mast and rope", "the ferryman's dice on a barrel"),
        place("Farm", -690, -180, 2, "farm", "a dovecote", "a cow shed barred from inside"),
        place("Watchtower", -480, 190, 3, "tower", "a timber tower with a beacon", "arrows in the door"),
        place("Toll bridge", -232, -50, 3, "yard", "a toll gate and flags", "the chain cut with an axe", 38),
        place("Chapel", -60, 210, 2, "chapel", "a slim spire", "offerings for a safe road"),
        place("Mill", 40, -175, 3, "works", "windmill sails", "one sail torn off"),
        place("Customs house", 290, 200, 4, "works", "a stone tower with the king's banner", "seized goods, tagged"),
        place("Inn yard", 480, 80, 4, "farm", "a lit sign and smoke", "a table of cards mid-hand", 55),
        place("Robbers' camp", 620, -120, 2, "camp", "a thin smoke in the trees", "a camp still warm"),
        place("Gatehouse", 890, 0, 3, "tower", "an arch across the road", "the portcullis jammed half down", 34),
        place("Ambushed wagons", 130, 90, 2, "yard", "a wagon on its side", "an ambush that went wrong", 30),
        place("Shepherd's gate", -610, 610, 1, "camp", "a gate on the skyline", "a flock bell on the post"),
        place("Old ford village", -460, -640, 2, "village", "a church stump and roofs", "doors marked with chalk"),
        place("Beech hangers", 10, 620, 1, "camp", "a red beech crown", "a hunter's hide"),
        place("Stone quarry", 150, -640, 2, "quarry", "a crane on the lip", "blocks cut for the king"),
        place("Vineyard", 360, 520, 2, "farm", "rows up the slope", "the press still full"),
        place("Smuggler's gap", 720, -560, 2, "stones", "a split rock", "bales hidden under turf"),
        place("Post station", 700, 210, 3, "farm", "a horse vane", "letters never sent"),
        place("Way-stone circle", -720, 330, 2, "stones", "a ring of tall stones", "someone digs under one"),
        place("Gibbet hill", -420, -250, 1, "stones", "the gibbet", "crows and a torn notice"),
        place("Burnt manor", -520, 420, 3, "ruin", "two chimneys without a house", "silver melted in the ash", 55),
        place("Tile works", 340, -330, 2, "works", "a squat kiln", "rows of unfired tiles"),
        place("Lower hamlet", -80, -420, 2, "village", "smoke from one house", "a child's cart in the lane", 60),
        place("Hill fort", 180, 310, 3, "ruin", "an earth ring on the height", "new stakes in old banks", 50),
        place("Charcoal burners", 820, -330, 1, "camp", "columns of smoke", "one kiln unattended"),
        place("Drovers' inn ruin", -780, -460, 1, "ruin", "a gable end", "a strongbox dragged away"),
        place("Lime cross", 560, 640, 1, "chapel", "a white cross", "a fresh grave"),
    ],
    "exits": exits(("Ferry landing", -985, 100), ("Shepherd's path", -640, 960), ("Old ford", -500, -960), ("Beech path", -20, 970),
                   ("Quarry track", 160, -975), ("Vineyard stairs", 440, 960), ("Smuggler's cut", 800, -890), ("Post road", 985, -15)),
    "roads": [ROAD],
    "mix": {"oak": 19, "bush": 24, "hedge": 16, "fence": 10, "boulder": 7, "way_stone": 4, "broken_wall": 7, "cart": 3, "woodpile": 4, "pine": 6},
    "colour": {"low": (124, 132, 70), "high": (156, 144, 94)},
}

MAPS = {"abbey": ABBEY, "salt_mine": MINE, "kings_road": KINGS}

axis = np.arange(SIZE // CELL, dtype=np.float32) * CELL - HALF
X, Z = axis[None, :], axis[:, None]


def along(points, step=4):
    line = resampled_line(points, step, 20)
    return line, np.linspace(0, 1, len(line))


def shape(d, noise):
    """The land alone, from the features of a description."""
    h = d["base"] + 2.2 * noise(140) + .7 * noise(48) + .2 * noise(14)
    warp = noise(110)
    hills = np.zeros_like(h)
    for points, tall, wide in d["ridges"]:
        line, _ = along(points)
        away, _ = nearest(line, np.zeros(len(line)), wide * 1.6)
        rise = tall * (1 - smooth(0, wide, np.minimum(away, 9999) * (1 + .18 * warp)))
        hills = np.maximum(hills, rise * (1 + .12 * noise(70)))
    for x, z, rx, rz, tall in d["domes"]:
        q = np.hypot((X - x) / rx, (Z - z) / rz) * (1 + .12 * warp)
        hills = np.maximum(hills, tall * (1 - smooth(0, 1.25, q)))
    h = h + hills
    # Hillsides break into steps of rock with ledges; where the rock is soft the slope stays whole.
    tall = d["crags"]
    gz, gx = np.gradient(gaussian_filter(h, 4), CELL)
    step = h / tall + .4 * noise(130) + .1 * noise(28)
    cut = (np.floor(step) + smooth(.66, .94, step - np.floor(step)) - step) * tall
    h = h + cut * smooth(.12, .28, np.hypot(gx, gz)) * smooth(-.8, 0, noise(190))
    # Gullies on the flanks, so that no long slope is one clean plane.
    h = h - 2.6 * smooth(.55, .95, 1 - np.abs(noise(95))) * smooth(.1, .25, np.hypot(gx, gz))
    for x, z, rings in d["pits"]:
        for rx, rz, deep in rings:
            q = np.hypot((X - x) / rx, (Z - z) / rz) * (1 + .05 * noise(60))
            bench = 1 - smooth(.90, 1.0, q)
            # The outer ring also levels the ground it lies in.
            if (rx, rz, deep) == rings[0]:
                level = d["base"] + 2
                w = 1 - smooth(1.0, 1.45, q)
                h = h * (1 - w) + (level + .5 * noise(40)) * w
            h = h - deep * bench
    # The edge of the map is closed by high rock.
    edge = np.maximum(np.abs(X), np.abs(Z)) + 14 * noise(80)
    h = h + d["rim"] * smooth(HALF - 34, HALF - 6, edge) + 8 * smooth(HALF - 90, HALF - 40, edge)

    water = np.full(h.shape, np.nan, np.float32)
    for points, top, bottom, half in d["rivers"]:
        line, share = along(points, 3)
        away, level = nearest(line, top + (bottom - top) * share, 140)
        banks = level + .7 + np.maximum(0, away - half - 3) * .16
        w = 1 - smooth(half + 12, half + 95, away)
        w = np.where(np.isfinite(water), 0, w)          # banks never fill an earlier river
        h = h * (1 - w) + np.clip(h, level + .7, banks) * w
        h = np.where(away < half, level - 2.0 + 2.3 * smooth(half * .55, half, away), h)
        water = np.where(away < half + 1.5, level, water)
    river = np.isfinite(water)
    for x, z, rx, rz, level in d["lakes"]:
        q = np.hypot((X - x) / rx, (Z - z) / rz) * (1 + .14 * noise(55))
        shore = level + .6 + np.maximum(0, q - 1) * min(rx, rz) * .12
        w = 1 - smooth(1.05, 1.7, q)
        h = h * (1 - w) + np.clip(h, level + .5, shore) * w
        h = np.where(q < 1, level + .25 - 2.4 * smooth(0, .45, 1 - q), h)
        water = np.where(q < 1.06, level, water)
    return h.astype(np.float32), water, river


def level_grounds(d, h, water, river):
    """A level ground under every place, with a long gentle foot. Islands stand just above the water."""
    levels = []
    for p in d["places"]:
        dist = np.hypot(X - p["x"], Z - p["z"])
        core = dist < p["r"] * .8
        level = float(np.median(h[core & ~river]))
        wet = water[(dist < p["r"]) & ~river]
        if np.isfinite(wet).any():
            level = max(level, float(np.nanmax(wet)) + .7)
        w = 1 - smooth(p["r"] * .85, p["r"] * 1.55, dist)
        w = np.where(river, 0, w)
        h = h * (1 - w) + level * w
        water = np.where((dist < p["r"] * .9) & ~river, np.nan, water)
        levels.append(level)
    for p in d["exits"] + STARTS:
        dist = np.hypot(X - p["x"], Z - p["z"])
        level = float(np.median(h[dist < 14]))
        w = 1 - smooth(10, 42, dist)
        h = h * (1 - w) + level * w
    return h.astype(np.float32), water.astype(np.float32), levels


def find_paths(d, h, water):
    """Ways that join every place, start and way out to its neighbours, over the gentlest ground."""
    step = 4
    low, wet = h[::step, ::step], np.isfinite(water[::step, ::step])
    n = len(low)
    at = np.arange(n * n).reshape(n, n)
    i, j, cost = [], [], []
    for a, b in ((0, 1), (1, 0), (1, 1), (1, -1)):
        one = np.s_[:n - a, max(0, -b):n - max(0, b)]
        two = np.s_[a:, max(0, b):n - max(0, -b)]
        far = step * CELL * math.hypot(a, b)
        slope = np.abs(low[one] - low[two]) / far
        price = far * (1 + 6 * slope + 60 * np.maximum(0, slope - .35) + 3 * (wet[one] | wet[two]))
        i.append(at[one].ravel()), j.append(at[two].ravel()), cost.append(price.ravel())
    i, j, cost = map(np.concatenate, (i, j, cost))
    net = coo_matrix((np.r_[cost, cost], (np.r_[i, j], np.r_[j, i])), shape=(n * n,) * 2).tocsr()
    ends = [(p["x"], p["z"]) for p in d["places"] + d["exits"] + STARTS]
    node = [int(at[min(n - 1, round((z + HALF) / CELL / step)), min(n - 1, round((x + HALF) / CELL / step))]) for x, z in ends]
    far, before = dijkstra(net, indices=node, return_predecessors=True)
    between = far[:, node]
    tree = minimum_spanning_tree(np.triu(between + 1e-3, 1)).toarray() > 0
    for k in range(len(node)):                      # a second and third way, so that one blocked path shuts nobody in
        for other in np.argsort(between[k])[1:4 if k < len(d["places"]) else 3]:
            tree[min(k, other), max(k, other)] = True
    lines = [resampled_line(road, 2, 25) for road in d["roads"]]
    main = len(lines)
    for a, b in zip(*np.nonzero(tree)):
        way, now = [], node[b]
        while now != node[a] and now >= 0:
            way.append((now % n * step * CELL - HALF, now // n * step * CELL - HALF))
            now = before[a, now]
        if len(way) > 1:
            lines.append(resampled_line([ends[b], *way, ends[a]], 2, 9))
    return lines, main


def grade(h, water, lines):
    """Makes every path walkable: nowhere steeper than 2 in 5, and a ford where it crosses water."""
    for steep in (.40, .36, .36):
        points, levels = [], []
        for line in lines:
            r, c = index(line)
            ground = gaussian_filter1d(h[r, c].astype(float), 3, mode="nearest")
            ford = water[r, c] - .35
            ground = np.where(np.isfinite(ford), np.maximum(ford, np.minimum(ground, ford + .1)), ground)
            far = np.r_[0, np.cumsum(np.hypot(*np.diff(line, axis=0).T))]
            under = np.minimum(np.minimum.accumulate(ground - steep * far) + steep * far,
                               np.minimum.accumulate((ground + steep * far)[::-1])[::-1] - steep * far)
            over = np.maximum(np.maximum.accumulate(ground + steep * far) - steep * far,
                              np.maximum.accumulate((ground - steep * far)[::-1])[::-1] + steep * far)
            points.append(line)
            levels.append((under + over) / 2)
        points, levels = np.concatenate(points), np.concatenate(levels)
        away, _ = nearest(points, np.zeros(len(points)), 16)
        r, c = np.nonzero(away < land.FAR)
        dist, k = cKDTree(points).query(np.stack([c, r], 1) * float(CELL) - HALF, k=6)
        weight = 1 / (dist + .5) ** 3
        level = (levels[k] * weight).sum(1) / weight.sum(1)
        w = 1 - smooth(3.5, 13, dist[:, 0])
        h[r, c] = h[r, c] * (1 - w) + level * w
    return h


def box_walls(x, z, turn, w, dp, tall, rng, gaps):
    """A room: four walls with doors and, in ruins, breaches."""
    cos, sin = math.cos(turn), math.sin(turn)
    out = []
    for side, (long, off) in enumerate(((w, dp), (w, -dp), (dp, w), (dp, -w))):
        door = rng.uniform(-long * .4, long * .4) if side in gaps else None
        parts = [(-long, long)] if door is None else [(-long, door - 1.3), (door + 1.3, long)]
        for a, b in parts:
            if b - a < .6:
                continue
            mid, half = (a + b) / 2, (b - a) / 2
            u, v, t = (mid, off, turn) if side < 2 else (off, mid, turn + math.pi / 2)
            out.append(("wall", x + u * cos - v * sin, z + u * sin + v * cos, t, half, .4, tall))
    return out


def furnish(d, h, water, rng):
    """In every place: houses, a landmark, the shape that its kind has, things left around and loot."""
    things, loot, floors, doors, rooms = [], [], [], [], []   # rooms of all places: neighbours may overlap
    plans = {"abbey": (16, 11, 9, 5), "village": (24, 8, 6, 3.6), "farm": (9, 10, 7, 3.6), "works": (8, 9, 7, 4),
             "camp": (7, 4.5, 4, 2), "ruin": (8, 9, 7, 2.4), "tower": (4, 6, 5, 3), "chapel": (4, 7, 5, 4),
             "yard": (6, 6, 5, 2.6), "stones": (3, 4.5, 4, 1.8), "quarry": (4, 6, 4.5, 2.6)}
    dry = lambda x, z: not water[index([(x, z)])][0] > h[index([(x, z)])][0]

    def clear(x, z, reach):
        return all(math.hypot(x - u, z - v) > s + reach for u, v, s in rooms)

    def thing(kind, x, z, turn=0.0):
        if dry(x, z) and clear(x, z, THINGS[kind][0] * .7):
            things.append((kind, x, z, turn, *THINGS[kind][:3]))

    def ring(kind, p, share, every, turn_by=math.pi / 2, gaps=4):
        """A circle of things round a place, open on `gaps` sides."""
        q = p["r"] * share
        n = max(6, int(2 * math.pi * q / every))
        for k in range(n):
            a = 2 * math.pi * k / n
            if (k * gaps * 2 // n) % 2 == 0 or gaps == 0 or k % 3:
                thing(kind, p["x"] + q * math.cos(a), p["z"] + q * math.sin(a), a + turn_by)

    for p in d["places"]:
        count, wide, deep, tall = plans[p["kind"]]
        high = {"tower": 26, "abbey": 24, "works": 16, "chapel": 14}.get(p["kind"], 11)
        half = 3 if high > 20 else 2
        things.append(("landmark", p["x"], p["z"], .2, half, half, high))  # what one steers by
        rooms.append((p["x"], p["z"], 5))
        before = len(rooms)
        turn0 = rng.uniform(0, math.pi)
        if p["kind"] == "abbey":                    # the broken nave: one great hall round its tower
            things += box_walls(p["x"], p["z"], 0, 17, 32, 12, rng, {0, 1, 2, 3})
            floors.append([(p["x"] + u, p["z"] + v) for u, v in ((-17, -32), (17, -32), (17, 32), (-17, 32))])
            doors += [(p["x"] + u, p["z"] + v) for u, v in ((0, 34), (0, -34), (19, 0), (-19, 0))]
            loot += [(p["x"] + u, p["z"] + v, p["tier"], p["name"]) for u, v in ((-11, 22), (11, -22), (-11, -14), (11, 14))]
            rooms[-1] = (p["x"], p["z"], 37)
        for _ in range(900):
            if len(rooms) - before >= count:
                break
            a, q = rng.uniform(0, 2 * math.pi), p["r"] * math.sqrt(rng.uniform(.03, .85))
            x, z = p["x"] + q * math.cos(a), p["z"] + q * math.sin(a)
            w, dp = wide * rng.uniform(.75, 1.25) / 2, deep * rng.uniform(.75, 1.25) / 2
            size = math.hypot(w, dp)
            reach = size + 1
            if not all(dry(x + a * reach, z + b * reach) for a, b in ((0, 0), (1, 1), (1, -1), (-1, 1), (-1, -1))) or any(math.hypot(x - u, z - v) < size + s + 1.2 for u, v, s in rooms):
                continue
            rooms.append((x, z, size))
            turn = turn0 + rng.choice([0, math.pi / 2]) + rng.normal(0, .08)
            gaps = set(rng.choice(4, 2 if p["kind"] not in ("ruin", "camp", "stones") else 3, replace=False).tolist())
            things += box_walls(x, z, turn, w, dp, tall * rng.uniform(.8, 1.15), rng, gaps)
            cos, sin = math.cos(turn), math.sin(turn)
            doors += [(x + u * cos - v * sin, z + u * sin + v * cos) for u, v in ((0, dp + 1.5), (0, -dp - 1.5), (w + 1.5, 0), (-w - 1.5, 0))]
            floors.append([(x + u * cos - v * sin, z + u * sin + v * cos) for u, v in ((-w, -dp), (w, -dp), (w, dp), (-w, dp))])
            for _ in range(1 + (p["tier"] > 3)):
                u, v = rng.uniform(-w + 1.1, w - 1.1), rng.uniform(-dp + 1.1, dp - 1.1)
                loot.append((x + u * cos - v * sin, z + u * sin + v * cos, p["tier"], p["name"]))
        if p["kind"] == "stones":
            ring("way_stone", p, .8, 7, gaps=0)
        elif p["kind"] == "farm":
            ring("fence", p, 1.02, 13)
        elif p["kind"] in ("tower", "abbey"):
            ring("broken_wall", p, 1.0, 10)
        elif p["kind"] == "camp":
            ring("cart", p, .9, 9)
        elif p["kind"] == "quarry":
            ring("crag", p, 1.05, 8, gaps=3)
        if p["kind"] in ("abbey", "ruin"):          # rows of pillars
            long = p["r"] * .55
            for u in np.arange(-long, long + 1, 7):
                for v in (-7, 7):
                    cos, sin = math.cos(turn0), math.sin(turn0)
                    thing("way_stone", p["x"] + u * cos - v * sin, p["z"] + u * sin + v * cos)
        kinds = ["barrels", "cart", "woodpile", "broken_wall", "fence", "bush"]
        for _ in range(int(p["r"] ** 2 / 28)):
            a, q = rng.uniform(0, 2 * math.pi), p["r"] * 1.15 * math.sqrt(rng.uniform(0, 1))
            x, z = p["x"] + q * math.cos(a), p["z"] + q * math.sin(a)
            kind = kinds[rng.integers(len(kinds))]
            thing(kind, x, z, rng.uniform(0, math.pi))
    for kind, a, b, every, tall in d["rows"]:
        long = math.dist(a, b)
        for k in range(int(long / every) + 1):
            x, z = (a[i] + (b[i] - a[i]) * k * every / long for i in (0, 1))
            if kind == "landmark":
                things.append((kind, x, z, math.atan2(b[1] - a[1], b[0] - a[0]), 2.5, 2.5, tall))
            else:
                off = 5 if k % 2 else -5
                thing(kind, x - off * (b[1] - a[1]) / long, z + off * (b[0] - a[0]) / long)
    return things, loot, floors, doors


def scatter(d, h, water, noise, rng):
    """Cover over the whole land: woods, rock fields, hedges and remains, thicker in some parts than in others."""
    spacing = d["spacing"]
    m = int(SIZE / spacing)
    q, p = np.meshgrid(np.arange(m), np.arange(m))
    wood, stony = noise(120), noise(90)
    gz, gx = np.gradient(h, CELL)
    slope = np.hypot(gx, gz)
    x = ((q + rng.uniform(.1, .9, q.shape)) * spacing - HALF).ravel()
    z = ((p + rng.uniform(.1, .9, p.shape)) * spacing - HALF).ravel()
    r, c = index(np.stack([x, z], 1))
    keep = ~(np.nan_to_num(water, nan=-1e9)[r, c] > h[r, c] - .1)
    for one in d["places"]:
        keep &= np.hypot(x - one["x"], z - one["z"]) > one["r"] * 1.05
    names = list(d["mix"])
    chance = np.array([d["mix"][n] for n in names], float)
    chance /= chance.sum()
    things = []
    for k in np.flatnonzero(keep):
        here = [rng.choice(names, p=chance)]
        dense = wood[r[k], c[k]]
        if dense > .35:                             # a grove
            trees = [n for n in ("oak", "pine", "dead_tree") if n in names]
            here += [rng.choice(trees + ["bush"]) for _ in range(int(1 + 2.5 * min(dense, 2)))]
        if stony[r[k], c[k]] > .9 or slope[r[k], c[k]] > .55:
            here += ["crag" if slope[r[k], c[k]] > .4 else "boulder", "boulder"]
        if len(here) == 1 and rng.random() < .55:
            here.append("bush")
        for i, name in enumerate(here):
            u, v = (x[k], z[k]) if not i else (x[k] + rng.uniform(-6, 6), z[k] + rng.uniform(-6, 6))
            turn = rng.uniform(0, math.pi)
            if name in ("hedge", "fence"):           # along the contour
                turn = math.atan2(gz[r[k], c[k]], gx[r[k], c[k]]) + math.pi / 2
            things.append((str(name), u, v, turn, *THINGS[name][:3]))
    return things


def raster(things, res, grow=0.0):
    """Height of what stands on each square of `res` metres, and which squares a body can't enter."""
    n = int(SIZE / res)
    tall, solid, kind = np.zeros((n, n), np.float32), np.zeros((n, n), bool), np.zeros((n, n), np.uint8)
    names = list(THINGS)
    for name, x, z, turn, hw, hd, high in things:
        w, dp = hw + grow, max(hd + grow, res * .72)
        w = max(w, res * .72)
        k = int(math.hypot(w, dp) / res) + 2
        c0, r0 = int((x + HALF) / res), int((z + HALF) / res)
        cols, rows = np.arange(max(0, c0 - k), min(n, c0 + k + 1)), np.arange(max(0, r0 - k), min(n, r0 + k + 1))
        dx = (cols + .5) * res - HALF - x
        dz = ((rows + .5) * res - HALF - z)[:, None]
        cos, sin = math.cos(turn), math.sin(turn)
        on = (np.abs(dx * cos + dz * sin) <= w) & (np.abs(dz * cos - dx * sin) <= dp)
        if not on.any():
            continue
        where = np.ix_(rows, cols)
        tall[where] = np.where(on, np.maximum(tall[where], high), tall[where])
        kind[where] = np.where(on, names.index(name) + 1, kind[where])
        if THINGS[name][3]:
            solid[where] |= on
    return tall, solid, kind


def fine_heights(a):
    """The ground every half metre: two flat triangles per square of 2 m, as the simulation has it."""
    k = int(CELL / FINE)
    a = np.pad(a, ((0, 1), (0, 1)), mode="edge")
    low, east, north, far = a[:-1, :-1], a[:-1, 1:], a[1:, :-1], a[1:, 1:]
    n = len(low) * k
    out = np.empty((n, n), np.float32)
    for i in range(k):
        for j in range(k):
            v, u = (i + .5) / k, (j + .5) / k
            out[i::k, j::k] = (low + u * (east - low) + v * (far - east)) if u >= v else (low + u * (far - north) + v * (north - low))
    return out


def walkable(h, water, solid):
    """Which points are joined on foot. A step goes to one of the four neighbours, both ways: no drops, no jumps."""
    g = fine_heights(h)
    k = int(CELL / FINE)
    wet = np.repeat(np.repeat(np.nan_to_num(water, nan=-1e9), k, 0), k, 1)
    free = ~solid & (g > wet - WADE)
    n = len(g)
    net = np.zeros((2 * n - 1, 2 * n - 1), bool)
    net[::2, ::2] = free
    net[::2, 1::2] = free[:, :-1] & free[:, 1:] & (np.abs(np.diff(g, axis=1)) < STEP)
    net[1::2, ::2] = free[:-1] & free[1:] & (np.abs(np.diff(g, axis=0)) < STEP)
    groups, _ = label(net)
    return groups[::2, ::2].copy()


def at_fine(x, z):
    n = int(SIZE / FINE)
    return min(n - 1, max(0, int((z + HALF) / FINE))), min(n - 1, max(0, int((x + HALF) / FINE)))


def sight(h, water, tall, rng, count=1500, rays=16):
    """How far one sees a standing person, from random dry spots in every direction (metres)."""
    ground = np.repeat(np.repeat(np.maximum(h, np.nan_to_num(water, nan=-1e9)), 2, 0), 2, 1)   # every metre
    top = ground + tall
    n = len(ground)
    spots = rng.uniform(80, SIZE - 80, (count * 3, 2)).astype(int)
    spots = spots[tall[spots[:, 1], spots[:, 0]] == 0][:count]
    turn = np.linspace(0, 2 * math.pi, rays, endpoint=False)
    far = np.arange(2, 601, 2)
    c = np.clip(np.rint(spots[:, None, None, 0] + far[None, None] * np.cos(turn)[None, :, None]), 0, n - 1).astype(np.int32)
    r = np.clip(np.rint(spots[:, None, None, 1] + far[None, None] * np.sin(turn)[None, :, None]), 0, n - 1).astype(np.int32)
    eye = ground[spots[:, 1], spots[:, 0]][:, None, None] + 1.65
    block = np.maximum.accumulate((top[r, c] - eye) / far, axis=2)
    block = np.concatenate([np.full((*block.shape[:2], 1), -1e9), block[:, :, :-1]], 2)
    hidden = (ground[r, c] + 1.5 - eye) / far <= block
    first = np.where(hidden.any(2), far[hidden.argmax(2)], far[-1])
    return {"median_m": float(np.median(first)), "share_over_150_m": round(float((first > 150).mean()), 3)}


def nearby_things(things, groups, main, rng):
    """Share of walkable spots with three things or more within 20 m, the measure of the plan."""
    at = rng.uniform(-HALF + 60, HALF - 60, (12000, 2))
    rows, cols = ((at[:, 1] + HALF) / FINE).astype(int), ((at[:, 0] + HALF) / FINE).astype(int)
    at = at[groups[rows, cols] == main]
    found = cKDTree([(t[1], t[2]) for t in things]).query_ball_point(at, 20, return_length=True)
    return round(float((found >= 3).mean()), 3)


def build(key, d):
    land.measure(SIZE)
    noise, rng = Noise(d["seed"]), np.random.default_rng(d["seed"])
    h, water, river = shape(d, noise)
    h, water, _ = level_grounds(d, h, water, river)
    lines, main_roads = find_paths(d, h, water)
    h = grade(h, water, lines)
    h = np.round(h, 2)
    things, loot, floors, doors = furnish(d, h, water, rng)
    things += scatter(d, h, water, noise, rng)

    # Paths stay open: what is scattered on one goes, and walls get a breach where a path meets them.
    path = np.concatenate(lines)
    tree = cKDTree(path)
    keep_clear = cKDTree([(x, z) for x, z, *_ in loot] + [(p["x"], p["z"]) for p in STARTS + d["exits"]] + doors)
    kept = []
    for t in things:
        if t[0] not in ("wall", "landmark"):
            reach = max(t[4], t[5])
            if tree.query((t[1], t[2]))[0] < 2.2 + reach or keep_clear.query((t[1], t[2]))[0] < 1.6 + reach:
                continue
        kept.append(t)
    things = kept
    tall, solid, kind = raster(things, FINE, .15)
    path_mask = np.zeros(solid.shape, bool)
    fine_path = np.concatenate([resampled_line(line, .4, 0) for line in lines])
    cells = np.clip(((fine_path + HALF) / FINE).astype(int), 0, len(solid) - 1)
    path_mask[cells[:, 1], cells[:, 0]] = True
    path_mask = binary_dilation(path_mask, iterations=3)
    solid &= ~path_mask
    tall[path_mask], kind[path_mask] = 0, 0

    # Loot lies on free ground; a spot under a wall or the landmark is left out.
    loot = [s for s in loot if not solid[at_fine(s[0], s[1])]]
    # The spot that stands for a place: the free point nearest its middle.
    free_r, free_c = np.nonzero(~solid[::4, ::4])
    free = cKDTree(np.stack([free_c, free_r], 1) * 4 * FINE - HALF + FINE / 2)

    def spot(x, z):
        u, v = free.data[free.query((x, z))[1]]
        return float(u), float(v)

    groups = walkable(h, water, solid)
    goals = [("place " + p["name"], *spot(p["x"], p["z"])) for p in d["places"]]
    goals += [("way out " + p["name"], *spot(p["x"], p["z"])) for p in d["exits"]]
    goals += [(f"loot in {name}", x, z) for x, z, _, name in loot]
    starts = [groups[at_fine(*spot(p["x"], p["z"]))] for p in STARTS]
    main = int(np.bincount(groups[::8, ::8].ravel())[1:].argmax()) + 1
    lost = [name for name, x, z in goals if any(groups[at_fine(x, z)] != s or s == 0 for s in starts)]
    dry = np.repeat(np.repeat(~(np.nan_to_num(water, nan=-1e9) > h), 4, 0), 4, 1)
    open_land = dry & ~solid

    def apart(mode):
        pts = [(STARTS[i]["x"], STARTS[i]["z"]) for i in STARTS_USED[mode]]
        return round(min(math.dist(a, b) for i, a in enumerate(pts) for b in pts[i + 1:]))

    # Sight is measured on the metre: a square is as high as what stands in any of its four halves.
    tall_m = tall.reshape(SIZE, 2, SIZE, 2).max((1, 3))
    check = {
        "starts": len(STARTS), "places": len(d["places"]), "ways_out": len(d["exits"]), "loot_spots": len(loot),
        "goals_checked_from_every_start": len(goals), "out_of_reach": lost,
        "walkable_share_of_dry_open_ground_joined_to_starts": round(float((groups[open_land] == main).mean()), 3),
        "steepest_step_allowed_m": STEP,
        "three_things_within_20_m": nearby_things(things, groups, main, rng),
        "sight_of_a_person": sight(h, water, tall_m, np.random.default_rng(5)),
        "sight_over_bare_land": sight(h, water, np.zeros_like(tall_m), np.random.default_rng(5)),
        "nearest_other_start_m": {m: apart(m) for m in STARTS_USED},
        "height_m": [round(float(h.min()), 1), round(float(h.max()), 1)],
        "things": len(things), "path_km": round(sum(float(np.hypot(*np.diff(l, axis=0).T).sum()) for l in lines) / 1000, 1),
    }
    return {"h": h, "water": water, "lines": lines, "main_roads": main_roads, "things": things, "loot": loot,
            "kind": kind, "floors": floors, "check": check}


def font(size, bold=False):
    try:
        return ImageFont.truetype(f"DejaVuSans{'-Bold' if bold else ''}.ttf", size)
    except OSError:
        return ImageFont.load_default(size)


def picture(d, m, px=2048):
    """Hillshaded view from above, north up, one pixel a metre."""
    big = lambda a: np.asarray(Image.fromarray(a.astype(np.float32), "F").resize((px, px), Image.BILINEAR))
    h = big(m["h"])
    water = np.repeat(np.repeat(np.nan_to_num(m["water"], nan=-1e9), 2, 0), 2, 1)
    gz, gx = np.gradient(h, SIZE / px)
    light = np.clip((1 + 1.6 * (gx * .6 - gz * .6)) / np.sqrt(1 + 2.56 * (gx * gx + gz * gz)), .25, 1.45)
    low, high = np.percentile(h, [3, 92])
    t = smooth(low, high, h)[..., None]
    colour = np.array(d["colour"]["low"]) * (1 - t) + np.array(d["colour"]["high"]) * t
    steep = smooth(.65, 1.0, np.hypot(gx, gz))[..., None]
    colour = colour * (1 - steep) + np.array((128, 118, 106)) * steep
    colour = colour * light[..., None]
    colour[(h / 4).astype(int) != (np.roll(h, 1, 0) / 4).astype(int)] *= .9
    deep = smooth(0, 2, water - h)[..., None]
    wet = water > h
    colour[wet] = (np.array((112, 150, 158)) * (1 - deep) + np.array((46, 88, 112)) * deep)[wet]
    img = Image.fromarray(np.clip(colour[::-1], 0, 255).astype(np.uint8))
    to = lambda x, z: ((x + HALF) * px / SIZE, (HALF - z) * px / SIZE)
    yards = Image.new("L", img.size, 0)
    draw = ImageDraw.Draw(yards)
    for p in d["places"]:
        u, v = to(p["x"], p["z"])
        q = p["r"] * px / SIZE
        draw.ellipse([u - q, v - q, u + q, v + q], fill=120)
    yards = np.asarray(yards.filter(ImageFilter.GaussianBlur(9)), float)[..., None] / 255
    yards[wet[::-1]] = 0
    img = Image.fromarray((np.array(img) * (1 - yards) + np.array((190, 158, 112)) * yards).astype(np.uint8))
    draw = ImageDraw.Draw(img)
    for i, line in enumerate(m["lines"]):
        main = i < m["main_roads"]
        draw.line([to(*p) for p in line], fill=(214, 182, 128) if main else (188, 158, 116), width=8 if main else 3, joint="curve")
    for floor in m["floors"]:
        draw.polygon([to(*p) for p in floor], fill=(138, 82, 58))
    # What stands on the land, from the same squares as the checks.
    names = list(THINGS)
    kind = np.asarray(Image.fromarray(m["kind"]).resize((px, px), Image.NEAREST))[::-1]
    pixels = np.array(img)
    for i, name in enumerate(names):
        pixels[kind == i + 1] = THINGS[name][4]
    img = Image.fromarray(pixels)
    draw = ImageDraw.Draw(img)
    for name, x, z, turn, *_ in m["things"]:        # crowns, which hide nothing from a walking body
        if name in ("oak", "pine"):
            u, v = to(x, z)
            q = (2.6 + turn % 1) * px / SIZE * (1 if name == "oak" else .8)
            draw.ellipse([u - q, v - q, u + q, v + q], fill=THINGS[name][4])
            draw.ellipse([u - q * .7, v - q * .8, u + q * .2, v + q * .1], fill=tuple(c + 22 for c in THINGS[name][4]))
    for x, z, tier, _ in m["loot"]:
        u, v = to(x, z)
        draw.ellipse([u - 2, v - 2, u + 2, v + 2], fill=(255, 214, 40) if tier < 4 else (255, 96, 40))
    for i, p in enumerate(STARTS):
        u, v = to(p["x"], p["z"])
        draw.ellipse([u - 17, v - 17, u + 17, v + 17], fill=(178, 34, 34), outline="white", width=3)
        draw.text((u, v), str(i + 1), fill="white", font=font(19, True), anchor="mm")
    taken = []

    def write(x, z, words, size, fill, below):
        u, v = to(x, z)
        f = font(size, True)
        for dy in (below, -below, below + 26, -below - 26, below + 52, -below - 52, below + 78):
            box = draw.textbbox((u, v + dy), words, font=f, anchor="mm")
            shift = max(0, 6 - box[0]) - max(0, box[2] - px + 6)
            box = (box[0] + shift, box[1], box[2] + shift, box[3])
            if not any(box[0] < b[2] and box[2] > b[0] and box[1] < b[3] and box[3] > b[1] for b in taken):
                break
        taken.append(box)
        draw.text((u + shift, v + dy), words, font=f, fill=fill, anchor="mm", stroke_width=3, stroke_fill=(20, 16, 12))

    for p in d["exits"]:
        u, v = to(p["x"], p["z"])
        draw.rectangle([u - 13, v - 13, u + 13, v + 13], fill=(36, 160, 88), outline="white", width=3)
        write(p["x"], p["z"], "OUT: " + p["name"], 21, (150, 255, 180), 30)
    for p in sorted(d["places"], key=lambda p: -p["tier"]):
        write(p["x"], p["z"], f"{p['name']} · {p['tier']}", 26 if p["tier"] >= 4 else 22,
              (255, 190, 140) if p["tier"] >= 4 else (255, 244, 216), min(p["r"], 40))
    for step, (words, ring) in enumerate(d.get("flood", [])):
        x, z, rings = d["pits"][0]
        rx, rz, _ = rings[ring]
        for a in range(0, 360, 6):
            draw.arc([*to(x - rx * .9, z + rz * .9), *to(x + rx * .9, z - rz * .9)], a, a + 3, fill=(90, 190, 255), width=5)
    # Title above the map, key and scale below it.
    top, foot = 84, 66
    sheet = Image.new("RGB", (px, px + top + foot), (24, 20, 16))
    sheet.paste(img, (0, top))
    draw = ImageDraw.Draw(sheet)
    c = m["check"]
    draw.text((20, 28), d["name"] + "   ·   2 × 2 km, draft", font=font(34, True), fill=(245, 232, 200), anchor="lm")
    note = d["note"] if not d.get("flood") else d["note"] + " (dashed blue)"
    draw.text((20, 64), note, font=font(19), fill=(200, 190, 170), anchor="lm")
    words = ("red: start · green: way out · yellow / orange dot: loot (orange tier 4+) · number after a name: tier · contours 4 m")
    draw.text((20, px + top + 20), words, font=font(19), fill=(225, 215, 190), anchor="lm")
    words = (f"{c['places']} places, {c['loot_spots']} loot spots · median sight to a person {c['sight_of_a_person']['median_m']:.0f} m"
             f" (bare land {c['sight_over_bare_land']['median_m']:.0f} m)")
    draw.text((20, px + top + 47), words, font=font(19), fill=(225, 215, 190), anchor="lm")
    u, v = px - 240, px + top + 46
    draw.line([(u, v), (u + 200 * px / SIZE, v)], fill="white", width=6)
    draw.text((u + 100 * px / SIZE, v - 20), "200 m", font=font(20, True), fill="white", anchor="mm")
    return sheet


def main():
    a = argparse.ArgumentParser()
    a.add_argument("out", type=pathlib.Path)
    a.add_argument("--picture", type=pathlib.Path, help="where the picture of all maps goes")
    a.add_argument("--only", default=",".join(MAPS))
    args = a.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    shots, bad = [], []
    for key in args.only.split(","):
        d = MAPS[key]
        m = build(key, d)
        img = picture(d, m)
        img.save(args.out / f"{key}.png", optimize=True)
        shots.append(img)
        heights = np.round(m["h"] * 100).astype(np.int32)
        np.savez_compressed(args.out / f"{key}-heights.npz", height_cm=heights, water_m=m["water"], cell_m=CELL)
        r1 = lambda v: round(float(v), 1)
        layout = {
            "status": "draft", "name": d["name"], "size_m": SIZE, "places": d["places"], "exits": d["exits"],
            "starts": STARTS, "starts_used": STARTS_USED,
            "loot": [{"x": r1(x), "z": r1(z), "tier": t, "place": p} for x, z, t, p in m["loot"]],
            "paths": [[[r1(x), r1(z)] for x, z in line[::3]] for line in m["lines"]],
            "things": [[t[0], r1(t[1]), r1(t[2]), round(float(t[3]), 2), r1(t[4]), r1(t[5]), r1(t[6])] for t in m["things"]],
            "check": m["check"],
        }
        (args.out / f"{key}.json").write_text(json.dumps(layout, separators=(",", ":")))
        print(key, json.dumps(m["check"]), f"heights crc {zlib.crc32(heights.tobytes()):08x}")
        bad += [f"{key}: {name}" for name in m["check"]["out_of_reach"]]
    if args.picture:
        args.picture.parent.mkdir(parents=True, exist_ok=True)
        side, gap = 1400, 12
        tall = round(side * shots[0].height / shots[0].width)
        all_of = Image.new("RGB", (side * len(shots) + gap * (len(shots) - 1), tall), (240, 236, 226))
        for i, img in enumerate(shots):
            all_of.paste(img.resize((side, tall), Image.LANCZOS), (i * (side + gap), 0))
        all_of.save(args.picture, optimize=True)
    if bad:
        print("OUT OF REACH:", *bad, sep="\n  ")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
