# Run a compiled Logo program on Pico

This target turns a Logo source file into a standalone Arm UART application.
It uses `logoc` and the Pico SDK to produce `logo_pico.elf`, its linker map,
`logo_pico.bin` and `logo_pico.uf2`. The RP2040 route runs Hello and Parcel in
Brickwright’s Pico simulator. The Pico 2 build produces a separate Cortex-M33
image.

## Build

Build the native compiler from the repository root. The original GNU firmware build uses
Pico SDK 2.2.0, Arm GNU Toolchain 14.2.Rel1, Ninja and `picotool` on `PATH`.
Use the SDK checkout and compiler directory you installed locally. The
[qualification record](../../../docs/qualification/2026-12-05-generated-pico-uart.md)
identifies the exact inputs used for the replay.

```sh
cmake --preset host
cmake --build --preset host --target logoc

build_logo_pico() {
    cmake -S examples/compiler/pico_uart -B "build-pico-uart/$1" -G Ninja \
        -DCMAKE_BUILD_TYPE=Release -DPICO_BOARD="${3:-pico}" \
        -DPICO_SDK_PATH=/path/to/pico-sdk \
        -DPICO_TOOLCHAIN_PATH=/path/to/arm-gnu/bin \
        -DLOGOC="$PWD/build-host/logoc" -DLOGO_SOURCE="$PWD/$2" &&
        cmake --build "build-pico-uart/$1"
}

build_logo_pico hello examples/portable/hello.lgo
build_logo_pico parcel logo/games/parcel
build_logo_pico error tests/fixtures/compiler/pico-uart-error.lgo
build_logo_pico pico2-hello examples/portable/hello.lgo pico2
```

For a serial connection, the application uses UART0 at 115200 baud, 8N1,
with TX on GP0 and RX on GP1. Connect the terminal before reset. Serial input
accepts CR, LF or CRLF and Ctrl+D sends end of input. The application runs
once per reset. Normal output passes through as written. Diagnostic and exit
lines begin with ASCII record separator (`0x1e`), followed by `logo-error`
or `logo-exit`.

## Reproduce the Pico 2 Arm Clang Hello image

Run from the repository root on Linux x86-64 with CMake, Ninja and a native C/C++
compiler. The [qualification record](../../../docs/qualification/2026-12-05-pico2-arm-clang.md)
lists the three source/download hashes. Extract the pinned Pico SDK 2.2.0,
LLVM Embedded Toolchain for Arm 19.1.5 and picotool 2.3.1 release source.
Set `sdk`, `llvm` and `picotool_src` to their **absolute** directories.
The LLVM directory contains `bin/clang` and `lib/clang-runtimes`.
The picotool release archive includes the generated data needed by its host build.

```sh
export SOURCE_DATE_EPOCH=0
cmake --preset host
cmake --build --preset host --target logoc
cmake -S "$picotool_src" -B build-pico-uart/picotool -G Ninja \
    -DCMAKE_BUILD_TYPE=Release -DPICO_SDK_PATH="$sdk" \
    -DPICOTOOL_NO_LIBUSB=ON -DPICOTOOL_FLAT_INSTALL=1
cmake --build build-pico-uart/picotool --target picotool

build="$PWD/build-pico-uart/clang-hello"
cmake -S examples/compiler/pico_uart -B "$build" -G Ninja \
    -DCMAKE_BUILD_TYPE=Release -DPICO_BOARD=pico2 -DPICO_PLATFORM=rp2350-arm-s \
    -DPICO_COMPILER=pico_arm_clang -DPICO_TOOLCHAIN_PATH="$llvm/bin" \
    -DPICO_SDK_PATH="$sdk" -DLOGO_PICOTOOL="$PWD/build-pico-uart/picotool/picotool" \
    -DLOGOC="$PWD/build-host/logoc" -DLOGO_SOURCE="$PWD/examples/portable/hello.lgo" \
    -DPICO_DEBUG_INFO_IN_RELEASE=OFF -DCMAKE_EXPORT_COMPILE_COMMANDS=ON \
    -DLOGO_PICO_LINK_AUDIT=ON
cmake --build "$build" --verbose
python3 scripts/qualify_pico2_hello.py "$build" --llvm-bin "$llvm/bin"
python3 scripts/pico_link_inputs.py "$build" --sdk "$sdk" --toolchain "$llvm"
```

The first report checks the source, regenerated C, ELF, map, BIN and UF2 and
prints the linker memory bounds. The second identifies each file opened by LLD,
the extracted archive members and their contributions to device memory. The audit
writes its intermediate inputs and linker response into `logo_pico.link.tar`
in the build directory. The ordinary build can omit `LOGO_PICO_LINK_AUDIT`.

## Import a Pico application in Brickwright

Use the RP2040 UF2 from `build-pico-uart/hello` or `build-pico-uart/parcel`.
Serve the UF2 where the app can fetch it and compute its SHA-256 with
`shasum -a 256`. In Machines, paste this JSON with your image URL and hash
filled in. Import it and run the resulting machine. The Pico UART terminal
in Controller receives the program output and sends replies.

```json
{
  "title": "Compiled Logo for Pico",
  "machine": "rp2040js",
  "executionMode": "functional",
  "boot": true,
  "slots": {
    "flash": {
      "url": "https://your-image-server.example/logo_pico.uf2",
      "sha256": "paste-the-uf2-sha256-here"
    }
  }
}
```

The headless replay uses Brickwright’s machine activation, UF2 loader and
Pico emulator from a checkout with locked dependencies installed.

```sh
BRICKWRIGHT_TREE=/path/to/brickwright node --test tests/test_pico_uart.mjs
```

Check the Pico 2 UF2 payload against the build's raw BIN with the existing
RP2350 firmware verifier.

```sh
python3 - <<'PY'
from pathlib import Path
from scripts.verify_firmware_assets import check_uf2

build = Path('build-pico-uart/pico2-hello')
check_uf2((build / 'logo_pico.uf2').read_bytes(), (build / 'logo_pico.bin').read_bytes())
PY
```

The examples use the console profile. Turtle display, physical-board
execution and a dedicated Code profile have separate qualification work.
