# Decisions: animals and horses

**2026-12-22, one thing for horses and hand carts.** Both are something a player holds, steers with the walking keys and loads like a chest, so one crate (`crates/animals`) knows both. They differ only in numbers (`content/source/animals.json`): the horse is fast, turns wide and can be hurt; the hand cart is slow, turns on the spot and can't. Automatic horse carts are something else: they belong to the factory, because they must give the same totals when nobody is near.

**2026-12-22, the mount moves and takes its rider along.** While somebody rides, only the mount has a place and a speed, and the player is where it is. So there is one truth, and nobody can be in two places. The body is an upright box of 1.4 x 1.4 x 2.4 m that holds the rider, too; it doesn't turn, so turning can never push it into a wall. It steps over 300 mm, which is a kerb but no stair, and doesn't fit through doors.

**2026-12-22, the rider's own game moves the horse at once.** `ride` is one plain function without any state of its own. The server uses it, and the client uses the same for the steps the server hasn't confirmed yet. Over a line that loses many packets, neither the rider nor a teammate sees it move more than 269 mm from one frame to the next; an even gallop is 233 mm.

**2026-12-22, a horse never dies.** Without health left it throws its rider and lies there for a minute. Until it gets up, anybody may take what is in its bags, and only then: that is the risk of carrying goods by horse. A horse that could die would make players leave it at home. A fall from more than about 3 m hurts it.

**2026-12-22, who drops out stays in the saddle.** The horse stops and waits. The same player comes back into the saddle. A teammate can take it over meanwhile; the one who is gone then stands beside it. Strangers can't. So nobody blocks a horse by leaving, and nobody loses goods by a bad line.

**2026-12-22, goods are checked twice, moved once.** Loading and unloading work on copies of bag and luggage, and both are put back only when both fit. Luggage is part of the proof that no item appears or vanishes (`World::imbalance`), which runs in every random game.

**2026-12-22, at most 16 for a team.** They are sent to everybody who sees them, and a yard full of horses would cost more than all players together. Starting value.
