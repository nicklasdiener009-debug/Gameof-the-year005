extends Node3D
## My own arms with a smith's hammer, seen from my eyes. Looks only.
##
## Poses are given as the eyes see them: x right, y up, z back, metres. Between two poses
## the hand moves like something with weight: it starts slowly and stops without swinging.

## Where the eyes are in the body that the arms were cut from.
const EYES := Vector3(0.0, 1.66, 0.09)
## The arms are drawn as if this were the width of the view, so that running doesn't stretch them.
const VIEW := 55.0

## Middle of the hold, the way the handle points, and the way the face of the hammer looks.
const AWAY := [Vector3(0.30, -0.72, -0.12), Vector3(0.1, 0.5, -0.85), Vector3(0, -0.6, -0.6)]
const READY := [Vector3(0.29, -0.33, -0.46), Vector3(-0.30, 0.90, -0.32), Vector3(-0.15, -0.1, -1.0)]
const APART := [Vector3(0.24, -0.31, -0.48), Vector3(-0.55, 0.72, -0.42), Vector3(-0.5, -0.3, -0.8)]
const HIT := [Vector3(0.16, -0.27, -0.56), Vector3(-0.25, -0.05, -0.97), Vector3(0, -1.0, 0.05)]
const LEFT := Vector3(-0.32, -0.85, -0.05)

## The blow lands together with the piece, stays a moment and comes back.
const DOWN := Settling.FALL
const REST := 0.06
const BACK := 0.30
## Blows a second while taking something apart.
const BEAT := 4.5

var _arms: SwordArms
var _hammer: Node3D
var _hand := Transform3D()
var _speed := Vector3.ZERO
var _spin := Vector3.ZERO
var _blow := 10.0
var _beat := 0.0
var _looked := Vector2.ZERO
var _drag := Vector2.ZERO


func _ready() -> void:
	var model: Node3D = preload("res://game/arms/arms.glb").instantiate()
	add_child(model)
	model.transform = Transform3D(Basis(Vector3.UP, PI), Vector3.ZERO)
	model.position = -(model.basis * EYES)
	_hammer = model.find_child("Hammer") as Node3D
	var body := model.find_children("*", "Skeleton3D", true, false)[0] as Skeleton3D
	_arms = SwordArms.new(body)
	for mesh: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
		mesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		mesh.extra_cull_margin = 4.0
		for i in mesh.mesh.get_surface_count():
			var look := mesh.mesh.surface_get_material(i) as BaseMaterial3D
			# Nearer than any wall, so that the hammer never sticks into one.
			look.use_z_clip_scale = true
			look.z_clip_scale = 0.2
			look.use_fov_override = true
			look.fov_override = VIEW
	_hand = _pose(AWAY)
	hide()


## The hammer comes down once.
func strike() -> void:
	_blow = 0.0


func follow(kind: String, working: bool, sway: Vector2, delta: float) -> void:
	if delta <= 0.0:
		return
	var goal := _pose(AWAY if kind == "" else APART if kind == "remove" else READY)
	_move_to(goal, delta)
	visible = kind != "" or _hand.origin.y > (AWAY[0] as Vector3).y + 0.04 or _blow < 1.0
	if not visible:
		return

	if working:
		_beat += delta * BEAT
		if _beat >= 1.0:
			_beat -= 1.0
			strike()
	else:
		_beat = 0.6
	_blow += delta
	var hand := _hand.interpolate_with(_pose(HIT), _down(_blow))

	# The hands stay behind a little when I look around, and move against the step.
	var eyes := get_parent() as Node3D
	var looking := Vector2(eyes.global_rotation.y, eyes.global_rotation.x)
	var turned := Vector2(wrapf(looking.x - _looked.x, -PI, PI), looking.y - _looked.y) / delta
	_looked = looking
	_drag = _drag.lerp(turned.limit_length(5.0) * 0.008, 1.0 - exp(-14.0 * delta))
	hand.origin += Vector3(_drag.x - sway.x * 0.5, -_drag.y - sway.y * 0.7, 0)
	hand.basis = Basis(Vector3.UP, _drag.x * 1.5) * hand.basis

	var into := (get_child(0) as Node3D).transform.affine_inverse()
	var grip := into * hand
	_arms.hold("r", grip.origin, grip.basis)
	_arms.hold("l", into * LEFT, into.basis)
	_hammer.transform = grip


## 0 before the blow, 1 while the hammer rests on the piece.
static func _down(time: float) -> float:
	if time < DOWN:
		return pow(time / DOWN, 2.2)
	if time < DOWN + REST:
		return 1.0
	return 1.0 - smoothstep(0.0, 1.0, (time - DOWN - REST) / BACK)


static func _pose(from: Array) -> Transform3D:
	var up := (from[1] as Vector3).normalized()
	var face := from[2] as Vector3
	face = (face - up * face.dot(up)).normalized()
	return Transform3D(Basis(up.cross(face), up, face), from[0])


func _move_to(goal: Transform3D, delta: float) -> void:
	const FOLLOW := 13.0
	var fade := exp(-FOLLOW * delta)
	var off := _hand.origin - goal.origin
	var pull := _speed + FOLLOW * off
	_hand.origin = goal.origin + (off + pull * delta) * fade
	_speed = (_speed - FOLLOW * pull * delta) * fade
	var apart := (_hand.basis * goal.basis.inverse()).get_rotation_quaternion()
	var angle := Vector3.ZERO
	if absf(apart.w) < 0.99999:
		angle = apart.get_axis() * wrapf(apart.get_angle(), -PI, PI)
	var wind := _spin + FOLLOW * angle
	var left := (angle + wind * delta) * fade
	_spin = (_spin - FOLLOW * wind * delta) * fade
	if left.length() > 0.00001:
		_hand.basis = Basis(left.normalized(), left.length()) * goal.basis
	else:
		_hand.basis = goal.basis
