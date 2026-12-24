#!/bin/sh
set -eu

ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
VERSION=${1:-1.0.4}
STAGE=$(mktemp -d)
trap 'rm -rf "$STAGE"' EXIT HUP INT TERM

install -d "$STAGE/DEBIAN" \
    "$STAGE/usr/bin" \
    "$STAGE/usr/lib/oakfre" \
    "$STAGE/usr/share/applications" \
    "$STAGE/usr/share/keyrings" \
    "$STAGE/etc/apt/sources.list.d" \
    "$STAGE/usr/share/icons/hicolor/scalable/apps"
install -m 0644 "$ROOT/packaging/control" "$STAGE/DEBIAN/control"
sed "s/^Version: .*/Version: $VERSION/" "$STAGE/DEBIAN/control" > "$STAGE/DEBIAN/control.tmp"
mv "$STAGE/DEBIAN/control.tmp" "$STAGE/DEBIAN/control"
install -m 0755 "$ROOT/src/oakfre.py" "$STAGE/usr/lib/oakfre/oakfre.py"
cat > "$STAGE/usr/bin/oakfre-player" <<'LAUNCHER'
#!/bin/sh
exec /usr/bin/python3 /usr/lib/oakfre/oakfre.py "$@"
LAUNCHER
chmod 0755 "$STAGE/usr/bin/oakfre-player"
install -m 0755 "$ROOT/packaging/oakfre-cli" "$STAGE/usr/bin/oakfre"
install -m 0644 "$ROOT/packaging/oakfre-player.desktop" "$STAGE/usr/share/applications/oakfre-player.desktop"
install -m 0644 "$ROOT/packaging/oakfre-player.svg" "$STAGE/usr/share/icons/hicolor/scalable/apps/oakfre-player.svg"
install -m 0644 "$ROOT/packaging/oakfre-archive-keyring.gpg" "$STAGE/usr/share/keyrings/oakfre-archive-keyring.gpg"
install -m 0644 "$ROOT/packaging/oakfre.sources" "$STAGE/etc/apt/sources.list.d/oakfre.sources"
install -d "$STAGE/usr/share/doc/oakfre-player"
install -m 0644 "$ROOT/README.md" "$STAGE/usr/share/doc/oakfre-player/README.Debian"

OUT="$ROOT/dist/oakfre-player_${VERSION}_all.deb"
mkdir -p "$ROOT/dist"
dpkg-deb --build --root-owner-group "$STAGE" "$OUT"
printf 'Built %s\n' "$OUT"
