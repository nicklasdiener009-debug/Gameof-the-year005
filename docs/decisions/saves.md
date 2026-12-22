# Saves

None of these is a decision of the person.

**2026-12-22, one flush is one batch with one checksum.** After a power cut any sector of the last flush may be missing while later ones are there. With a checksum per record that looked like damage in the middle, and the world refused to open. Now only the last batch can be incomplete, and it was never promised to anybody. Other way: skip damage always, which would hide lost play.

**2026-12-22, going back is the operator's choice and deletes nothing.** The old files are renamed, because replaying them later would bring back what was dropped. Other way: cut the logs, which can't be undone.

**2026-12-22, a full disk stops saves before it stops play.** A failed save gives its space back and the log goes on. Only when the log itself can't grow the server stops. There is no warning before the disk is full: the standard library can't ask for the free space.
