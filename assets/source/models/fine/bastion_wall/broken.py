"""State `broken` of the bastion wall, see wall.py: a ragged hole right through, the bars bent, a merlon snapped."""
from bastion_wall.wall import *

GROUND = False


def make():
    with moving("field_broken", state="broken"):
        broken()
    with moving("merlon_broken", state="broken"):
        merlon(1, True)
