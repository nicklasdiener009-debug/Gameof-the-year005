# What players can change

Status: proposal, 2026-12-21. Picture: [customization.jpg](look/customization.jpg).

Rule for everything here: **a choice about looks never hides information, and a choice about strength always costs something else.** Nothing is ever sold for real money.

## Machines
Working parts and their numbers belong to the content data (slots: tool, drive, mount, key part). For the look: each slot is a visible place on the machine, and each part changes its shape there, so a visitor can read a machine by looking at it. Free choices: wood stain, trim metal, one crest plate. Roof kind and signal arm can't be changed.

## Buildings and walls
- **Built from pieces on the 50 cm grid:** floor, wall, wall with door, wall with window, corner post, roof slope, ridge, gable, stairs, railing, beam, arch, tower ring, battlement. Walls are 4 m long, half pieces 2 m.
- **Every piece has a material.** Changing it later keeps the building standing: you pay the difference.

| Material | Costs | Good at | Weak at |
|---|---|---|---|
| Timber and plaster | little, early | quick to build | fire, axes |
| Grey or sand stone | brick and lime, middle | strong | slow to build |
| Dark stone with iron | iron and steel, late | takes longest to break | most upkeep |

Both stone colours are equally strong, so sand or grey is only taste. The numbers belong to the content data and the raid rules.

- **Free on every piece:** paint for doors and shutters, wood stain, three roof patterns, lanterns, banners.

## Team
One banner for the whole team: background, pattern, two colours, a crest from our own set. It appears on banners, shields, tunics, carts and crest plates. No own pictures can be uploaded, so nobody can bring in offensive or copied images. The server checks that two teams in one world differ clearly in colour.

## Armour
One piece for each of the seven body parts that can be hurt, so what you see is what protects you. Details in [CHARACTERS.md](CHARACTERS.md).

## Weapons
A sword has a blade, guard, grip and pommel; an axe has a head, shaft and end cap.

| Part | Changes | Costs |
|---|---|---|
| Blade or axe head | reach, weight, cut or stab | longer or heavier is slower |
| Guard | how well a caught blow is held | weight near the hand |
| Grip or shaft | one or two hands, tiredness | two hands means no shield or torch |
| Pommel or end cap | balance: quicker turn or harder blow | one or the other |

- The outline of a weapon always tells its reach. Skins never change it.
- The colour tier (Worn, Forged, Fine, Masterwork, Royal) belongs to the whole weapon and shows as metal and studs on guard and pommel.
- The first sword-fight test uses fixed weapons. Parts come after it.

## What is saved, and who owns it

| Thing | Saved as | Owner |
|---|---|---|
| Material and paint of a piece | two small numbers per piece | building and placement |
| Banner | five small numbers per team | raiding and defence |
| Machine parts and trim | part id per slot, trim number | simulation core, content data |
| Armour and weapon parts | item id per place | player and controls, combat |
| List of allowed choices | data files | content data |
| How each choice looks | models and textures | art and sound |

The server stores and checks every choice. The game on your computer only draws it.
