class_name Tip
## What a pointer over something shows: a title line and a wrapped text.


static func make(words: String) -> Control:
	var title := words.get_slice("\n", 0)
	var box := Kit.column([Kit.label(title, Look.BODY, Look.GOLD, "bold")], 2)
	if "\n" in words:
		var more := Kit.text(words.substr(title.length() + 1), Look.SMALL, Look.CREAM)
		more.custom_minimum_size.x = 300
		box.add_child(more)
	return box
