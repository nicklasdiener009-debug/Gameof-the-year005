import asyncio
import json
import statistics
import subprocess
import sys
import time
from pathlib import Path

import pytest

from netsim import DOWN, UP, Cuts, Line, Profile, Relay, load_profile

NAMES = json.loads(Path(__file__).with_name("profiles.json").read_text())


def line(profile, seed=1, connection=0, direction=UP):
    return Line(profile, seed, connection, direction, Cuts(profile, seed, connection))


def fates(profile, n=20000, step=0.02, **kw):
    x = line(profile, **kw)
    return x, [(k * step, x.send(k * step, 100)) for k in range(n)]


# --- the decisions, without any network ---

@pytest.mark.parametrize("name", NAMES)
def test_measured_delay_and_loss_match_the_profile(name):
    p = load_profile(name)
    x, got = fates(p, 100000)
    alive = x.stats["packets"] - x.stats["cut"]
    assert x.stats["lost"] / alive == pytest.approx(p.loss, rel=0.1, abs=0.0005)
    delays = [(t - sent) * 1000 for sent, ts in got for t in ts]
    assert statistics.mean(delays) == pytest.approx(p.delay_ms, rel=0.02, abs=0.1)
    assert max(delays) <= p.delay_ms + p.jitter_ms + 5 and min(delays) >= p.delay_ms - p.jitter_ms - 0.001
    assert x.stats["repeated"] / alive == pytest.approx(p.repeat * (1 - p.loss), rel=0.15, abs=0.0005)


def test_same_seed_same_fate_and_everything_else_changes_it():
    p = load_profile("awful")
    base = fates(p)[1]
    assert base == fates(p)[1]
    for other in ({"seed": 2}, {"connection": 1}, {"direction": DOWN}):
        assert base != fates(p, **other)[1]


def test_fate_does_not_depend_on_timing():
    p = Profile(loss=0.1, burst=3, repeat=0.1)
    assert [len(ts) for _, ts in fates(p, step=0.02)[1]] == [len(ts) for _, ts in fates(p, step=0.5)[1]]


def test_losses_come_in_bursts():
    def mean_run(burst):
        runs, now = [], 0
        for _, ts in fates(Profile(loss=0.05, burst=burst), 100000)[1]:
            if ts:
                runs += [now] if now else []
                now = 0
            else:
                now += 1
        return statistics.mean(runs)

    assert mean_run(1) == pytest.approx(1, rel=0.1) and mean_run(5) == pytest.approx(5, rel=0.1)


def test_jitter_reorders():
    arrivals = [ts[0] for _, ts in fates(Profile(delay_ms=100, jitter_ms=50), step=0.01)[1]]
    assert sum(b < a for a, b in zip(arrivals, arrivals[1:])) > 1000


def test_line_speed_and_full_queue():
    x = line(Profile(kbit_s=800, queue_ms=100))          # 100 kB a second
    arrivals = [ts[0] for k in range(1000) if (ts := x.send(k * 0.001, 1000))]   # 1 MB a second offered
    assert len(arrivals) / arrivals[-1] == pytest.approx(100, rel=0.05)
    assert x.stats["queue_full"] > 800


def test_cuts_stop_both_directions_together():
    p = Profile(cut_every_s=10, cut_s=2)
    cuts = Cuts(p, 1, 0)
    lines = [Line(p, 1, 0, d, cuts) for d in (UP, DOWN)]
    dead = [[not x.send(k * 0.1, 1) for k in range(10000)] for x in lines]
    assert dead[0] == dead[1]
    assert sum(dead[0]) / 10000 == pytest.approx(2 / 12, rel=0.1)


@pytest.mark.parametrize("bad", [{"loss": 1}, {"loss": 3}, {"repeat": 2}, {"delay_ms": -1}, {"burst": 0}, {"loss": 0.9, "burst": 1}])
def test_impossible_profiles_are_refused(bad):
    with pytest.raises(ValueError):
        Profile(**bad)


# --- through real sockets ---

class Echo(asyncio.DatagramProtocol):
    """A server that answers every packet and remembers who sent it."""

    def __init__(self):
        self.seen = []

    def connection_made(self, transport):
        self.transport = transport

    def datagram_received(self, data, addr):
        self.seen.append((addr, data))
        self.transport.sendto(data, addr)


class Player(asyncio.DatagramProtocol):
    def __init__(self):
        self.got = []

    def datagram_received(self, data, addr):
        self.got.append((asyncio.get_running_loop().time(), data))


async def play(profile, players=1, packets=100, gap=0.005, wait=0.5, seed=1, homes=0):
    loop = asyncio.get_running_loop()
    server_side, echo = await loop.create_datagram_endpoint(Echo, local_addr=("127.0.0.1", 0))
    relay = Relay(server_side.get_extra_info("sockname"), profile, seed, homes=homes)
    where = await relay.start(("127.0.0.1", 0))
    sides = [await loop.create_datagram_endpoint(Player, remote_addr=where) for _ in range(players)]
    sent = {}
    for k in range(packets):
        for n, (side, _) in enumerate(sides):
            data = f"{n}:{k}".encode()
            sent[data] = loop.time()
            side.sendto(data)
        await asyncio.sleep(gap)
    await asyncio.sleep(wait)
    totals = relay.totals()
    relay.close()
    server_side.close()
    for side, _ in sides:
        side.close()
    return sent, [p.got for _, p in sides], echo.seen, totals


def test_a_perfect_line_passes_everything_to_the_right_player():
    sent, got, seen, _ = asyncio.run(play(Profile(), players=5))
    for n, packets in enumerate(got):
        assert [d for _, d in packets] == [f"{n}:{k}".encode() for k in range(100)]
    assert len({addr for addr, _ in seen}) == 5


@pytest.mark.skipif(sys.platform == "darwin", reason="a Mac has only 127.0.0.1")
def test_every_player_can_have_a_home_of_its_own():
    _, got, seen, _ = asyncio.run(play(Profile(), players=3, packets=5, homes=9))
    assert {addr[0] for addr, _ in seen} == {"127.9.0.1", "127.9.0.2", "127.9.0.3"} and all(len(g) == 5 for g in got)


def test_delay_through_sockets():
    sent, (got,), _, _ = asyncio.run(play(Profile(delay_ms=50)))
    trips = sorted((t - sent[d]) * 1000 for t, d in got)
    assert len(trips) == 100 and 100 <= trips[50] < 115


def test_same_packets_are_lost_again():
    p = Profile(loss=0.2, burst=2, repeat=0.1)
    runs = [asyncio.run(play(p, wait=0.2)) for _ in range(2)]
    assert [d for _, d in runs[0][2]] == [d for _, d in runs[1][2]] and 0 < len(runs[0][2]) != 100


def test_the_server_sees_a_new_address_after_a_cut():
    p = Profile(cut_every_s=0.3, cut_s=0.1, new_port=True)
    _, (got,), seen, totals = asyncio.run(play(p, packets=200))
    assert len({addr for addr, _ in seen}) >= 2 and totals[0]["ports_used"] >= 2
    assert got[-1][1] == b"0:199" or len(got) > 50       # answers come back over the new one too


def test_a_server_that_starts_late_does_no_harm():
    async def story():
        loop = asyncio.get_running_loop()
        spare, _ = await loop.create_datagram_endpoint(Echo, local_addr=("127.0.0.1", 0))
        where = spare.get_extra_info("sockname")
        spare.close()
        await asyncio.sleep(0.05)
        relay = Relay(where, Profile(), 1)
        side, player = await loop.create_datagram_endpoint(Player, remote_addr=await relay.start(("127.0.0.1", 0)))
        for _ in range(5):
            side.sendto(b"early")
            await asyncio.sleep(0.02)
        server, _ = await loop.create_datagram_endpoint(Echo, local_addr=where)
        side.sendto(b"late")
        await asyncio.sleep(0.1)
        for t in (relay, side, server):
            t.close()
        return player.got

    assert [d for _, d in asyncio.run(story())] == [b"late"]


def test_enough_speed_for_a_full_world():
    # 40 players, 60 packets a second each way: 4,800 packets a second.
    async def load():
        return await play(Profile(delay_ms=20), players=40, packets=180, gap=1 / 60, wait=0.3)

    start = time.perf_counter()
    sent, got, _, _ = asyncio.run(load())
    late = sorted((t - sent[d]) * 1000 for g in got for t, d in g)
    print(f"{len(late)} round trips in {time.perf_counter() - start:.1f} s, 99% within {late[int(len(late) * 0.99)]:.1f} ms of 40")
    assert len(late) >= 0.999 * len(sent) and late[int(len(late) * 0.99)] < 60


def test_command_line():
    run = subprocess.run([sys.executable, str(Path(__file__).with_name("netsim.py")), "--listen", "127.0.0.1:0", "--server",
                          "127.0.0.1:9", "--profile", "home", "--seconds", "0.2"], capture_output=True, text=True, timeout=20)
    assert run.returncode == 0 and run.stdout.startswith("ready on 127.0.0.1:") and run.stdout.strip().endswith("[]")
