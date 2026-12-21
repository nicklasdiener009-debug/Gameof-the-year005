"""Client and server ends of a connection for the stand-in, over packets that may get lost.

Neither end knows about sockets or clocks: `receive(packet, address, now)` and `flush(now)`,
with `now` in seconds. So the same code runs over real UDP (udp.py) and in a simulated network
where every run is the same (leavers.py).

Every packet is JSON: {"c": connection, "k": key, "a": last message received in order,
"m": [[number, message], ...], "s": state}. Messages are repeated until they are confirmed.
The state may get lost; the next one replaces it.

Names of messages are those of structure/INTERFACES.md. Two things had to be added to make
rejoining safe, and both are marked ADDED.
"""
import json

FLUSH_S, RESEND_S, STATE_S, SILENT_S = 0.05, 0.25, 0.2, 10
MOST = 20                        # messages in one packet


def pack(obj):
    return json.dumps(obj, separators=(",", ":")).encode()


class Reliable:
    """One end of an ordered stream of messages in each direction."""

    def __init__(self):
        self.sent, self.waiting, self.got, self.early = 0, {}, 0, {}

    def add(self, message):
        self.sent += 1
        self.waiting[self.sent] = [message, -1.0]

    def due(self, now):
        out = []
        for n in sorted(self.waiting):
            if len(out) < MOST and now - self.waiting[n][1] >= RESEND_S:
                self.waiting[n][1] = now
                out.append([n, self.waiting[n][0]])
        return out

    def take(self, packet):
        """The new messages of a packet, in order and each only once."""
        for n in [n for n in self.waiting if n <= packet["a"]]:
            del self.waiting[n]
        for n, message in packet["m"]:
            if n > self.got:
                self.early[n] = message
        out = []
        while self.got + 1 in self.early:
            self.got += 1
            out.append(self.early.pop(self.got))
        return out


class NetClient:
    """The same four parts as LocalClient: view, send, answers, events."""

    def __init__(self, name, key, connection):
        # The number of the connection must be higher than that of any earlier one of this player.
        self.name, self.key, self.connection = name, key, connection
        self.link, self.view, self.number = Reliable(), None, None
        self.answers, self.events, self.held, self.unsent = {}, [], [], []
        self.log = {}            # command number -> label, for the tests
        self.last_flush = -1.0
        self.link.add({"Hello": {"name": name}})

    @property
    def ready(self):
        return self.view is not None and self.number is not None

    def send(self, body, label=None):
        self.number += 1
        self.log[self.number] = label
        self.link.add({"Command": [self.number, body, label]})
        return self.number

    def receive(self, data, address, now):
        p = json.loads(data)
        if p["c"] != self.connection:
            return
        if state := p.get("s"):
            if self.view is None or state["tick"] >= self.view["tick"]:
                self.view = unpack_view(state)
        for m in self.link.take(p):
            if "Welcome" in m:
                self.number = m["Welcome"]["last"]          # ADDED: go on counting after the last command that was carried out
            elif "Answer" in m:
                self.held.append(m["Answer"])
            elif "Event" in m:
                self.events.append(m["Event"])
        # ADDED: an answer carries its tick, and counts once the state shown is at least that new.
        # Otherwise the player still sees the old bag and does the same thing twice.
        while self.held and self.view and self.view["tick"] >= self.held[0][2]:
            number, answer, _ = self.held.pop(0)
            self.answers[number] = answer

    def flush(self, now):
        if now - self.last_flush < FLUSH_S - 1e-9:
            return []
        self.last_flush = now
        return [pack({"c": self.connection, "k": self.key, "a": self.link.got, "m": self.link.due(now)})]


class NetServer:
    def __init__(self, world, keys, broken=()):
        self.world, self.keys, self.broken = world, keys, set(broken)
        self.now = {}            # player -> connection
        self.done = []           # (label, answer) of every command carried out, for the tests
        self.events_seen = 0

    def receive(self, data, address, now):
        try:
            p = json.loads(data)
            key, number, _, _ = p["k"], p["c"], p["a"], p["m"]
        except (ValueError, KeyError, TypeError):
            return
        name = self.keys.get(key) if isinstance(key, str) else None
        if name is None or type(number) is not int:
            return
        c = self.now.get(name)
        if c is None or number > c["number"]:
            c = self.now[name] = {"number": number, "link": Reliable(), "address": address, "heard": now, "state": -1.0, "flushed": -1.0, "in": False, "away": False}
        elif number < c["number"] and "old connections" not in self.broken:
            return               # a late packet of a connection that this player has given up
        c["heard"] = now
        if number == c["number"]:
            c["address"] = address
            messages = c["link"].take(p)
            if c["away"]:            # heard again after a long silence, and the player never noticed
                c["away"], c["in"] = False, True
                self.world.join(name)
        else:
            messages = [m for _, m in p["m"]]
        for m in messages:
            if "Hello" in m and number == c["number"]:
                last = self.world.join(name)["last"]
                c["in"] = True
                c["link"].add({"Welcome": {"tick": self.world.tick, "last": 0 if "welcome" in self.broken else last}})
            elif "Command" in m:
                self.command(name, c, *m["Command"])

    def command(self, name, c, number, body, label):
        p = self.world.players[name]
        if "repeats" in self.broken and number <= p["last"]:
            p["last"] = number - 1
        new = number == p["last"] + 1
        answer = self.world.command(name, number, body)
        if new:
            self.done.append((label, answer))
        c["link"].add({"Answer": [number, answer, self.world.tick]})

    def flush(self, now):
        """[(address, packet)]"""
        for who, event in self.world.events[self.events_seen:]:
            for name, c in self.now.items():
                if c["in"] and who in (None, name):
                    c["link"].add({"Event": event})
        self.events_seen = len(self.world.events)
        out = []
        for name, c in self.now.items():
            if c["in"] and now - c["heard"] > SILENT_S:
                self.world.leave(name)
                c["away"], c["in"] = True, False
            if not c["in"] or now - c["flushed"] < FLUSH_S - 1e-9:
                continue
            c["flushed"] = now
            packet = {"c": c["number"], "a": c["link"].got, "m": c["link"].due(now)}
            if now - c["state"] >= STATE_S - 1e-9:
                c["state"] = now
                packet["s"] = pack_view(self.world.view(name))
            out.append((c["address"], pack(packet)))
        return out


def pack_view(v):
    """The whole small world. The real game sends a mirror instead, see INTERFACES.md chapter 4."""
    return {**v, "open": sorted(v["open"]), "done": sorted(v["done"]), "stages_done": sorted(v["stages_done"])}


def unpack_view(v):
    return {**v, "things": {int(i): t for i, t in v["things"].items()}, **{k: set(v[k]) for k in ("open", "done", "stages_done")}}
