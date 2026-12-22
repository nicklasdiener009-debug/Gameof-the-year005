# Depth: weapons, character, armour, machines

Design, 2026-12-22. Working choices, open to change. All numbers become data in `content/`.

## Rules for every new choice
- It gives something and takes something. Nothing is best everywhere, and `content/` checks it.
- No character levels, no experience, no extra hours. The 100-hour target stays.
- The fight promises stay: a right guard always holds, strikes are readable, no kill from one blow (at most 45 of 100 life per blow, checked).
- The factory makes no weapons and no armour. It makes what keeps them and you going.
- Nothing chosen = today's game. Old saves load and old replays give the same result.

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

## Machines
Most of this is designed in `content/` and not yet in the game.
- **Slots:** tool, drive and mount per machine (28 parts, `source/parts.txt`). This is the biggest gain.
- Already there: speed setting, tiers with key parts, alternate recipes, by-products.
- Later: pumps and flow limits, so pipes need planning too.
- Horses: courser (fast, small load) or draught horse (slow, big load).

## Build tasks, in order
Each is one small pull request with a two-player check.

| # | Owner | Task | Done when |
|---|---|---|---|
| 1 | Content | Weapon, armour, fitting, meal and trade tables; loader; balance checks | `check.py` green, no choice wins everywhere |
| 2 | Content (factory) | Machine slots: put in, take out, effects in whole numbers | two players see one part change a line; old saves load |
| 3 | Sword fighting | Each fighter has a weapon profile; damage kinds; armour per part | same replay with no gear; duel table from fight bots |
| 4 | Server and saving | Gear record per player: save section, commands, server checks | cheater can't make gear; rejoin keeps it |
| 5 | Sword fighting | Shield, spear, mace, axe hook | each beats something in the duel table |
| 6 | Raids and expeditions | Gear and fittings drop; what is lost on death; trades outside fights | counted in the playtime check |
| 7 | Menus | Loadout screen; machine parts panel | both players can change everything |
| 8 | Models and characters | Weapon and four armour makes on the body | clip |
| 9 | Sword fighting | Bind and wind, shove, half-swording, kick | judged on a clip |

1 to 3 can start now and in parallel.

## Architecture
No rebuild needed. One new thing: **gear is owned piece by piece** (kind, colour, fittings, wear), while goods stay plain counts. It lives with the player on the server and needs a new save section and new commands (take numbers first). Before gear travels between worlds or is stolen, it goes through the same checked transfer as items.
