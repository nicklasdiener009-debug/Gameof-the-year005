# Bots, and a small server to try them on

    python3 -m pytest .                          fast tests, about half a minute
    python3 -m pytest . --slow                   also plays the first two stages and runs 25 crashing players, seven minutes more
    python3 -m pytest test_bots.py --long -k three   one bot plays three stages, about twenty minutes
    python3 team.py ../../content/data --bots 4 --stages 2 --crash-hours 0.5
    python3 leavers.py ../../content/data        every command at every moment on four connections
    python3 udp.py ../../content/data            the stand-in server on a real UDP port

Needs only Python, and pytest for the tests.

| File | What it is |
|---|---|
| `standin.py` | A small stand-in for the game server. It takes the commands of `docs/plan/INTERFACES.md`. It will be thrown away once the real server can take its place. |
| `client.py` | What a bot sees and does: `view`, `send`, `answers`, `events`. For the real server, write one more class with these four parts on top of the client core. |
| `brain.py` | A bot that plays stages 1 to 3 from the content data: first by hand, then with lines of machines, belts, pipes and shafts, with a way out for every by-product. |
| `team.py` | Several bots of one team that share the work, drop out at random moments and come back. |
| `net.py` | Client and server ends of a connection over packets that may get lost. |
| `leavers.py` | Workers that crash at a planned moment, forget everything and come back, in a simulated network made of `tools/netsim`. |
| `real.py` | The real thing: starts `ff-server`, one `ff-player` (`tools/player`) for each bot, and if wanted a bad line between them. |
| `alone.py` | One player with a workshop in the real world of the server, without the server (`ff-alone` in `tools/player`): 53 hours of play in a quarter of a minute. |
| `works.py` | The player of `alone.py` builds a real factory for the first great delivery: extractors on the ore, long shafts, rows of machines between chests. |
| `pair.py` | The same with two players in one world: one has the workshop and the machines, the other the ore, the barley and the raw goods. |
| `stage.py` | The two of `pair.py` play the whole first stage on the real server with real clients, much faster than the clock (`ff-stage` in `tools/player`), with bad lines, drop-outs and power cuts of the server. |
| `endure.py` | Does a world stay healthy? A factory grows for some days and then keeps its size for many more; memory, save and update time must stop growing too (`ff-endure`). |
| `gaps.py` | Which goods the real rules can't make yet, for each stage. It asks the factory itself. |
| `together.py` | Two players build one factory on the real server, drop out and come back while the server loses its power. |
| `many.py` | 25 players on the real server over bad lines, who drop out all the time, and a count of every floor they laid. |
| `record.py` | Records a game as its list of commands, and plays it again to the same end. |
| `film.py` | Turns a recorded game into a short film from above. Needs Pillow and ffmpeg; not covered by the tests. |
| `udp.py` | The same over real sockets. |

## What it showed (2026-12-21, on the content of that day)

- One bot finishes stage 1 in about 9.3 hours of game time, about half of it waiting for two products of the delivery. It never stops to think, so this is a lower limit for one player who builds each line once. No item was copied or lost.
- One bot finishes stages 1 and 2 in 50.2 hours of game time, 41 of them in stage 2, with 934 machines and 2,908 things built. The content plans 23 hours for both. The bot walked for 39 of its 50 hours, because it fetches every load on foot from the chest of that line. So carts, horses and shared stores decide how long stage 2 takes, far more than the speed of machines. It is one careful but clumsy player, not a measurement of people.
- Two bots finish stage 1 in 6.8 hours, four in 7.0 instead of 9.3 for one: waiting for the two slowest products decides, not hands. Stages 1 and 2 take two bots 40.7 hours and four bots 47.0, because every bot builds more lines than the delivery needs. Better sharing would help, so this says little about real teams.
- Teams of 3 and 4 that dropped out 198 to 296 times finished both stages in 38 to 44 hours. A bot that comes back takes over what it or somebody else left half built. Nothing was copied or lost. It found one way to get stuck: a bag full of parts for work that others had finished; bots now put those into shared chests.
- 80 planned crashes on each of four connections, one for almost every command, the first and second time, at five moments: nothing copied, lost or done twice, and every bot was back within 1.3 seconds.
- 25 players in one world, each crashing six times, on three connections: the same result.
- Taking away any one of three rules is noticed: the welcome tells the last command number, a repeated command is not carried out again, and packets of a connection that was given up are ignored.
- Goods yard and riding horse (2026-12-22, `team.py --bots 1 --stages 2 --habits yard,horse,kit`, with `--spread 1.5` for the wide map). The yard is real here: all 52 lines end within 30 m of one point, over 15 km of belts in all, that the bot pays for.

  | What the bot does | Map of the bots | Same map, 1.5 times as wide |
  |---|---|---|
  | content before the horse, on foot | 50.4 h | 70.5 h |
  | rides, takes belts for a whole line along | 28.2 h | 36.2 h |
  | the same, and all lines end in a yard | 30.9 h | 36.5 h |

  The horse saves nearly all of the hours. The yard saves 4 to 7 more hours of walking, but the bot then waits that much longer or more for materials. Not in here: storehouses, splitters, saddlebags, carts, and sites 850 m apart.

- Stage 3 (2026-12-22, one bot with a horse, `team.py --bots 1 --stages 3 --habits horse,kit`): all 15 unlocks after 64 hours of game time, the great delivery after 145, in one unbroken game. Stages 1 and 2 are 26 of those. The content plans 18 hours for stage 3. More than half of the time goes into building lines for the delivery, by one pair of hands:

  | Line | Machines | Lines built | Hours to build one |
  |---|---|---|---|
  | `scribes_library` | 296 | 2 | 25 |
  | `ring_of_pumps` | 97 | 3 | 5 |
  | `rose_window` | 59 | 3 | 3 |
  | `printed_book` | 100 | 1 | 6 |

  At the end 11,464 things stood there, belts and shafts among them. A team would share this work; that is not measured yet. Five things stopped the bot on the way: a recipe that only unpacks what was packed, by-products that filled their chest until the line stood still, prices larger than a bag, no water left for a third library, and ore places that were booked by only looking for room. The game takes about twenty minutes to compute.

- The same game after the great delivery of stage 3 was halved and its unlocks got a third cheaper, with the 30% that a player alone delivers (`team_delivery_pct_1`): stage 1 after 5.5 hours, stage 2 after 18.1, all unlocks of stage 3 after 52.8, the end after 91.0. So stage 3 takes 73 hours instead of 120: 35 for the unlocks and 38 for the delivery. One library line still takes 24 hours to build, for only 42 libraries, and that is nearly two thirds of the delivery. `team.py` gives every team its share now; `--full` turns that off.

## On the real server (2026-12-22)

    python3 together.py                          under two minutes; needs Rust
    python3 alone.py --stage                     the whole first stage by the real rules, 15 seconds; needs Rust
    python3 together.py --connection awful       the same over a bad line
    python3 stage.py --line mobile --drop 60 --kill 120 --faster 50     the whole first stage with all troubles, 20 to 30 minutes
    python3 endure.py                            12 game days, up to 2,000 machines, under four minutes

Every change plays this once on a direct line. It passes only if both players see the same factory, both see the floor the other one laid and stand on it, two wishes for one place gave one floor, no copy of it differed from the server's, nothing was built twice, every save adds up and every log gives the same world again. With `--slow` it is played over three bad lines too.

    python3 many.py                              25 players for a minute and a half, half on `mobile`, half on `awful`

On 2026-12-22 (60 s, seed 1) they dropped out 161 times, often right after a wish. Nobody was sent away, no floor was lost or laid twice, nobody could take up another team's floor, and players in one place saw the same. The slowest return took 25 s, on a line that breaks for 10 s now and then. The server lets in 8 connections from one address, so `netsim.py --homes` gives every player one of their own.

With `--calm --connections good` nobody drops out: each player then takes 48 kbit/s down and 49 up, packet addresses and joining included, and the server uses 7% of one core. There are floors in that world, but no factory yet.

It found that on a bad line a wish could overtake the last steps: whoever stopped and mined at once was told `Busy`. Since a wish waits for the steps before it, that is over, and the bots no longer try again.

- By the real rules (2026-12-22, `alone.py --stage`), one player who automates nothing has all unlocks of stage 1 after 10.4 hours of game time and the full great delivery after 53.3. Seven of the unlocks are paid within 47 minutes with what hands make. Of the 53 hours, 31 are spent at a machine that is loaded and emptied by hand, 11 gathering, 6 walking and 5 making things by hand. No item was lost or came from nowhere. The land is the small test map, where every ore is within 220 m of the start.
- `alone.py --line`: as soon as belts are unlocked, the same player builds a line from trees to planks in a chest, two belts and two shafts, turned by one horse mill. It stands after 34 minutes of game time and makes 45 planks a minute, exactly what the recipe promises.
- `works.py`: with a factory the same player ends stage 1 after 28.5 hours instead of 53.3. The player still carries all goods between the machines, so this isn't the end of what a good player can do. Fuel counts as much as machines: a horse mill burns 10 barley a minute whether one bench works or as many as it can turn, and a farmstead grows 60, so machines share mills until each is fully loaded. Mills loaded with up to 2.5 times what they can turn saved 3 hours, but with the safety pin (first tried on pull request 146) such a factory stands still for good.
- `pair.py`: two players end stage 1 after 20.0 hours, one alone after 28.5 (17.4 and 25.2 with overloaded mills). The same game played twice ends at the same step.
<<<<<<< HEAD
- `loop.py`: two players of two teams on the real server go through the whole loop in under a minute: pay an unlock, build a wall and a door, sign up, raid, break the wall, strike with a sword, drop out, survive two server restarts and see the raid end. Raid thresholds (stage 3, 30 hours) are lowered for it. Expeditions, stealing and other worlds are not in the game yet.
=======
- `walls.py`: the same two players go on into stage 2 on a test map with its ores. After 25.9 game hours in all they have `coal_and_coke` and the first line with liquids: a kiln whose tar runs into a cistern and a boiling vat that makes pitch. The rest of stage 2 is not played yet.
>>>>>>> origin/main
- `gaps.py`, since pipes are in: every good of all five stages can be made (38, 64, 75, 82 and 80), and all unlocks and great deliveries can be paid. It asks whether a recipe can run at all, so it says nothing about power, flow or height.
- `stage.py`: on the real server two players end stage 1 after 17.3 hours of play when nothing goes wrong (twice), as the rules alone promise. With drop-outs every hour and a power cut every two, on average, it takes 17.8 to 18.1 hours: 31 and 37 drop-outs and 9 power cuts each on `mobile`, 32 and 10 on `awful`. After each of the 28 power cuts the server was back at the very step it had, with every machine, belt and item the same. No item was lost or doubled, and no client ever had a wrong copy of the factory.
- On the server with animals and carts the same game took 18.3 to 18.8 hours, five times on `awful`: 177 drop-outs, 67 power cuts, nothing lost or doubled. That was with overloaded mills; without them expect about 2.5 hours more. A client that was without a line for over a minute gives up its old copy of the factory and asks for a new one; the report counts that apart from a copy that is wrong.
- A player whose moves come too late is set back some metres by the server after it seemed to have arrived. The first bots then stood too far from the ore; now they look and walk on.
- `endure.py`: with 2,000 machines for 12 game days, and with 500 for 61, nothing goes on growing after the factory stops: 21.6 and 10.8 MB of memory, saves of 180 and 64 kB, 10 and 3.3 microseconds for an update (the slowest 2.8 ms). Meanwhile players emptied chests, tore down and rebuilt a fifth of the chests and belts each round, left and came back. Every day the world was written, read again and compared ten seconds later: always the same, no item missing. Hands make goods out of nothing there, so it says nothing about hours of play.

## Limits

- `ff-stage` divides delays by the speed of the clock. A hiccup of the machine isn't divided: at 100 times speed 50 ms are 5 seconds without a line for the players. On a busy machine they are set back by some metres and walk on.

- The stand-in has no walls, storeys, turned machines, splitters, lifts, carts or removal, and no second product on a chest. Everything the drafts leave open is a guess in `ASSUMED` at the top of `standin.py`.
- The client gets the whole small world several times a second. The real game sends a mirror.
- Bots of a team talk through shared memory in the same program, not through the game. What a bot was building survives its drop-out there, as if the others had seen it.
- Long belts and pipes run over posts and may cross everything. Goods sold at a market hall disappear, and money is not counted.
- The test map has a place for every basic ore each 70 m, which is kinder than the real world.
