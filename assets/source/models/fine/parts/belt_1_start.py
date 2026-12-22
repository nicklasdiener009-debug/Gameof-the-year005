"""The start that belongs to the first belts, laid turned half round and driven forwards like all other pieces. An end
that runs backwards would leave out one slat at the joint, see belt_end.py."""
from parts import belt_end


def make():
    belt_end.make("belt_start", "oak", start=True)
