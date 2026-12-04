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
cp third_party/pico-sdk/LICENSE.TXT dist/licenses/pico-sdk-psram-BSD-3-Clause.txt
cat > dist/licenses/board-attributions.txt <<'EOF'
Board font: Copyright (c) 2026 Pico Logo fork contributors, under MIT.
See pico-logo-MIT.txt for the permission terms.
PCG: Copyright 2014-2019 Melissa O'Neill <oneill@pcg-random.org>, and the
PCG Project contributors. See pcg-MIT.txt for the upstream MIT notice.
PSRAM retiming arithmetic: Copyright (c) 2026 Raspberry Pi (Trading) Ltd.,
under BSD-3-Clause. See pico-sdk-psram-BSD-3-Clause.txt.
The preset subdirectories carry notices from the SDK actually used to build
each board. Radio firmware, additional SDK sources and the C/compiler runtime
require their own distribution review.
EOF

for preset in $PRESETS; do
    echo "=== Building $preset ==="
    cmake --preset="$preset" -DLOGO_TLS_CA_BUNDLE=
    cmake --build --preset="$preset"
    # Use the SDK selected by this configured build (including an existing
    # cache). A single dist may contain boards built with different SDKs.
    sdk_path=$(sed -n 's/^PICO_SDK_PATH:PATH=//p' "build-$preset/CMakeCache.txt")
    test -n "$sdk_path"
    notices="dist/licenses/$preset"
    mkdir -p "$notices"
    cp "$sdk_path/LICENSE.TXT" "$notices/pico-sdk.txt"
    case "$preset" in
        pico2w|pico+2w)
            cp "$sdk_path/lib/lwip/COPYING" "$notices/lwip.txt"
            cp "$sdk_path/lib/cyw43-driver/LICENSE.RP" "$notices/cyw43-LICENSE.RP"
            ;;
    esac
    if [ "$preset" = "pico+2w" ]; then
        cp "$sdk_path/lib/mbedtls/LICENSE" "$notices/mbedtls.txt"
    fi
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
