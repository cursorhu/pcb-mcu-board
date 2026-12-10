#!/usr/bin/env bash
source "$(dirname "$0")/env.sh"
exec "$EDA_TOOL_ROOT/router-env/bin/python" -m free_router "$@"

