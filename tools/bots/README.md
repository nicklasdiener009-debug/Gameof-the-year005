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
    python3 together.py --connection awful       the same over a bad line

Every change plays this once on a direct line. It passes only if both players see the same factory, both see the floor the other one laid and stand on it, two wishes for one place gave one floor, no copy of it differed from the server's, nothing was built twice, every save adds up and every log gives the same world again. With `--slow` it is played over three bad lines too.

    python3 many.py                              25 players for a minute and a half, half on `mobile`, half on `awful`

On 2026-12-22 (60 s, seed 1) they dropped out 161 times, often right after a wish. Nobody was sent away, no floor was lost or laid twice, nobody could take up another team's floor, and players in one place saw the same. The slowest return took 25 s, on a line that breaks for 10 s now and then. The server lets in 8 connections from one address, so `netsim.py --homes` gives every player one of their own.

With `--calm --connections good` nobody drops out: each player then takes 48 kbit/s down and 49 up, packet addresses and joining included, and the server uses 7% of one core. There are floors in that world, but no factory yet.

It found that on a bad line a wish can overtake the last steps: whoever stops and mines at once may be told `Busy`.

## Limits

- The stand-in has no walls, storeys, turned machines, splitters, lifts, carts or removal, and no second product on a chest. Everything the drafts leave open is a guess in `ASSUMED` at the top of `standin.py`.
- The client gets the whole small world several times a second. The real game sends a mirror.
- Bots of a team talk through shared memory in the same program, not through the game. What a bot was building survives its drop-out there, as if the others had seen it.
- Long belts and pipes run over posts and may cross everything. Goods sold at a market hall disappear, and money is not counted.
- The test map has a place for every basic ore each 70 m, which is kinder than the real world.
