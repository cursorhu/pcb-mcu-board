#!/usr/bin/env bash
set -euo pipefail

if [ "$#" -ne 7 ] && [ "$#" -ne 10 ]; then
  echo "Usage: bash $0 CONTROLS BALANCED PROBES ALIGNMENT_BASE PLAN_DIR EVIDENCE_DIR OUTPUT_DIR [SUBSTITUTION_SPEC FROZEN_EVIDENCE FROZEN_OUTPUT]" >&2
  exit 2
fi
controls=$1 balanced=$2 probes=$3 baseline=$4 plan=$5 evidence=$6 output=$7
substitution_args=()
if [ "$#" -eq 10 ]; then
  substitution_args=(--substitution "$8")
fi
: "${EDA_SESSION_ID:?Select the project session using scripts/eda-cli.sh session list}"
mkdir -p "$evidence" "$output"
printf '{"refresh":true}\n' > "$evidence/refresh.json"
cp "$baseline/buck-local-plan.json" "$evidence/"

timeout 60 node scripts/eda-invoke.mjs scripts/eda-reopen-pcb.js > "$evidence/reopen.json"
jq -e '.ok and .value.persist.ok' "$evidence/reopen.json" >/dev/null
for pair in 'pcb-state state' 'board-model model' 'connectivity-diagnostics connectivity' 'pour-geometry pours' 'layout-inventory layout' 'check-schematic erc' 'export-schematic schematic'; do
  read -r script name <<< "$pair"
  timeout 60 node scripts/eda-invoke.mjs "scripts/eda-$script.js" "$evidence/refresh.json" > "$evidence/final-native-$name.json"
  jq -e .ok "$evidence/final-native-$name.json" >/dev/null
done
jq -r '.value.netlist' "$evidence/final-native-schematic.json" > "$evidence/final-native-netlist.json"
jq -r '.value.render.base64' "$evidence/final-native-schematic.json" | base64 -d > "$output/MCU_RevC_Schematics.zip"
python3 scripts/native-revc-session.py "$evidence/final-native-state.json" "$plan/alignment.ses" "$evidence/final-native.ses" > "$evidence/session.json"
python3 scripts/audit-revc-session-geometry.py "$evidence/final-native.ses" --model "$evidence/final-native-model.json" \
  --native-rules-state "$evidence/final-native-state.json" --out "$evidence/final-native-geometry.json" > "$evidence/geometry.log"
python3 scripts/audit-revc-session-vias.py "$evidence/final-native.ses" --model "$evidence/final-native-model.json" \
  --out "$evidence/final-native-vias.json" > "$evidence/vias.log"
python3 scripts/audit-revc-gpio-paths.py --model "$evidence/final-native-model.json" --state "$evidence/final-native-state.json" --out "$evidence/final-native-paths.json"
python3 scripts/audit-revc-usb-return.py "$evidence/final-native-state.json" "$evidence/final-native-pours.json" "$evidence/final-native-return.json" > "$evidence/return.log"
python3 scripts/audit-revc-buck-local.py "$evidence" > "$evidence/buck.log"
python3 scripts/verify-revc-headers.py "$controls" "$evidence" design/revc-header-expansion.json \
  "$output/MCU_RevC_Header_Routing.json" "$output/MCU_RevC_J11_J12_Pinout.csv" --balanced --front-service --module-alignment "${substitution_args[@]}"
python3 scripts/verify-revc-probes.py "$balanced" "$probes" "$evidence" "$output" \
  --balanced-state "$plan/alignment-state.json" --front-service --module-alignment-model "$plan/alignment-model.json" "${substitution_args[@]}"
python3 scripts/verify-revc-module-alignment.py "$baseline" "$evidence" design/revc-module-alignment.json \
  "$output/MCU_RevC_Header_Routing.json" "$output/MCU_RevC_Module_Alignment.json" "${substitution_args[@]}"
EDA_FAB_OUTPUT="$output" EDA_EXPORT_IBOM=0 node scripts/export-manufacturing.mjs > "$evidence/export.json"
python3 scripts/audit-manufacturing.py --directory "$output" --state "$evidence/final-native-state.json" --model "$evidence/final-native-model.json" \
  --netlist "$evidence/final-native-netlist.json" --report "$output/MCU_RevC_REVIEW_ONLY_Audit.json" > "$evidence/manufacturing.log"
python3 scripts/render-revc-silkscreen.py "$output/MCU_RevC_REVIEW_ONLY_CAM.zip" "$evidence/final-native-model.json" "$output/MCU_RevC_Silkscreen.svg"
if [ "$#" -eq 10 ]; then
  python3 scripts/verify-revc-substitution.py "$8" "$9" "${10}" "$evidence" "$output"
fi
python3 scripts/verify-revc-handoff.py "$controls/final-native-netlist.json" "$evidence/final-native-netlist.json" "$evidence/final-native-erc.json" \
  "$evidence/final-native-state.json" "$evidence/final-native-connectivity.json" "$evidence/final-native-model.json" "$output" \
  --headers design/revc-header-expansion.json --bus-debug design/revc-bus-debug.json --module-alignment "${substitution_args[@]}"
unzip -tq "$output/MCU_RevC_58x46_Review.zip"
