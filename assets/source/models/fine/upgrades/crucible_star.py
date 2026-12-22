"""Tier 4 add-ons of crucible."""
from upgrades.kit import build


def make():
    build(dict(x=5.45, front=-5.4, rear=5.4, high=5.2, s=1.25, crown=[(4.0, -3.0, 8.9, 1.0)], dials=[(0, 3.0, 10.5, .8, 3.45, None, 1.35)]), 4)
