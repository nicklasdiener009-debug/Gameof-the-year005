# Networking and server

None of these is a decision of the person.

**2026-12-21, everything of a tick leaves together, after one flush of the log.** 20 flushes a second, each well under a millisecond on a good disk, and nobody ever hears of something that a crash could undo. Other way: a flush for each command, which costs more and gains 50 ms at most.

**2026-12-21, refused commands are logged and numbered like others.** Then a restart knows every number that was answered, and a wish is done once even if the server is killed between doing and answering.

**2026-12-21, the first use of a name claims it.** The client sends a token, the world keeps only its hash. Whoever has the token is that player. Accounts can replace this without touching the rest. Anybody may join any team with a free place; invitations are still to be made.

**2026-12-21, a site is mirrored only while one team alone has machines there.** Its state shows what is in every chest. As soon as others build on it, everybody loses the copy until they are gone. This lets a stranger switch off the pictures of a site by building one chest there. The answer is a rule about who may build where, or a state per team; both belong to other areas.

**2026-12-21, the client holds each mirrored site twice.** One is confirmed by the server, the other runs ahead to the moment that is drawn. News that come too late put the second back to the first, so they are never wrong.

**2026-12-21, others are drawn in the past, by as much as this line needs.** Lost messages count like late ones. At least 100 ms, on a bad line up to a second. Corrections of the own body glide, half of it in 150 ms.

**2026-12-21, the test relay is a feature of `crates/net`.** `relay` opens the bad lines of its tests to the tests of the server. No program uses it.

**2026-12-22, strangers wait in a pool of their own.** 48 connections that haven't said who they are, beside 64 of players. Each has 5 s for the handshake, 5 s for the first message and 5 s to say who it is. A player who comes back takes over the place of their older connection, so a full server never locks out its own players. Somebody with very many addresses can still keep the door busy; the answer to that is a list of known players or a service in front, both later.

**2026-12-22, "refused" means "try again" for 20 s.** After 0.1 to 0.3 s first, then up to 3 s, partly chance, so that a crowd doesn't come back as one. The transport does this, not the game. Sixty at once were all in within a second.

**2026-12-22, after a breakdown of the network the server opens it again.** At the same address, once a second. After more than ten in a row it stops with an error instead of running on where nobody can reach it. The log is safe, so the next start goes on from there.

**2026-12-22, a snapshot goes out only as fast as the line takes it.** The next part waits while more than 256 kB wait to be sent. So the largest one, 16 MB, passes through a queue of 8 MB.

**2026-12-22, the engine asks for the factories around a place, and gets one flat picture of one tick.** It is worked out from the mirror at the moment of asking. Belts and machines keep no list for drawing, so what nobody looks at costs nothing. Other way: news about each good, which every engine would have to put together again.

**2026-12-22, looking and clicking is in the client core, not in an engine.** `crates/hands` decides what is pointed at and what a click means. An engine passes the camera and draws the ghost it gets back.
