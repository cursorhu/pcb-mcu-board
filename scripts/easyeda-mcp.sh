#!/usr/bin/env bash
source "$(dirname "$0")/env.sh"
exec node "$EDA_TOOL_ROOT/easyeda-all-in-one-mcp/src/index.js" "$@"

