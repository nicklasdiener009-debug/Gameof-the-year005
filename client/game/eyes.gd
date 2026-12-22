class_name Eyes
extends RefCounted
## Turns the bare place of the feet into the way a head moves: over steps and slopes in one
## flowing line, down a little when landing, with a small sway of walking.
##
## Knows nothing of keys or rules. The same at any number of frames a second.

## How tightly the head follows the feet, per second. Higher is stiffer.
const FOLLOW := 12.0
## The head never hangs further behind than this.
const SLACK := 0.8
## Metres walked in one full sway, left foot and right foot.
const STRIDE := 3.1

## 0 leaves only what is needed against jolts: no sway, no tilt, no dip, no wider view.
var motion := 1.0

## Offset of the eyes from standing still at the feet, and the tilt of the head.
var height := 0.0
var sway := Vector2.ZERO
var tilt := 0.0
## 0 when walking or slower, 1 in a full run. For the width of the view.
var haste := 0.0
## A heavy thing landed close by: radians the view dips, for a tenth of a second.
var jolt := 0.0

var _started := false
var _feet := 0.0
var _speed := 0.0
# How fast the ground under the feet goes up, evened out over the steps of stairs.
var _climb := 0.0
var _was_on_ground := true
var _fall := 0.0
var _stride := 0.0
var _pace := 0.0
var _push := 0.0


## `strength` from 0 to 1.
func knock(strength: float) -> void:
	_push = maxf(_push, strength * motion)


## `aside` is the speed to the right as seen by the player.
func follow(feet: Vector3, velocity: Vector3, on_ground: bool, aside: float, delta: float) -> void:
	if not _started:
		_started = true
		height = feet.y
		_feet = feet.y
	if delta <= 0.0:
		return

	var rise := (feet.y - _feet) / delta
	_feet = feet.y
	var soon := 1.0 - exp(-9.0 * delta)
	if not on_ground:
		if not _was_on_ground:
			# Falling faster and faster is no jolt: the head falls along.
			_climb += velocity.y - _fall
		elif velocity.y > 3.0:
			# The legs push off: the head goes along at once, not a moment later.
			_climb = velocity.y
			_speed = lerpf(_speed, velocity.y, 0.6)
		_climb = lerpf(_climb, velocity.y, soon)
	elif not _was_on_ground:
		# The fall ends here for the feet; the head still has its speed and dips.
		_climb = 0.0
		_speed *= 0.45 * motion
	else:
		_climb = lerpf(_climb, rise, soon)
	_was_on_ground = on_ground
	_fall = velocity.y

	# A spring without bounce, solved exactly, so that it does not depend on the frames.
	var off := height + _climb * delta - feet.y
	var apart := _speed - _climb
	var fade := exp(-FOLLOW * delta)
	var pull := apart + FOLLOW * off
	height = feet.y + clampf((off + pull * delta) * fade, -SLACK, SLACK)
	_speed = _climb + (apart - FOLLOW * pull * delta) * fade

	var pace := Vector2(velocity.x, velocity.z).length()
	var soft := 1.0 - exp(-8.0 * delta)
	_pace = lerpf(_pace, pace if on_ground else 0.0, soft)
	_stride = fmod(_stride + pace * delta / STRIDE * TAU, TAU)
	var size := minf(_pace / 5.0, 1.35) * motion
	sway = Vector2(sin(_stride) * 0.014, sin(_stride * 2.0) * 0.02) * size
	tilt = lerpf(tilt, -aside / 5.0 * deg_to_rad(0.7) * motion, soft)
	haste = lerpf(haste, clampf((pace - 5.5) / 2.5, 0.0, 1.0) * motion, 1.0 - exp(-6.0 * delta))

	# Down at once and back without swinging over.
	jolt = lerpf(jolt, _push * deg_to_rad(0.55), 1.0 - exp(-60.0 * delta))
	_push *= exp(-28.0 * delta)
