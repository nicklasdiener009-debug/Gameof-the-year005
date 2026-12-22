class_name SwordArms
extends RefCounted
## Lets the arms of character.glb follow a weapon. Looks only: it reads where the blade is and never decides a hit.
##
## Each frame, after the walk or guard loop has been applied:
##     arms.follow(SwordArms.grip_for(yaw, pitch, reach, chest), 0.145)
## Everything is in the skeleton's own space: metres, y up, facing +z, left is +x.
## A grip has its origin in the middle of the right hand's hold and the blade along +y.

const MAX_SLANT := deg_to_rad(40.0)
const ARM := 0.50           ## how far the grip may be from the shoulder

var body: Skeleton3D
var overreach := 0.0      ## metres the right hand fell short of the grip, 0 when it holds it
var _bone := {}
var _hold := {}           ## place of the grip in each hand's own frame


func _init(skeleton: Skeleton3D) -> void:
	body = skeleton
	for i in body.get_bone_count():
		_bone[body.get_bone_name(i)] = i
	body.reset_bone_poses()
	for side in ["r", "l"]:
		var hand := _frame(side)
		var knuckles := (_at("index_01_" + side) + _at("pinky_01_" + side)) * 0.5
		_hold[side] = hand.inverse() * (knuckles - _at("hand_" + side)) + Vector3(0.012, -0.006, 0.030)


## Where the grip is for a blade direction. Angles in radians, yaw to the left and pitch up; reach 0 is pulled back, 1 a full thrust.
static func grip_for(yaw: float, pitch: float, reach: float, chest: Vector3) -> Transform3D:
	var blade := Vector3(sin(yaw) * cos(pitch), sin(pitch), cos(yaw) * cos(pitch))
	var out := lerpf(0.28, 0.54, reach)
	# The hand moves less than the blade points, as with a real arm.
	var hand := chest + Vector3(-0.10 + sin(yaw * 0.75) * out * 0.8, -0.13 + sin(pitch * 0.8) * 0.30, 0.12 + maxf(cos(yaw * 0.8), 0.15) * out * 0.8)
	var shoulder := chest + Vector3(-0.17, 0.0, 0.0)
	hand = shoulder + (hand - shoulder).limit_length(ARM)
	var side := blade.cross(Vector3.UP)
	side = side.normalized() if side.length() > 0.05 else Vector3.LEFT
	return Transform3D(Basis(side, blade, side.cross(blade)), hand)


## left_hand is how far the left hand holds below the right one, in metres; 0 leaves the left arm alone.
func follow(grip: Transform3D, left_hand := 0.0) -> void:
	_reach("r", grip.origin, grip.basis)
	_close("r", [75.0, 85.0, 45.0])
	overreach = maxf(0.0, (_at("hand_r") + _frame("r") * _hold["r"]).distance_to(grip.origin) - 0.005)
	if left_hand > 0.0:
		_reach("l", grip.origin - grip.basis.y * left_hand, grip.basis)
		_close("l", [75.0, 85.0, 45.0])


## One hand closes round something else than a weapon: `place` is the middle of the hold, y the way it points.
func hold(side: String, place: Vector3, way: Basis) -> void:
	_reach(side, place, way)
	_close(side, [75.0, 85.0, 45.0])


func _reach(side: String, place: Vector3, weapon: Basis) -> void:
	var out := 1.0 if side == "l" else -1.0
	for bone in ["clavicle_", "upperarm_", "lowerarm_", "hand_", "thumb_01_", "thumb_02_", "thumb_03_"]:
		_rest(bone + side)
	var shoulder := _at("upperarm_" + side)
	# The shoulder girdle helps with the last bit of reach.
	var to := place - shoulder
	var arm := shoulder.distance_to(_at("lowerarm_" + side)) + _at("lowerarm_" + side).distance_to(_at("hand_" + side))
	var stretch := clampf((to.length() - arm * 0.85) / 0.2, 0.0, 1.0)
	_turn("clavicle_" + side, Quaternion((shoulder - _at("clavicle_" + side)).normalized(), (shoulder - _at("clavicle_" + side) + to.normalized() * 0.09 * stretch).normalized()))
	# Of all ways to turn the hand round the grip, take the one that bends the wrist least.
	var across := weapon.y
	var blade := weapon.y
	var elbow_pole := Vector3(out * 0.75, -1.0, -0.35)
	var fingers := place - shoulder
	var want := Basis.IDENTITY
	for round in 4:
		# The grip may lie slantwise in the palm, so the blade can point along the arm in a thrust.
		var arm_way := fingers.normalized()
		var slant := clampf(PI / 2 - blade.angle_to(arm_way), -MAX_SLANT * 0.5, MAX_SLANT)
		var hinge := arm_way.cross(blade)
		across = blade.rotated(hinge.normalized(), slant) if hinge.length() > 0.05 else blade
		fingers -= across * fingers.dot(across)
		want = _basis_of(side, across, fingers if fingers.length() > 0.01 else weapon.x)
		_two_bones(side, place - want * _hold[side], elbow_pole)
		fingers = _at("hand_" + side) - _at("lowerarm_" + side)
	var turn := (want * _frame(side).inverse()).get_rotation_quaternion()
	if turn.w < 0.0:
		turn = -turn
	# Half of the twist sits in the forearm, so the wrist never looks wrung out.
	var along := (_at("hand_" + side) - _at("lowerarm_" + side)).normalized()
	var twist := Quaternion(along, 2.0 * atan2(Vector3(turn.x, turn.y, turn.z).dot(along), turn.w))
	_turn("lowerarm_" + side, Quaternion.IDENTITY.slerp(twist, 0.5))
	_turn("hand_" + side, (want * _frame(side).inverse()).get_rotation_quaternion())


func _two_bones(side: String, target: Vector3, pole: Vector3) -> void:
	var a := _at("upperarm_" + side)
	var upper := a.distance_to(_at("lowerarm_" + side))
	var lower := _at("lowerarm_" + side).distance_to(_at("hand_" + side))
	var dir := (target - a).normalized()
	var length := clampf(target.distance_to(a), absf(upper - lower) + 0.02, (upper + lower) * 0.995)
	var c := (upper * upper + length * length - lower * lower) / (2.0 * upper * length)
	var side_way := (pole - dir * pole.dot(dir)).normalized()
	_aim("upperarm_" + side, "lowerarm_" + side, dir * c + side_way * sqrt(maxf(0.0, 1.0 - c * c)))
	_aim("lowerarm_" + side, "hand_" + side, a + dir * length - _at("lowerarm_" + side))


func _close(side: String, degrees: Array) -> void:
	for finger in ["index", "middle", "ring", "pinky"]:
		for k in 3:
			_rest("%s_0%d_%s" % [finger, k + 1, side])
	var hand := _frame(side)
	var way := signf(hand.x.cross(hand.y).dot(hand.z))
	for finger in ["index", "middle", "ring", "pinky"]:
		for k in 3:
			_turn("%s_0%d_%s" % [finger, k + 1, side], Quaternion(hand.x, deg_to_rad(degrees[k]) * way))
	_aim("thumb_01_" + side, "thumb_02_" + side, hand * Vector3(0.45, 0.45, 0.75))
	_aim("thumb_02_" + side, "thumb_03_" + side, hand * Vector3(-0.05, 0.85, 0.5))
	_turn("thumb_03_" + side, Quaternion(hand.x, deg_to_rad(45.0) * way))


## A hand's own axes: x across the palm to the index finger, y along the fingers, z out of the palm.
func _frame(side: String) -> Basis:
	var wrist := _at("hand_" + side)
	return _basis_of(side, _at("index_01_" + side) - _at("pinky_01_" + side), _at("middle_01_" + side) - wrist, true)


func _basis_of(side: String, across: Vector3, fingers: Vector3, keep_fingers := false) -> Basis:
	var x: Vector3
	var y: Vector3
	if keep_fingers:
		y = fingers.normalized()
		x = (across - y * across.dot(y)).normalized()
	else:
		x = across.normalized()
		y = (fingers - x * fingers.dot(x)).normalized()
	return Basis(x, y, x.cross(y) * (1.0 if side == "l" else -1.0))


func _at(bone: String) -> Vector3:
	return body.get_bone_global_pose(_bone[bone]).origin


func _turn(bone: String, by: Quaternion) -> void:
	var pose := body.get_bone_global_pose(_bone[bone])
	var parent := body.get_bone_global_pose(body.get_bone_parent(_bone[bone])).basis
	body.set_bone_pose_rotation(_bone[bone], (parent.inverse() * Basis(by) * pose.basis).get_rotation_quaternion())


func _rest(bone: String) -> void:
	body.set_bone_pose_rotation(_bone[bone], body.get_bone_rest(_bone[bone]).basis.get_rotation_quaternion())


func _aim(bone: String, child: String, dir: Vector3) -> void:
	_turn(bone, Quaternion((_at(child) - _at(bone)).normalized(), dir.normalized()))
