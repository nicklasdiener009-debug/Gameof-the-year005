"""Tier 4 add-ons of joiner_bench."""
from upgrades.kit import build


def make():
    build(dict(x=4.6, front=-5.0, rear=5.0, high=4.0, s=1.05, crown=[(0, 0, 5.9, 1.3)], dials=[(0, -5.25, 5.2, .75, -4.7)]), 4)
