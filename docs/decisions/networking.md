# Networking and server

None of these is a decision of the person.

**2026-12-21, everything of a tick leaves together, after one flush of the log.** 20 flushes a second, each well under a millisecond on a good disk, and nobody ever hears of something that a crash could undo. Other way: a flush for each command, which costs more and gains 50 ms at most.

**2026-12-21, refused commands are logged and numbered like others.** Then a restart knows every number that was answered, and a wish is done once even if the server is killed between doing and answering.

**2026-12-21, the first use of a name claims it.** The client sends a token, the world keeps only its hash. Whoever has the token is that player. Accounts can replace this without touching the rest.

**2026-12-22, a site is mirrored to the team that has it, and to nobody else.** Its state shows what is in every chest. Before, everybody lost the copy as soon as a second team built there, so one chest of a stranger switched off the pictures of a site. Now nobody else may build there: see [world.md](world.md).

**2026-12-21, the client holds each mirrored site twice.** One is confirmed by the server, the other runs ahead to the moment that is drawn. News that come too late put the second back to the first, so they are never wrong.

**2026-12-21, others are drawn in the past, by as much as this line needs.** Lost messages count like late ones. At least 100 ms, on a bad line up to a second. Corrections of the own body glide, half of it in 150 ms.

**2026-12-21, the test relay is a feature of `crates/net`.** `relay` opens the bad lines of its tests to the tests of the server. No program uses it.

**2026-12-22, strangers wait in a pool of their own.** 48 connections that haven't said who they are, beside 64 of players. Each has 5 s for the handshake, 5 s for the first message and 5 s to say who it is. A player who comes back takes over the place of their older connection, so a full server never locks out its own players. Somebody with very many addresses can still keep the door busy; the answer to that is a list of known players or a service in front, both later.

**2026-12-22, "refused" means "try again" for 20 s.** After 0.1 to 0.3 s first, then up to 3 s, partly chance, so that a crowd doesn't come back as one. The transport does this, not the game. Sixty at once were all in within a second.

**2026-12-22, after a breakdown of the network the server opens it again.** At the same address, once a second. After more than ten in a row it stops with an error instead of running on where nobody can reach it. The log is safe, so the next start goes on from there.

**2026-12-22, a snapshot goes out only as fast as the line takes it.** The next part waits while more than 256 kB wait to be sent. So the largest one, 16 MB, passes through a queue of 8 MB.

**2026-12-22, the engine asks for the factories around a place, and gets one flat picture of one tick.** It is worked out from the mirror at the moment of asking. Belts and machines keep no list for drawing, so what nobody looks at costs nothing. Other way: news about each good, which every engine would have to put together again.

**2026-12-22, looking and clicking is in the client core, not in an engine.** `crates/hands` decides what is pointed at and what a click means. An engine passes the camera and draws the ghost it gets back.

**2026-12-22, looking around costs by the way somebody went, not by what stands there.** The buildings are also kept in squares of 32 m. A square where nothing can have come into sight or gone out of it since the last look is passed over whole. Each player looks around every 8 ticks, in turns, and four at most look for the first time in one tick. What is built or removed is told in the same tick. A test compares it with looking at every single thing. Measured with 20,000 machines, 12,000 belts and 40 players running about, in release, three times each: a tick took 20 to 24 ms in the middle, 47 to 77 at worst, and now takes 2.3 ms, 99% below 8, at worst 11. That is without the flush of the log. The flush takes 0.3 ms, but waits for the disk now and then, once 0.33 s.

**2026-12-22, the whole state is written once for all who need it in a tick,** by up to four threads, because the world stands still meanwhile. The hash for the log, the save and the hashes of the mirrored sites share it. Other way: hash one site after the other over several ticks, but then the log has no hash of one moment.

**2026-12-22, a command names the last move before it.** Otherwise somebody who walks to a chest and uses it at once is "too far away": moves wait up to 100 ms in the server and may get lost, commands don't. The server waits for that move, at most half a second. The price: a command right after a move takes effect as late as the move. Whoever quits before that has given the command all the same: it is carried out when they leave. On an awful line (200 ms, a twelfth lost) about one wish in fifty that is given while walking is still "too far away", because the server skipped moves that came too late. Other way: the server allows more reach than the client, which lets cheats reach farther, too.

**2026-12-22, two programs of one player don't share answers.** Command numbers belong to the player, not to the program. Who plays on a second computer and then goes on at the first would hear the answers to somebody else's wishes. So the server remembers which run of the program gave the last command. The first computer then says "not known whether done" for what was under way, and doesn't repeat it. Other way: numbers of their own for each run, which the server would have to keep for ever.

**2026-12-22, a team is founded by its first player and opened by a code.** Eight letters out of 20 that nobody mixes up when read out, 25 thousand million in all. An address gets about twelve tries an hour. It is in the saves and logs of the world, because a replay needs it: whoever passes those on passes on the code. The code never changes, so somebody who has it and leaves can still tell it on; a new code on wish is for later. Strangers can still found the empty teams of a server, one for each start on the map. The answer to that is a list of known players or a password for the server.

**2026-12-22, bodies of players who are gone are put away, not removed.** After 5 minutes the world steps over them. The player keeps place, bag and what was being made. If something stands there by then, they come back on top of it. Other way: back to the start, which would be a free journey home.

**2026-12-22, names that look alike are refused.** No space at the start, the end or twice in a row, and no signs that can't be seen. Letters of all languages stay possible, so an "А" of another alphabet can still pass for an "A": whoever must be sure looks at the team.

**2026-12-22, a long log is ended early by a save.** Refused commands stand in the log too, so many players who send as much as they may could reach its limit (1 GiB) between two saves, and then the server stops. Now a quarter of that starts a save, and with it a new log.

**2026-12-22, what people do is worked out by the server beside the simulation.** Everybody near sees somebody build, take away, use something, gather and craft, and where they look. The simulation doesn't need it, so it is in no log, save or hash, and a replay comes to the same world. How far up somebody looks is one byte with each movement and each body, in steps of 3 degrees. The rest changes seldom, so it goes on the reliable channel, once for each change. Whoever waits for ingredients or for room in the bag stops looking busy after the time that one piece takes; when it goes on, that shows from the next piece on. Other way: a field in each body, which costs bytes twenty times a second; or clients that guess it from events, which says nothing of what began before they came near. Measured with 20 players close together who all walk and do something every second, messages without what the transport adds: 36.5 kbit/s down for each player before, 41.5 now. The budget is 64. The protocol is 8, the header for engines is 2.

**2026-12-22, tests keep the game's time.** Tests that measure time or way connect through `ff_net::clockwork` (tests only, feature `relay`): an in-memory line that moves only when the test does, with the dice, queues, limits and reasons of the real one and a small copy of QUIC between them. So a slow machine can't change their outcome, and a failure repeats. The real network stays covered by `ff-net`'s own tests and by the server's tests without such bounds; `cargo test --release -p ff-net --lib as_bad -- --ignored --nocapture` compares the two.

**2026-12-22, a held input counts as walked.** While no movement arrives, the server walks on with the last one. It told the player's program only the number of the last movement it got, so the program walked those steps a second time and ran ahead, by up to a metre after a hiccup, and what it did there was "too far". Now the number in the news of bodies counts the held steps too, at most half a second of them, and forgets them with the next movement that finds no other waiting: a program that stood still sends none late. The server walks as before, so nobody gains a step.

**2026-12-22 — Parcels are told (protocol 20).** `ServerMessage::Parcels` lists the parcels of the own team within its sight (position, what is in them) and those that are gone; a parcel out of sight counts as gone, and after a rejoin all come again. Strangers get nothing. The C interface has them as `FfFrame.parcels`, added at the end while version 2 is unreleased. `RemoveMany` now takes one from the command allowance for each thing, at most all that is ever saved up, so that the largest one still gets through. The client keeps doing-news of at most 1024 players and drops item ids that its content doesn't have.

**2026-12-23, a team sets off when all of it who are online are ready, and crosses by reconnecting.** One server holds home and rounds; a player changes world with a `Bye` that says so and the same `Hello` again, so every part of joining, coming back after a broken line and after a restart is the one that was there. Readiness is in no save: after a restart it is said again. Other ways: a second port or a second connection for the round, and queues of a lobby, which come later.

**2026-12-23, behind a dead line nobody runs on.** The server walked on with the last input for up to 10 s and the player's program walked its own way, so after a cut of some seconds a player was set back 17 to 70 m. Now the server lets the body stand after half a second without movements (a guard with the sword stays up), and the program stands after 0.7 s without news and shows the plate of the broken line. What is left is under 5 m and glides. Other way: believe the program where it is, which would let cheats jump.

**2026-12-23, coming in knocks.** On a bad line the wait after a long cut was up to 12 s, because a quiet line notices a lost packet only after seconds. While a program comes in it sends a `Ping` every 100 ms, and the server answers before it knows who that is; the first retry comes after 0.45 s and not after 1 s; a try to connect ends after 4 s and the next follows within a second. Coming in over the awful line of the tests (200 ms, 8 % lost) took at worst 12 s in 120 tries and now 5 s, and play goes on 0.6 to 5 s after a cut of up to 45 s. Who is turned away by a full server waits 8 s before the next try.

**2026-12-23, a body is told when something is new of it.** For three ticks after a change, else every eighth tick, and where somebody with a sword in the hand is, only the fight says. Among 40 guards the worst second took 243 kbit/s for each player and takes 133 now; with 8 of them 94 and 70. Somebody not heard of for two seconds is out of sight, but not in the second after a gap in all news. Still above the 64 kbit/s of everyday play: each drawn sword costs 36 bytes, twenty times a second. Farther swords less often would save more, but the program then takes them for put away.
