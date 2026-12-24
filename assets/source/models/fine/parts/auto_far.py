"""Far shapes for a machine that has none drawn by hand yet, see ../far.py. A machine's far_shapes.py says:

    from parts.auto_far import *
    MARKS = marks("port_belt_out_1", ...)
    LEVELS = levels()     or with the large masses as boxes for the horizon: levels(((x0, y0, z0), (x1, y1, z1)), ...)

The nearer levels are the model's own parts, those that show most first. Where that leaves holes, a closed skin round
its large masses comes first, see masses() in ../far.py. The one for the horizon is that skin alone.
"""
SIZE, GRID, OWN, INSIDE, POINTS = 1024, 1, {}, {}, {}


def marks(*names):
    return {name: name for name in names}


def near(area, node, low, high, size):
    """How far the surface of a part may move in level 0."""
    if size < 1e-5:
        return None
    return .003 if max(high - low) < .2 else .005


def levels(*masses):
    def boxes(d):
        for low, high in masses:
            d.box(low, high, "d", reach=.3, deep=1.0)

    return {1: (None, 9000, 1, .012), 2: (None, 1500, 2, .04), 3: (boxes, 0, 1, 0) if masses else (None, 240, 1, 0)}
