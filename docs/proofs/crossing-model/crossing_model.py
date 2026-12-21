#!/usr/bin/env python3
"""Second, independent check of the trip rules in structure/INTERFACES.md, section 8.

    python3 crossing_model.py [--crashes N]     default 2; prints every broken rule it catches

structure/transfer-proof treats every step as one write to one disk. A real server works in
memory and writes to disk a little later, so a crash takes it back in time. This model adds
that: each home world and the host have a memory and a disk, a crash can come between them,
and every request to the ledger can arrive late, more than once, or never.

The story: A may take a sword to the host. A and B can drop it, pick it up, die or leave.
"""
import argparse
from collections import deque
from typing import NamedTuple

A, B = 0, 1
NOWHERE, GROUND = "nowhere", "ground"

FAULTS = {
    "asks_before_disk": "the host or a home asks the ledger before its own step is on disk",
    "no_numbers": "a hand-over that arrives late or twice is carried out again",
    "no_hand_over": "the ledger is not told when somebody else picks the sword up",
    "settles_twice": "a home adds the returned things without noting it in the same write",
}


class Home(NamedTuple):
    sword: int = 0                   # how many are in this world
    departed: bool = False
    brought: bool = False
    settled: bool = False


class Host(NamedTuple):
    sword: object = NOWHERE          # A, B, GROUND or NOWHERE
    body: tuple = (0, 0)             # 0 = not arrived, 1 = here, 2 = gone
    outbox: tuple = (None, None)     # what a player who is gone takes home
    wish: object = None              # (player, number): wants to pick the sword up
    number: int = 0                  # hand-overs asked for so far


class Ledger(NamedTuple):
    trips: tuple = (None, None)      # None or (state, holds the sword?)
    number: int = 0                  # last hand-over carried out
    host_lost: bool = False


class State(NamedTuple):
    homes: tuple = (Home(sword=1), Home())
    host: Host = Host()
    ledger: Ledger = Ledger()
    homes_disk: tuple = (Home(sword=1), Home())
    host_disk: Host = Host()
    asked: frozenset = frozenset()   # requests on their way; they may arrive any number of times
    crashes: int = 2


def put(t, i, v):
    return t[:i] + (v,) + t[i + 1:]


def carry_out(ledger, request, fault):
    """The ledger handles one request. It writes to disk before anyone sees the result."""
    kind, p, value = request
    trip = ledger.trips[p]
    if kind == "open" and trip is None:
        state = "void" if ledger.host_lost else "open"
        return ledger._replace(trips=put(ledger.trips, p, (state, value)))
    if kind == "close" and trip and trip[0] == "open":
        return ledger._replace(trips=put(ledger.trips, p, ("closed", value)))
    if kind == "move" and not ledger.host_lost and (value > ledger.number or fault == "no_numbers"):
        trips = tuple(t and t[0] == "open" and ("open", q == p) or t for q, t in enumerate(ledger.trips))
        return ledger._replace(trips=trips, number=max(ledger.number, value))
    return ledger


def requests(s, fault):
    """Everything the servers may ask the ledger now."""
    for p in (A, B):
        if s.homes[p].departed and (s.homes_disk[p].departed or fault == "asks_before_disk"):
            yield ("open", p, s.homes[p].brought)
        box = s.host.outbox[p]
        if box is not None and (s.host_disk.outbox[p] == box or fault == "asks_before_disk"):
            yield ("close", p, box)
    if s.host.wish and (s.host_disk.wish == s.host.wish or fault == "asks_before_disk"):
        yield ("move", *s.host.wish)


def settle(home, trip, fault):
    note = fault != "settles_twice"
    return home._replace(sword=home.sword + trip[1], settled=note)


def finish_wish(s, fault):
    """The host lets the player pick up once the ledger has carried out the hand-over."""
    h = s.host
    if h.wish and (s.ledger.number >= h.wish[1] or fault == "no_hand_over"):
        p = h.wish[0]
        return h._replace(wish=None, sword=p if h.body[p] == 1 and h.sword == GROUND else h.sword)
    return h


def leave(h, p, alive):
    has = h.sword == p
    return h._replace(body=put(h.body, p, 2), outbox=put(h.outbox, p, has and alive),
                      sword=(NOWHERE if alive else GROUND) if has else h.sword)


def steps(s, fault, wishes=3):
    """Every (what happens, next state)."""
    h, lost = s.host, s.ledger.host_lost
    for p, name in ((A, "A"), (B, "B")):
        home, trip = s.homes[p], s.ledger.trips[p]
        if not home.departed:
            yield f"{name} departs", s._replace(homes=put(s.homes, p, Home(departed=True, brought=bool(home.sword))))
        if trip and trip[0] != "open" and home.departed and not home.settled:
            yield f"{name} comes home", s._replace(homes=put(s.homes, p, settle(home, trip, fault)))
        if home != s.homes_disk[p]:
            yield f"home {name} writes to disk", s._replace(homes_disk=put(s.homes_disk, p, home))
            if s.crashes:
                yield f"home {name} crashes", s._replace(homes=put(s.homes, p, s.homes_disk[p]), crashes=s.crashes - 1)
        if lost:
            continue
        if trip and trip[0] == "open" and h.body[p] == 0:
            yield f"{name} arrives", s._replace(host=h._replace(body=put(h.body, p, 1), sword=p if trip[1] else h.sword))
        if h.body[p] == 1:
            if h.sword == p:
                yield f"{name} drops the sword", s._replace(host=h._replace(sword=GROUND))
            if h.sword == GROUND and not h.wish and h.number < wishes:
                yield f"{name} reaches for the sword", s._replace(host=h._replace(wish=(p, h.number + 1), number=h.number + 1))
            yield f"{name} gets out", s._replace(host=leave(h, p, True))
            yield f"{name} dies", s._replace(host=leave(h, p, False))
    if not lost:
        if (after := finish_wish(s, fault)) != h:
            yield "the pick-up is done", s._replace(host=after)
        if h != s.host_disk:
            yield "the host writes to disk", s._replace(host_disk=h)
            if s.crashes:
                yield "the host crashes", s._replace(host=s.host_disk, crashes=s.crashes - 1)
        if any(t and t[0] == "open" for t in s.ledger.trips):
            trips = tuple(t and t[0] == "open" and ("void", t[1]) or t for t in s.ledger.trips)
            yield "the host is given up", s._replace(ledger=s.ledger._replace(trips=trips, host_lost=True))
    for r in requests(s, fault):
        if r not in s.asked and not (fault == "no_hand_over" and r[0] == "move"):
            yield f"asks the ledger to {r[0]} {'AB'[r[1]]}", s._replace(asked=s.asked | {r})
    for r in s.asked:
        if (ledger := carry_out(s.ledger, r, fault)) != s.ledger:
            yield f"the ledger carries out {r[0]} {'AB'[r[1]]}", s._replace(ledger=ledger)


def swords(s):
    return sum(h.sword for h in s.homes) + (not s.ledger.host_lost and s.host.sword != NOWHERE)


def calm_down(s, fault):
    """Lets everyone go home without further trouble."""
    for _ in range(12):
        s = s._replace(homes_disk=s.homes, host_disk=s.host)
        for r in list(requests(s, fault)):
            if not (fault == "no_hand_over" and r[0] == "move"):
                s = s._replace(ledger=carry_out(s.ledger, r, fault))
        h = s.host
        if not s.ledger.host_lost:
            h = finish_wish(s, fault)
            for p in (A, B):
                t = s.ledger.trips[p]
                if h.body[p] == 1 and not h.wish:
                    h = leave(h, p, True)
                elif h.body[p] == 0 and t and t[0] == "open":
                    h = h._replace(body=put(h.body, p, 1), sword=p if t[1] else h.sword)
        homes = tuple(settle(x, t, fault) if t and t[0] != "open" and x.departed and not x.settled else x
                      for x, t in zip(s.homes, s.ledger.trips))
        s = s._replace(host=h, homes=homes)
    return s


def problem_of(s, fault):
    if swords(s) > 1:
        return "the sword exists twice"
    end = calm_down(s, fault)
    if any(h.departed and not (h.settled or fault == "settles_twice") for h in end.homes):
        return "somebody never comes home"
    if swords(end) > 1:
        return "the sword will exist twice"
    # Things that belong to nobody are lost with the host. That is a rule, not a mistake.
    if swords(end) == 0 and not end.ledger.host_lost:
        return "the sword is lost"
    return None


def explore(fault=None, crashes=2):
    """(states seen, None) or (states seen, (problem, shortest list of events))."""
    first = State(crashes=crashes)
    came, queue = {first: None}, deque([first])
    while queue:
        s = queue.popleft()
        if problem := problem_of(s, fault):
            events = []
            while came[s]:
                what, s = came[s]
                events.append(what)
            return len(came), (problem, events[::-1])
        for what, after in steps(s, fault):
            if after not in came:
                came[after] = (what, s)
                queue.append(after)
    return len(came), None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--crashes", type=int, default=2)
    crashes = ap.parse_args().crashes
    count, problem = explore(crashes=crashes)
    print(f"all rules, {crashes} crashes: {count} situations, " + (f"{problem[0]} after: {', '.join(problem[1])}" if problem else "no item copied or lost"))
    ok = problem is None
    for fault, text in FAULTS.items():
        _, problem = explore(fault, crashes)
        ok &= problem is not None
        print(f"\nbroken on purpose: {text}\n  " + (f"caught, {problem[0]} after: {', '.join(problem[1])}" if problem else "NOT CAUGHT"))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
