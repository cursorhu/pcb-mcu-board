#!/usr/bin/env bash
source "$(dirname "$0")/env.sh"
if command -v lceda-pro >/dev/null 2>&1; then
  exec lceda-pro "$@" --no-sandbox
fi
exec "$EDA_TOOL_ROOT/lceda-pro/lceda-pro" "$@" --no-sandbox

