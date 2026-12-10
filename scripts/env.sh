#!/usr/bin/env bash
set -euo pipefail
PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
EDA_TOOL_ROOT="${EDA_TOOL_ROOT:-/home/iauser/Documents/kane/pcb-fpga-motherboard/.tools}"
export PROJECT_ROOT EDA_TOOL_ROOT
export PATH="$EDA_TOOL_ROOT/runtime/node_modules/.bin:$EDA_TOOL_ROOT/router-env/bin:$PATH"
export FREE_ROUTER_HOME="$EDA_TOOL_ROOT/free-router"
export PYTHONPATH="$FREE_ROUTER_HOME${PYTHONPATH:+:$PYTHONPATH}"
export EASYEDA_CDP_HOST=127.0.0.1
export EASYEDA_CDP_PORT=9223
export EASYEDA_PAGE_MATCH=pcb-mcu-board
export DISPLAY="${EDA_DISPLAY:-:1}"

