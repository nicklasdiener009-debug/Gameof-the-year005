# Bots, and a small server to try them on

    python3 -m pytest .                          fast tests, about half a minute
    python3 -m pytest . --slow                   also plays the first two stages and runs 25 crashing players, three minutes more
    python3 leavers.py ../../content/data        every command at every moment on four connections
    python3 udp.py ../../content/data            the stand-in server on a real UDP port

Needs only Python, and pytest for the tests.

| File | What it is |
|---|---|
| `standin.py` | A small stand-in for the game server. It takes the commands of `docs/plan/INTERFACES.md`. It will be thrown away once the real server can take its place. |
| `client.py` | What a bot sees and does: `view`, `send`, `answers`, `events`. For the real server, write one more class with these four parts on top of the client core. |
| `brain.py` | A bot that plays stages 1 and 2 from the content data: first by hand, then with lines of machines, belts, pipes and shafts, with a way out for every by-product. |
| `net.py` | Client and server ends of a connection over packets that may get lost. |
| `leavers.py` | Workers that crash at a planned moment, forget everything and come back, in a simulated network made of `tools/netsim`. |
| `real.py` | The real thing: starts `ff-server`, one `ff-player` (`tools/player`) for each bot, and if wanted a bad line between them. |
| `together.py` | Two players build one factory on the real server, drop out and come back while the server loses its power. |
| `record.py` | Records a game as its list of commands, and plays it again to the same end. |
| `film.py` | Turns a recorded game into a short film from above. Needs Pillow and ffmpeg; not covered by the tests. |
| `udp.py` | The same over real sockets. |

## What it showed (2026-12-21, on the content of that day)

- One bot finishes stage 1 in about 9.3 hours of game time, about half of it waiting for two products of the delivery. It never stops to think, so this is a lower limit for one player who builds each line once. No item was copied or lost.
- One bot finishes stages 1 and 2 in 50.2 hours of game time, 41 of them in stage 2, with 934 machines and 2,908 things built. The content plans 23 hours for both. The bot walked for 39 of its 50 hours, because it fetches every load on foot from the chest of that line. So carts, horses and shared stores decide how long stage 2 takes, far more than the speed of machines. It is one careful but clumsy player, not a measurement of people.
- 80 planned crashes on each of four connections, one for almost every command, the first and second time, at five moments: nothing copied, lost or done twice, and every bot was back within 1.3 seconds.
- 25 players in one world, each crashing six times, on three connections: the same result.
- Taking away any one of three rules is noticed: the welcome tells the last command number, a repeated command is not carried out again, and packets of a connection that was given up are ignored.

## On the real server (2026-12-22)

    python3 together.py                          a minute and a half; needs Rust
    python3 together.py --connection awful       the same over a bad line

Every change plays this once on a direct line. It passes only if both players see the same factory, no copy of it differed from the server's, nothing was built twice, every save adds up and every log gives the same world again. With `--slow` it is played over three bad lines too.

It found that on a bad line a wish can overtake the last steps: whoever stops and mines at once may be told `Busy`.

## Limits

- The stand-in has no walls, storeys, turned machines, splitters, lifts, carts or removal, and no second product on a chest. Everything the drafts leave open is a guess in `ASSUMED` at the top of `standin.py`.
- The client gets the whole small world several times a second. The real game sends a mirror.
- One bot plays stage 1 alone. Several bots in one team don't share work yet.
- Long belts and pipes run over posts and may cross everything. Goods sold at a market hall disappear, and money is not counted.
- The test map has a place for every basic ore each 70 m, which is kinder than the real world.
