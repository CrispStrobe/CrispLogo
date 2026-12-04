# Palette, PCG and board SDK notices

## Tailwind colours

Slots 16–175 of the 256-entry board palette match the selected colours in
[Tailwind CSS v3.4.17](https://github.com/tailwindlabs/tailwindcss/blob/4f9f603e12b51cc53b8a09c7739b8f88c8eb87eb/src/public/colors.js).
The 20 hue groups use sRGB values from shades 900 through 200 in descending
order. Comparing by hue and shade gave 160/160 matches in the generator and
the checked-in RGB888 table. Rounding those values with the generator's
RGB565 conversion gave 160/160 matches in the board's 16-bit table.
The 480 ordered RGB bytes have SHA-256
`93e84a8cddc3f750c6ef1eb51c4a1dfebc0890178ffa00c3cf09ee22a0aa888a`.
The original header attributed them to v4 and reversed the stated shade order.

The deployed RGB888 and RGB565 arrays retain all 256 prior values. The
generator now also reproduces the board's RGB888 text colours at indices 4,
6 and 9 and the independent LCD values at indices 2, 6 and 9. A value-by-value
comparison of the resulting 256 RGB888 and 256 RGB565 slots found no differences
from the deployed tables.
Tailwind Labs, Inc.'s [MIT notice](../../third_party/tailwindcss/LICENSE)
matches the [pinned upstream license](https://github.com/tailwindlabs/tailwindcss/blob/4f9f603e12b51cc53b8a09c7739b8f88c8eb87eb/LICENSE)
byte-for-byte (1,071 bytes, SHA-256
`60e0b68c0f35c078eef3a5d29419d0b03ff84ec1df9c3f9d6e39a519a5ae7985`).

## Which outputs contain the data

| Output | Production input | Notice supplied by the current build |
| --- | --- | --- |
| Default Logo source ZIP or LittleFS data image | The twelve reviewed files in the [device inventory](../../scripts/package_device_image.py) | Pico Logo MIT. Neither output carries the interpreter or its palette table. |
| Linux CLI | The [turtle primitives](../../core/primitives_turtle.c) read RGB888. The interpreter uses the PCG generator. | Pico Logo MIT, Tailwind MIT, PCG MIT and littlefs BSD-3-Clause. |
| Standalone browser | The [WASM host](../../devices/wasm/wasm_host.c) copies RGB888 for initial colours. The [canvas adapter](../../web/turtle.mjs) consumes resolved RGB values. The interpreter uses PCG. | The ten fixed browser notices include the two upstream MIT texts for Tailwind and PCG. |
| RP2350 device builds | The [LCD driver](../../devices/picocalc/lcd.c) uses rounded RGB565. The interpreter uses PCG. | `./dist.sh --device` places the palette and PCG notices beside the board-font and project attributions, and the SDK notices described below. |

The PCG source revision selected for new builds offers Apache-2.0 or MIT.
This fork uses the MIT option. The [license text](../../third_party/pcg/LICENSE-MIT.txt)
credits Melissa O'Neill and PCG Project contributors for 2014–2017. The
[upstream header](https://github.com/imneme/pcg-c/blob/83252d9c23df9c82ecb42210afed61a7b42402d7/include/pcg_variants.h)
carries the 2014–2019 attribution. The notice is 1,093 bytes with SHA-256
`67cce7e631a9068dad37306bd8fbf51753c918bcbd3acaf312b8ecc4707a3dae`.

Earlier CL03 and CL08 executables were built from older PCG and package
sources and lacked the Tailwind license file. Their published hashes
identify past execution evidence. A distributor with an archived copy can
retrieve the [companion Tailwind notice](../../third_party/tailwindcss/LICENSE).
For a runtime with the reviewed PCG source and complete current package
inventory, use the [qualified runtime downloads and SHA-256 digests](https://github.com/CrispStrobe/pico-logo/blob/f5fa0f97c2a985d1ff8194f12e88bf17c5a650b4/docs/qualification/receipts/2026-12-04-distribution/README.md). Consumers that pin a previous WASM archive, including Brickwright, need the replacement browser package.

## Device-only components

The SDK 2.3.0 inspection used commit
[`98a542c`](https://github.com/raspberrypi/pico-sdk/tree/98a542c1a62fb549ffb5d66a3e5892b06276b670).
The [PSRAM retiming calculation](../../devices/picocalc/picocalc_hardware.c)
credits the SDK's [`psram_configure_params`](https://github.com/raspberrypi/pico-sdk/blob/98a542c1a62fb549ffb5d66a3e5892b06276b670/src/rp2_common/hardware_psram/psram.c),
copyright 2026 Raspberry Pi (Trading) Ltd., under BSD-3-Clause.
The [SDK license](../../third_party/pico-sdk/LICENSE.TXT) carries its own 2020
notice. The source and device attributions preserve both.

The local device distribution copies per-preset notices from the SDK that
CMake actually selected. All three presets receive the SDK's notice.
Pico 2 W and Pimoroni Pico Plus 2 W also receive [lwIP's notice](https://github.com/lwip-tcpip/lwip/blob/77dcd25a72509eb83f72b033d219b1d40cd8eb95/COPYING)
and [the CYW43 driver's Raspberry Pi license](https://github.com/georgerobotics/cyw43-driver/blob/055d64274b014dd7b1c2fc94d26e8a18face7124/LICENSE.RP).
The latter restricts use and redistribution to the specified Raspberry Pi
semiconductor devices and requires its notice for binaries. The default device distribution clears the CA bundle and builds the Pimoroni image without Mbed TLS. For a custom HTTPS build, include the [Mbed TLS license](https://github.com/Mbed-TLS/mbedtls/blob/0bebf8b8c7f07abe3571ded48a11aa907a1ffb20/LICENSE) with the notices for your selected roots. Apache-2.0 is available for Mbed TLS.

Commercial release of a UF2 still requires review of the actual linked SDK
and toolchain runtime components and, for wireless boards, of the radio
[firmware and CLM payloads](https://github.com/georgerobotics/cyw43-driver/tree/055d64274b014dd7b1c2fc94d26e8a18face7124/firmware)
and their redistribution terms. Builder-selected trust roots add a separate
input when configured. The compile and flash-image checks establish the build
identity and the embedded font/HELP bytes.
