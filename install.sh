#!/bin/sh
# Install Gizmo for the current user only (no sudo):   ./install.sh
# Remove again:                                        ./install.sh --uninstall
set -eu
cd "$(dirname "$0")"
PREFIX="${XDG_DATA_HOME:-$HOME/.local/share}"
BIN="$HOME/.local/bin"
AUTOSTART="${XDG_CONFIG_HOME:-$HOME/.config}/autostart/desktop-cat.desktop"

if [ "${1:-}" = "--uninstall" ]; then
  "$BIN/desktop-cat" quit 2>/dev/null || true
  rm -rf "$PREFIX/desktop-cat" "$BIN/desktop-cat" "$PREFIX/applications/desktop-cat.desktop" "$AUTOSTART"
  for s in 32 48 64 128 256; do rm -f "$PREFIX/icons/hicolor/${s}x${s}/apps/desktop-cat.png"; done
  echo "Gizmo removed. Saved state is still in ~/.config/desktop-cat (delete it to start fresh)."
  exit 0
fi

missing=""
python3 -c "import gi; gi.require_version('Gtk','3.0'); gi.require_version('Wnck','3.0'); gi.require_foreign('cairo')" \
  2>/dev/null || missing="python3-gi python3-gi-cairo gir1.2-gtk-3.0 gir1.2-wnck-3.0"
if [ -n "$missing" ]; then
  echo "Gizmo needs a few system packages first:"
  echo "  sudo apt install $missing"
  exit 1
fi

mkdir -p "$PREFIX/desktop-cat" "$BIN" "$PREFIX/applications" "$(dirname "$AUTOSTART")"
rm -rf "$PREFIX/desktop-cat/desktop_cat"
cp -r desktop_cat "$PREFIX/desktop-cat/"
find "$PREFIX/desktop-cat" -name '__pycache__' -prune -exec rm -rf {} +
cat > "$BIN/desktop-cat" <<LAUNCH
#!/bin/sh
export PYTHONPATH="$PREFIX/desktop-cat\${PYTHONPATH:+:\$PYTHONPATH}"
exec python3 -m desktop_cat "\$@"
LAUNCH
chmod 755 "$BIN/desktop-cat"
sed "s|^Exec=.*|Exec=$BIN/desktop-cat|" packaging/desktop-cat.desktop > "$PREFIX/applications/desktop-cat.desktop"
for s in 32 48 64 128 256; do
  mkdir -p "$PREFIX/icons/hicolor/${s}x${s}/apps"
  cp "packaging/icons/desktop-cat-$s.png" "$PREFIX/icons/hicolor/${s}x${s}/apps/desktop-cat.png"
done
sed "s|^Exec=.*|Exec=$BIN/desktop-cat|" packaging/desktop-cat-autostart.desktop > "$AUTOSTART"
echo "Gizmo installed. Starts on login (untick 'Start on login' in Gizmo's menu to stop that)."
echo "Start now with: $BIN/desktop-cat"
