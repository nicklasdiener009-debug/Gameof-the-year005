"""Tier 4 add-ons of grand_workshop."""
from upgrades.kit import build


def make():
    build(dict(back=False, x=11.55, front=-7.9, rear=7.9, high=6.4, s=1.5, crown=[(0, 0, 10.0, 2.0)], dials=[(-6.9, -6.7, 7.1, .9, -6.65, 8.34), (6.9, -6.7, 7.1, .9, -6.65, 8.34)]), 4)
