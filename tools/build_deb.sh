#!/bin/sh
# Build dist/desktop-cat_<version>_all.deb  (needs dpkg-deb and fakeroot)
set -eu
cd "$(dirname "$0")/.."
VERSION=$(python3 -c "import json;print(json.load(open('desktop_cat/gizmo.json')).get('package_version','1.0.0'))")
STAGE=build/deb
rm -rf "$STAGE"
mkdir -p "$STAGE/DEBIAN" "$STAGE/usr/bin" "$STAGE/usr/share/desktop-cat/desktop_cat/sprites" \
         "$STAGE/usr/share/applications" "$STAGE/etc/xdg/autostart" "$STAGE/usr/share/doc/desktop-cat"

echo "rendering sprites..."
python3 tools/build_sprites.py >/dev/null
python3 tools/make_icons.py >/dev/null

cp desktop_cat/*.py desktop_cat/gizmo.json "$STAGE/usr/share/desktop-cat/desktop_cat/"
mkdir -p "$STAGE/usr/share/desktop-cat/desktop_cat/brain"
cp desktop_cat/brain/*.py "$STAGE/usr/share/desktop-cat/desktop_cat/brain/"
cp desktop_cat/sprites/*.png desktop_cat/sprites/index.json "$STAGE/usr/share/desktop-cat/desktop_cat/sprites/"
install -m 755 packaging/desktop-cat.sh "$STAGE/usr/bin/desktop-cat"
install -m 644 packaging/desktop-cat.desktop "$STAGE/usr/share/applications/desktop-cat.desktop"
install -m 644 packaging/desktop-cat-autostart.desktop "$STAGE/etc/xdg/autostart/desktop-cat.desktop"
for s in 32 48 64 128 256; do
  mkdir -p "$STAGE/usr/share/icons/hicolor/${s}x${s}/apps"
  install -m 644 "packaging/icons/desktop-cat-$s.png" "$STAGE/usr/share/icons/hicolor/${s}x${s}/apps/desktop-cat.png"
done
install -m 644 README.md "$STAGE/usr/share/doc/desktop-cat/README.md"
printf 'Gizmo, the desktop cat. Personal project, all rights reserved by the author.\n' \
  > "$STAGE/usr/share/doc/desktop-cat/copyright"

SIZE=$(du -sk "$STAGE/usr" "$STAGE/etc" | awk '{s+=$1} END {print s}')
cat > "$STAGE/DEBIAN/control" <<CONTROL
Package: desktop-cat
Version: $VERSION
Section: games
Priority: optional
Architecture: all
Installed-Size: $SIZE
Maintainer: Raiyan <raiyan@localhost>
Depends: python3 (>= 3.10), python3-gi, python3-gi-cairo, python3-cairo, gir1.2-gtk-3.0, gir1.2-wnck-3.0, libx11-6, libxss1
Recommends: pulseaudio-utils | pipewire-bin
Description: Gizmo, a pixel-art kitten that lives on your desktop
 Gizmo is a retro pixel-art orange and white kitten that roams your screens,
 climbs windows, travels between displays, eats, naps, plays with toys,
 wants pets, gets needy and a little naughty, reacts to your typing and to
 the time of day. Runs on X11 desktops (GNOME on Xorg tested).
CONTROL
cat > "$STAGE/DEBIAN/postrm" <<'POSTRM'
#!/bin/sh
set -e
if [ "$1" = "purge" ]; then
  echo "Gizmo's saved state lives in each user's ~/.config/desktop-cat (left in place)."
fi
POSTRM
chmod 755 "$STAGE/DEBIAN/postrm"
find "$STAGE" -name '__pycache__' -prune -exec rm -rf {} +
mkdir -p dist
fakeroot dpkg-deb --build "$STAGE" "dist/desktop-cat_${VERSION}_all.deb" >/dev/null
echo "built dist/desktop-cat_${VERSION}_all.deb ($(du -h "dist/desktop-cat_${VERSION}_all.deb" | cut -f1))"
