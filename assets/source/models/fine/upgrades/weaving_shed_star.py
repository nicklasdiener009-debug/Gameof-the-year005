"""Tier 4 add-ons of weaving_shed."""
from upgrades.kit import build


def make():
    build(dict(x=4.55, front=-5.9, rear=5.9, high=4.2, s=1.1, crown=[(0, 0, 6.9, 1.35)], dials=[(0, -3.95, 6.1, .75, -3.5)]), 4)
