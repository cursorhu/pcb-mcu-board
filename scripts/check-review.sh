#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
python3 scripts/index-evidence.py
python3 scripts/check-electrical-limits.py
python3 scripts/audit-netlist.py
python3 scripts/audit-pcb.py
python3 scripts/audit-board-edge-pads.py
python3 scripts/audit-embedded-footprints.py
python3 scripts/report-footprint-inventory.py
python3 scripts/gerber_u2_guard.py
python3 scripts/audit-manufacturing.py
python3 scripts/audit-release.py "$@"
