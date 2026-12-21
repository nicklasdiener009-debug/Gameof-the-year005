#!/usr/bin/env python3
"""Turns a recorded game into a short film from above. Needs Pillow and ffmpeg.

    python3 film.py ../../content/data game.json.gz film.mp4

It shows the stand-in, not the real game: coloured boxes for machines, lines for belts.
"""
import argparse
import gzip
import json
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from record import replay
from standin import TICKS, tables

W, H, FPS, SECONDS, HOLD = 1920, 1080, 30, 48, 3
GROUND, INK, PANEL = (74, 98, 62), (245, 238, 220), (38, 32, 28)
KINDS = {"extractor": (196, 140, 66), "crafter": (168, 74, 58), "generator": (78, 128, 176), "storage": (222, 196, 128), "special": (150, 110, 170)}
ORES = {"oak_log": (44, 74, 36), "iron_ore": (150, 92, 76), "copper_ore": (92, 150, 122), "limestone": (190, 188, 176), "clay": (170, 116, 84),
        "sand": (214, 194, 134), "flax": (124, 140, 200), "barley": (210, 180, 80), "coal": (44, 44, 48), "water": (72, 120, 160)}
HOUR = 3600 * TICKS


def font(size):
    for name in ("DejaVuSans-Bold.ttf", "LiberationSans-Bold.ttf", "Arial Bold.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            pass
    return ImageFont.load_default(size)


def clock(end, built):
    """Game tick for every frame: slow at the start, fast while only waiting is left."""
    points = [(0, 0), (0.14, 0.45 * HOUR), (0.86, built), (1, end)]
    out = []
    for f in range(FPS * SECONDS):
        x = f / (FPS * SECONDS - 1)
        for (a, p), (b, q) in zip(points, points[1:]):
            if x <= b:
                out.append(int(p + (q - p) * (x - a) / (b - a)))
                break
    return out


class Film:
    def __init__(self, data, out, stages):
        self.d, self.view, self.n, self.stages = data, None, 0, stages
        self.big, self.mid, self.small = font(44), font(28), font(17)
        self.pipe = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                                      "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(out)], stdin=subprocess.PIPE)
        self.title, self.since = "A bot starts with empty hands", 0

    def camera(self, world):
        """Everything built and the player, with room around it; moves softly."""
        xs, zs = [], []
        for t in world.things.values():
            if "box" in t:
                xs += t["box"][:2]
                zs += t["box"][2:]
        for p in world.players.values():
            x, z = world.where(p)
            xs.append(x)
            zs.append(z)
        cx, cz = (min(xs) + max(xs)) / 2, (min(zs) + max(zs)) / 2
        cm = max(5.2, (max(xs) - min(xs) + 3000) / (W - 420), (max(zs) - min(zs) + 3000) / (H - 60))      # cm per pixel
        goal = (cx, cz, cm)
        self.view = goal if self.view is None else tuple(a + (b - a) * 0.05 for a, b in zip(self.view, goal))

    def at(self, x, z):
        cx, cz, cm = self.view
        return (W + 380) / 2 + (x - cx) / cm, H / 2 - (z - cz) / cm

    def frame(self, world):
        self.n += 1
        for _, e in world.events:
            if e["event"] == "Unlocked":
                self.title, self.since = "Unlocked: " + self.d["unlocks"][e["unlock"]]["name"], self.n
            elif e["event"] == "StageReached":
                self.title, self.since = f"Stage {self.d['stages'][e['stage']]['order']} finished", self.n
        world.events.clear()
        self.camera(world)
        cm = self.view[2]
        im = Image.new("RGB", (W, H), GROUND)
        g = ImageDraw.Draw(im)
        for p in world.places.values():
            x, y = self.at(*p["pos"])
            if -80 < x < W + 80 and -80 < y < H + 80:
                item = "water" if p["resource"] == "river" else self.d["resources"][p["resource"]]["item"]
                r = 420 / cm
                g.ellipse((x - r, y - r, x + r, y + r), fill=ORES.get(item, (120, 120, 120)))
        for t in world.things.values():
            if "ends" in t:
                a, b = (self.port(world, e) for e in t["ends"])
                if self.d["transports"][t["kind"]]["kind"] == "shaft":
                    g.line((a, b), fill=(96, 76, 56), width=max(1, int(40 / cm)))
                    continue
                mid = (b[0], a[1])
                g.line((a, mid, b), fill=(60, 50, 42) if self.d["transports"][t["kind"]]["kind"] == "belt" else (176, 116, 70), width=max(2, int(110 / cm)), joint="curve")
                if t["moving"]:
                    one, two = abs(mid[0] - a[0]), abs(b[1] - mid[1])
                    gap = max(12, 260 / cm)
                    s, r = (self.n * 2.2) % gap, max(1.5, 45 / cm)
                    while s < one + two:
                        q = (a[0] + (mid[0] - a[0]) * s / one, a[1]) if s < one else (b[0], mid[1] + (b[1] - mid[1]) * (s - one) / (two or 1))
                        g.ellipse((q[0] - r, q[1] - r, q[0] + r, q[1] + r), fill=(250, 220, 130))
                        s += gap
        count = {}
        for t in world.things.values():
            if "box" in t:
                spec = self.d["machines"][t["kind"]]
                count[spec["kind"]] = count.get(spec["kind"], 0) + 1
                (x0, y1), (x1, y0) = self.at(t["box"][0], t["box"][2]), self.at(t["box"][1], t["box"][3])
                colour = KINDS[spec["kind"]]
                resting = spec["kind"] in ("crafter", "extractor") and not t["busy"]
                if resting:
                    colour = tuple(c * 6 // 10 for c in colour)
                g.rounded_rectangle((x0, y0, x1, y1), radius=max(1, int(90 / cm)), fill=colour, outline=PANEL, width=max(1, int(20 / cm)))
                name = self.d["items"][self.d["recipes"][t["recipe"]]["outputs"][0]["item"]]["name"] if t["recipe"] else spec["name"]
                if g.textlength(name, self.small) < x1 - x0 - 6:
                    g.text(((x0 + x1) / 2, (y0 + y1) / 2), name, INK, self.small, anchor="mm")
        for p in world.players.values():
            x, y = self.at(*world.where(p))
            g.ellipse((x - 11, y - 11, x + 11, y + 11), fill=(255, 255, 255), outline=(200, 40, 40), width=5)
        self.panel(g, world, count)
        self.pipe.stdin.write(im.tobytes())

    def port(self, world, end):
        t = world.things[end[0]]
        q = next(q for q in self.d["machines"][t["kind"]]["ports"] if q["id"] == end[1])
        return self.at(t["pos"][0] + q["pos_cm"][0], t["pos"][1] + q["pos_cm"][2])

    def panel(self, g, world, count):
        g.rectangle((0, 0, 380, H), fill=PANEL)
        minutes = world.tick // (60 * TICKS)
        g.text((28, 30), f"{minutes // 60}:{minutes % 60:02} hours", INK, self.big)
        y = 110
        for kind, label in (("extractor", "Mines, farms"), ("crafter", "Workshops"), ("generator", "Power"), ("storage", "Chests")):
            g.rounded_rectangle((28, y + 4, 54, y + 30), radius=5, fill=KINDS[kind])
            g.text((68, y), f"{label}: {count.get(kind, 0)}", INK, self.mid)
            y += 44
        y += 20
        order = sorted(self.d["stages"].values(), key=lambda s: s["order"])
        stage = next((s for s in order[:self.stages] if s["id"] not in world.stages_done), order[self.stages - 1])
        g.text((28, y), f"Stage {stage['order']}: unlocked", INK, self.mid)
        y += 44
        for u in sorted((u for u in self.d["unlocks"].values() if u["how"] == "milestone" and u["stage"] == stage["id"]), key=lambda u: u["order"]):
            done = u["id"] in world.done
            g.text((28, y), ("+ " if done else "  ") + u["name"], INK if done else (120, 110, 100), self.small)
            y += 26
        y += 24
        got = world.delivered.get(stage["id"], {})
        g.text((28, y), "Delivery", INK, self.mid)
        for s in stage["delivery"]:
            y += 46
            part = min(1, got.get(s["item"], 0) / s["amount"])
            g.text((28, y), f"{self.d['items'][s['item']]['name']}  {got.get(s['item'], 0)} / {s['amount']}", INK, self.small)
            g.rectangle((28, y + 24, 352, y + 34), fill=(80, 70, 62))
            g.rectangle((28, y + 24, 28 + int(324 * part), y + 34), fill=(222, 170, 70))
        if self.n - self.since < 75:
            w = g.textlength(self.title, self.big)
            x = (W + 380) / 2
            g.rounded_rectangle((x - w / 2 - 30, 28, x + w / 2 + 30, 104), radius=14, fill=PANEL)
            g.text((x, 66), self.title, INK, self.big, anchor="mm")

    def close(self, world):
        for _ in range(FPS * HOLD):
            self.frame(world)
        self.pipe.stdin.close()
        if self.pipe.wait():
            raise RuntimeError("ffmpeg failed")


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("content")
    ap.add_argument("game")
    ap.add_argument("out")
    o = ap.parse_args()
    game = json.loads(gzip.decompress(Path(o.game).read_bytes()))
    data = tables(o.content)
    placed = [r[0] for r in game["commands"] if r[3]["do"] == "Place"]
    ticks = clock(game["end_tick"], placed[-1])
    film = Film(data, o.out, game["stages"])

    def look(world):
        film.frame(world)
        return max(1, ticks[film.n] - world.tick) if film.n < len(ticks) else 1

    film.close(replay(o.content, game, max(1, ticks[0]), look))
    return 0


if __name__ == "__main__":
    sys.exit(main())
