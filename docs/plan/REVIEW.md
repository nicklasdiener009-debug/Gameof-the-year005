# Independent review of draft 1, 2026-12-21

A fresh helper read the documents without the author's reasoning. Verdict on draft 1: not ready to build from. All 20 findings led to a change.

| # | Finding | What changed |
|---|---|---|
| 1 | A log flushed once a second breaks the trip steps | Nothing only in memory may go to the ledger; the proof now contains crashes that lose unflushed work |
| 2 | Ledger answers were not in the log | Everything from outside is a logged command |
| 3 | A trip could not be cancelled | New end state, and groups arrive in one go |
| 4 | Old saves would fail the hash check after an upgrade | Order of loading fixed: check, upgrade, translate, new hash |
| 5 | Two commands in one step could spend the same items | Commands run one after another, each complete or not at all |
| 6 | Letters, counters and generators were missing from the save | Sections `core` and `letters`, saves only between ticks |
| 7 | Trip ids could be reused after a crash | Epoch in every id |
| 8 | The old-backup rule could not be carried out | The ledger keeps brought and returned items, new rule |
| 9 | Losing the ledger was not covered | Two disks on two machines, and a stated behaviour when it is unreachable |
| 10 | Hand-over while someone leaves was undefined | One write, only between open trips; only the one who asked waits |
| 11 | Only unique items were covered | Rules for stacks stated. The proof still covers unique items only |
| 12 | Updates could strand players | Content hash per trip, no trips during an update |
| 13 | The log could not be read reliably | New record layout with checksums, build and content |
| 14 | Mirrors could not be computed from raw commands | The server sends decided changes; new message RequestSite |
| 15 | Clients learned too much | No seed, and an audience for every event and body |
| 16 | Raid times had no clock | Logged clock commands, real time agreed by the lobby |
| 17 | The save table was unprotected | Table checksum, instance number, size limit |
| 18 | Unclear what follows after the 5 minutes | Stated for host and home |
| 19 | Ledger and lobby had no messages or rights | Message table and keys |
| 20 | Limits contradicted each other, one yes could open a world | Separate limit for movement, cost per blueprint part; the vote is gone |

Draft 2 has not had a second independent review. That happens before F2 is merged, together with its code.
