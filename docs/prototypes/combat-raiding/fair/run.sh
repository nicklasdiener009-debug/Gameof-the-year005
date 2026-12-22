#!/bin/sh
# ./run.sh [fights] : all numbers, four groups side by side, into results.json
cd "$(dirname "$0")" || exit 1
T=$(mktemp -d); i=0
for g in '^(equal|skill|two)' '^trick' '^delay' '^(colour|worn|weapon)'; do i=$((i+1)); ONLY="$g" OUT="$T/$i.json" node sim.mjs "${1:-2000}" > "$T/$i.txt" & done; wait
cat "$T"/*.txt; node -e 'const f=require("fs");let r={};for(const i of [1,2,3,4])Object.assign(r,JSON.parse(f.readFileSync(process.argv[1]+"/"+i+".json")));if(!process.env.SET)f.writeFileSync("results.json",JSON.stringify(r,null,1))' "$T"
