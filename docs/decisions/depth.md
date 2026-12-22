# Depth: factory, weapons, character, armour

Design, 2026-12-22. Working choices, open to change. All numbers become data in `content/`.

Two goals: teams and players don't all play the same, and the factory is at least as deep as the fighting.

## Rules for every new choice
- It gives something and takes something. Nothing is best everywhere, and `content/` checks it.
- No character levels, no experience, no extra hours. The 100-hour target stays.
- The fight promises stay: a right guard always holds, strikes are readable, no kill from one blow (at most 45 of 100 life per blow, checked).
- The factory makes no weapons and no armour. It makes what keeps them and you going.
- Nothing chosen = today's game. Old saves load and old replays give the same result.

## Factory (the main thing)
Two factories at the same stage should look and run differently.
- **A guild per team.** Picked at stage 2, changed only for a large delivery. Each is better at one craft and worse at another. Every team can still make everything, so trade pays.

| Guild | Better at | Worse at |
|---|---|---|
| Smiths | furnaces: faster | looms and vats use more power |
| Weavers | cloth and dyes: fewer inputs | furnaces slower |
| Millwrights | more force from wheels and engines | parts cost more to make |
| Carters | carts and belts carry more | machines slightly slower |
| Alchemists | by-products become useful goods | each run is slower |

- **Machine slots:** tool, drive and mount (28 parts, `source/parts.txt`). Fast and hungry, slow and thrifty, more buffer, harder to steal from. Designed, not yet in the game; the biggest gain.
- **Recipes:** alternates found on expeditions (`source/alternates.txt`): short chain with more ore, or long chain with less. A team can't find them all quickly, so trade and travel matter.
- **Power:** brook wheels (free, only by water), windmills, horse mill (eats fodder), coal engine (water in, tar out). Each shapes where and how you build.
- **Moving goods:** belts, lifts, horse carts, pipes; later flow limits and pumps, so liquids need planning.
- **Already there:** speed setting, tiers with key parts, by-products.

## Ways to play
Each is a full way to help the team; nobody is locked into one.
- **Builder:** designs lines, picks parts and recipes. Most progress comes from here.
- **Carter and trader:** routes, horses, market.
- **Explorer:** brings back recipes, parts and fittings.
- **Raider or defender:** takes and protects key parts and sacks.

## Weapons
| Weapon | Damage | Good at | Weak at |
|---|---|---|---|
| Longsword (today) | cut, thrust | all round | plate |
| Axe | cut, some blunt | hooking a guard or shield aside | slow to recover |
| Mace | blunt | staggering through plate | short |
| Spear | thrust | reach | useless once the other is inside it |
| Dagger | thrust | armour gaps, very fast | reach, guard |
| Shield + short sword | cut | wider guard | slow, less damage |
| Fists | blunt | carrying, always there | everything else |

- Every team has the grey set of all of them. Expeditions give better colours (already in the loot) and **fittings**.
- Fittings: blade or head, grip, counterweight. Each trades one number for another (weight for stagger, length for speed).
- Colour is a small edge: at most +10% damage from grey to gold. It takes a fitting slot more at Fine and Royal.

## Armour
- Three parts: head, body (chest and belly), limbs. Each takes its own piece.
- Four makes: work clothes (nothing, fast), padded (good against blunt), riveted (good against cut), plate (good against cut and thrust, weak to blunt).
- Weight costs walking speed and breath. So does carried loot.
- Every make but work clothes has gaps that a precise thrust hits.
- Pieces dent and lose protection. Repair takes rivets, leather and padding from the factory.

## Character
- **Attributes** (all visible in how you move): life per body part, breath, balance, footing, carry weight. Only gear, food, wounds and trades change them.
- **Trades:** choose 2 of 8, change them at home. Porter (carry), Scout (quiet, sees alarms), Surgeon (treats others fast), Mason (mends walls), Smith (repairs gear in the field), Rider (horse handling), Duellist (breath back), Warden (balance). Each has a drawback. More unlock with stages.
- **One meal and one drink**, made by the factory, for 30 minutes: e.g. rye bread = more breath, slower healing; strong ale = steadier, slower turn.
- Wounds and treatments stay as planned (bandages, splints, surgeon's kit).

## Build tasks, in order
Each is one small pull request with a two-player check.

| # | Owner | Task | Done when |
|---|---|---|---|
| 1 | Content (factory) | Machine slots: put in, take out, effects in whole numbers | two players see one part change a line; old saves load |
| 2 | Content | Guild, weapon, armour, fitting, meal and trade tables; loader; balance checks | `check.py` green; no choice wins everywhere; each guild finishes within 10% of the same hours |
| 3 | Content (factory) | Guild effects in the simulation; alternate recipes switchable once found | same result with no guild; two teams differ |
| 4 | Sword fighting | Weapon profile per fighter; damage kinds; armour per part | same replay with no gear; duel table from fight bots |
| 5 | Server and saving | Gear and guild in the save: new section, commands, server checks | a cheater can't make gear; rejoin keeps it |
| 6 | Menus | Machine parts, recipe choice, guild and loadout screens | both players can change everything |
| 7 | Sword fighting | Shield, spear, mace, axe hook | each beats something in the duel table |
| 8 | Raids and expeditions | Recipes, parts and gear drop; what is lost on death; trades outside fights | counted in the playtime check |
| 9 | Models and characters | Fitted parts on machines; weapons and armour on the body | clip |
| 10 | Content (factory) | Pumps and flow limits | a line that needs them runs for two players |
| 11 | Sword fighting | Bind and wind, shove, half-swording, kick | judged on a clip |

1, 2 and 4 can start now and in parallel.

## Architecture
No rebuild needed. Two new things. Each team gets a guild that the factory rules read. **Gear is owned piece by piece** (kind, colour, fittings, wear), while goods stay plain counts. It lives with the player on the server and needs a new save section and new commands (take numbers first). Before gear travels between worlds or is stolen, it goes through the same checked transfer as items.
