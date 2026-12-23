# Decisions: art

**2026-12-22, the painted style.** Dark, medieval and serious, but clearly not real: smooth heavy shapes, slightly crooked, calm painted surfaces without grain, fire as the bright accent. Of three tries of the same yard the middle one was chosen: the first stayed too close to real, the third looked like a toy. It holds for the whole world.

**2026-12-22, the look is data.** Colours, textures and light live in `assets/style/` as numbers and pictures that any engine can read. The Unreal materials are made from them by a script, never by hand.

**2026-12-22, precise and real instead of painted.** This replaces the painted style above: the heavy, crooked shapes and flat surfaces looked sloppy. Now real proportions, exact joints and scanned materials, with a design of our own: a guild that builds machines like clocks. One corner (Smelting Hearth, belts, a piece of building) has to pass a strict comparison before anything else is rebuilt. Details in `docs/plan/world-art/LOOK.md`.

**2026-12-22, traces of use belong to the material.** The vertex colours only say where something is worn, sheltered, sooty or a separate piece; one material turns that into wear, dirt, soot and damp. So the same scan serves every machine, and nothing is painted by hand.

**2026-12-23, one look for the whole picture.** Low gold light, deep blue shadows, and haze that glows towards the sun, so that warm always means fire, brass or evening. Loud yellow-greens are calmed and black ends in dark blue. This is a small colour table that Unreal folds into the one it uses anyway, plus a grade per hour of the day, so it costs no time per picture. Other way: a pass of our own over the picture, which would cost time on the Mac. The night has a sign of its own: round the moon stands the pale dial of the old guild, twelve strokes like all its clocks. Banks of cloud stand along the horizon, and land and sky end in the same haze. Checked in a browser with our own shader code and on pictures from the game, not yet in Unreal.

**2026-12-23, light, hour and weather are in one place.** `FFSky` now moves sun and moon and sets haze, sky light and exposure; `FFEffects` only reads the light. It replaces the paragraph in effects.md on who turns the sun; the rules stay (one light, sun by day and moon by night, changing over at the horizon; steps of 0.2 degrees). Under a roof the picture gets a little brighter within a second, because rooms were pitch dark. New and to be measured: rays past what stands before the sun (`rays` in light.json, `no rays of light` in the cost test).
