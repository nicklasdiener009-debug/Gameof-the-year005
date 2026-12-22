class_name CoreFrame
## What there is to draw. Read only, and valid until the next frame.
## All places in metres and all angles in Godot's direction.

## Simulation step (60 a second) and how far we are on the way to the next, 0 to 1.
var step := 0
var part := 0.0

## My own body: the middle between the feet, and how it moves.
var feet := Vector3.ZERO
var velocity := Vector3.ZERO
var on_ground := true

## Everyone else in sight: {id, pos: Vector3, turn: float, action: String}
var bodies: Array[Dictionary] = []

## Built since the last frame. The first frame after joining holds everything nearby.
## Block: {entity, kind: "machine"/"junction"/"structure", id: String, pos: Vector3 (middle
##         of the floor), turn: float (around y), size: Vector3 (before turning), ports}
## Line:  {entity, kind: "line", id: String, carries: "belt"/"lift"/"pipe"/"shaft",
##         points: PackedVector3Array (from the exit to the entrance), from, to (entities)}
## Port:  {kind: "belt"/"pipe"/"shaft", flow: "in"/"out", pos, out} before turning
var built: Array[Dictionary] = []
## Entities removed since the last frame.
var gone := PackedInt64Array()

## What happened since the last frame: {what: "placed"/"removed", entity} or
## {what: "refused", why: String}
var events: Array[Dictionary] = []
