#!/bin/sh
# One picture of one screen, without a real display.
#   client/ui/tools/shot.sh 1280x720 out.png machine 106 [click=Text ...]
# Needs godot 4.8, xvfb, and the stand-in: cargo build -p ff-screens
mkdir -p "$(dirname "$2")"
size=$1 out=$(realpath -m "$2") screen=$3 about=${4:--}
[ $# -gt 4 ] && shift 4 || shift $#
cd "$(dirname "$0")/../.." || exit 1
[ -d .godot ] || godot --headless --import >/dev/null 2>&1
xvfb-run -a -s "-screen 0 ${size}x24" godot --path . --rendering-driver opengl3 --audio-driver Dummy --resolution "$size" \
	res://ui/tools/shot.tscn -- "$screen" "$about" "$out" "$@" 2>&1 | grep -A1 -E "ERROR|WARNING|SCRIPT" | grep -v -i -E "v-sync|vsync"
[ -f "$out" ]
