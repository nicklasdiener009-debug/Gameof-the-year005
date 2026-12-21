# Factory fighter (working title)

A medieval multiplayer factory game for PC: mine, process and automate in long production chains, and protect what you built.

- What we are building: [docs/design.md](docs/design.md)
- Where things stand: [docs/status.md](docs/status.md)
- How it is put together, and who owns what: [docs/plan/STRUCTURE.md](docs/plan/STRUCTURE.md)
- The tasks: [docs/plan/FOUNDATION.md](docs/plan/FOUNDATION.md)

## Start

    python3 tools/ci/check.py --setup    once: Python libraries for the content check
    python3 tools/ci/check.py            all fast checks, the same everywhere

Needs Rust through rustup (`rust-toolchain.toml` picks the version) and Python 3.11 or newer.
