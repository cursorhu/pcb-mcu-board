#!/usr/bin/env bash
set -euo pipefail

destination=$1
baseline="${ROUTE_BASELINE:-output/g431-u1-ground-fanout}"
critical_ground_receipt=output/g431-u1-ground-fanout/add-receipt.json
board='output/easyeda-pro/mcu-peripheral-test-board/pcb/MCU Peripheral Board RevA.epcb2'
model="$destination/model.json"
state="$destination/state.json"
route_plan=design/g431-matched-critical-final.json
route_replacements=()
if [[ -n "${ROUTE_CAP_RETURN_RECEIPT:-}" ]]; then
  route_replacements+=(--superseded-route CP2102N-input --supplemental-receipt "$ROUTE_CAP_RETURN_RECEIPT")
fi
if [[ -n "${ROUTE_KELVIN_RECEIPT:-}" ]]; then
  route_replacements+=(--superseded-route buck-vos-kelvin --supplemental-receipt "$ROUTE_KELVIN_RECEIPT")
fi
divider_ground_receipt="${ROUTE_DIVIDER_GROUND_RECEIPT:-reports/g431-r12-r15-bridge-applied.json}"

node scripts/eda-invoke.mjs scripts/eda-reopen-pcb.js > "$destination/reopen.json"
node scripts/eda-invoke.mjs scripts/eda-pcb-state.js > "$state"
node scripts/eda-invoke.mjs scripts/eda-board-model.js > "$model"
node scripts/eda-invoke.mjs scripts/eda-connectivity-diagnostics.js > "$destination/rats.json"
node scripts/eda-invoke.mjs scripts/eda-pour-geometry.js > "$destination/pours.json"
python3 scripts/native-revc-session.py "$state" "$baseline/native.ses" "$destination/native.ses" > "$destination/session.log"
python3 scripts/audit-revc-session-geometry.py "$destination/native.ses" --native-rules-state "$state" --model "$model" --out "$destination/geometry.json" > "$destination/geometry.log"
python3 scripts/audit-revc-session-vias.py "$destination/native.ses" --model "$model" --out "$destination/vias.json" > "$destination/vias.log"
python3 scripts/audit-revc-layout.py "$state" "$destination/layout.json" --model "$model" --preview "$destination/layout.svg" > "$destination/layout.log"
python3 scripts/audit-revc-usb.py --state "$state" --model "$model" --plan "$route_plan" --out "$destination/usb.json" > "$destination/usb.log"
python3 scripts/audit-revc-routing.py --state "$state" --model "$model" --layer-policy mixed --plan "$route_plan" \
  --receipt reports/g431-matched-critical-applied.json --power-spec design/g431-power-pours.json \
  --superseded-route C16-GND --superseded-route USB-DM-B7 \
  --supplemental-receipt reports/g431-c18-c16-escape-applied.json \
  --supplemental-receipt reports/g431-closure-ground-bridges-applied.json \
  --supplemental-receipt reports/g431-j3-escape-applied.json \
  --supplemental-receipt "$divider_ground_receipt" \
  --supplemental-receipt reports/g431-r20-ground-fanout-applied.json \
  "${route_replacements[@]}" \
  --supplemental-receipt "$critical_ground_receipt" --out "$destination/routing.json" > "$destination/routing.log" || true
mapfile -t edited_nets < <(jq -r '.allowNets[]' "$destination/scope.json")
qualifiers=()
for net in "${edited_nets[@]}"; do qualifiers+=(--allow-net "$net"); done
mapfile -t moved_components < <(jq -r '.allowMoves[]?' "$destination/scope.json")
for component in "${moved_components[@]}"; do qualifiers+=(--allow-move "$component"); done
python3 scripts/qualify-g431-native-candidate.py --baseline-state "$baseline/state.json" --baseline-model "$baseline/model.json" \
  --baseline-rats "$baseline/rats.json" --state "$state" --model "$model" --board "$board" --rats "$destination/rats.json" \
  --layout "$destination/layout.json" --session "$destination/native.ses" --geometry "$destination/geometry.json" \
  --vias "$destination/vias.json" --usb "$destination/usb.json" --routing "$destination/routing.json" \
  --out "$destination/qualification.json" "${qualifiers[@]}" > "$destination/qualification.log"
