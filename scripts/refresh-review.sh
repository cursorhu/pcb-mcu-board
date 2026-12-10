#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
node scripts/eda-invoke.mjs scripts/eda-export-schematic.js > reports/schematic-native-export.json
python3 scripts/extract-schematic-review.py
node scripts/eda-invoke.mjs scripts/eda-check-schematic.js > reports/schematic-erc-raw.json
node scripts/eda-invoke.mjs scripts/eda-pcb-audit.js > reports/pcb-pad-audit.json
node scripts/eda-invoke.mjs scripts/eda-pcb-state.js > reports/pcb-state-routed.json
node scripts/eda-invoke.mjs scripts/eda-assembly-inventory.js > reports/pcb-assembly-inventory.json
node scripts/mcp-call.mjs pcb_export_fab "{\"outDir\":\"$PWD/output/manufacturing-review\",\"prefix\":\"MCU_RevA_REVIEW_ONLY\",\"includeStep\":false}" > reports/manufacturing-export.json
bash scripts/eda-cli.sh format validate --file 'output/easyeda-pro/mcu-peripheral-test-board/pcb/MCU Peripheral Board RevA.epcb2' --max-problems 10 > reports/pcb-source-validation.json
bash scripts/eda-cli.sh format validate --file 'output/easyeda-pro/mcu-peripheral-test-board/pcb/MCU Peripheral Board RevA.epcb2' --lenient --max-problems 10 > reports/pcb-source-compat-validation.json
python3 scripts/record-native-checkpoint.py
bash scripts/check-review.sh "$@"
