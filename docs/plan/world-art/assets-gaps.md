# Free asset gaps

Checked 2026-12-21. Asset ids refer to `assets.csv`. "Make" means simple shapes built in Blender or generated in code.
Judgements come from page text and file lists. No model was viewed and no sound was played, so preview each before use.

## Gaps and the cheapest free fix

| Gap | What exists | Cheapest free fix |
|---|---|---|
| Factory machines (presses, crushers, looms, bellows, cranes) | KayKit (A001) has a windmill, watermill and lumbermill with separate moving parts. Kenney Factory Kit (A020) looks modern. | Make about 10 modular parts: timber frame, axle, gear, drum, hopper, stone, hammer, bellows, chute, roof. Assemble every machine from them. |
| Shafts and gears | No permissively licensed medieval set was verified. The Gear Pack found is share-alike (A052). | Generate in code: tooth count, radius and width as inputs. One mesh per size, instanced, rotated in the vertex shader. |
| Medieval belts | Kenney Conveyor Kit (A019) is a belt set, but made for factories and warehouses. | Copy its piece list, not its look. Make plank or leather belts on wooden rollers, with a scrolling texture instead of moving geometry. |
| Horse with rider | Horse clips exist (A011). No riding clip was found in the free humanoid lists. | Parent the player to a saddle bone. Start from a sitting clip (A003) and hand-key idle, walk and gallop loops, plus mount and dismount. |
| Horse harness, carts, wagons | KayKit has a wheelbarrow. The free tiers checked list no cart. | Make one cart bed, one wheel and one shaft pole. Reuse them for hand, horse and rail carts. |
| Medieval rail carts | Kenney Train Kit (A021) is tagged track and rail; its style was not checked. | Reuse the track layout with wooden sleepers. Put the cart bed on small wheels. |
| Guard dog behaviour | Husky, shiba and wolf models, with some attack clips in the pack (A011); which animal has which clip was not listed. | Hand-key sit, sleep and alert poses if missing. Add a collar mesh. |
| Mechanical sounds | Mill, gear and millstone recordings (A029 to A034). No verified belt, press, crane, rope or bellows loops. | Cut short loops from those files and vary the pitch by shaft speed. Record wood creaks, rope and leather on a phone. |
| Wind for windmills, open river, cart wheels on dirt, rowing | Not verified in this pass. | Search Freesound with the CC0 filter and log each sound page. |
| Music for long sessions | Three CC0 tracks (tavern, market, feast). No verified calm, night or combat tracks. | Use sparse ambience first, with music only at events. Find or write 3 to 5 calm loops later. |
| Mountains and terrain | Rocks and board-game-scale mountains only. | Generate terrain from noise. Use flat ground colours, with kit rocks on steep slopes. |
| Painted textures | No hand-painted CC0 set was verified. Poly Haven and ambientCG are photoreal. | Use one shared gradient atlas like KayKit's. Repaint two or three downscaled CC0 textures for wood and stone. |

## Triangle notes

- KayKit buildings measured 1,100 to 3,200 triangles. That is fine for landmarks but heavy for thousands of copies.
- Suggested budgets (my estimate, not tested): common machines under 800, belt pieces under 100, belt items under 60. Add a distant version of each.
- Quaternius Universal Base Characters average 13,000 triangles, so they were left out of the CSV.

## Sources to avoid or limit

- **Sonniss GDC bundles:** fine in the game, but the sounds may not be shared as sounds. Keep them out of any public repository. The licence also bans AI training.
- **Mixamo:** free for commercial games, but needs an Adobe ID. Adobe's community FAQ says raw files may not go to people outside the team.
- **Fab Standard License:** not tied to Unreal, but standalone redistribution is banned. It allows sharing through a private repository. Check each item, because other licences exist there.
- **Unity Asset Store:** its terms restrict sharing assets outside the finished product. Not suitable for a public repository.
- **Quaternius kits under QAL:** the site now uses two licences, CC0 and its own QAL (updated 2026-08-28). QAL allows commercial games but bans standalone redistribution. The Quaternius rows in the CSV say CC0 on their own pages; check any other kit, and the licence file in each download.
- **CC BY-SA, NC, ND and GPL art:** share-alike can reach modified assets; the others are rejected outright.
- **Freesound in general:** licences vary per sound. Rejected example: "orecart_move_1", marked CC0 but credited by its uploader to someone else's YouTube video.
- **OpenGameArt in general:** licences vary per item. "Medieval: Harvest Season" was left out because its licence field was blank in the copy read.
- **Game rips, fan models and lookalikes of other factory or survival games:** never use them.

## Before shipping

- Open Kenney Impact Sounds by hand: its row is marked NOT VERIFIED because its page could not be read. Kenney Fantasy Town Kit was left out for the same reason, and is worth checking too.
- Save each pack's licence file next to the asset and keep a credits list.
- Recheck licences on the day of download: most pages were read as stored copies.
