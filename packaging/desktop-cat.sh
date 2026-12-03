#!/bin/sh
# Launcher for Gizmo, the desktop cat.
export PYTHONPATH="/usr/share/desktop-cat${PYTHONPATH:+:$PYTHONPATH}"
exec python3 -m desktop_cat "$@"
