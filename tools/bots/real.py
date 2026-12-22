"""Bots on the real server: starts ff-server and one ff-player for each bot.

ff-player (tools/player) is a player without a screen on the same client core as the game, so
what works here works through the real messages, encryption and all.
"""
import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class Broken(Exception):
    """Something that must never happen."""


def environment():
    """The programs of tools/player and the server with them get a folder of their own. In that
    of the main workspace, which the check compiles at the same time, one would overwrite the
    crates of the other."""
    folder = Path(os.environ.get("CARGO_TARGET_DIR", ROOT / "target")) / "player"
    return dict(os.environ, CARGO_TARGET_DIR=str(folder))


def build():
    """Compiles the server and the players. Gives the folder they are in."""
    words = ["--manifest-path", "tools/player/Cargo.toml", "--locked", "-p", "ff-player", "-p", "ff-server"]
    subprocess.run(["cargo", "build", "--quiet", *words], cwd=ROOT, env=environment(), check=True)
    return Path(environment()["CARGO_TARGET_DIR"]) / "debug"


class Server:
    """The real server program with its world in `folder`."""

    def __init__(self, programs, folder, content):
        self.program, self.folder, self.content = programs / "ff-server", Path(folder), str(content)
        self.folder.mkdir(parents=True, exist_ok=True)
        self.log = open(self.folder.parent / "server.txt", "ab")
        self.listen = "127.0.0.1:0"
        self.start("--new", "7")

    def start(self, *more):
        self.process = subprocess.Popen(
            [self.program, "run", "--world", self.folder, "--listen", self.listen, "--content", self.content,
             "--open-teams", *more],
            stdout=subprocess.PIPE, stderr=self.log, text=True)
        ready = self.process.stdout.readline().split()
        if ready[:1] != ["ready"]:
            raise Broken(f"the server did not start, see {self.log.name}")
        self.address = ready[1]
        self.listen = self.address.split("#")[0]     # the same after a restart

    def kill(self):
        """As if the machine lost its power."""
        self.process.kill()
        self.process.wait()

    def stop(self):
        self.process.terminate()
        if code := self.process.wait(30):
            raise Broken(f"the server ended with {code}, see {self.log.name}")

    def check(self):
        """Every save is good and adds up, and every log gives the same world again."""
        saves, logs = sorted(self.folder.glob("*.save")), sorted(self.folder.glob("*.log"))
        for save in saves:
            self.ask("check", save)
        for log in logs:
            save = log.with_suffix(".save")
            if save not in saves:
                raise Broken(f"{log.name} has no save to start from")
            self.ask("replay", save, log)
        return f"{len(saves)} saves add up, and {len(logs)} logs give the same world again"

    def ask(self, word, *files):
        done = subprocess.run([self.program, word, *files, "--content", self.content], capture_output=True, text=True)
        if done.returncode:
            raise Broken(f"{word}: {done.stderr or done.stdout}")
        return done.stdout


class BadLine:
    """The relay of tools/netsim, in a process of its own. Players connect to `address`."""

    def __init__(self, server, profile, seed=1, homes=0):
        target, fingerprint = server.address.split("#")
        self.process = subprocess.Popen(
            [sys.executable, "-u", ROOT / "tools/netsim/netsim.py", "--listen", "127.0.0.1:0", "--server", target,
             "--profile", profile, "--seed", str(seed), "--homes", str(homes)], stdout=subprocess.PIPE, text=True)
        self.address = self.process.stdout.readline().split()[2].rstrip(",") + "#" + fingerprint

    def stop(self):
        """Ends the line, and gives what went over each connection."""
        self.process.send_signal(signal.SIGINT)
        return json.loads(self.process.communicate(timeout=10)[0].splitlines()[-1])


class RealClient:
    """One player. `look` is what it sees; `do` waits for the answer."""

    def __init__(self, programs, server, name, team=0, address=None, patience=1):
        self.words = [programs / "ff-player", address or server.address, name, str(team), f"the token of {name}, long enough",
                      "--content", server.content]
        self.name, self.patience = name, patience      # how many times longer everything may take
        self.start()

    def start(self):
        self.process = subprocess.Popen(self.words, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        self.answers, self.events = {}, []
        self.until(lambda s: s["state"] == "playing", 30, "a welcome")

    def crash(self):
        self.process.kill()
        self.process.wait()

    def ask(self, **what):
        self.process.stdin.write(json.dumps(what) + "\n")
        self.process.stdin.flush()
        line = self.process.stdout.readline()
        if not line:
            raise Broken(f"{self.name} ended")
        back = json.loads(line)
        if "wrong" in back:
            raise Broken(f"{self.name}: {what}: {back['wrong']}")
        return back

    def look(self):
        seen = self.ask(look=True)
        if seen["state"] == "ended":
            raise Broken(f"{self.name} was sent away: {seen['ended']}")
        if seen["differences"]:
            raise Broken(f"{self.name} computed a factory differently from the server")
        for note in seen["notes"]:
            if "ticket" in note:
                if note["ticket"] in self.answers:
                    raise Broken(f"{self.name}: two answers to one wish")
                self.answers[note["ticket"]] = note["refused"]
            else:
                self.events.append(note)
        return seen

    def until(self, so, seconds, what):
        """Looks until it is so, and gives what was seen then."""
        end = time.monotonic() + seconds * self.patience
        while time.monotonic() < end:
            if so(seen := self.look()):
                return seen
            time.sleep(0.05)
        raise Broken(f"{self.name}: no {what} after {seconds} s; sees {json.dumps(seen)[:1500]}")

    def send(self, what, **words):
        return self.ask(send=what, **words)["ticket"]

    def answer(self, ticket, seconds=30):
        self.until(lambda _: ticket in self.answers, seconds, "answer")
        return self.answers[ticket]

    def do(self, what, **words):
        if why := self.answer(self.send(what, **words)):
            raise Broken(f"{self.name}: {what} {words}: {why}")

    def go(self, pos, near=2000):
        self.ask(walk=[pos[0], pos[-1]], near=near)
        self.until(lambda s: s["arrived"], 120, f"way to {pos}")
