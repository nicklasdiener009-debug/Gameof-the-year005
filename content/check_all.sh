#!/bin/sh
# Builds the content and runs every check at the same time (about 20 seconds). Usage: sh content/check_all.sh <python with numpy and scipy>
cd "$(dirname "$0")"; S=../tools/content-format; T=$(mktemp -d)
python3 source/build.py || exit 1
run() { n=$1; shift; { "$@" > "$T/$n" 2>&1; echo "exit $?" >> "$T/$n"; } & }
run format python3 $S/check_content.py data
run design python3 verify.py
run finds python3 finds.py
run setups "$1" setups.py
python3 extras.py > "$T/extras" 2>&1; echo "exit $?" >> "$T/extras"; run guide python3 guide.py; run trips python3 trips.py
run hours env PYTHONPATH=../tools/content-checker "$1" -m content_checker data --team 4 --format-checker $S/check_content.py
mkdir -p "$T/off"; run trade_off sh -c "CONTENT_OUT=$T/off/data CONTENT_TRADE=off python3 source/build.py && python3 $S/check_content.py $T/off/data && python3 verify.py $T/off/data"
wait; for f in format design finds setups extras trips guide trade_off hours; do echo "== $f"; cut -c1-220 "$T/$f" | head -${LINES_MAX:-14}; tail -1 "$T/$f"; done; rm -r "$T"
