# Crash model for trips

    python3 crossing_model.py [--crashes 2]
    python3 -m pytest .          1 crash, about 10 seconds

An independent second check of `structure/INTERFACES.md` section 8. `structure/transfer-proof` treats every step as one write to disk. This model adds what a real server does: it works in memory and writes later, so a crash takes it back in time, and requests to the ledger come late, twice or never.

Result: no copy and no loss, as long as these rules hold. Each one, broken on purpose, copies the sword:

1. A home or host asks the ledger only when its own step is on disk. A log that is written once a second is too late: it must be written before the request goes out.
2. Hand-overs carry a rising number per host, and the ledger ignores old numbers.
3. The ledger knows about a hand-over before the item moves.
4. A home adds the returned things and notes the trip as settled in the same write.

Not covered: restoring old backups, a given-up host that returns, more than two players, several items.
