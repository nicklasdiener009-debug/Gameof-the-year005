# Building

None of these is a decision of the person.

**2026-12-22, things may stay in the air.** When what carried something is removed, it stays where it is and can still carry more. Players know this from other factory games, and nobody loses a floor full of machines by taking away one post. Other way: things fall or go too, which needs rules about what holds what and makes every rebuilding a risk.

**2026-12-22, lines may cross each other.** Belts, lifts and shafts pass through one another, but never through a block. Crossing without a bridge keeps building quick, and nothing in the simulation depends on it. Other way: lines block each other like blocks do.

**2026-12-22, removing gives back today's price.** What is given back follows from the content of now, not from what was once paid. So a save holds no prices, and the client can show the amount beforehand. After an update that changes a price, old things give back the new one.

**2026-12-22, a structure can have several solid parts.** They are data (`boxes_cm`), used by bodies on server and client and by lines. So one climbs stairs, and people and belts go through a doorway. Other blocks keep out of the whole size, so nothing can be built into a doorway or onto a step.

**2026-12-22, a line may touch the blocks at its two ends only within 1.5 m of the port.** That leaves room to turn right behind the port, also at small junctions, but not to run back through a machine.

**2026-12-22, doors and gates open and shut.** What moves is data (`leaf_cm`). A new door is open. Only the own team can move it, from 6 m at most; whoever is not of the team walks through an open one and has to break a shut one. A door doesn't shut on a body or on a belt: the answer is `Blocked`, and nobody is ever pushed. The server alone decides, and the door moves on screen when its word arrives, so it never swings back. Other way: a door that pushes people aside, which needs rules for people between a door and a wall, and is a weapon.

**2026-12-22, walls reach into each other by half their thickness.** Walls, doors and gables stand on the edges between squares. So at a corner, and where a gable meets a roof, each needs the space of the other for half its thickness. Structures may share that much and no more; machines share nothing. Other way: walls that end before the corner, which leaves holes or needs corner pieces.
