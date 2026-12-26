# Handover: people and animals (2026-12-25)

Bodies, own arms, fighters with weapon, armour and team cloth, villagers and animals are in `unreal/Source/FFPeople` and
`unreal/Make/people.py`. The pack `people-1` (shared folder `packs/people-1/`) holds all models. The scripts that make armour
and weapons are in `characters/person/src/gear/`, those for animals in `characters/person/src/beasts/` (`beasts.py` makes
the models, `look.py` pictures of them). After changing the pack run `builds/art/publish.py`.

Animals: `FFBeast` moves the bones (walk, trot, gallop, hop, graze, look up, fall), `FFAnimals` decides which animal does
what, in the wild and in the yards. `beasts.txt` in `unreal/Make/people_test/` holds the bones of the models for the test;
renew it when a model's joints move. Without the models the animals are plain shapes.

Swimming: `walk.rs` carries who is in more than 1.4 m of water, `FF_SWIMS` in `FfBody.moving` tells the picture, and
`PersonPose::Swim` moves them: breaststroke when they go ahead, treading water otherwise. The own arms in first person
don't swim yet, and there are no rings on the water.

Crouching: `PlayerCommand::Creep` (left Alt, or the right stick pressed), `Input::crouch`, `FF_CROUCHES` in `FfBody.moving`,
`Seen::bCrouches` for the pose, `CROUCH_M` for the own eyes. A crouched body is as tall as before for walls and blows.

Horses: `horse.py` makes both models. `FFHorses.h` in `FFLink` passes their places from `FFFactory` to `FFAnimals` and the
height of the saddle on to the rider in `FFPeople`.

Not yet seen in Unreal: the animals and horses on bones. After taking them over, the people's models have to be imported anew.
The old parts in the pack (`sheep_*`, `goose_*`, `dog_*`) can go once no version in use reads them.

Clothes and hair of villagers: `folk_*` in the pack, made by `gear/folk.py` and fitted by `gear/fit.py` to the clips; order and
choice in `FFVillagers.h`, dyes in `AFFPeople::Wear`. A new piece goes at the end of `Folk` and of the list in `AFFPeople::Load`.
`soft.py` makes the second face. `armour.py` also takes the cap off all three bodies (`worker_bare`, `worker_1_bare`, `worker_2_bare`); without them those farther
off keep it. Not yet seen in Unreal either, nor are the threads and hairs of `grained` in `people.py`.

Villagers walk the villages and the town (`FFVillagers.h`, drawn by `AFFPeople::AddVillagers`, places from
`ff_settlements`).
