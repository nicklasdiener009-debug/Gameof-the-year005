class_name Space
## The one place where simulation units become Godot units and back.
##
## Simulation: whole millimetres, x east, y up, z NORTH, angles in 1/65536 of a turn,
## 0 looks north and a quarter turn looks east.
## Godot: metres, x east, y up, z SOUTH, and a turn goes the other way round.

const TURN := 65536


static func from_mm(p: Vector3i) -> Vector3:
	return Vector3(p.x, p.y, -p.z) * 0.001


static func to_mm(p: Vector3) -> Vector3i:
	return Vector3i(roundi(p.x * 1000.0), roundi(p.y * 1000.0), roundi(-p.z * 1000.0))


## Rotation around y for something that looks along `turn`. Models look north (-z).
static func from_turn(turn: int) -> float:
	return -TAU * turn / TURN


static func to_turn(rotation_y: float) -> int:
	return posmod(roundi(-rotation_y / TAU * TURN), TURN)


static func from_quarter(turn: int) -> float:
	return -TAU * turn / 4.0
