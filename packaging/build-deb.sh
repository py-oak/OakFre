#!/bin/sh
set -eu

ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
VERSION=${1:-1.0.0}
STAGE=$(mktemp -d)
trap 'rm -rf "$STAGE"' EXIT HUP INT TERM

install -d "$STAGE/DEBIAN" \
    "$STAGE/usr/bin" \
    "$STAGE/usr/lib/oakfre" \
    "$STAGE/usr/share/applications" \
    "$STAGE/usr/share/icons/hicolor/scalable/apps" \
    "$STAGE/usr/share/icons/hicolor/48x48/apps" \
    "$STAGE/usr/share/icons/hicolor/128x128/apps"
install -m 0644 "$ROOT/packaging/control" "$STAGE/DEBIAN/control"
sed "s/^Version: .*/Version: $VERSION/" "$STAGE/DEBIAN/control" > "$STAGE/DEBIAN/control.tmp"
mv "$STAGE/DEBIAN/control.tmp" "$STAGE/DEBIAN/control"
install -m 0755 "$ROOT/src/oakfre.py" "$STAGE/usr/lib/oakfre/oakfre.py"
cat > "$STAGE/usr/bin/oakfre-player" <<'LAUNCHER'
#!/bin/sh
exec /usr/bin/python3 /usr/lib/oakfre/oakfre.py "$@"
LAUNCHER
chmod 0755 "$STAGE/usr/bin/oakfre-player"
install -m 0644 "$ROOT/packaging/oakfre-player.desktop" "$STAGE/usr/share/applications/oakfre-player.desktop"
install -m 0644 "$ROOT/packaging/oakfre-player.svg" "$STAGE/usr/share/icons/hicolor/scalable/apps/oakfre-player.svg"
python3 - "$STAGE" <<'PYTHON'
import struct
import sys
import zlib

stage = sys.argv[1]

def png_chunk(stream, kind, data):
    stream.write(struct.pack(">I", len(data)))
    stream.write(kind)
    stream.write(data)
    stream.write(struct.pack(">I", zlib.crc32(kind + data) & 0xffffffff))

def write_icon(path, size):
    scale = size / 128
    pixels = bytearray()
    for y in range(size):
        for x in range(size):
            px = x / scale
            py = y / scale
            if px >= 8 and px <= 120 and py >= 12 and py <= 116:
                rx = px - 8
                ry = py - 12
                corner = 20 * scale
                if rx < 0 or ry < 0:
                    inside = False
                else:
                    inside = True
                color = (23, 35, 43)
                if px >= 25 and px <= 103 and py >= 29 and py <= 99:
                    color = (38, 57, 67)
                if (px - 54) * (px - 54) + (py - 45) * (py - 45) < 1:
                    color = (131, 214, 187)
                if px >= 54 and px <= 86 and py >= 45 and py <= 83:
                    if px - 54 >= (py - 45) / 2 and px - 54 <= 38 - (py - 45) / 2:
                        color = (131, 214, 187)
                if ((px - 22) ** 2 + (py - 24) ** 2 <= 16 or
                    (px - 106) ** 2 + (py - 24) ** 2 <= 16 or
                    (px - 22) ** 2 + (py - 104) ** 2 <= 16 or
                    (px - 106) ** 2 + (py - 104) ** 2 <= 16):
                    color = (233, 241, 245)
            else:
                color = (0, 0, 0)
            pixels.extend((255 if color == (0, 0, 0) else color[0],
                           255 if color == (0, 0, 0) else color[1],
                           255 if color == (0, 0, 0) else color[2],
                           0 if color == (0, 0, 0) else 255))

    with open(path, "wb") as out:
        out.write(b"\x89PNG\r\n\x1a\n")
        png_chunk(out, b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0))
        raw = bytearray()
        stride = size * 4
        for y in range(size):
            raw.append(0)
            raw.extend(pixels[y * stride:(y + 1) * stride])
        png_chunk(out, b"IDAT", zlib.compress(bytes(raw), 9))
        png_chunk(out, b"IEND", b"")

for size in (48, 128):
    write_icon(stage + f"/usr/share/icons/hicolor/{size}x{size}/apps/oakfre-player.png", size)
PYTHON
install -d "$STAGE/usr/share/doc/oakfre-player"
install -m 0644 "$ROOT/README.md" "$STAGE/usr/share/doc/oakfre-player/README.Debian"

OUT="$ROOT/dist/oakfre-player_${VERSION}_all.deb"
mkdir -p "$ROOT/dist"
dpkg-deb --build --root-owner-group "$STAGE" "$OUT"
printf 'Built %s\n' "$OUT"
