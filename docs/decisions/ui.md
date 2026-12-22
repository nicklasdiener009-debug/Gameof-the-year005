# UI

Made by the UI area. None of these is a decision of the person.

**2026-12-21, menus are pages of an illuminated book.** Leather cover with brass corners, vellum page, a vine in the margin, a painted first letter, headings in red, gold leaf for the one thing to do, wax for what is wrong. The planner is a master builder's sketch that draws itself in about a second. Numbers and running text stay in one plain, clear font. Colour never carries a meaning alone: a word, number or icon says the same. All of it sits in `client/ui/kit/`, so a screen gets the style by using the kit.

**2026-12-21, screens ask and wish, they don't calculate.** A screen sends a question such as `{"ask": "plan", ...}` or a wish such as `{"do": "set_speed", ...}` through `UiDoor` and lays out the answer. The sums are in the crate `ff-screens`, which knows no engine. Other way: sums in the screens, which would put rules in the client and break when a number in the data changes.

**2026-12-21, a stand-in plays the game until the client core is ready.** `ff-screens-standin` answers from the real product data and a made-up save. Set `UiRoot.door` to another `UiDoor` to replace it; no screen changes. `crates/screens/README.md` lists every question and answer.

**2026-12-21, the planner has its own small solver.** It gives the same result as `tools/content-checker`; the check `screens` compares them for thousands of plans on every change. Other way: a solver library, which brings many dependencies for a problem of a few dozen rows.

**2026-12-21, pictures are drawn by scripts in this repository:** `client/ui/icons/make_icons.py`, `client/ui/art/make_art.cjs` and `make_ink.py`. No outside pictures. Fonts and their licences: `client/ui/fonts/README.md`.

**2026-12-22, the menus draw themselves, and the engine paints triangles.** For the move to Unreal the screens are in the crate `ff-menus`, on the open library egui. It gives triangles and textures; Unreal's part is one small module without any layout. Menus are tested by clicking in ordinary Rust tests, pictures need no engine, and another engine would need only that small part again. Other way: Unreal's own menu files, which are binary, can't be merged and open only in the editor.

**2026-12-22, the menus follow the smooth, dark style.** Dark oak, slate and brass in place of the vellum book. One pointed arch for each window, gold for what can be pressed, and what is chosen glows like hot metal.

**2026-12-22, a clockmaker's instrument, on two screens first.** The build menu and the planner are drawn as lines and flat plates (`crates/menus/src/fine.rs`) instead of painted textures: lines of one screen pixel in old brass, pointed arches only in the corners of the window, a dial where something fills or runs, amber for what is chosen, red only with a word beside it. The other screens follow once these two are judged.

**2026-12-22, a lesson says the very next step.** `ff-screens` works it out from the open condition of a task, what the player carries and the state of the machines (`crates/screens/src/hint.rs`), so nobody writes steps by hand and new lessons get theirs by themselves. The words are in `crates/menus/text/hud.json`. Which tasks are done has to come from the server; until then only what lies in bags and chests and what stands nearby is ticked in the running game.

**2026-12-22, the main menus are all in that look.** Build menu, planner, bag, chest, machine and settings, after worked-out drawings with measures. Goods and buildings are pictures of the finished models (`crates/menus/art/models/`, by content id); a brass line drawing means that a building has no finished model yet, and an old painted icon that a good has none. The same few signs are drawn as lines everywhere: amber tick, wax seal, clock, cog for force, padlock. Stage, health, notebook, raid and the display during play still have the painted look.

**2026-12-22, who keeps which setting.** Loudness and the size of text belong to the menus' own module in Unreal, the way of looking around to the player's, and the keys to `FFKeys`. Unreal tells the library every key and mouse button that goes down, by the engine's own name for it, together with the keys of all actions and those that always do the same, such as the numbers. The library decides which action gets which, so that this is tested without the engine (`crates/menus/tests/clicks.rs`); Unreal only keeps the result. Two actions never share a key: they swap. Escape can't be given away, or nobody could get back to the settings. Text goes from 80 to 115 percent; beyond that the machine screen no longer fits in a window of 1280 by 720. Other way: letting the menus scroll sideways, which hides what matters.

**2026-12-22, before the game.** The main menu is a dial whose hand points to what the player looks at, with the world still in sight behind it. Friends come in with one line that can be pasted from any chat, `host:port#fingerprint/CODE`; without the code the player begins a team of their own. The menus know the worlds from a book on the player's computer (`crates/screens/src/start.rs`). Each world gets a secret of its own there, because the owner of one world could otherwise play as this player in another. A world of one's own can't be deleted in the menu, only invitations can be forgotten. Other way: a list of public worlds, which needs a service that somebody runs and pays for.

**2026-12-22, a lost connection.** A break of less than 0.8 s says nothing. A longer one shows a small plate at the top, with the seconds to the next try; open screens stay open. Only an end takes the screen, says why, and leads to the main menu.
