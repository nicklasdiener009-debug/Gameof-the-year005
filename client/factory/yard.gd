extends Node3D
## A small forge yard that shows how to use FactoryDrawing and Graphics.
##
## Needs the library (rust/build.sh) and the models (rust/bench/collect.py <models> client/factory/kit).

const KIT: String = "res://factory/kit"

var drawing: Node3D
var graphics: Graphics


func _ready() -> void:
	graphics = Graphics.new()
	add_child(graphics)
	lay_ground()
	# Through ClassDB, so that the project also opens without the library.
	if not ClassDB.class_exists("FactoryDrawing"):
		push_warning("The library is missing. Run client/factory/rust/build.sh")
		return
	drawing = ClassDB.instantiate("FactoryDrawing")
	drawing.set("near", 15.0)
	drawing.set("middle", 50.0)
	drawing.set("far", 150.0)
	add_child(drawing)
	var wrong: String = drawing.call("load_models", KIT)
	if wrong != "":
		push_warning(wrong)
		return
	place()


func place() -> void:
	for i: int in 3:
		var x: float = -9.0 * i
		drawing.call("machine", "hearth", Vector3(x, 0.0, 0.0), 0.0)
		belt([Vector3(x, 1.0, 16.0), Vector3(x, 1.0, 2.5)], "iron_ore", 1.4)
		drawing.call("shaft", Vector3(x + 3.0, 1.5, 0.0), Vector3(x + 6.0, 1.5, 0.0))
	drawing.call("shaft", Vector3(6.0, 1.5, 0.0), Vector3(14.0, 1.5, 0.0))
	belt([Vector3(0.0, 1.0, -2.5), Vector3(0.0, 1.0, -6.0), Vector3(16.0, 1.0, -6.0)], "iron_bar", 1.2)
	belt([Vector3(-9.0, 1.0, -2.5), Vector3(-9.0, 1.0, -5.0), Vector3(-9.0, 4.0, -11.0),
			Vector3(-9.0, 4.0, -14.0), Vector3(16.0, 4.0, -14.0)], "iron_bar", 1.2)
	belt([Vector3(-18.0, 1.0, -2.5), Vector3(-18.0, 1.0, -10.0), Vector3(-40.0, 1.0, -10.0)], "iron_bar", 1.2)
	drawing.call("build")


func belt(points: Array[Vector3], item: String, goods_per_metre: float) -> void:
	drawing.call("belt", PackedVector3Array(points), 0.8, item, goods_per_metre)


func lay_ground() -> void:
	var plane: PlaneMesh = PlaneMesh.new()
	plane.size = Vector2(300.0, 300.0)
	var soil: StandardMaterial3D = StandardMaterial3D.new()
	soil.albedo_color = Color(0.32, 0.28, 0.22)
	plane.material = soil
	var ground: MeshInstance3D = MeshInstance3D.new()
	ground.mesh = plane
	add_child(ground)
