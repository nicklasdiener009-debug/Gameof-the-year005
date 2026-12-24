"""Far shapes of the Shaping Bench, see ../parts/auto_far.py."""
from parts.auto_far import *

MARKS = marks("port_belt_in_1", "port_belt_out_1", *(f"way_{end}_1_{i}" for end in ("in", "out") for i in range(1, 5)))
LEVELS = levels()
