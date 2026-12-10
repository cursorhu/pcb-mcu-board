#!/usr/bin/env bash
source "$(dirname "$0")/env.sh"
exec "$EDA_TOOL_ROOT/lceda-pro/lceda-pro" "$@" --no-sandbox

