# Saves

None of these is a decision of the person.

**2026-12-22, one flush is one batch with one checksum.** After a power cut any sector of the last flush may be missing while later ones are there. With a checksum per record that looked like damage in the middle, and the world refused to open. Now only the last batch can be incomplete, and it was never promised to anybody. Other way: skip damage always, which would hide lost play.

**2026-12-22, going back is the operator's choice and deletes nothing.** The old files are renamed, because replaying them later would bring back what was dropped. Other way: cut the logs, which can't be undone.

**2026-12-22, a full disk stops saves before it stops play.** A failed save gives its space back and the log goes on. Only when the log itself can't grow the server stops. There is no warning before the disk is full: the standard library can't ask for the free space.

**2026-12-22, a layout is checked with the content of its day.** Beside each kept save lies the content that it was made with. With today's content the bytes change whenever somebody adds an item, and nobody could tell that from a changed layout. If the format of the content changes so much that the old copy can't be read, another save is recorded. Other way: a small content made only for the test. It would have to be kept up by hand and could not hold a whole game.

**2026-12-22, each section has its own version, and version 1 is fixed from now on.** One number for all would ask for an upgrade of everything after every change. Layouts could still change in place until the first release, but then the way that saves the worlds of players would be tried for the first time when it matters.

2026-12-23: When a player or operator accepts a replay that comes out differently (after a crash and an update), that holds for the rounds of expeditions as for the home world; before, a running round was given up. Once a trip to a round has ended, it is still given up: the replay could hold goods that are home already. The copy kept beside a world before such a replay takes the folders inside too, the rounds and their ledger.
