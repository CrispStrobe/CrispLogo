#!/bin/sh
set -e

case "$#:$1" in
    0:) mode=source ;;
    1:--device) mode=device ;;
    *) echo "Usage: ./dist.sh [--device]" >&2; exit 2 ;;
esac

PRESETS="pico2 pico2w pico+2w"

# Start each dist from a clean slate so artifacts from a previous run (e.g. a
# uf2 for a preset that was since removed) do not linger in the output.
rm -rf dist
mkdir -p dist

python3 scripts/package_device_image.py --source-zip dist/pico-logo-example-sources.zip
if [ "$mode" = source ]; then
    exit 0
fi

mkdir -p dist/licenses
cp LICENSE dist/licenses/pico-logo-MIT.txt
cp third_party/littlefs/LICENSE.md dist/licenses/littlefs-BSD-3-Clause.txt
cp third_party/tailwindcss/LICENSE dist/licenses/tailwindcss-MIT.txt
cp third_party/pcg/LICENSE-MIT.txt dist/licenses/pcg-MIT.txt
cat > dist/licenses/board-attributions.txt <<'EOF'
Board font: Copyright (c) 2026 Pico Logo fork contributors, under MIT.
See pico-logo-MIT.txt for the permission terms.
PCG: Copyright 2014-2019 Melissa O'Neill <oneill@pcg-random.org>, and the
PCG Project contributors. See pcg-MIT.txt for the upstream MIT notice.
This directory covers Pico Logo, the board font, palette, PCG and littlefs.
The SDK, toolchain and wireless components have additional terms.
EOF

for preset in $PRESETS; do
    echo "=== Building $preset ==="
    cmake --preset="$preset" -DLOGO_TLS_CA_BUNDLE=
    cmake --build --preset="$preset"
    cp "build-$preset/pico-logo.uf2" "dist/logo-$preset.uf2"
    echo "=== Built dist/logo-$preset.uf2 ==="
done

echo "=== Building mklfsimg ==="
# Configure the host build fresh. A build-host cache from a previous Xcode SDK
# can pin a now-deleted CMAKE_OSX_SYSROOT and warn on every subsequent run.
rm -rf build-host
cmake --preset=host
cmake --build --preset=host --target mklfsimg
echo "=== Creating logo.img (LittleFS restore image) ==="
python3 scripts/package_device_image.py --mklfsimg ./build-host/mklfsimg dist/logo.img
echo "=== Created dist/logo.img ==="

echo "All builds complete:"
ls -lh dist/logo-*.uf2 dist/logo.img
