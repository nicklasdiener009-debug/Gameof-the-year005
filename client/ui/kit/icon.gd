class_name Icon
extends TextureRect
## A picture from the sheet ui/icons/icons.png, by key such as "item.plank" or "ui.power".

static var _at: Dictionary = {}
static var _ink: Dictionary = {}
static var _cell := 96
static var _sheet: Texture2D
static var _cut: Dictionary[String, AtlasTexture] = {}


static func texture_for(key: String) -> Texture2D:
	if _sheet == null:
		var file: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://ui/icons/icons.json"))
		_at = file["at"]
		_cell = int(file["cell"])
		_sheet = load("res://ui/icons/icons.png")
	if not _cut.has(key):
		var found := key
		if not _at.has(found) and key.begins_with("item."):
			found = "category." + Words.category_of(key.trim_prefix("item."))
		if not _at.has(found):
			found = "ui.hammer"
		var a := AtlasTexture.new()
		a.atlas = _sheet
		a.region = Rect2(Vector2(_at[found][0], _at[found][1]) * _cell, Vector2(_cell, _cell))
		a.filter_clip = true
		_cut[key] = a
	return _cut[key]


## A building as an ink drawing, for the planner's sketch.
static func ink_for(machine: String) -> Texture2D:
	var key := "machine." + machine
	if _ink.is_empty():
		_ink = JSON.parse_string(FileAccess.get_file_as_string("res://ui/art/ink.json"))
	if not _ink["at"].has(key):
		return texture_for(key)
	if not _cut.has("ink." + key):
		var a := AtlasTexture.new()
		var cell := Vector2(_ink["cell"], _ink["cell"])
		a.atlas = load("res://ui/art/ink.png")
		a.region = Rect2(Vector2(_ink["at"][key][0], _ink["at"][key][1]) * cell, cell)
		a.filter_clip = true
		_cut["ink." + key] = a
	return _cut["ink." + key]


static func make(key: String, size: float = 32.0) -> Icon:
	var i := Icon.new()
	i.texture = texture_for(key)
	i.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	i.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	i.custom_minimum_size = Vector2(size, size)
	i.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	i.mouse_filter = Control.MOUSE_FILTER_IGNORE
	i.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	return i
