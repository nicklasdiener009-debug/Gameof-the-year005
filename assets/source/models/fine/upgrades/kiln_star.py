"""Tier 4 add-ons of kiln."""
from upgrades.kit import build


def make():
    build(dict(x=2.75, front=-2.75, rear=2.75, high=4.0, s=.95, crown=[(0, 0, 8.85, .9)], dials=[(0, -1.1, 5.6, .65, -.6)]), 4)
