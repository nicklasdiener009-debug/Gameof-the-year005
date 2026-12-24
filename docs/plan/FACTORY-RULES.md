# Factory rules: what players know, and what ours does

2026-12-21, checked against the code at commit `8ee562f`. The person wants the factory to work the way players know from Satisfactory. This page goes through it rule by rule, in our own words.

- **Known** is what the game's public wiki says; the pages are under [Sources](#sources). *(not confirmed)* marks what no page confirmed.
- **Ours now** names the file or test. `rules.rs`, `known_rules.rs` and `building.rs` are the tests of the factory and building crates. "Planned" means a document says it and no code does it.
- **Verdict:** *same*, *on purpose* (different, with the reason), *missing*, or *change* (we have another rule and should replace it).
- **Task** points to the [list at the end](#tasks). All new numbers here are starting values.

**In short:** what is built behaves as players expect: belts, splitters, mergers, machines and mines. What is missing is mostly around it: belts longer than one piece, replacing in place, liquids and transport.

**Since then (2026-12-22):** tasks 4, 9, the sorters of task 10 and the simulation part of task 3 are built. Their rows say so.

## Rules that should change

Nothing here is decided. Each line contradicts or adds to an existing rule, so its owner has to agree.

| Where | Rule today | Proposal | Task |
|---|---|---|---|
| `rules.rs`, `fuel_burns_only_while_somebody_draws_power` | A generator burns all or nothing | It burns in step with its load | 11 |
| `crates/building/src/lib.rs`, `plan_block` | A floor more than 3 m up needs something right under it | It may also hold on to a floor beside it | 7 |
| The same | A wall may be put over a belt, but a belt can't be led through a wall | Neither, except through an opening made for it | 7 |
| [INTERFACES.md](INTERFACES.md), section 1 | Names Upgrade, PlacePart, PlaceMany; the world carries out none of them. No command replaces a belt | Add them when their task is done | 5, 12, 13 |
| [Content format](../../tools/content-format/FORMAT.md) | No belt post, wall opening or clutch | Add them | 2, 7, 14 |

## Belts and lifts

| How players know it | Ours now | Verdict | Task |
|---|---|---|---|
| Six speeds; the number is what really arrives each minute | The same six steps, exact for every belt and lift, also through a splitter and merger (`every_belt_and_lift_carries_what_the_content_says`) | same | |
| All speeds keep the same distance between goods; a faster belt moves faster | Only ticks are known (`travel`, `gap`). Nothing turns metres into ticks yet, and `AddBelt` accepts a `gap` that doesn't fit the belt's kind | missing | 1 |
| When the end is blocked, goods queue up touching each other and the stop travels back | Exact (`a_blocked_belt_fills_up_with_items_touching`) | same | |
| Room at the end: the queue moves on by itself | Same test | same | |
| A product the machine doesn't use blocks the belt | `a_belt_waits_with_an_item_nobody_needs` | same | |
| Pieces have a longest length and are joined at poles without limit | 50 m a piece, joined on Belt Posts without limit and without a pause | same | |
| A belt may end in the open; goods wait at its end | Ends on a Belt Post; goods wait before it | same | |
| Slopes up to about 35 degrees | 65%, about 33 degrees | same | |
| Lifts go straight up, reach nearly 50 m, can be chained, and pass floors through a hole | 45 m; at least as much up as sideways; no chaining, no hole | missing | 2, 7 |
| A better belt is drawn over the old one; the old cost comes back | Remove and build anew; the goods end up in the bag | missing | 5 |
| A splitter or merger can be set onto a running belt | Placing it on a level belt cuts the belt there; the goods stay (`a_splitter_goes_onto_a_running_belt`) | same | 5 |
| Belts need no power | None | same | |
| You can walk on belts and they carry you | A belt carries who lands on it, at its own speed, and stops nobody from below (`a_belt_carries_who_stands_on_it_and_stops_nobody`). Lifts don't | same | 8 |
| Goods can be taken off a belt by hand *(not confirmed; the wiki says only that it can't be done on lifts)* | The use key at a belt or lift takes all of the sort nearest its end (`the_use_key_takes_the_goods_off_a_belt`). Raiders can't | same | 5 |
| Belts may overlap other things, with a warning | Belts may cross belts, without a warning. Belts through machines and walls are refused | on purpose: a wall that belts slip through is no wall in a raid | 7 |

## Splitters, mergers and sorting

| How players know it | Ours now | Verdict | Task |
|---|---|---|---|
| A splitter serves its connected exits in turn, so 2 or 3 get equal shares | Equal to one item (`a_splitter_shares_evenly_and_passes_over_a_blocked_exit`) | same | |
| A full exit is passed over, the others get its share | Same test, for each exit | same | |
| All exits full: the splitter stops its entrance | Follows from the same rule | same | |
| A slow exit takes what it can, the rest goes on | It runs at its full speed (`what_a_slow_exit_leaves_goes_to_the_others`). With enough goods every exit does, whatever belts meet (`junctions_make_full_use_of_every_belt`) | same | |
| A row of splitters fills the nearest machine first; with enough supply all run in the end | Follows from the rules above; ours fills sooner, see machines | same | |
| A merger takes from its entrances in turn and skips empty ones; belt speed gives no right of way | `a_merger_takes_turns_and_skips_empty_entrances` | same | |
| A splitter holds a few goods inside, and wrong ones can get stuck there | One item for each exit, shown there; a player can take it. It is on its way: another filter or belt doesn't change its exit (`what_waits_at_an_exit_can_be_had`) | same, but no more than one | |
| Sorter: each exit is set to one product, anything, anything without its own rule, only what is left over, or closed | The same five: `Items`, `Anything`, `Unnamed`, `Overflow`, `Nothing` (`a_sorter_sends_goods_where_they_belong`). A new sorter lets anything through everywhere | same | |
| Left over means: only when no other exit can take it now | `overflow_gets_only_what_finds_no_room_elsewhere` | same | |
| The large sorter takes many rules | 24 products per exit | same | |
| A product that no exit is for blocks the sorter | The same, and it says so: `NoExit` (`what_no_exit_is_for_blocks_like_on_a_belt_and_says_so`) | same | |
| Priority merger: each entrance has a rank; a lower one gets its turn only while the higher ones are empty; equal ranks alternate | **Accepted, but works as a plain merger.** The loader skips `priority`. Tried: three full entrances gave a third each | missing, and misleading until then | 1, 10 |

## Machines

| How players know it | Ours now | Verdict | Task |
|---|---|---|---|
| Any product of the recipe may come in at any belt entrance | `Works::act` | same | |
| Inputs fill to about a stack *(only a forum says so)*; then the belt waits | Belts fill two runs; by hand a whole stack fits | on purpose: long rows start sooner, and less is locked up in machines. Watch it in playtests | |
| Products pile up to about a stack, then the machine stops | A stack, or two runs if that is more (`a_machine_stops_when_its_output_is_full_and_starts_again_by_itself`) | same | |
| It starts again by itself when there is room | Same test | same | |
| One full by-product stops the whole machine | `Works::has_room` asks for room for all products | same | |
| Uneven recipes run at a steady rate; too little input means pauses, not loss | `uneven_recipes_keep_a_steady_rate`, `a_starved_machine_uses_all_that_the_belt_brings` | same | |
| A new recipe hands back what is inside | `SetRecipe`, `a_crafter_works_at_the_speed_of_its_recipe` | same | |
| Switch a machine off and on | `SetSwitch`; the run goes on where it was | same | |
| A light shows running, waiting or in trouble; the window shows how much of the time it works | `View` names the state and the product it is about, `Factory::worked` the share of the last minute (tests in `why.rs`). The window shows the state and the share | same | 3 |
| Copy recipe and speed from one machine to the next | Copy and Paste in the machine window, between machines of one kind | same | 12 |
| A chest gives the last thing in its last place first | The lowest item number first (`chests_hold_their_slots_and_give_the_lowest_item_first`) | on purpose: the same on every computer. It matters only for mixed chests | |

## Speed and amplification

| How players know it | Ours now | Verdict | Task |
|---|---|---|---|
| Speed can be set from almost nothing to 250% | `SetSpeed`, 1% to 100%. More, up to 250%, needs speed parts that don't exist yet; their numbers are in `content/data/balance/factory.json` | same, but for the parts | 18 |
| Faster costs more power than it gives, slower saves more than it loses | The `speed_curve` of each machine, in straight lines between its points, rounded up to whole watts | same | |
| Above 100% needs a found or made item in the machine | The content asks for nothing | open: better tiers with key parts already play this role. Suggest none | 9 |
| You can type in the output you want and get the speed | Nothing | missing | 9 |
| The work left at the end of a run counts for the next, so odd speeds stay exact | Done (`Run::overshoot`); tested for mines, not for crafters at odd speeds | same | 9 |
| Generators speed up too, in step with their fuel | The content has no speed for them | on purpose for now: more wheels are more to build and to defend | |
| Rare found items make more product from the same input for much more power | Machine parts in `content/extra`: some give free runs or more left-overs, each with a downside | on purpose, not built: made by the factory and not limited to a fixed number in the world | 18 |
| No counterpart | Tiers with a key part that raiders can steal: the machine drops one tier and runs on | on purpose (decided by the person); tiers and parts are built, the theft itself belongs to the raids | 13 |

## Power, overload and repair

| How players know it | Ours now | Verdict | Task |
|---|---|---|---|
| Machines and generators joined by lines form one network | Shafts and couplings; force passes through machines, so one shaft drives a row | same idea, medieval on purpose | |
| Too little power: nothing slows down, the whole network goes dark at once with a loud sound | All slow down to the same percent. After 15 seconds, or at once below 20%, the pin breaks and all stand still (`a_pin_breaks_after_15_seconds_with_too_little_power`) | on purpose: a warning first | |
| Somebody finds a pole or generator, pulls the lever, and it runs again; without less load or more supply it fails again | `ResetPin` at any generator or gearbox of the network, free of charge (`a_player_puts_the_pin_back`) | same | |
| A network without any generator just stands still and needs no repair | Stands still | same | |
| Cutting a line stops what hangs behind it at once | `a_cut_shaft_stops_at_once` | same | |
| A window shows supply, use now, and the most that all machines could use | `Factory::power` has all three (`a_network_says_what_it_gives_and_needs`). The window doesn't show them yet | same, but for the window | 3 |
| An idle machine still draws a little | Nothing | on purpose: too small to matter | |
| The first generator burns in step with its load; the others burn at full rate even when nobody needs it | Burns nothing without load, everything at any load | change: all in step with the load. Kinder, and one rule for all | 11 |
| Some generators need a second supply such as water, some leave waste | A coal engine takes its water with each piece of fuel. Engines that leave waste are refused | waste: missing | 11 |
| Some sources swing up and down | Windmill `min_w`, `max_w` in the content; the code uses the average | missing | 14 |
| Storage fills from what is left over, at a limited rate, and covers any shortage at once until it is empty; only then the network fails | Weight towers and millpond wheels charge from spare force and give it back up to their limit, before anything slows (`crates/server/tests/power_grid.rs`) | same. Output is limited on purpose: a weight falls only so fast | |
| Switches cut a network in two; ranked ones drop the least important part first | A clutch cuts a network by hand; ranked ones open, lowest first, before a pin breaks, and only a player closes them again | same | |
| Lines carry any amount | Shafts have a limit in the content that nothing enforces: 300 kW went through a 200 kW shaft | on purpose, not built: a reason for better shafts, and a weak spot players can see | 15 |

**Overload.** It follows the design's "too little power slows or stops the line" and gives the known moment of failure and repair.

1. **Straining.** Too little supply slows everything, as today. Shafts turn visibly slower and creak, and the team gets a warning.
2. **Broken pin.** After 15 seconds without a second of enough supply, or at once below 20%, the safety pin breaks. The network stands still and a loud crack is heard. Work in progress is kept.
3. **Repair.** Somebody goes to any generator or coupling of that network and puts the pin back. It costs nothing at first. If the load is still too high, it strains and breaks again.
4. **No supply at all** (no generator, or no fuel anywhere) breaks no pin. The network starts again by itself.

**Theft.** The person decided that stealing one thing must not stop a whole factory. A stolen key part lowers that machine's draw, so it can't break a pin. Two things to watch: generators have no key parts in the content today, and if they get some, a theft could stop everything. And a raider who cuts the main shaft can break the pin of the part with too few wheels. That is visible and quick to repair, but the raid rules should name it.

**While nobody of the team is online** no pin breaks: machines only slow down, and the seconds don't count. So no morning starts with a factory that stood still all night.

## Liquids

The first piece is built (`crates/factory/src/pipes.rs`, tests in `crates/factory/tests/pipes.rs`): liquids flow through pipes between machines and tanks, and a machine stops when its liquid has nowhere to go. Pipes branch at a pipe cross. Coal engines burn only with water. Height counts and pumps are built (`sharing.rs`); each pipe carries at most its litres a minute (`flow.rs`). How it was decided is in `docs/decisions/factory.md`.

| How players know it | Ours now | Verdict | Task |
|---|---|---|---|
| Two pipe sizes, each with its most per minute | Copper 3,000 and lead 6,000 l a minute, checked once a second along a tree of the pipes (`flow.rs`); a ring adds nothing | same | |
| Low pipes fill first; liquid climbs only as high as its source or pump can push | Every machine and tank pushes 6 m above its opening; a pump lifts further (`crates/server/tests/pumps.rs`) | same | |
| A pump sets the height anew from where it stands. Pumps side by side don't add up. Without power it lets liquid through one way and pushes nothing | A pump lifts from where it stands and draws its force from a shaft; without force liquid runs through it one way | same | |
| When sources meet, the highest push counts | Each source serves whoever it reaches, the weakest first | same effect | |
| Valves let liquid through one way and can limit it | Not in the content | missing | 16 |
| Tanks store liquid and push a little when full | Tanks store; joined tanks stand equally high | push: missing | 16 |
| A pipe holds one liquid; a lever empties a pipe or the whole network | One liquid at a time in all that hangs together. Taking a tank down empties it | lever: missing | 16 |
| Liquid sloshes back and forth, so nearly full pipes give uneven flow | Shared by need once a second | on purpose: players fight this, and nobody enjoys it | |
| By-product water has no right of way, and lines jam unless players build around it | By-products first; a water intake fills only to half | on purpose: the first proof jammed without it | 16 |
| Liquids can be packed and carried on belts | Barrels in the content | same | |

## Carts, rail and boats

Built: routes between cart yards, rail yards and river docks (`crates/animals/src/carts.rs`, `docs/decisions/animals.md`). The kind of yard says what drives there.

| How players know it | Ours now | Verdict | Task |
|---|---|---|---|
| A stop is set to load or to unload | The same | same | |
| Road vehicles follow a path the player lays, and several share it without crashing | A route; the game finds the way round hills, along rivers and past buildings. A player may set points (not in the menu) | partly | 17 |
| The whole load changes hands at the end of a short stop | The same | same | |
| Vehicles need fuel, which the stop hands out | None; rail yards and docks draw force from a shaft | open: fodder for horses would fit and use up chaff | 17 |
| Rail stops: list of stations, waiting time, choice of goods per stop | Up to eight stops, each with its goods and waiting time; both can change while carts drive | same | |
| Trains carry liquids from pipe to pipe | The same: a wagon and a barge have a tank besides their room for goods, a rail yard and a dock have pipe ports | same | |
| While a train loads, the station's belts stand still, so players add chests | Nothing | on purpose not: belts keep running. The pause is only a trap | |
| Rails carry power to all stations | No | on purpose: force comes through shafts, so far sites need their own wheels | |
| Signals keep trains apart | One train on each stretch between two stops | same, simpler | |
| Flying carriers link two places each, over any land | None; a barge late in the game | on purpose: the setting, and a road can be ambushed | |

## Ore places

| How players know it | Ours now | Verdict | Task |
|---|---|---|---|
| Poor, normal and rich places give half, normal and double | 50, 100 and 200% (`extraction_is_exact_over_time`) | same | |
| They never run out | `Deposit` has no amount | same | |
| One mine per place | The factory doesn't check: it doesn't know which place. The world has to | missing | 1 |
| A rich place gives more than a slow belt carries; the mine then waits | Follows from the belt and output rules | same | |
| A better mine is set over the old one and keeps its connections | `Refit`: belts and shafts stay (`a_better_mine_goes_over_the_old_one`). With the better mine in hand, a click on the old one | same | 5 |
| Gathering by hand gives more at rich places | One piece a second everywhere (`Players::mine`) | on purpose: by hand matters for minutes only | |

## Making things by hand

| How players know it | Ours now | Verdict | Task |
|---|---|---|---|
| At a bench, holding a button; slower than machines | A list of up to 100 runs at a time, anywhere, also while walking (`Players::craft`) | on purpose: holding a button is no fun and keeps a player from the team | |
| Simple products can be made by hand, complex ones need machines | `by_hand` on 17 recipes | same | |
| Equipment has its own bench | No bench | on purpose: weapons are no factory product | |

## Building, dismantling and building aids

| How players know it | Ours now | Verdict | Task |
|---|---|---|---|
| Dismantling gives back the full cost and the contents | Exact (`what_is_paid_comes_back_exactly`, `Factory::contents`) | same | |
| If the bag is full, the rest lies in a crate | Players only refuse what doesn't fit; the world has no rule yet | missing | 6 |
| Mark many things and remove them at once | One at a time | missing | 6 |
| When a machine goes, its belts stay | They go with it (`Building::removal`), up to 50 m of belt | same: only the piece at the machine goes | 2 |
| The first floor touches the ground, later ones attach to it, nothing falls down | A floor also holds on to a floor beside it, so bridges and overhangs work (`floors_reach_out_from_floors_and_belts_pass_through_openings`) | same | 7 |
| Machines never overlap; belts, pipes and poles may, with a warning | Blocks never overlap, and none may stand on a belt. Belts pass walls through a wall with an opening, lifts pass floors through a floor with one | same | 7 |
| Highest building point *(not confirmed)* | 200 m above the land | same for all practical use | |
| Most things in one world *(not confirmed)* | The budget is 40,000 machines ([QUALITY.md](QUALITY.md)); no limit for players | open: a limit per team, before others can join | |
| Lines snap to openings and floors; holding the ghost still and nudging it | `crates/hands` | same | |
| Build up to ten in a row with one click | Pull: an area of floors, walls, machines or whole copies, up to ten each way; the wheel sets the room between; belts and shafts that fit join by themselves (`crates/hands`) | wider | |
| Copy something that stands, with its settings | One machine with its recipe, or an area with its lines, up to 400 pieces; steps back and forth (`crates/client-core/src/work.rs`) | wider | |
| Save a part of a factory and place it as one, also remove it as one | `PlaceMany` planned; 235 ready-made plans in `content/extra` | missing | 12 |
| Hovering near power to build high up | Nothing | on purpose no flying: it would pass over every wall in a raid. Instead a building view | 12 |

## Tasks

In the order in which players notice them. "Tests" are what would prove it. Every change to `crates/factory` also goes into the slow reference (`tests/common/slow.rs`), so `equals_the_slow_reference` keeps its worth, and into `loading_changes_nothing_that_follows`.

**1. Real belts, and nothing that only pretends** (simulation core, content data)
Goal: one distance between goods for all belts (1 m); the world works out `travel` from the length and `gap` from the kind. One mine per ore place. The loader reads what it skips today, and the factory refuses what it can't do yet: priority merger, weight tower, engines with a second supply.
Files: `crates/world`, `crates/content/src`, `plan` in `crates/factory/src/site.rs`, `content/source`.
Tests: a 50 m belt of each kind holds the same number of goods when blocked; a wrong `gap` is refused; a second mine at the same place is refused; the unfinished things are refused by name.

**2. Belt posts: built.** (simulation core, building, content data)
Goal: lines of any length, open ends, chained lifts. A post has one way in and one way out and adds no pause.
Files: `crates/factory/src/{node,site}.rs`, `crates/building/src/lib.rs`, `crates/content`, `content/source`, content format.
Tests: 500 m over ten posts carry the full number for each kind; blocked, goods touch across a post; when a machine goes, the line up to the last post stays with its goods; 85,000 belts with posts stay in the budget.

**3. Why does it stand still? Built, but for a network's numbers in a window.** (simulation core, UI)
Goal: each machine says one of: working, waiting for a named product, output full with a named product, no recipe, switched off, not connected, too little power, pin broken. Also its share of working time over the last minutes. A network says supply, use now and the most possible.
Files: `View` in `crates/factory/src/lib.rs`, `power.rs`, `crates/client-core`, `client/ui`.
Tests: one small factory per reason; the share of time equals that of the slow reference; the numbers of a network equal sums made by hand.

**4. Overload with a pin to repair: built.** (simulation core; the person confirms the rule)
Goal: the proposal above. Files: `crates/factory/src/{power,state}.rs`, `crates/api` (`ResetPower`, two events), SIMULATION.md, `content/data/balance`.
Tests: 14 seconds of shortage break nothing, 15 do; one second of enough supply starts the count anew; after a repair without less load it breaks again; no fuel anywhere breaks nothing; no single stolen key part breaks a pin; straining and broken survive saving; the count is the same in long stretches.

**5. Replace in place: built.** (simulation core, building)
Goal: a better belt, lift or mine over the old one, both ways; a splitter, merger or post onto a running belt; take goods off a belt. Pay the difference.
Files: `crates/api` (`Upgrade`), `crates/factory/src/{belt,site}.rs`, `crates/building/src/lib.rs`, `crates/world`.
Tests: goods stay on the belt in order and at the same place in metres; nothing appears or vanishes over random replacing; cost and refund add up; a refused replacement changes nothing.

**6. Remove many, and a parcel for what doesn't fit: done, in the world and in the game.** (building, players)
Goal: up to 50 things in one command; what the bag can't hold waits in a parcel on the spot. Files: `crates/api`, `crates/world`, `crates/players`.
Tests: removing a random factory with a full bag loses nothing; two players removing the same thing get it once.

**7. Floors that reach out, and openings for belts: built.** (building, content data)
Goal: floors attach to floors beside them; belts and lifts pass walls and floors only through an opening; no machine or wall on top of a belt.
Files: `crates/building/src/{lib,line,grid}.rs`, `content/source`.
Tests: a 20 m bridge between two towers; a wall over a belt is refused, a belt through an opening is not; random building still never overlaps. Raiding and defence reviews how strong an opening is.

**8. Walk on belts: built.** (player and controls, building)
Goal: belts are solid from above and carry whoever stands on them. Files: `crates/players/src/walk.rs`, `crates/building`, `crates/api` (`Solids`).
Tests: standing still on a belt moves a player as fast as its goods; nobody is pushed into a wall; 40 players stay in the budget. Raiding and defence has to know: a belt becomes a way in.

**9. Speed setting: built, but not the window that works out the speed.** (simulation core, UI)
Goal: `SetSpeed` in whole percent with the power curve; the window works out the speed for a wanted output. Files: `crates/content`, `crates/factory/src/{node,site,state}.rs`, `crates/api`.
Tests: 37%, 133% and 250% are exact over an hour; changing speed mid-run loses no work; power equals the curve.

**10. Sorters: built. Priority mergers: open.** (simulation core, content data)
Goal: five rules per exit (product, any, any without a rule, left over, closed) and three ranks per entrance. Files: `Junction` in `crates/factory/src/node.rs`, `site.rs`, `state.rs`, `crates/api` (`SetFilter`), `crates/content`, content format.
Tests: each rule alone and in pairs; left over gets nothing while another exit has room; a product without an exit blocks and is named by task 3; a low rank gets nothing while a high one has goods; equal ranks share to one item.

**11. Engines as in the content** (simulation core)
Goal: fuel in step with the load, a second supply, left-overs. Files: `Engine` in `crates/factory/src/node.rs`, `power.rs`.
Tests: half the load burns half the fuel over an hour, to one piece; no water, no force; a full exit for clinker stops the engine. The part with water waits for task 16.

**12. Building many at once** (building, tools and UI of the client)
Goal: rows of ten, copy with settings, ghost held still and nudged, plans saved and placed as one. A building view: the camera leaves the body, up to 40 m and only over the team's own land, and never while a raid is on.
Files: `crates/api` (`PlaceMany`), `crates/world`, `client/tools`, `client/ui`.
Tests: a plan is paid and built as a whole or not at all; settings come along; placed and removed, the world is as before; no command reaches farther than the building view allows.

**13. Tiers, key parts and theft** (simulation core, raiding and defence)
Goal: `PlacePart`, `Steal`, tiers from the content. Files: `crates/factory`, `crates/api`, `crates/raids`, `crates/content`.
Tests: after a theft the machine runs on one tier lower from the next tick, and nothing inside is lost; the machines behind it only get less; the part exists exactly once.

**14. Weight towers, clutches and wind** (simulation core, content data)
Goal: storage bridges a shortage before anything slows; a clutch cuts a network; ranked clutches open before a pin breaks, and only a player closes them again; wind swings between its limits the same way on every computer.
Files: `crates/factory/src/{power,state,site}.rs`, `content/source`.
Tests: energy in equals energy out plus what is left; an empty tower starts the count of task 4; the lowest rank opens first.

**15. Limits of shafts** (simulation core)
Goal: too much force breaks the pin of that shaft, not of the whole network. Start with shafts that are the only link between two parts; there the load is clear. How rings share force needs a proof first.
Files: `crates/factory/src/power.rs`, a proof in `docs/proofs`.
Tests: 200 kW holds and one machine more breaks; the part behind it stands, the rest runs on; cost with 240 networks within the budget.

**16. Liquids** (simulation core)
Goal: the table above. Start with a proof of flow limits and height, because flow-proof left both out. Files: `docs/proofs`, `crates/factory` (a new `pipe.rs`), `crates/building`, `content/source` (valve, push of sources).
Tests: equal to a slow reference; nothing above the push gets liquid; waste water never jams while a use for it runs; two liquids never meet.

**17. Horse carts** (simulation core, world and terrain)
Goal: stops that load or unload, routes, several carts, belts that keep running. Files: `crates/animals` (`carts.rs`), `crates/api` (`SetRoute`, `AssignCart`), `crates/world`. Built; how it works is in `docs/decisions/animals.md`.
Tests: as in flow-proof, near and far give the same state; a cart on the road is in the save; goods per hour equal load divided by round trip.

**18. Machine parts** (content data, simulation core)
Goal: the chosen parts from `content/extra` work. Needs 9 and 13. Files: `crates/content`, `crates/factory`, content format.
Tests: every tenth run free, exactly; no loop gives something for nothing.

**19. Rail and barges** (simulation core, world and terrain). Built.
Goal: list of stops, waiting time, goods per stop, one train per piece of track. Needs 17. Files: as 17.
Tests: as 17; two trains never share a piece of track and never wait for each other for ever.

### What can run side by side

- **First:** 1, because 2, 5, 9, 10 and 11 build on it.
- **Then three lines at once:** belts 2 → 5 → 10; power 3 → 4 → 11 → 14 → 15; building 6, 7 and 8 in any order.
- **Machines:** 9 → 13 → 18, beside the power line if one person merges `node.rs`.
- **12** needs 2 and 6. The proof for **16** and the design of routes for **17** can start now; both need new files only.
- Four things touch the same files in all lines: `crates/api`, `state.rs`, the slow reference and the save version. Agree on the new commands of 4, 5, 6, 9 and 10 in one go.

## Checked with small factories

`crates/factory/tests/known_rules.rs`, 8 tests. Four mistakes put in on purpose (merger and splitter without turns, a splitter that waits for its turn, one tick lost per run) each failed at least one of them. Tried once and not kept: the priority merger shares evenly, `AddBelt` takes a wrong `gap`, goods can't be taken off a belt, and a shaft carries more than its limit.

## Not confirmed

- How much a machine's inputs hold. The wiki gives about a stack for outputs only; a forum says both follow the stack size.
- Taking goods off belts by hand, the highest building point, and the most things in one world.
- Whether ranked switches close again by themselves, and whether a network whose generators all run out of fuel needs a repair.
- The ranks of the priority merger come from a player's guide, not the wiki.
- The wiki pages were read as stored copies. Some call themselves unfinished, and the latest version may differ.

## Sources

- Belts: [belts](https://satisfactory.wiki.gg/wiki/Conveyor_Belts), [lifts](https://satisfactory.wiki.gg/wiki/Conveyor_Lifts), [poles](https://satisfactory.wiki.gg/wiki/Conveyor_Poles)
- Junctions: [splitter](https://satisfactory.wiki.gg/wiki/Conveyor_Splitter), [merger](https://satisfactory.wiki.gg/wiki/Conveyor_Merger), [smart](https://satisfactory.wiki.gg/wiki/Smart_Splitter), [programmable](https://satisfactory.wiki.gg/wiki/Programmable_Splitter), [rows of splitters](https://satisfactory.wiki.gg/wiki/Manifold), [priority merger](https://gamever.io/knowledge-base/satisfactory-priority-merger-how-input-priority-actually-works) (guide)
- Machines: [production lines](https://satisfactory.wiki.gg/wiki/Tutorial:Production_line), [buildings](https://satisfactory.wiki.gg/wiki/Buildings), [storage](https://satisfactory.wiki.gg/wiki/Storage_Container), [buffers](https://steamcommunity.com/app/526870/discussions/0/4691154324419523495/) (forum)
- Speed: [clock speed](https://satisfactory.wiki.gg/wiki/Clock_speed), [amplifier](https://satisfactory.wiki.gg/wiki/Production_amplifier)
- Power: [power](https://satisfactory.wiki.gg/wiki/Power), [electricity](https://satisfactory.wiki.gg/wiki/Electricity), [ranked switches](https://satisfactory.wiki.gg/wiki/Priority_Power_Switch)
- Liquids: [pipes](https://satisfactory.wiki.gg/wiki/Pipelines), [height](https://satisfactory.wiki.gg/wiki/Head_lift), [pumps](https://satisfactory.wiki.gg/wiki/Pipeline_Pump), [tanks](https://satisfactory.wiki.gg/wiki/Fluid_Buffer), [valves](https://satisfactory.wiki.gg/fr/wiki/Valve)
- Transport: [truck stops](https://satisfactory.wiki.gg/wiki/Truck_Station), [paths](https://satisfactory.wiki.gg/wiki/Vehicle_Paths), [train stations](https://satisfactory.wiki.gg/wiki/Train_Station), [freight](https://satisfactory.wiki.gg/wiki/Freight_Platform), [drones](https://satisfactory.wiki.gg/wiki/Drone_Port)
- Ore: [places](https://satisfactory.wiki.gg/wiki/Resource_Node), [mines](https://satisfactory.wiki.gg/wiki/Miner)
- Building: [building tool](https://satisfactory.wiki.gg/wiki/Build_Gun), [overlap](https://satisfactory.wiki.gg/wiki/Build_clearance), [ramps and floors](https://satisfactory.wiki.gg/wiki/Ramp), [plans](https://satisfactory.wiki.gg/wiki/Blueprint_Designer), [hovering](https://satisfactory.wiki.gg/wiki/Hoverpack), [first steps](https://satisfactory.wiki.gg/wiki/Tutorial:How_to_play)
