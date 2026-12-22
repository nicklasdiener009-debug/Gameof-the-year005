"""The cloister and the three halls: infirmary, workshop, brewhouse."""
from kit import *
from shared import masonry, opening, wall_parts
from stage import dresses, piece


def walls(place, put, foot=.5):
    for one in place.things:
        if one["what"] != "wall":
            continue
        outside = "side" in one
        for part, (x, y), turn, *rest in wall_parts(one):
            if part == "plain":
                put(masonry, (x, y, one["y"]), turn, (rest[1], 1, 1), long=rest[0], high=one["high"], thick=one["thick"], foot=foot if outside else 0.0)
            else:
                wide, tall, sill = rest[0]
                put(opening, (x, y, one["y"]), turn, wide=wide, tall=tall, sill=sill, high=one["high"], thick=one["thick"], out=outside, foot=foot if outside else 0.0)


@dresses("workshop")
def workshop(place, put):
    walls(place, put)
