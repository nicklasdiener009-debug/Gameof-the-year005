# Handover: people and animals (2026-12-23)

Merged: bodies, own arms, fighters with weapon, armour and team cloth, and drawn animals (`unreal/Source/FFPeople`,
`unreal/Make/people.py`). The pack `people-1` (shared folder `packs/people-1/`) holds all models; the scripts that make
armour, weapons and animals are in `characters/person/src/gear/`. After changing the pack run
`builds/art/publish.py`.

`FfSword.weapon` and `.armour` come with pull request 277; `FFDoings.h` takes them up by itself once they are there.

Not yet seen in Unreal: fighters, armour and animals (compiled and drawn at the next run on the Mac).

Villagers walk the villages and the town (`FFVillagers.h`, drawn by `AFFPeople::AddVillagers`, places from
`ff_settlements`). Animals turn before they walk, their feet don't slide, and they nod, waddle and look about
(`FFAnimalMoves.h`, `FFAnimal::Move`). Wild game (pull request 317) can take `Move` for its legs once it is merged.
