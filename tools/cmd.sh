#!/bin/sh
# send a command to the running Gizmo from the source tree: tools/cmd.sh feed
cd "$(dirname "$0")/.." && exec python3 -m desktop_cat "$@"
