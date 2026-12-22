"""Round edges where one can see them: one facet for every part, none on what is smaller than a hand or hardly rounded.
Called at the end of each area; the machine has five thousand parts."""
import bpy

import kit


def lighten(small=.10, slight=.0016, keep=()):
    bpy.context.view_layer.update()
    for thing, node in kit.parts:
        size = max(thing.dimensions)
        for edge in [m for m in thing.modifiers if m.type == "BEVEL"]:
            if node not in keep and (size < small or edge.width <= slight):
                thing.modifiers.remove(edge)
            else:
                edge.segments = 1
