# Server, protocol, net, save, client core: handover (2026-12-23)

**Merged:** steady server tests on `ff_net::clockwork` (195), what others do (216), old-save tests (`tests/saves/README.md`, 216). Parcel messages follow.

**Codex builds the whole expedition world** (trips, ledger link, lobby, crossing, rejoin). Its api and world changes are reviewed by the structure owner; server, protocol, save and client-core changes by this area.

**Open, in this order:**
1. Server tick at full scale is within budget (2026-12-23, `docs/decisions/factory.md`).
2. `say` that never blocks, and a real error type for `Server::open` that says where a replay differs. A slow disk no longer stalls the step (`crates/save/src/writer.rs`, `Held` in `server.rs`), except when a trip opens or ends.
3. Gear and guild commands and saves (`docs/decisions/depth.md`, task 5).
4. Whole-factory summaries of far sites for the menus overview; tell that area the message format.
5. Raid sign-up news and fights: review what the raid and sword areas send.
6. Limits for traffic, save size and update time; cheating and flooding.
7. A shared event timetable (caravans, bells, flocks, the clock hand).

**Never tried on real things:** the way in through a real router, two houses, IPv6 (invitations are IPv4), the firewall question of Windows and macOS. The tests use made-up routers.

**Traps:** a new save section needs its own version in `LAYOUTS` and a name in the old-save tests. A new server message needs a line in `crates/sound/data/events.json`. Server tests that measure time or way use `Stage::clocked`. Walking and characters asked for `Doing` values 7 (repairing) and 8 (climbing).
