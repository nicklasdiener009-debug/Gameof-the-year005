class_name UiStandinDoor
extends UiDoor
## Talks to the program ff-screens-standin, which plays the client core with a sample game.
## Build it with: cargo build -p ff-screens

const PROGRAM := "ff-screens-standin"

var _pipe: FileAccess
var _process := -1


## False when the program has not been built.
func start() -> bool:
	var root := ProjectSettings.globalize_path("res://").path_join("..").simplify_path()
	# Another content folder, to try changes before they are merged.
	var content := OS.get_environment("FF_CONTENT")
	if content.is_empty():
		content = root.path_join("content")
	# Another game to play, such as first-hour.
	var game := OS.get_environment("FF_GAME")
	if game.is_empty():
		game = "game"
	for kind: String in ["release", "debug"]:
		var program := root.path_join("target").path_join(kind).path_join(PROGRAM)
		if OS.get_name() == "Windows":
			program += ".exe"
		if FileAccess.file_exists(program):
			var run := OS.execute_with_pipe(program,
					[content, root.path_join("crates/screens/sample/%s.json" % game)])
			if run.is_empty():
				return false
			_pipe = run["stdio"]
			_process = run["pid"]
			return true
	return false


func ask(question: Dictionary) -> Dictionary:
	return _say(question)


func send(wish: Dictionary) -> Dictionary:
	return _say(wish)


func _say(what: Dictionary) -> Dictionary:
	if _pipe == null or not OS.is_process_running(_process):
		return {"error": "the stand-in is not running", "refused": "not_possible_here"}
	_pipe.store_line(JSON.stringify(what))
	_pipe.flush()
	var size := _pipe.get_line().to_int()
	var bytes := PackedByteArray()
	while bytes.size() < size:
		var more := _pipe.get_buffer(size - bytes.size())
		if more.is_empty():
			return {"error": "the stand-in stopped", "refused": "not_possible_here"}
		bytes.append_array(more)
	var answer: Variant = JSON.parse_string(bytes.get_string_from_utf8())
	return answer if answer is Dictionary else {"error": "unreadable answer"}


func _notification(what: int) -> void:
	if what == NOTIFICATION_PREDELETE and _process > 0:
		OS.kill(_process)
