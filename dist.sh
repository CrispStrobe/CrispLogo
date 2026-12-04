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
