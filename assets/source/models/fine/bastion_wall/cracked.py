"""State `cracked` of the bastion wall, see wall.py: a crack through the field, bricks gone, a bar and a strap sprung."""
from bastion_wall.wall import *

GROUND = False


def make():
    with moving("field_cracked", state="cracked"):
        cracked()
