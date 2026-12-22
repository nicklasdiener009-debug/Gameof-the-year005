# assets/style: the painted look as plain data

Owner: art. Smooth, heavy, dark and medieval; clearly painted, never cute. Any engine can use it.

- **`looks.json`**: the colour of every surface, the light of every time of day, weather and region, and how round, thick and crooked things are. Change numbers here, never in a scene. The scripts that build models read it too.
- **`tex/`**: per material a calm tone (`_a`), a normal map with green up (`_n`) and shade, roughness and metal (`_o`: red, green, blue). Made by `source/make_textures.py`; our own work, no outside pictures. No grain on purpose: detail comes from how a thing is built.
- **`unreal_style.py`** builds the Unreal materials and sets the light: `build()`, `light("dusk")`, `light("greatwood")`. **Not run in Unreal yet**: written from the documentation. `python3 unreal_style.py --plan` checks the numbers without Unreal.

**For models:** the colour of a piece goes in the vertex colour, white if the material gives it. Optional worn edges: put the distance in metres to the four edges of a face in the second and third texture coordinates (left, right, bottom, top) and set `Edges` to 1. A model stands with the middle of its floor at 0, 0, 0; the damp dark foot is painted from there.

**Picture with everything:** `docs/plan/world-art/look/yard-night.jpg`.
