"""Tier 4 add-ons of boiling_vat."""
from upgrades.kit import build


def make():
    build(dict(x=4.75, front=-8.2, rear=8.2, high=5.6, s=1.3, crown=[(0, 0, 10.7, 1.5)], dials=[(0, -7.65, 8.1, .9, -7.2, None, .45)]), 4)
