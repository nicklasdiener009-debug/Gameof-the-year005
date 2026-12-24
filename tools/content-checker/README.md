# Content checker

Reads a content folder in data format 1 and answers three questions: can every product be made, does anything lead nowhere, and how many hours does each stage take?

    pip install -r requirements.txt
    python3 -m content_checker <content folder>          full check
    python3 -m content_checker <content folder> --no-hours
    python3 -m content_checker.study <content folder>    which guesses matter, team sizes, expeditions
    python3 -m pytest tests

Exit code 0 = fine, 1 = errors in the content, 2 = the folder is not well-formed. It uses `structure/content-format/check_content.py` for reading; pass `--format-checker` if that file moves.

## What it reports

| Code | Meaning |
|---|---|
| GOAL_BLOCKED | A milestone or delivery needs something that can't be made yet. The text says why. |
| NOT_MAKEABLE, ONLY_OPTIONAL, NOT_AUTOMATIC | An item nobody can make, only with a lucky find, or only by hand. |
| DEAD_END, ONLY_SOLD | A product or whole chain that leads to no goal, building or power, or only to a sale. |
| JAM | A left-over that has no use at that point. A liquid or gas stops the line (error), a solid fills storage (warning). |
| FREE_ITEMS | Recipes that together make items out of nothing. |
| NEVER_RUNS, NOT_BUILDABLE, UNLOCKED_TOO_EARLY, NEEDS_ORDER, MACHINE_UNUSED | Mistakes in unlocks and buildings. |
| HOURS_OFF, TOO_SHORT | A stage is more than 15% off its planned hours, or the game is under 100 hours. |
| STEP_TOO_LONG | An unlock takes more than 3.5 hours, or a great delivery more than 35% of its stage: too long without something new. |
| LANDMARK | The Expedition Gate, the Raid Gate or the Great Alarm Bell opens outside its hours. All these limits are in `assumptions.json`. |
| TRADE_FROM | Information only: from which goal on a region needs other regions. It looks at whether a resource occurs there, not at how much. |

## How the hours are estimated

For each goal, in order, a simulated team plans the new recipes, finds new raw resources, builds machines and waits for production. It picks the number of machines that finishes soonest. Machines stay and keep working. The parts for new machines come from the machines already there, so a factory grows at a limited pace. A quick, a typical and a slow player are shown; the typical one is compared with the plan.

Planning a recipe takes longer the more it has to connect: every belt counts once, every pipe twice. Work by hand and a better mine on an ore the team already digs need no plan. Smaller teams bring their share of each great delivery (`team_delivery_pct_*`); their hours are shown, not judged.

### Where the numbers come from

Nothing is measured with people in our game yet. The hours are still a rule, so that no change makes a stage longer or shorter unnoticed; when playtests give real numbers, change `assumptions.json`, not the rule.

- **Yardstick:** Satisfactory 1.0, put into our format by `content/reference/yardstick.py`, comes out at 70 / 101 / 158 hours for one quick, typical or slow player. Real players say 70 and 113 hours, and first runs 100 to 200 ([player reports](https://steamcommunity.com/app/526870/discussions/0/4843149028231506387)). Its director said 80 to 100 ([interview](https://www.pcgamesn.com/satisfactory/satisfactory-game-length)). All player speeds were multiplied until this fitted (again on 2026-12-23, when carrying came in: times 0.945). How the time splits between planning, building and exploring is still a guess.
- **Several players:** a team of n works n^0.8 times as fast. This is a guess without a source, and it matters a lot.
- **Expeditions:** 25 minutes each, half succeed, a success gives one found recipe. These are proposals, not decided.
- `ranges` holds a low and a high value for every guess. `study` tries them one by one.

- **Carrying:** prices and the parts for new machines are carried by hand, one round for every kind of goods, 200 m each way, on foot or with the best horse, half as often once horse carts drive. A guess.
- **Used up again and again:** a meal and a drink for each player every half hour, and what 200 pieces of the newest wall eat, at 3 played hours a day. A guess.
- **Small teams:** the planned hours are for a team of four. Planning a line takes one head the same time however little it has to make, so alone the game would take 274 hours. The villages make some goods for a small team instead (`village_*` in `content/source/team_sizes.json`, rules in `crates/world/src/village.rs`); such a good costs half the planning of a line, and comes no faster than the villages make it. The player is taken to pick, before each milestone, the goods that save the most planning. That gives about 136 hours alone, 128 for two, 121 for three. The check holds every stage alone under 1.8 times the plan, and a smaller team always behind a larger one.

Not counted yet: transport costs and routes, walking between machines beyond that, machine tiers and speed settings, raids, trade delays, and expedition loot other than recipes. Extractors run at 100% purity. Whether the ore places on the map give enough is checked by `content/supply.py`. Basic raw solids can also be picked up by hand.
