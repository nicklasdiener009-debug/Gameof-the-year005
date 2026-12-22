# Decisions: art

**2026-12-22, the painted style.** Dark, medieval and serious, but clearly not real: smooth heavy shapes, slightly crooked, calm painted surfaces without grain, fire as the bright accent. Of three tries of the same yard the middle one was chosen: the first stayed too close to real, the third looked like a toy. It holds for the whole world.

**2026-12-22, the look is data.** Colours, textures and light live in `assets/style/` as numbers and pictures that any engine can read. The Unreal materials are made from them by a script, never by hand.

**2026-12-22, precise and real instead of painted.** This replaces the painted style above: the heavy, crooked shapes and flat surfaces looked sloppy. Now real proportions, exact joints and scanned materials, with a design of our own: a guild that builds machines like clocks. One corner (Smelting Hearth, belts, a piece of building) has to pass a strict comparison before anything else is rebuilt. Details in `docs/plan/world-art/LOOK.md`.

**2026-12-22, traces of use belong to the material.** The vertex colours only say where something is worn, sheltered, sooty or a separate piece; one material turns that into wear, dirt, soot and damp. So the same scan serves every machine, and nothing is painted by hand.
