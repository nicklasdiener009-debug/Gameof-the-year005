class_name Settling
## How a piece comes to rest: it hangs just above its place, falls and stands dead still.
## Heavy and exact, never bouncing. Looks only; the piece is already there for the rules.
##
## Whoever draws the pieces asks `above`, whoever makes sound and dust asks `lands_after`.

const HEIGHT := 0.12
const FALL := 0.09
## In a row, each next piece lands this much later. A very long row takes no longer than `LONGEST`.
const NEXT := 0.035
const LONGEST := 0.7
const LIFT := 0.12


## Seconds until each piece that was placed in this frame lands, by entity.
static func lands_after(frame: CoreFrame) -> Dictionary[int, float]:
	var out: Dictionary[int, float] = {}
	var placed: Array[int] = []
	for event in frame.events:
		if event.what == "placed":
			placed.append(event.entity)
	var next := minf(NEXT, LONGEST / maxi(placed.size(), 1))
	for i in placed.size():
		out[placed[i]] = FALL + i * next
	return out


## Metres above its place, `left` seconds before it lands.
static func above(left: float) -> float:
	var fallen := 1.0 - clampf(left / FALL, 0.0, 1.0)
	return HEIGHT * (1.0 - fallen * fallen)
