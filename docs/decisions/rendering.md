# Decisions: rendering and performance

Made by the rendering thread. None of these is a decision of the person.

**2026-12-21, everything that moves is moved by the graphics chip.** The processor sends a machine's speed once when it changes. Goods are sent once per 50 ms tick and only within 60 to 90 m; further away they are painted on the belt. Other way: one engine node per machine, which stops being smooth at a few thousand.

**2026-12-21, first budget for a MacBook Air M5, estimates until it is measured there:** 13.5 ms per picture on the graphics chip, 1 ms per picture and 3 ms per tick on the processor for the factory, 2 million triangles, 1,000 draw calls, 32 lights without shadows.

**2026-12-21, the picture adapts by itself.** `Graphics` measures the time of the graphics chip. When that is too long it lowers the number of pixels first, then ambient shade, shadows and edge smoothing. Reason: nobody has measured the detailed look on a real chip yet.

**2026-12-21, machines move with weight.** Parts rise slowly, fall by their own weight and rest. A stalled machine sags above its openings, so belts and shafts still fit. Goods drop onto the belt without a bounce.

**2026-12-21, goods run on inside machines.** The simulation only counts what lies in a machine's stores and how far its work is; the drawing derives every place from that and from marks in the model (`way_in_1_1`, `way_out_1_1`). So no good appears or vanishes in the open, and a jam or a missing input is visible. Other way: an animation per machine, which would not follow the real state.
