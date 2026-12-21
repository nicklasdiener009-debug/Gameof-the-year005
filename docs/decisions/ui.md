# UI

Made by the UI area. None of these is a decision of the person.

**2026-12-21, menus are pages of an illuminated book.** Leather cover with brass corners, vellum page, a vine in the margin, a painted first letter, headings in red, gold leaf for the one thing to do, wax for what is wrong. The planner is a master builder's sketch that draws itself in about a second. Numbers and running text stay in one plain, clear font. Colour never carries a meaning alone: a word, number or icon says the same. All of it sits in `client/ui/kit/`, so a screen gets the style by using the kit.

**2026-12-21, screens ask and wish, they don't calculate.** A screen sends a question such as `{"ask": "plan", ...}` or a wish such as `{"do": "set_speed", ...}` through `UiDoor` and lays out the answer. The sums are in the crate `ff-screens`, which knows no engine. Other way: sums in the screens, which would put rules in the client and break when a number in the data changes.

**2026-12-21, a stand-in plays the game until the client core is ready.** `ff-screens-standin` answers from the real product data and a made-up save. Set `UiRoot.door` to another `UiDoor` to replace it; no screen changes. `crates/screens/README.md` lists every question and answer. Since the player's world runs, `UiCoreDoor` asks the core itself; the program stays for pictures and tests of single screens.

**2026-12-21, the planner has its own small solver.** It gives the same result as `tools/content-checker`; the check `screens` compares them for thousands of plans on every change. Other way: a solver library, which brings many dependencies for a problem of a few dozen rows.

**2026-12-21, pictures are drawn by scripts in this repository:** `client/ui/icons/make_icons.py`, `client/ui/art/make_art.cjs` and `make_ink.py`. No outside pictures. Fonts and their licences: `client/ui/fonts/README.md`.

**2026-12-21, one line of help and the number keys belong to the UI.** The hands say what is going on by the key of a text (`hinted`), and the display words it with the keys the player really has. Other way: ready sentences from the hands, which can't be translated and named keys that had moved.

**2026-12-21, Esc opens the settings.** View, mouse and camera movement change while the slider moves. The page lists every key from `project.godot`, so the list can't go out of date.
