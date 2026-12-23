"""What keeps the Raid Gate light: points for shade further apart, and every part thinned by its size. Call lighten() at
the end of make()."""
import bpy

import kit
import make as builder

builder.GRID = .3                       # an arch of 9 m: shade needs no points every 9 cm
ALIKE = {"brass": "bronze", "iron_cast": "iron_forged", "lead": "iron_forged", "slate": "stone_cut"}     # few surfaces
SHARE = ((.08, .28), (.2, .34), (.6, .38), (2.0, .45), (1e9, .55))      # largest side in metres, share of triangles kept
TOOTHED = 1500                          # rings and wheels with this many faces keep their teeth


def lighten():
    bpy.context.view_layer.update()
    for thing, node in kit.parts:
        if thing.name.split(".")[0] in ALIKE:           # the name says the surface when the parts are joined
            thing.name = ALIKE[thing.name.split(".")[0]]
        for i, m in enumerate(thing.data.materials):
            if m and m.name in ALIKE:
                thing.data.materials[i] = bpy.data.materials.get(ALIKE[m.name]) or bpy.data.materials.new(ALIKE[m.name])
        for m in thing.modifiers:
            if m.type == "BEVEL":
                m.segments = 1
        size = max(thing.dimensions)
        if len(thing.data.polygons) < 12 or len(thing.data.polygons) > TOOTHED or node and size > .2:
            continue                    # what moves close to its neighbour keeps its true shape
        cut = thing.modifiers.new("thin", "DECIMATE")
        cut.ratio = next(share for most, share in SHARE if size < most)
