#!/bin/sh
# Double-clickable launcher for macOS (runs start.sh in a Terminal window).
cd "$(dirname "$0")" || exit 1
exec sh ./start.sh
