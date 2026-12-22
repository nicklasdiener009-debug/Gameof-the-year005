"""Tier 1 add-ons of mill."""
from upgrades.kit import build


def make():
    build(dict(x=3.2, front=-3.1, rear=3.1, high=4.3, crown=[(0, 1.85, 7.95, .9)], dials=[(0, .2, 6.15, .7, 1.2)]), 1)
