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
| HOURS_OFF, TOO_SHORT | A stage is more than 30% off its planned hours, or the game is under 100 hours. A warning until `measured` is true in `assumptions.json`, then an error. |
| TRADE_FROM | Information only: from which goal on a region needs other regions. It looks at whether a resource occurs there, not at how much. |

## How the hours are estimated

For each goal, in order, a simulated team plans the new recipes, finds new raw resources, builds machines and waits for production. It picks the number of machines that finishes soonest. Machines stay and keep working. The parts for new machines come from the machines already there, so a factory grows at a limited pace. A quick, a typical and a slow player are shown; the typical one is compared with the plan.

Planning a recipe takes longer the more it has to connect: every belt counts once, every pipe twice.

### Where the numbers come from

Nothing is measured in our game yet, so wrong hours only warn. Use the hours to compare stages and to see the effect of a change.

- **Yardstick:** Satisfactory 1.0, put into our format by `content/reference/yardstick.py`, comes out at 70 / 101 / 158 hours for one quick, typical or slow player. Real players say 70 and 113 hours, and first runs 100 to 200 ([player reports](https://steamcommunity.com/app/526870/discussions/0/4843149028231506387)). Its director said 80 to 100 ([interview](https://www.pcgamesn.com/satisfactory/satisfactory-game-length)). All player speeds were multiplied until this fitted. How the time splits between planning, building and exploring is still a guess.
- **Several players:** a team of n works n^0.8 times as fast. This is a guess without a source, and it matters a lot.
- **Expeditions:** 25 minutes each, half succeed, a success gives one found recipe. These are proposals, not decided.
- `ranges` holds a low and a high value for every guess. `study` tries them one by one.

Not counted yet: transport costs and routes, walking, machine tiers and speed settings, resource limits per site, raids, trade delays, and expedition loot other than recipes. Extractors run at 100% purity. Basic raw solids can also be picked up by hand.
