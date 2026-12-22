#!/usr/bin/env python3
"""The stand-in server and the clients over real UDP.

    python3 udp.py ../../content/data --listen 127.0.0.1:7777 --workers 2 --speed 5

Starts a server for a small world. Put netsim.py in front of it for a bad connection.
Player k uses the key "key<k>"; that is a stand-in too, not a login.
"""
import argparse
import asyncio
import sys

from leavers import Worker, small_world
from net import NetClient, NetServer
from standin import TICKS, tables


class Socket(asyncio.DatagramProtocol):
    def __init__(self, end):
        self.end = end

    def connection_made(self, transport):
        self.transport = transport

    def datagram_received(self, data, addr):
        self.end.receive(data, addr, asyncio.get_running_loop().time())

    def error_received(self, exc):
        pass


async def serve(world, server, listen, speed=1.0, ready=None):
    """Runs until cancelled. `speed` makes game time faster than the clock. The future `ready`
    gets the address, which is needed when `listen` leaves the choice of a port to the system (port 0)."""
    loop = asyncio.get_running_loop()
    transport, _ = await loop.create_datagram_endpoint(lambda: Socket(server), local_addr=listen)
    if ready:
        ready.set_result(transport.get_extra_info("sockname"))
    began, tick = loop.time(), world.tick
    try:
        while True:
            world.advance(tick + int((loop.time() - began) * TICKS * speed))
            for address, packet in server.flush(loop.time()):
                transport.sendto(packet, address)
            await asyncio.sleep(0.01)
    finally:
        transport.close()


async def play_one(data, address, k, life):
    """One worker over a real socket until its work is done. Cancel it for a crash."""
    loop = asyncio.get_running_loop()
    client = NetClient(f"worker{k}", f"key{k}", life)
    transport, _ = await loop.create_datagram_endpoint(lambda: Socket(client), remote_addr=address)
    worker = Worker(client, data, k, f"worker{k}/{life}")
    game = worker.run()
    try:
        while next(game, None) is not None:
            for packet in client.flush(loop.time()):
                transport.sendto(packet)
            await asyncio.sleep(0.01)
    finally:
        transport.close()


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("content")
    ap.add_argument("--listen", default="127.0.0.1:7777")
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--speed", type=float, default=1.0)
    o = ap.parse_args()
    host, port = o.listen.rsplit(":", 1)
    world = small_world(tables(o.content), o.workers)
    server = NetServer(world, {f"key{k}": f"worker{k}" for k in range(o.workers)})
    try:
        asyncio.run(serve(world, server, (host, int(port)), o.speed))
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
