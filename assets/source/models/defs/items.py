"""Goods as they lie on a belt. Origin = middle of the underside, at most .6 m wide."""


def lumps(m, tint, strip="rock"):
    if not m.near(2):
        return m.box((.44, .42, .24), (0, 0, .12), strip, tint=tint, taper=.6, bevel=0)
    spots = ((-.15, -.13, .21), (.13, -.15, .17), (.14, .11, .22), (-.12, .15, .18), (.0, .02, .20), (-.02, -.19, .14))
    for i, (x, y, size) in enumerate(spots if m.near(1) else ((0, 0, .46),)):
        r = m.rand()
        m.lump(size * (.95 + .3 * r[0]), (x + (r[1] - .5) * .05, y + (r[2] - .5) * .05, size * .38 + (.13 if i == 4 else 0)),
               strip, tint)


def iron_ore(m):
    lumps(m, (.80, .47, .34))


def iron_bar(m):
    n = 3 if m.near(2) else 1
    for i in range(n):
        x, z = ((-.1, .05), (.1, .05), (0, .15))[i] if n > 1 else (0, .07)
        m.box((.17 if n > 1 else .38, .5, .1 if n > 1 else .14), (x, 0, z), "iron", along="y", taper=.8, tint=(1, 1, 1), vary=.15,
              bevel=.008)


def cobble(m):
    """One paving stone for the ground of the pictures and the first yard; laid out by the engine."""
    m.box((.54, .47, .16), (0, 0, 0), "stone", bevel=.03 if m.near(1) else 0, skip="z", vary=0)


MODELS = {"cobble": (cobble, None), "item_iron_ore": (iron_ore, None), "item_iron_bar": (iron_bar, None)}
