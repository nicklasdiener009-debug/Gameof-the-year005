# Engine and hosting comparison (21 December 2026)

Status: decided on 2026-12-21: Godot, with a sword-fight test as checkpoint. An early move to Unreal stays possible. PC is decided; it should also run on a Mac.

## Recommendation
**Godot 4.8 for graphics, with our own factory simulation and server written in Rust, separate from the engine.**

Main trade-off: Unreal gives better looks, sword-fight animation and big-world tools out of the box. With Godot we build more of that ourselves. In return, many Claude threads can build, test and film the game on ordinary Linux machines, and there is nothing to pay.

## Engines
| | Godot 4.8 + Rust | Unreal 5.9 + Rust or C++ | Unity 6 + C# | Bevy 0.20 (all Rust) |
|---|---|---|---|---|
| Cost | Free, MIT licence, no royalty | Free under $10M company revenue a year; 5% royalty after a product's first $1M | Personal free up to $200K; Pro from $2,310 per seat a year | Free, open source |
| Works on our Linux machines without a screen | Yes, tested | Not tested. Docs recommend 32 GB memory; users report about 400 GB for a source build. Ours have 15 GB and 61 GB free | Personal cannot be activated without the Unity Hub app, so we would need Pro | Yes, tested |
| Mac | Runs on Apple Silicon, macOS 13+. We made a Mac app from Linux | Min. M1/M2, 16 GB; recommended M3, 32 GB. Best graphics features are beta or experimental on Mac | Supported (not checked further) | Supported (not checked further) |
| Visual editor | Yes | Yes, the strongest | Yes | None yet |
| Many threads at once | Scenes and scripts are text, easy to merge | Many assets are binary, hard to merge | Mostly text | All code |
| Big world | Fine to about 8 x 8 km on foot; beyond that we shift the origin or compile a special build. We write terrain streaming | Built in | Partly built in | We write it |
| Main risk | We build more ourselves; few very large 3D games to copy from | Slow, heavy builds limit parallel work | Licence cost and account needed on every machine | Breaking changes between releases, no editor |

## What we measured
Machine: 4 shared cores at 2.1 GHz, 15 GB memory, no graphics card. Simple prototype: miners, smelters, assemblers and real belts that back up. Whole numbers only. Real machines will do more work per step, so expect slower than this.

| Factory in one world | Rust, average per step | C#, average per step |
|---|---|---|
| 10,000 machines, 190,000 items on belts | 0.15 ms | 0.32 ms |
| 100,000 machines, 1.9 million items | 1.7 ms | 3.0 ms |
| 100,000 machines, 4 threads | 0.6 to 0.7 ms | 1.5 ms |

- A step may take 50 ms at 20 steps a second. **Both languages are fast enough, so speed alone does not decide this.** Rust was about twice as fast.
- Rust and C# ended in exactly the same state, and so did 1 and 4 threads. A repeatable simulation works.
- Godot 4.8 loaded the Rust code, ran without a screen in 1.4 s, and sent about 20,700 moving belt items to the renderer in 0.5 to 1.6 ms per frame.
- Godot recorded a clip without a graphics card, in both its simple and its main renderer: 60 frames in 13 s, and 15 frames in 15 s. See godot-clip.mp4.
- From Linux we packaged a Windows program and a signed-for-testing Apple Silicon app. **Neither has been started on a real Windows PC or Mac yet.**
- Rebuilding the Godot link after a change to the simulation: 1.9 s.

Not measured: frame rate on a real graphics card, sword fighting on a slow connection, Unreal and Unity in practice.

## Why the simulation stays outside the engine
The same Rust program can run the server, the tests and the bots, with no engine. If Godot disappoints, only the graphics part is replaced. Godot's own multiplayer layer is not used for the game: one studio's MMO test hit trouble at 80 to 100 players with it. We send our own messages.

## Sword fighting on a slow connection
No engine solves this for us. The plan: the client shows your own swing at once, the server decides hits and allows for delay, and swings have a visible wind-up that hides about 100 to 150 ms. Unreal has more ready-made help for movement. This needs an early test with two players and an artificial delay.

## Hosting
Three kinds of server, all the same Rust program in a container:

| Kind | Lives | Where |
|---|---|---|
| Home world, one per group of up to 4 or 5 teams | Always on; can sleep when empty | Rented machine at a fixed monthly price |
| Raid visit between worlds | During the raid time | The defender's world stays the boss. Visitors connect to it; their loot moves home only when they get out |
| Extraction map | About 20 to 40 minutes | Short-lived container, started on demand and thrown away |

A central service (accounts, who owns which item, matchmaking, raid times) must sit above these. An item moving between servers must be recorded once there, so a crash or cheat can't copy or lose it.

### Prices found (excluding VAT, checked December 2026)
| Option | Price | Good for |
|---|---|---|
| Hetzner Cloud CCX13, 2 dedicated vCPU, 8 GB | EUR 43.49 a month with IPv4, 20 TB traffic | First home worlds |
| Hetzner Cloud CCX33, 8 dedicated vCPU, 32 GB | EUR 138.99 a month | Several worlds |
| OVH GAME-1, 8 fast cores, 64 GB, game attack protection | EUR 279.99 a month plus the same as setup | Public launch |
| Edgegap | $0.00115 per vCPU-minute plus $0.10 per GB sent | Extraction maps near players |
| Amazon GameLift, c6a.large | $0.099 an hour | Alternative to Edgegap |
| Agones | Free software; you pay for the machines | Later, at larger scale |

Hathora, often suggested for this, closed its game hosting in May 2026. Hetzner raised prices several times in 2026, so check again before buying.

**Estimate** for one 30-minute extraction map on Edgegap: about $0.17, assuming 1 vCPU, 25 players and 30 KB/s each. Most of it is traffic.

### Hosting recommendation
1. Now: nothing rented. The server runs in tests and on our own machines.
2. First outside playtest: one Hetzner CCX13. Needs the person's yes.
3. Launch: game servers with attack protection for home worlds, on-demand containers for extraction maps.

Worlds that players host themselves can work, but must not raid official worlds or bring items out: their owner could cheat.

## Other costs later
Steam: $100 once per game, paid back after $1,000 in sales.

## Bevy test
Bevy also works on our machines without a screen: it ran 60 frames with the same number of moving belt items in 7 s and saved a picture. Updating the items took about 0.4 ms per frame. The first build took 19 minutes (other builds were running at the same time); a rebuild took 2.3 s. So Bevy is a workable second choice on the technical side. It loses to Godot because it has no visual editor and its releases often break existing code.

## Sources
- Unreal: https://www.unrealengine.com/eula/unrealengine , https://dev.epicgames.com/documentation/unreal-engine/linux-development-requirements-for-unreal-engine , https://dev.epicgames.com/documentation/unreal-engine/macos-development-requirements-for-unreal-engine , https://forums.unrealengine.com/t/required-disk-space-to-install-ue5-from-source/2742506
- Unity: https://unity.com/products/pricing-updates , https://docs.unity.com/en-us/engine/6000.7/manual/get-started/install-and-upgrade/licenses-and-activation/license-activation-methods
- Godot: https://docs.godotengine.org/en/4.8/about/system_requirements.html , https://docs.godotengine.org/en/stable/tutorials/physics/large_world_coordinates.html , https://forum.godotengine.org/t/our-experience-building-an-mmo-tech-demo-with-godot-4-4-1-net-c/134348
- Bevy: https://bevy.org/news/bevy-0-20/
- Hosting: https://trackvps.com/hetzner-cloud-pricing , https://www.ovhcloud.com/en-ie/bare-metal/game/game-64/ , https://edgegap.com/comparison/edgegap-vs-hathora , https://aws.amazon.com/gamelift/servers/pricing/
- Steam: https://partner.steamgames.com/doc/gettingstarted/appfee

Prototype code: prototype/ in this folder. It is a throwaway test, not the start of the game.
