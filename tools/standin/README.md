# Stand-in for the client core

One player on a small made-up land, on the player's own computer, without a server. The engine part (`client/link/`) talks to this until `crates/client-core` can do the same, and then this folder is deleted.

Its rules for walking and building are placeholders, good enough to feel and film the controls. Nothing here is game code: the real rules are in `crates/players`, `crates/building` and `crates/terrain`.
