"""Tier 4 add-ons of cooperage."""
from upgrades.kit import build


def make():
    build(dict(x=3.85, front=-6.0, rear=6.0, high=3.8, s=1.0, crown=[(0, 0, 6.0, 1.2)], dials=[(0, -5.9, 5.2, .7, -5.45)]), 4)
