#!/usr/bin/env python3
"""A bad connection on purpose: a UDP relay between players or bots and a server.

    python3 netsim.py --listen 127.0.0.1:7000 --server 127.0.0.1:7777 --profile mobile --seed 1

Connect to the listen address instead of the server; neither side needs a change. Needs only
Python, no administrator rights, and works on Linux, Mac and Windows. Ctrl+C prints totals.

What happens to a packet depends only on the seed, the number of the connection (in order of
arrival), the direction and the number of the packet. So the same traffic meets the same
trouble again. Cuts depend on the seconds since the connection began.

Profile fields, all for one direction and all optional:
  delay_ms, jitter_ms   delay is delay_ms plus or minus up to jitter_ms; jitter also reorders
  loss, burst           part of all packets lost, and how many in a row on average
  repeat                part of all packets that arrive twice
  kbit_s, queue_ms      speed of the line, and how long a queue may get before packets drop
  cut_every_s, cut_s    a full break of cut_s, on average every cut_every_s
  new_port              after a cut the server sees another address, like a phone changing networks
"""
import argparse
import asyncio
import hashlib
import json
import random
import sys
from dataclasses import dataclass, fields
from pathlib import Path

UP, DOWN = "up", "down"          # from player to server, and back


@dataclass(frozen=True)
class Profile:
    delay_ms: float = 0
    jitter_ms: float = 0
    loss: float = 0
    burst: float = 1
    repeat: float = 0
    kbit_s: float = 0            # 0 = unlimited
    queue_ms: float = 200
    cut_every_s: float = 0       # 0 = never
    cut_s: float = 0
    new_port: bool = False

    def __post_init__(self):
        if not 0 <= self.loss < 1 or not 0 <= self.repeat <= 1:
            raise ValueError("loss and repeat are parts of 1, such as 0.03")
        if self.burst < 1 or min(self.delay_ms, self.jitter_ms, self.kbit_s, self.queue_ms, self.cut_every_s, self.cut_s) < 0:
            raise ValueError("burst is at least 1, and nothing is negative")
        if self.loss and self.loss / (1 - self.loss) > self.burst:
            raise ValueError("so much loss needs a longer burst")


def load_profile(name, path=Path(__file__).with_name("profiles.json")):
    rows = json.loads(Path(path).read_text(encoding="utf-8"))
    if name not in rows:
        raise ValueError(f"unknown profile {name!r}; known: {', '.join(rows)}")
    known = {f.name for f in fields(Profile)}
    if extra := set(rows[name]) - known:
        raise ValueError(f"profile {name}: unknown fields {sorted(extra)}")
    return Profile(**rows[name])


def dice(*parts):
    """A random generator that depends on nothing but these parts, on every computer."""
    return random.Random(int.from_bytes(hashlib.sha256(repr(parts).encode()).digest()[:8], "big"))


class Cuts:
    """When one connection is dead, in seconds since it began. Both directions share it."""

    def __init__(self, profile, seed, connection):
        self.p, self.rng = profile, dice(seed, connection, "cuts")
        self.spans, self.known_until = [], 0.0

    def number(self, t):
        """(is it cut at t, how many cuts have begun by t)"""
        if not self.p.cut_every_s or not self.p.cut_s:
            return False, 0
        while self.known_until <= t:
            start = self.known_until + self.rng.uniform(0.5, 1.5) * self.p.cut_every_s
            self.spans.append((start, start + self.p.cut_s))
            self.known_until = start + self.p.cut_s
        begun = sum(a <= t for a, _ in self.spans)
        return any(a <= t < b for a, b in self.spans), begun


class Line:
    """One direction of one connection. Decides the fate of each packet; knows no sockets."""

    def __init__(self, profile, seed, connection, direction, cuts):
        self.p, self.cuts = profile, cuts
        self.rng = dice(seed, connection, direction)
        self.losing = False
        self.free_at = 0.0       # when the line has sent everything before
        self.stats = {"packets": 0, "bytes": 0, "lost": 0, "cut": 0, "queue_full": 0, "repeated": 0}

    def send(self, t, size):
        """Packet of `size` bytes handed in at second t: the seconds at which it arrives (0, 1 or 2)."""
        p, s = self.p, self.stats
        s["packets"] += 1
        s["bytes"] += size
        # Always roll the same number of dice, so that one packet's fate never shifts the next one's.
        chance, again, wobble, wobble2 = (self.rng.random() for _ in range(4))
        if p.loss:
            # Two states, losing or not. A bad spell lasts `burst` packets on average.
            leave = 1 / p.burst
            enter = p.loss * leave / (1 - p.loss)
            self.losing = chance >= leave if self.losing else chance < enter
        if self.cuts.number(t)[0]:
            s["cut"] += 1
            return []
        if self.losing:
            s["lost"] += 1
            return []
        start = t
        if p.kbit_s:
            start = max(t, self.free_at)
            if (start - t) * 1000 > p.queue_ms:
                s["queue_full"] += 1
                return []
            start += size * 8 / (p.kbit_s * 1000)
            self.free_at = start

        def arrival(w):
            return start + max(0.0, p.delay_ms + (2 * w - 1) * p.jitter_ms) / 1000

        out = [arrival(wobble)]
        if again < p.repeat:
            s["repeated"] += 1
            out.append(arrival(wobble2))
        return out


class Connection:
    """One player: remembers their address and has its own socket towards the server."""

    def __init__(self, relay, number, player):
        self.relay, self.number, self.player = relay, number, player
        self.began = self.last_used = relay.loop.time()
        self.cuts = Cuts(relay.profile, relay.seed, number)
        self.lines = {d: Line(relay.profile, relay.seed, number, d, self.cuts) for d in (UP, DOWN)}
        self.socket, self.ready, self.ports_used = None, None, 0

    async def open(self):
        self.socket, _ = await self.relay.loop.create_datagram_endpoint(
            lambda: ServerSide(self), remote_addr=self.relay.server, local_addr=self.relay.home(self.number))
        self.ports_used += 1

    async def up(self, data):
        cuts_begun = self.cuts.number(self.relay.loop.time() - self.began)[1]
        if self.socket is None or (self.relay.profile.new_port and cuts_begun >= self.ports_used):
            if self.ready is None:
                old = self.socket
                self.ready = asyncio.ensure_future(self.open())
                self.ready.add_done_callback(lambda _: old and old.close())
            ready = self.ready
            await ready
            if self.ready is ready:
                self.ready = None
                self.ports_used = max(self.ports_used, cuts_begun + 1)
        self.pass_on(UP, data)

    def pass_on(self, direction, data):
        loop = self.relay.loop
        self.last_used = loop.time()
        for t in self.lines[direction].send(self.last_used - self.began, len(data)):
            loop.call_at(self.began + t, self.deliver, direction, data)

    def deliver(self, direction, data):
        if self.relay.closed:
            return
        if direction == UP:
            self.socket.sendto(data)
        else:
            self.relay.outside.sendto(data, self.player)


class ServerSide(asyncio.DatagramProtocol):
    def __init__(self, connection):
        self.connection = connection

    def datagram_received(self, data, addr):
        self.connection.pass_on(DOWN, data)

    def error_received(self, exc):
        pass                     # the server is not there (yet): to the player that is just silence


class Relay(asyncio.DatagramProtocol):
    def __init__(self, server, profile, seed, idle_s=600, homes=0):
        self.server, self.profile, self.seed, self.idle_s, self.homes = server, profile, seed, idle_s, homes
        self.connections, self.count, self.closed = {}, 0, False
        self.outside = self.loop = None
        self.finished = []       # totals of connections that were forgotten

    def home(self, number):
        """The address the server sees: with `homes`, as if every player lived somewhere else."""
        return (f"127.{self.homes}.{number // 250 % 250}.{1 + number % 250}", 0) if self.homes else None

    async def start(self, listen):
        self.loop = asyncio.get_running_loop()
        self.outside, _ = await self.loop.create_datagram_endpoint(lambda: self, local_addr=listen)
        return self.outside.get_extra_info("sockname")

    def datagram_received(self, data, addr):
        c = self.connections.get(addr)
        if c is None:
            self.forget_idle()
            c = self.connections[addr] = Connection(self, self.count, addr)
            self.count += 1
        if c.socket and not self.profile.new_port:
            c.pass_on(UP, data)
        else:
            c.relay.loop.create_task(c.up(data))

    def error_received(self, exc):
        pass                     # a player has gone

    def forget_idle(self):
        now = self.loop.time()
        for addr, c in list(self.connections.items()):
            if now - c.last_used > self.idle_s:
                self.finished.append(self.totals_of(c))
                if c.socket:
                    c.socket.close()
                del self.connections[addr]

    @staticmethod
    def totals_of(c):
        return {"connection": c.number, "ports_used": c.ports_used, **{d: dict(line.stats) for d, line in c.lines.items()}}

    def totals(self):
        return self.finished + [self.totals_of(c) for c in self.connections.values()]

    def close(self):
        self.closed = True
        for c in self.connections.values():
            if c.socket:
                c.socket.close()
        self.outside.close()


def address(text):
    host, _, port = text.rpartition(":")
    if not host or not port.isdigit():
        raise argparse.ArgumentTypeError(f"{text!r} is not host:port")
    return host.strip("[]"), int(port)


async def run(o, profile):
    relay = Relay(o.server, profile, o.seed, homes=o.homes)
    host, port = (await relay.start(o.listen))[:2]
    print(f"ready on {host}:{port}, to {o.server[0]}:{o.server[1]}, seed {o.seed}, {profile}", flush=True)
    try:
        await asyncio.sleep(o.seconds if o.seconds else 10 ** 9)
    finally:
        print(json.dumps(relay.totals()), flush=True)
        relay.close()


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--listen", type=address, required=True, help="port 0 picks a free one")
    ap.add_argument("--server", type=address, required=True)
    ap.add_argument("--profile", required=True, help="a name from profiles.json")
    ap.add_argument("--profiles", default=Path(__file__).with_name("profiles.json"))
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--homes", type=int, default=0, choices=range(256), metavar="1-255",
                    help="the server sees each connection from an address of its own, 127.THIS.x.y (Linux and Windows)")
    ap.add_argument("--seconds", type=float, help="stop by itself after this time")
    o = ap.parse_args()
    try:
        profile = load_profile(o.profile, o.profiles)
    except (OSError, ValueError) as e:
        ap.error(str(e))
    try:
        asyncio.run(run(o, profile))
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
