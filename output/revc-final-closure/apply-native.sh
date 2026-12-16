#!/usr/bin/env bash
set -euo pipefail

session=$1
destination=$2
baseline="${ROUTE_BASELINE:-output/g431-u1-ground-fanout}"
board='output/easyeda-pro/mcu-peripheral-test-board/pcb/MCU Peripheral Board RevA.epcb2'
expected=$(jq -er --arg board "$board" '.sourceHashes[$board]' "$baseline/qualification.json")
actual=$(sha256sum "$board" | cut -d' ' -f1)
[[ "$expected" == "$actual" ]]
mkdir -p "$destination"
python3 scripts/audit-revc-session-geometry.py "$session" --model "$baseline/model.json" \
    --native-rules-state "$baseline/state.json" --out "$destination/pre-geometry.json" > "$destination/pre-geometry.log"
python3 scripts/audit-revc-session-vias.py "$session" --model "$baseline/model.json" \
    --out "$destination/pre-vias.json" > "$destination/pre-vias.log"
python3 output/g431-joint-CFO0ma/session-patch.py "$baseline/state.json" "$session" "$destination/patch"
jq -s '{allowNets: (map((.routes // []) + (.vias // []) + (.deleteLines // []) + (.deleteVias // [])) | add | map(.net) | unique)}' \
    "$destination/patch.add.json" "$destination/patch.delete.json" > "$destination/scope.json"
jq -e '.allowNets|length>0' "$destination/scope.json" >/dev/null
if [[ -f "$baseline/scope.json" ]]; then
    jq -s '{allowNets:(map(.allowNets)|add|unique)}' "$baseline/scope.json" "$destination/scope.json" > "$destination/scope-combined.json"
    mv "$destination/scope-combined.json" "$destination/scope.json"
fi
cp --reflink=auto --update=none "$board" "$destination/original.epcb2.checkpoint"
node scripts/eda-invoke.mjs scripts/eda-delete-patch.js "$destination/patch.delete.json" > "$destination/deleted.json"
node scripts/eda-invoke.mjs scripts/eda-apply-routes.js "$destination/patch.add.json" > "$destination/added.json"
ROUTE_BASELINE="$baseline" bash output/revc-final-closure/audit-native.sh "$destination"
