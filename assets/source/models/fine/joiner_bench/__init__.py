"""Joiner's Bench (joiner_bench), 9 x 10 x 6 m: the closing ring.

Two belts bring the parts, two corners and two short roller tables lead them into the round bench from the west and the
east. Twelve jaws rise out of the bench, close round them like an eye, three mallets fall one after the other, the ring
sinks and opens, and the finished piece leaves to the north under a screw press.

Changed against ../workshops/DESIGN.md, and why:
- The bench stands at y -1.2, in line with the ways in, so that the pieces come straight from both sides and the open
  south shows the ring. The shaft is lifted over the way out (workshops/portal.py) and is the axle of the peg drum.
- The jaws slide on slanting ways: open, they lie sunk with their tops level with the bench and the goods glide over
  them; closed, they stand .26 m above it as a crown. With level jaws the ways in and out would be shut for ever.
- The scroll plate swings to and fro through 36 degrees instead of going round. Its twelve slots have a round piece at
  each end, so the ring rests open for the goods and rests shut for the blows, while the eccentric runs on evenly.
- The press never comes below z 1.65; its brass wheel is swung by a second eccentric.

The house (December 2026): no hall roof any more, it hid everything. A tower with a steep gable over the hinder half of the
bench, a great wheel before the gable with the key part in its middle, and two small roofs over the tool racks.

    motion.py   all the sizes that several areas share, and where everything is at a turn of the shaft
"""
