#!/bin/bash
S="$1"; kind=$2; w=$3; L=/c/Users/micha/ladybug_tools
export PATH="$L/python:$L/python/Scripts:$L/Radiance/bin:$PATH" RAYPATH="C:/Users/micha/ladybug_tools/Radiance/lib" PYTHONUTF8=1
[ $kind = dl ] && R=annual-daylight-enhanced || R=imageless-annual-glare
for v in ${4:-cells blades drops bare}; do
  P="C:/Users/micha/simulation/office_v2_8e_$v/$kind"; mkdir -p "$P"; t=$SECONDS
  echo "$(date +%H:%M) start $kind $v"; lbt-recipes run $R "$S/hb/${kind}_$v.json" -p "$P" -w $w > "$S/hb/log_${kind}_$v.txt" 2>&1; echo "$(date +%H:%M) end $kind $v code $? after $((SECONDS-t)) s"
done
