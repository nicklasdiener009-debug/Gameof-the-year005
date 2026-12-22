import asyncio
import json
from types import SimpleNamespace

import pytest
from brain import YARD_CM, NoPlace, StageBot
from client import LocalClient, play
from leavers import Worker, crowd, run, small_world, sweeps
from net import NetServer
from netsim import Relay, load_profile
from record import Recorder, content_hash, record, replay, state_hash, the_map
from standin import ASSUMED, TICKS, World, delivery, distance
from team import team_game
from udp import play_one, serve

HOUR = 3600 * TICKS


def game(data, hours):
    world = World(data, strict=True)
    bot = StageBot(LocalClient(world, "bot"), data, "settlement")
    finished = play(world, [bot.run()], hours * HOUR)
    world.check()
    return world, bot, finished


# ---- the stand-in ----
def world_with(data, bag):
    w = World(data, strict=True)
    p = w.join("a")
    p["bag"].update(bag)
    w.made.update(bag)
    return w, LocalClient(w, "a")


def test_a_repeated_command_is_carried_out_once(data):
    w, _ = world_with(data, {"oak_log": 4})
    body = {"do": "CraftByHand", "recipe": "plank", "times": 1}
    first = w.command("a", 1, body)
    assert "done" in first and w.command("a", 1, body) == first
    assert w.players["a"]["bag"]["oak_log"] == 2
    assert "refused" in w.command("a", 3, body)           # number 2 is missing
    w.check()


@pytest.mark.parametrize("body", [
    {"do": "CraftByHand", "recipe": "plank", "times": -5}, {"do": "CraftByHand", "recipe": "plank", "times": True},
    {"do": "CraftByHand", "recipe": "brick", "times": 1}, {"do": "Mine", "place": "nowhere", "amount": 5},
    {"do": "Take", "thing": 1, "item": "plank", "amount": 10 ** 9}, {"do": "Deliver", "stage": "settlement", "item": "plank", "amount": 1},
    {"do": "Place", "kind": "kiln", "pos": [0, 0]}, {"do": "Move", "to": [1e99, 0]}, {"do": "Move"}, {"do": "tables"}, {}, None, "Mine", {"do": 5}])
def test_nonsense_is_refused_and_changes_nothing(data, body):
    w = World(data)
    w.join("a")["bag"]["oak_log"] = 4
    before = w.count()
    assert "refused" in w.command("a", 1, body)
    assert w.count() == before and not w.queue


def test_check_notices_a_copied_and_a_lost_item(data):
    for change in (1, -1):
        w, _ = world_with(data, {"plank": 5})
        w.players["a"]["bag"]["plank"] += change
        with pytest.raises(AssertionError, match="plank"):
            w.check()


def test_too_many_commands_in_a_second(data):
    _, c = world_with(data, {})
    for _ in range(ASSUMED["commands_per_s"] + 5):
        c.send({"do": "Move", "to": [0, 0]})
    assert sum("refused" in a for a in c.answers.values()) == 5


def test_a_long_line_goes_over_posts(data):
    w, c = world_with(data, {i: 500 for i in ("plank", "peg", "rope", "nail", "timber_beam")})
    w.open.update(f"{k}/{i}" for k in ("machines", "transports") for i in data[k])
    pos = w.players["a"]["pos"]
    a = w.place_machine(w.players["a"], data["machines"]["chest"], pos)["id"]
    b = w.new(kind="chest", pos=[7000, 0], box=(6850, 7150, -150, 150), recipe=None, busy=False, links={}, store={}, **{"in": {}, "out": {}})["id"]
    ends = [[a, "belt_out_1"], [b, "belt_in_1"]]
    for path, fine in ((ends, False), ([ends[0], [20, 0], ends[1]], False), ([ends[0], [3500, 0], ends[1]], True)):
        n = c.send({"do": "Place", "kind": "belt_1", "path": path})
        assert ("done" in c.answers[n]) == fine, c.answers[n]


# ---- the bot that plays ----
def test_no_machine_hoards_what_it_needs(data):
    world, _, _ = game(data, 4)
    for t in world.things.values():
        r = data["recipes"].get(t.get("recipe") or "")
        for item, n in t.get("in", {}).items():
            most = next((s["amount"] for s in r["inputs"] if s["item"] == item), 0) * ASSUMED["input_room"] if r else 10
            assert n <= most + 60, (t["kind"], item, n)          # and what may lie on a belt of 60 m


def test_the_first_hours(data):
    world, bot, _ = game(data, 2)
    assert "moving_goods" in world.done and len(bot.lines) >= 3
    assert not bot.refusals


def test_the_same_game_twice(data):
    a, b = (json.dumps([w.things, w.made, sorted(w.done)], sort_keys=True) for w in (game(data, 1.5)[0], game(data, 1.5)[0]))
    assert a == b


def test_a_recorded_game_ends_the_same(data, content):
    world = Recorder(data)
    play(world, [StageBot(LocalClient(world, "bot"), data, "settlement").run()], HOUR)
    game = {"format": 1, "content": content_hash(content), "stages": 1, "players": ["bot"], "end_tick": world.tick, "commands": world.log}
    assert state_hash(replay(content, game)) == state_hash(world)
    assert state_hash(replay(content, game, every=777, look=lambda w: None)) == state_hash(world)
    # And the comparison notices one missing command.
    game["commands"] = game["commands"][:-1]
    assert state_hash(replay(content, game)) != state_hash(world)


@pytest.mark.slow
def test_the_whole_first_stage(data):
    world, bot, finished = game(data, 40)
    assert finished and "settlement" in world.stages_done
    print(f"{world.tick / HOUR:.1f} hours, {len(world.things)} things built")


@pytest.mark.slow
def test_the_first_two_stages(content):
    game = record(content, stages=2)              # checks that nothing was copied or lost
    assert game["finished"]
    print(f"{game['end_tick'] / HOUR:.1f} hours, {len(game['commands'])} commands")
    assert state_hash(replay(content, game)) == game["end_state"]


def test_a_price_can_be_brought_in_parts(data):
    world = World(data, strict=True)
    client = LocalClient(world, "bot")
    unlock = next(u for u in data["unlocks"].values() if u["how"] == "milestone" and u["order"] == 1 and u["stage"] == "settlement")
    cost = {c["item"]: c["amount"] for c in unlock["cost"]}
    item, n = next(iter(cost.items()))

    def buy(**items):
        world.players["bot"]["bag"].update(items)
        world.made.update(items)
        number = client.send({"do": "BuyUnlock", "unlock": unlock["id"]})
        world.advance(world.tick + TICKS)
        return client.answers.pop(number)

    assert "refused" in buy()
    assert buy(**{item: n - 1}) == {"done": {"unlocked": False}} and unlock["id"] not in world.done
    assert buy(**{i: k + 5 for i, k in cost.items()}) == {"done": {"unlocked": True}} and unlock["id"] in world.done
    assert world.players["bot"]["bag"][item] == n + 5 - 1                  # only what was missing is taken
    world.check()


def test_nothing_is_made_by_unpacking_what_it_was_packed_from(data):
    world = World(data, the_map(data, 3), strict=True)
    world.open |= {f"recipes/{r}" for r in data["recipes"]} | {f"machines/{m}" for m in data["machines"]}
    bot = StageBot(LocalClient(world, "bot"), data, "windows")
    assert bot.comes_from("barrel_of_coal_tar", "coal_tar") and not bot.comes_from("coal_tar", "coal_tar")
    assert bot.recipe("coal_tar")["id"] != "empty_coal_tar"


def test_places_have_names_of_their_own(data):
    for stages in (1, 2, 3):
        places = the_map(data, stages)
        assert len({p["id"] for p in places}) == len({tuple(p["pos"]) for p in places}) == len(places)


def test_without_room_for_one_more_line_the_others_have_to_do(data):
    world, client = world_with(data, {})
    world.open |= {f"recipes/{r}" for r in data["recipes"]} | {f"machines/{m}" for m in data["machines"]}
    bot = StageBot(client, data, "settlement")
    bot.home = [0, 0]

    def power(_):                                   # the last places go while the line gets its power
        for place in world.places.values():
            place["taken"] = "somebody"
        yield from bot.wait(1, "power")

    bot.ensure_power = power
    assert bot.room_for_another("plank")
    bot.lines["plank"] = ["a line that stands"]
    assert bot.room_for_another("plank") and not bot.booked         # looking takes nothing
    play(world, [bot.build_line("plank")], HOUR)
    assert not bot.team.jobs and not bot.making and not bot.room_for_another("plank")
    bot.lines.clear()
    with pytest.raises(NoPlace):                    # but without any line the bot is stuck, and says so
        play(world, [bot.build_line("plank")], HOUR)


# ---- several bots, one factory ----
def test_a_team_builds_together_and_drops_out(data):
    world, finished, crashes = team_game(data, 3, hours=2.5, crash_hours=0.2)
    assert not finished and set(crashes) == {"bot0", "bot1", "bot2"}
    assert "moving_goods" in world.done


def test_a_team_moves_its_lines_into_a_goods_yard_and_rides(data):
    world, _, crashes = team_game(data, 2, hours=5.5, crash_hours=1, habits=["yard", "horse", "kit"], spread=1.5)
    assert crashes and "into_the_saddle" in world.done
    assert all("speed" in p for p in world.players.values())
    chests = [t for t in world.things.values() if t["kind"] == "chest"]
    fed = {t["ends"][1][0]: t["ends"][0][0] for t in world.things.values() if "travel" in t}
    moved = [c for c in chests if world.things.get(fed.get(c["id"]), {}).get("kind") == "chest"]
    assert len(moved) >= 5                                              # chest to chest: a line that was moved
    assert all(distance(a["pos"], b["pos"]) < YARD_CM * 1.5 for a in moved for b in moved)


def test_a_small_team_delivers_its_share_and_no_more(data):
    full = delivery(data, "settlement", 100)
    share = delivery(data, "settlement", 33)
    assert all(share[i] - 1 < n * 0.33 <= share[i] for i, n in full.items())       # rounded up
    w = World(data, strict=True, delivery_pct=33)
    w.join("a")["bag"].update(full)
    w.made.update(full)
    client = LocalClient(w, "a")
    for item, n in full.items():
        assert "settlement" not in w.stages_done
        client.send({"do": "Deliver", "stage": "settlement", "item": item, "amount": n})
    assert "settlement" in w.stages_done
    assert +w.players["a"]["bag"] == {i: n - share[i] for i, n in full.items()}
    w.check()


@pytest.mark.slow
@pytest.mark.parametrize("bots", [2, 4])
def test_a_team_finishes_the_first_stage(data, bots):
    alone = game(data, 40)[0].tick
    assert team_game(data, bots, full=True)[0].tick < 0.85 * alone
    world, finished, crashes = team_game(data, bots, crash_hours=0.3, full=True)
    assert finished and sum(crashes.values()) > 20
    print(f"{world.tick / HOUR:.1f} hours, {sum(crashes.values())} drop-outs")


@pytest.mark.slow
def test_a_team_that_drops_out_all_the_time_finishes_two_stages(data):
    world, finished, crashes = team_game(data, 3, stages=2, crash_hours=0.5, seed=7, full=True)
    assert finished and sum(crashes.values()) > 100
    print(f"{world.tick / HOUR:.1f} hours, {sum(crashes.values())} drop-outs")


@pytest.mark.long
def test_one_bot_finishes_three_stages(data):
    world, finished, _ = team_game(data, 1, stages=3, habits=["horse", "kit"], full=True)
    assert finished and "windows" in world.stages_done
    print(f"{world.tick / HOUR:.1f} hours, {len(world.things)} things built")


# ---- dropping out ----
def test_every_command_at_every_moment(content):
    for name, (wrong, numbers) in sweeps(content, ["good", "home", "mobile", "awful"], 1):
        assert not wrong, name
        assert numbers["lives"] == 2 * numbers["crashes planned"], name        # every planned crash happened
        assert numbers["slowest return (s)"] < 5, name


@pytest.mark.slow
def test_25_players_who_all_crash_six_times(content):
    for name, (wrong, numbers) in sweeps(content, ["home", "mobile", "awful"], 1, crowd):
        assert not wrong and numbers["back_s"] < 5, name


def test_a_worker_empties_its_chest_so_that_deliveries_get_their_turn(data):
    """Taking three planks at a time was slower than the bench on a bad line: the chest never got empty, nothing was delivered."""
    things = {kind: {"id": i, "kind": kind, "recipe": "plank", "in": {"barley": 16, "oak_log": 16}, "store": {}}
              for i, kind in enumerate(("shaping_bench", "horse_mill", "chest", "shaft_1", "belt_1"))}
    client = SimpleNamespace(view={"me": {"bag": {"foundation_course": 6, "peg": 40}, "pos": [300, 1700]}, "done": set()})
    worker = Worker(client, data, 0, "worker0/1", buys=False)
    worker.x, worker.mine = 0, lambda: things
    things["chest"]["store"]["plank"] = 11
    assert worker.next_step() == ("Take", {"thing": things["chest"]["id"], "item": "plank", "amount": 11})
    things["chest"]["store"]["plank"] = 0
    assert worker.next_step()[0] == "Deliver"


CRASHES = [[("Place", 2, 0.06), ("Take", 1, 0.2)], [("Mine", 1, 0.06), ("Put", 1, 0.2)], [("Deliver", 1, 0.06)], [("CraftByHand", 1, 0.0)]]


@pytest.mark.parametrize("broken", ["welcome", "repeats", "old connections"])
def test_the_checks_notice_a_server_with_one_rule_missing(data, broken):
    assert not run(data, CRASHES, "mobile", away_s=0.05)[0]
    # A late packet needs luck, so try some seeds.
    assert any(run(data, CRASHES, "mobile", seed, away_s=0.05, broken=(broken,), most_s=200)[0] for seed in range(8))


def test_a_silence_longer_than_the_server_waits(data):
    # "awful" breaks the line for 10 seconds at a time and comes back from another address.
    wrong, _ = run(data, [[], []], "awful", seed=3)
    assert not wrong


# ---- the same over real UDP ----
def test_real_sockets_and_a_crash(data):
    async def go():
        world = small_world(data, 2, rounds=2, extra={"barley": 48, "oak_log": 24})
        server = NetServer(world, {"key0": "worker0", "key1": "worker1"})
        ready = asyncio.get_running_loop().create_future()
        running = asyncio.create_task(serve(world, server, ("127.0.0.1", 0), 5, ready))         # any free port
        relay = Relay(await ready, load_profile("good"), 1)
        address = await relay.start(("127.0.0.1", 0))
        other = asyncio.create_task(play_one(data, address, 1, 1))
        victim = asyncio.create_task(play_one(data, address, 0, 1))
        await asyncio.sleep(1.5)
        victim.cancel()
        await asyncio.wait_for(asyncio.gather(play_one(data, address, 0, 2), other), 50)
        running.cancel()
        relay.close()
        return world, server

    world, server = asyncio.run(go())
    world.check()
    labels = [label for label, _ in server.done]
    assert len(labels) == len(set(labels)) and any(x.startswith("worker0/2") for x in labels)
    assert world.delivered["settlement"]["foundation_course"] == 4
