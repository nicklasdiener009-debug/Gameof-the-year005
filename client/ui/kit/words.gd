class_name Words
## All text on the screens. Our own lines are in ui/text/<language>/, one file per screen; names and
## descriptions of products and machines come from the core. No line is written in code.

static var _ours: Dictionary = {}
static var _content: Dictionary = {}
static var _items: Dictionary = {}
static var _makes: Dictionary = {}
static var stages: Array = []


static func start(door: UiDoor, language: String = "en") -> void:
	var folder := "res://ui/text/%s" % language
	for file in DirAccess.get_files_at(folder):
		if file.ends_with(".json"):
			var lines: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(folder.path_join(file)))
			_ours.merge(lines)
	var catalogue := door.ask({"ask": "catalogue"})
	_content = catalogue.get("texts", {})
	_items = catalogue.get("items", {})
	_makes = catalogue.get("makes", {})
	stages = catalogue.get("stages", [])


## A line of our own. Gaps in it are filled by name: say("planner.short", {"n": 3}).
static func say(key: String, gaps: Dictionary = {}) -> String:
	if not _ours.has(key):
		push_warning("no text for %s" % key)
		return key
	return str(_ours[key]).format(gaps)


## Whether a line exists, for texts whose key comes from the core.
static func knows(key: String) -> bool:
	return _ours.has(key)


## The name of a thing: "item", "machine", "recipe", "transport", "structure", "resource", "stage" or "unlock".
static func name_of(kind: String, id: String) -> String:
	return _content.get("%s.%s.name" % [kind, id], id.replace("_", " ").capitalize())


## Any other text of the content, such as text_of("machine", "kiln", "description"). Empty when there is none.
static func text_of(kind: String, id: String, what: String) -> String:
	return _content.get("%s.%s.%s" % [kind, id, what], "")


## The first product of a recipe, for its picture.
static func product_of(recipe: String) -> String:
	return _makes.get(recipe, recipe)


static func is_solid(item: String) -> bool:
	return _items.get(item, {}).get("form", "solid") == "solid"


static func category_of(item: String) -> String:
	return _items.get(item, {}).get("category", "part")


## 1240 -> "1,240". Up to `places` decimals, and only when they say something.
static func number(n: float, places: int = 1) -> String:
	var step := pow(10.0, -places)
	var shown := snappedf(n, step)
	if shown == 0.0 and n > 0.0:
		return say("number.less_than", {"n": String.num(step, places)})
	var text := String.num(absf(shown), places)
	if "." in text:
		text = text.rstrip("0").rstrip(".")
	var whole := text.get_slice(".", 0)
	var grouped := ""
	for i in whole.length():
		if i > 0 and (whole.length() - i) % 3 == 0:
			grouped += say("number.thousands")
		grouped += whole[i]
	var rest := text.get_slice(".", 1) if "." in text else ""
	return ("-" if shown < 0.0 else "") + grouped + (say("number.point") + rest if rest else "")


## "45 / min", or "300 l / min" for liquids.
static func per_min(item: String, n: float) -> String:
	return say("number.per_min" if is_solid(item) else "number.litres_per_min", {"n": number(n)})


static func amount(item: String, n: float) -> String:
	return number(n) if is_solid(item) else say("number.litres", {"n": number(n)})


static func force(kw: float) -> String:
	return say("number.force", {"n": number(kw, 0 if kw >= 10.0 else 1)})
