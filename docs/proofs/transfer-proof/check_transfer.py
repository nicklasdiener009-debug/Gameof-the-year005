#!/usr/bin/env python3
"""Tries every possible order of events for bringing items to another server and
back: crashes that lose everything not yet on disk, lost and repeated messages,
refused arrivals, and a host that is given up for good.

Parties: the home world of player A, the home world of player B, the host (an
extraction map or a raided world) and the ledger. A home and the host work in
memory. "flush" copies memory to disk, "crash" goes back to the disk copy. The
ledger writes every change to disk before it answers. A lost message is a step
that comes later; a repeated one is a step tried twice.

A brings a sword, the host owns a gem. In every reachable state each item must
have exactly one rightful place, and from every state all can still finish.
To keep the search small, B's home (which brings nothing) flushes at once.

Two searches: "two players" has one trip each for A and B; "back and forth" has
two trips of A in a row, each with whatever is in A's bag at that moment.

    python3 check_transfer.py            the real rules, must pass
    python3 check_transfer.py --broken   leaves out one rule at a time, each must fail

Not modelled: stacks and amounts, restoring an old backup, late copies of an old
hand-over message (prevented by hand-over numbers), loss of the ledger.
"""
import sys
from collections import deque, namedtuple

A, B = 0, 1
EMPTY = frozenset()
SWORD, GEM = frozenset(["sword"]), frozenset(["gem"])
RULES = ("write before sending", "settle once", "ledger decides", "ledger knows hands", "refusal is final")

# departing: None or (trip, items); done: how many trips are over and settled
Home = namedtuple("Home", "bag departing done")
# per trip: body and outbox are None or a set of items; refused/admitted are flags
# wish: None or (player or "store", item), a hand-over that waits for the ledger
Host = namedtuple("Host", "body ground store outbox wish admitted refused reverted")
# line: None or (status, items); items is what counts for that status
State = namedtuple("State", "home homedisk host hostdisk ledger")

HOST = Host((None, None), EMPTY, GEM, (None, None), None, (False, False), (False, False), False)
HOMES = (Home(SWORD, None, 0), Home(EMPTY, None, 0))
START = State(HOMES, HOMES, HOST, HOST, (None, None))


def put(t, i, v):
    return t[:i] + (v,) + t[i + 1:]


def settled(s, owners, p):
    """Trip p is over for its home: p is the owner's n-th trip and n trips are done."""
    return s.home[owners[p]].done > owners[:p].count(owners[p])


def steps(s, without, owners):
    h, ledger = s.host, s.ledger
    is_open = [bool(l) and l[0] == "open" for l in ledger]
    is_void = [bool(l) and l[0] == "void" for l in ledger]
    gone = any(is_void)
    early = without == "write before sending"
    sent = h if early else s.hostdisk

    def home(who, new):
        out = s._replace(home=put(s.home, who, new))
        return out._replace(homedisk=put(out.homedisk, who, new)) if who == B else out

    def line(p, status, items):
        return s._replace(ledger=put(ledger, p, (status, items)))

    def host(**changes):
        return s._replace(host=h._replace(**changes))

    if s.home != s.homedisk:
        yield "A flushes", s._replace(homedisk=s.home)
        yield "A crashes", s._replace(home=s.homedisk)
    if h != s.hostdisk:
        yield "host flushes", s._replace(hostdisk=h)
        yield "host crashes", s._replace(host=s.hostdisk)

    for p in (A, B):
        me = s.home[owners[p]]
        mine = me.departing is not None and me.departing[0] == p
        if me.departing is None and me.done == owners[:p].count(owners[p]):
            yield "depart", home(owners[p], Home(EMPTY, (p, me.bag), me.done))
        written = me if early else s.homedisk[owners[p]]
        if mine and written.departing == me.departing and ledger[p] is None:
            # Opening at a host that was given up is refused by the ledger.
            yield "ledger opens", line(p, "cancelled" if gone else "open", me.departing[1])
        if ledger[p] and not is_open[p] and mine:
            again = frozenset(i + "'" if i in me.bag else i for i in ledger[p][1])
            yield "home settles", home(owners[p], Home(me.bag | again, me.departing if without == "settle once" else None, me.done + 1))

        if h.reverted:
            continue
        # Arriving, or being refused. A refusal is written down before the ledger hears of it.
        if is_open[p] and not h.admitted[p] and (not h.refused[p] or without == "refusal is final"):
            yield "admit", host(body=put(h.body, p, ledger[p][1]), admitted=put(h.admitted, p, True))
        if is_open[p] and not h.admitted[p] and not h.refused[p]:
            yield "refuse", host(refused=put(h.refused, p, True))
        if is_open[p] and h.refused[p] and sent.refused[p]:
            yield "ledger cancels", line(p, "cancelled", ledger[p][1])

        body = h.body[p]
        waits = h.wish is not None and h.wish[0] == p   # only the one who asked has to wait
        if body is not None and not waits:
            if "gem" in h.store:
                yield "loot", host(body=put(h.body, p, body | GEM), store=h.store - GEM)
            for item in body:
                yield "drop", host(body=put(h.body, p, body - {item}), ground=h.ground | {item})
            yield "exit", host(body=put(h.body, p, None), outbox=put(h.outbox, p, body))
            yield "die", host(body=put(h.body, p, None), ground=h.ground | body, outbox=put(h.outbox, p, EMPTY))
            if h.wish is None:
                for item in h.ground:
                    yield "ask to pick up", host(wish=(p, item))
        if h.outbox[p] is not None and sent.outbox[p] == h.outbox[p]:
            if is_open[p] or (without == "ledger decides" and is_void[p]):
                yield "ledger closes", line(p, "closed", h.outbox[p])
            elif ledger[p][0] == "closed":
                yield "host clears outbox", host(outbox=put(h.outbox, p, None))

    if not h.reverted and h.wish is None:
        for item in h.ground:
            yield "ask to store", host(wish=("store", item))
    if not h.reverted and h.wish is not None and sent.wish == h.wish and not gone:
        who, item = h.wish
        owner = next((q for q in (A, B) if is_open[q] and item in ledger[q][1]), None)
        if owner is not None and owner != who and without != "ledger knows hands":
            # One write, and only while every trip concerned is open.
            moved = put(ledger, owner, ("open", ledger[owner][1] - {item}))
            if who != "store":
                moved = put(moved, who, ("open", moved[who][1] | {item}))
            yield "ledger moves", s._replace(ledger=moved)
        elif who == "store":
            yield "stored", host(ground=h.ground - {item}, store=h.store | {item}, wish=None)
        else:
            # Its own thing, or a thing that is the host's by now.
            yield "picked up", host(ground=h.ground - {item}, body=put(h.body, who, h.body[who] | {item}), wish=None)

    if any(is_open):
        yield "ledger voids", s._replace(ledger=tuple(("void", l[1]) if o else l for l, o in zip(ledger, is_open)))
    if gone and not h.reverted:
        mine = h.ground | h.store
        for p in (A, B):
            mine |= h.body[p] or EMPTY
            if h.outbox[p] and ledger[p][0] == "void":
                mine |= h.outbox[p]
        for l, v in zip(ledger, is_void):
            if v:
                mine -= l[1]
        yield "host returns and reverts", host(body=(None, None), ground=EMPTY, store=mine,
                                               outbox=(None, None), wish=None, reverted=True)


def places(s, item, owners):
    found = []
    for who, me in enumerate(s.home):
        found += [f"bag {who}"] * ((item in me.bag) + (item + "'" in me.bag))
    promised = False
    for p in (A, B):
        me, l = s.home[owners[p]], s.ledger[p]
        if me.departing is not None and me.departing[0] == p and l is None and item in me.departing[1]:
            found.append(f"departing {p}")
        if l and not settled(s, owners, p) and item in l[1]:
            found.append(f"ledger {l[0]} {p}")
        # Copies on the host don't count for what an open trip still holds or a void
        # one gives back. (Things of a cancelled trip never reached the host.)
        promised |= bool(l) and l[0] in ("open", "void") and item in l[1]
    h = s.host
    if not promised:
        spots = [h.ground, h.store, *(b or EMPTY for b in h.body)]
        spots += [o for o, l in zip(h.outbox, s.ledger) if o and l[0] != "closed"]
        found += ["host"] * sum(item in x for x in spots)
    return found


def finished(s, owners):
    h = s.host
    return (all(settled(s, owners, p) for p in (A, B)) and s.home == s.homedisk and h == s.hostdisk
            and h.body == (None, None) and h.outbox == (None, None) and h.wish is None)


def explore(owners, without=None):
    came_from, back, queue = {START: None}, {}, deque([START])
    while queue:
        s = queue.popleft()
        for item in ("sword", "gem"):
            where = places(s, item, owners)
            if len(where) != 1:
                path = []
                while came_from[s]:
                    name, s = came_from[s]
                    path.append(name)
                return f"{item} has {len(where)} places {where} after: " + ", ".join(reversed(path)), len(came_from)
        for name, n in steps(s, without, owners):
            back.setdefault(n, []).append(s)
            if n not in came_from:
                came_from[n] = (name, s)
                queue.append(n)
    can_end = {s for s in came_from if finished(s, owners)}
    queue = deque(can_end)
    while queue:
        for s in back.get(queue.popleft(), ()):
            if s not in can_end:
                can_end.add(s)
                queue.append(s)
    stuck = len(came_from) - len(can_end)
    return (f"{stuck} states can never finish" if stuck else None), len(came_from)


SEARCHES = {"two players": (A, B), "back and forth": (A, A)}

if __name__ == "__main__":
    bad = 0
    if "--broken" in sys.argv:
        for rule in RULES:
            problem = explore(SEARCHES["two players"], rule)[0] or explore(SEARCHES["back and forth"], rule)[0]
            print(f"without '{rule}': {problem or 'NOT NOTICED'}")
            bad += problem is None
    else:
        for name, owners in SEARCHES.items():
            problem, count = explore(owners)
            print(f"{name}: " + (problem or f"OK: {count} states, every item has exactly one place in each, and each can finish"))
            bad += problem is not None
    sys.exit(bool(bad))
