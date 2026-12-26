# Project structure

Read this first. The other pages: [INTERFACES.md](INTERFACES.md) (with its [REVIEW.md](REVIEW.md)), [SIMULATION.md](SIMULATION.md), [QUALITY.md](QUALITY.md) (budgets, files, merging), [FOUNDATION.md](FOUNDATION.md) (the first tasks), [content-format/FORMAT.md](../../tools/content-format/FORMAT.md).

Status: plan, 2026-12-21. Decided by the person: a PC game, made with Godot (moving to Unreal later must stay possible), at most 4 players per team in the main world, each team signs up for raid hours by itself, a stolen part drops a machine one tier while it keeps running, and extraction maps have solo, duo and squad rounds. Open: the finer rules. "Starting value" marks numbers that playtests may change.

## The shape

    content data ──► simulation (no graphics) ──► server program ──► network
                                                                       │
                 engine: pictures, sound, input ◄── client core ◄──────┘

- **Simulation, server and client core** are one Rust workspace. None of it knows the engine.
- **Client core** is a library: it talks to the server, mirrors nearby factories and predicts your own movement. The engine asks it what to draw and hands it what the player pressed. That is the only seam between engine and game.
- The engine never computes game rules. Engine physics is for looks only.

### What the engine choice changes

| Part | Changes? |
|---|---|
| content, simulation, server, saves, messages, bots, checks | no |
| `client/`, asset import, client build and screenshots in checks | yes |
| how the client core is attached | Godot: extension library. Unity or Unreal: C library. Bevy: direct |

The client is built for Windows and for Mac from the first day, because it has to run on both. The server is built for Linux.

## Ready to change the engine

The person wants to be able to move to another engine, such as Unreal, later. So these are rules, not wishes:

- **Engine code only draws and takes input.** `client/` asks the client core what to show and hands it what was pressed. It holds no recipe, price, damage, speed or other rule, and never reads `content/data`.
- **No engine physics or engine multiplayer** for anything that matters in the game. Loose effects, cloth and smoke are fine.
- **Originals stay in formats that both engines import:** models and animations glTF (`.glb`, `.gltf`) or `.fbx`, pictures `.png` or `.exr`, sounds `.wav`, music `.wav` or `.ogg`, fonts `.ttf` or `.otf`. What an engine makes out of them can be thrown away and made again.
- **Engine files** (scenes, materials, shaders) live only in `client/` (Godot, until Unreal does the same) and `unreal/`. In `unreal/` everything is text: C++, settings and scripts that make levels, materials and blueprints. What Unreal or a script makes is not in git; the few binary files that can't be made by a script are listed in `unreal/binary-files.json` with an owner and a reason. `check.py unreal` checks this, and that nothing of Epic's is in this public repository. They are what a move costs: drawing code, screens, materials, effects and animation set-up are built again.
- The map pack is our own format, so the land moves too.

`python3 tools/ci/check.py engine` checks what a program can check: no content, engine multiplayer or engine bodies in `client/`, no engine files elsewhere, and only these formats in the list of assets. The C test program of task F10 proves that something other than our engine can use the client core.

## Three kinds of place, one program

| Place | Lives | Saved |
|---|---|---|
| **Home world** | always; factories, bases, trade | fully, as in INTERFACES section 4 |
| **Home world as a host** | the same world while visitors from elsewhere raid it | the same save, plus the visitors' trips |
| **Extraction map** | for one round, then thrown away | fully while the round runs, so that a crash can be recovered |

All three run the same server program with the same systems, so fighting, carrying and looting exist once. An extraction map is a world with another map pack, no building, and an end time.

Two small programs know about more than one world. The **ledger** records who is away with what. The **lobby** matches teams that signed up for the same hour, and fills solo, duo and squad rounds; it never sees items. They are separate, so a fault in matching cannot touch anyone's things. The ledger is what makes copied or lost items impossible (INTERFACES section 8).

## Folders and owners

One owner per folder. Others ask the owner, or send a pull request that the owner reviews.

| Folder | Holds | Owner area |
|---|---|---|
| `crates/base/` | ids, whole-number maths, random numbers, byte encoding, hashing | simulation core |
| `crates/api/` | commands, events, letters between systems, the `System` trait | simulation core |
| `crates/world/` | composes all systems in a fixed order | simulation core |
| `crates/factory/` | machines, belts, pipes, power, carts and routes | simulation core |
| `crates/building/` | placement rules, collision of buildings, walls and doors | building and placement |
| `crates/players/` | movement, inventory, interaction, riding | player and controls |
| `crates/combat/` | duels, stamina, hits | combat |
| `crates/raids/` | teams, sign-up, raid hours, alarms, protection, what can be stolen | raiding and defence |
| `crates/expeditions/` | rounds on an extraction map: entrances, exits, loot, end time | raiding and defence |
| `crates/animals/` | horses, guard animals | animals and horses |
| `crates/terrain/` | height map, ore places, collision of the land, region loading | world and terrain |
| `crates/progress/` | stages, unlocks, deliveries, market |
| `crates/economy/` | prices at the Market Hall that move with what is made and sold; `world` asks it, coins stay in `progress` | content data | content data |
| `crates/content/` | loads and checks `content/` | content data |
| `crates/protocol/` | messages, their encoding and version | networking and server |
| `crates/server/` | the headless program | networking and server |
| `crates/client-core/` | connection, mirror, prediction, C interface | networking and server |
| `crates/client-lib/`, `tools/client-core/` | the one library that engines load: client core and menus in one file; building it for every system | UI |
| `crates/hands/` | what a player points at, snapping, the ghost of a building; client side, without an engine | player and controls |
| `crates/lobby/` | matching teams for raid hours, and groups for extraction rounds | networking and server |
| `crates/drawing/` | from what the simulation says to lists of things to draw, for any engine | rendering and performance |
| `crates/weather/` | day, night and weather from the tick alone, the same for every player | effects and weather |
| `crates/voice/` | players' voices: microphone to pieces for the network, and back to sound over bad lines | networking and server |
| `crates/sound/` | what is heard, and the mix, for any engine; the sounds as text | UI |
| `crates/save/` | save files, action log, upgrades of old saves | saving and loading |
| `crates/trips/`, `crates/ledger/` | carrying items between worlds, exactly once | raiding and defence |
| `content/` | items, recipes, machines, numbers | content data |
| `world/` | map sources and the exported map | world and terrain |
| `client/game/` | input, camera, player | player and controls |
| `client/world/` | drawing land, sky, loading | world and terrain |
| `client/factory/` | drawing machines, belts, items; all performance work | rendering and performance |
| `client/ui/` | screens, planner, help | UI |
| `assets/` | list of assets with source and licence; not the large files | art and sound |
| `tools/bots/`, `tools/content-checker/`, `tools/replay/`, `tools/netsim/`, `tools/bigfactory/`, `tools/check/` | bots, content check, same-result test, bad connections, test factory, the steps of the checks | test bots and tools |
| `tools/ci/` (runs the steps, merges), `tools/unreal/` (the build station), `tools/local-ai/` (the night worker), `.github/`, `Cargo.toml`, `Cargo.lock`, `README.md`, `CLAUDE.md` | checks, merging, shared set-up | builds and merging |
| `tests/replays/`, `tests/saves/` | recorded games, old saves | test bots and tools |
| `docs/` | design, decisions, status page, handovers | builds and merging |

Trade, stages and the market had no area in the rules, so they sit with content data. Combat and raids keep separate crates so the two never wait on each other.

Files that more than one area needs, and their single owner:

- `crates/api/` and `crates/world/`: simulation core
- `crates/protocol/`: networking and server
- `Cargo.toml`, `Cargo.lock`: builds and merging. A new outside library is a request to this owner.
- each area writes decisions in its own file `docs/decisions/<area>.md`, so no two areas edit the same page

## Who may depend on whom

The test-only package `crates/crossing-tests` runs the two worlds and the ledger in one process. It depends on their public interfaces and has no production target.

`base` ◄ `content`, `api` ◄ each system crate ◄ `world` ◄ `save`, `protocol` ◄ `server`, `client-core` ◄ `client-lib` ◄ engine.

`client-core` also uses `hands`, and `factory`, `players`, `building` and `terrain`: it mirrors factories, predicts your own steps and says whether something can be built, all with the server's own code. `server` reads bodies and buildings out of `players` and `building` to tell clients about them, and only its tests use `client-core`: real clients play on a real server. It holds the rounds and, with `ledger`, `trips` and `expeditions`, takes players into them and home. `client-lib` runs that same `server` on a thread of its own when a player starts a world on their own computer; the player then joins it over the network like everybody else. System crates never import each other. They talk through commands, events and letters in `crates/api/`. A check in `tools/ci/` reads the dependency list and fails on a forbidden arrow, so this does not rest on discipline.

## Names

`ff` is a placeholder prefix, because the game's name is not decided. It appears in crate names and program names only, never in saves or messages.
