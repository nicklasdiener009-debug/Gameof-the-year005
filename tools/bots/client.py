"""What a bot sees and does. Bots know only this file, never the server.

To let the bots play on the real server, write one more class with the same four parts:
`view`, `send`, `answers` and `events`. The real one will sit on the client core
(ff_send, ff_frame, ff_query).
"""


class LocalClient:
    """Talks to a stand-in server in the same process, without a network. Used for long games."""

    def __init__(self, world, name):
        self.world, self.name = world, name
        world.join(name)
        self.number, self.answers, self.events = 0, {}, []

    @property
    def view(self):
        return self.world.view(self.name)

    def send(self, body):
        self.number += 1
        self.answers[self.number] = self.world.command(self.name, self.number, body)
        return self.number


def play(world, bots, until):
    """Runs bots, each a generator that yields the number of ticks it wants to wait."""
    waiting = {k: world.tick for k in range(len(bots))}
    while waiting:
        k = min(waiting, key=lambda k: (waiting[k], k))
        if waiting[k] > until:
            break
        world.advance(waiting[k])
        try:
            waiting[k] = world.tick + max(1, next(bots[k]))
        except StopIteration:
            del waiting[k]
    return not waiting
