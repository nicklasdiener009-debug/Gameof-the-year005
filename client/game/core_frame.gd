class_name CoreFrame
## What there is to draw. Read only, and valid until the next frame.
## All places in metres and all angles in Godot's direction: already through `Space`.

## Simulation step (60 a second) and how far we are on the way to the next, 0 to 1.
var step := 0
var part := 0.0

## My own body.
var me := 0
var eye := Vector3(0, 1.7, 0)
var velocity := Vector3.ZERO
var on_ground := true

## Everyone in sight, me included: {id, pos: Vector3, turn: float, action: String}
var bodies: Array[Dictionary] = []

## Built since the last frame. The first frame after joining holds everything nearby.
## Block: {entity, kind: "machine"/"junction"/"structure", id: String, pos: Vector3,
##         turn: float, size: Vector3}
## Line:  {entity, kind: "line", id: String, points: PackedVector3Array}
var built: Array[Dictionary] = []
## Entities removed since the last frame.
var gone := PackedInt64Array()

## What happened since the last frame: {what: String, ...}
var events: Array[Dictionary] = []

## My bag: {item: String, amount: int} or {} for each slot.
var bag: Array[Dictionary] = []
