# Generated Logo on the Pico UART

The native `logoc` from `df8f7d521f8d43fb8a05ca278546bf44097bc55d` generated
C99 from the unmodified Hello and Parcel examples and an original diagnostic
fixture. The Arm build linked each with a small UART host. The generated
source, SDK startup, raw BIN and resulting UF2 were built locally. The
[build and import instructions](../../examples/compiler/pico_uart/README.md)
include the complete replay command and Brickwright machine JSON.

| Target and fixture | Linked BIN bytes | UF2 bytes | Static RAM bytes | Peak core 0 stack bytes |
| --- | ---: | ---: | ---: | ---: |
| RP2040 Hello | 18,368 | 36,864 | 1,492 | 296 |
| RP2040 Parcel | 53,852 | 108,032 | 3,596 | 2,568 |
| RP2040 division by zero | 17,552 | 35,328 | 1,492 | 1,032 |
| RP2350 Arm Secure Hello | 20,080 | 40,960 | 6,636 | Build-only cell |

Static RAM includes the RAM vector table, initialized data and BSS. All four
ELFs reserve a 4,096-byte stack. The linker places the heap ceiling at
`0x20040000` for RP2040 and `0x20080000` for RP2350. Stack peaks come from
sampling each instruction on the RP2040 replay. Parcel's most demanding
tested input used 2,568 bytes, leaving 1,528 bytes in its reserved stack.

The seven headless tests use the machine activation API and package's
SHA-256 verifier, then load the checked UF2 with Brickwright's board adapter.
They compare all firmware bytes from the UF2 with the linked BIN and check
the format, family and payload coverage. The Hello program printed its line
and returned zero. Parcel's balanced, uneven, invalid, and EOF inputs matched
the existing byte transcripts. The test sent each reply after its prompt and
exercised CR, LF and CRLF as well as a raw Ctrl+D end marker. The division
fixture printed `before`, reported `pico-uart-error.lgo:3:7`, and returned one.
A one-byte modification failed machine activation with the original digest.

The Pico 2 ELF is ELF32 ARM, `8-M.MAIN`, with entry `0x1000014d`. Its
RP2350 Arm Secure UF2 payload matched the linked BIN through
`scripts/verify_firmware_assets.py`. The original Pico Hello ELF is ELF32
ARM, `6S-M`, with entry `0x100001e9`. Physical execution and the Pico 2
runtime are separate test cells.

| Input | Identity |
| --- | --- |
| Pico SDK | [2.2.0 at `a1438dff`](https://github.com/raspberrypi/pico-sdk/tree/a1438dff1d38bd9c65dbd693f0e5db4b9ae91779) |
| Arm GNU Toolchain | [14.2.Rel1 Darwin ARM64](https://developer.arm.com/-/media/Files/downloads/gnu/14.2.rel1/binrel/arm-gnu-toolchain-14.2.rel1-darwin-arm64-arm-none-eabi.tar.xz), SHA-256 `c7c78ffab9bebfce91d99d3c24da6bf4b81c01e16cf551eb2ff9f25b9e0a3818` |
| UF2 packager | `picotool` 2.3.1 |
| Brickwright machine activation | [`dd275fa1`](https://github.com/CrispStrobe/brickwright/tree/dd275fa1b05ed54c45803d209742387aa37dcf88) |
| Pin used by the adapter | [bw-board `b63701e5`](https://github.com/CrispStrobe/bw-board/tree/b63701e58f47b949503a0779eb8453bab3262c91) |
| Emulator | [rp2040js 1.3.4](https://www.npmjs.com/package/rp2040js/v/1.3.4), the Brickwright lockfile tarball |

| Local UF2 | SHA-256 |
| --- | --- |
| RP2040 Hello | `cb59f51b71479edf070f82cdcc51421083f93c1127b1f0d99108f9a50c2e6077` |
| RP2040 Parcel | `14a5d2916134055938161e7662b31a186d1953ba8f52ab5cfb41c6417c551f08` |
| RP2040 division by zero | `5fb5d7eeb2cff82b97d1855d21f444eeb98f9a8cf021423835b36c067b738a5a` |
| RP2350 Hello | `5449fe0107f7c70b713cf5389a3c5b752f3c466c60b90384fba3802a44c14115` |

The optional build uses SDK platform, startup and UART sources and links the
Arm toolchain's newlib, libm and libgcc. Generated C retains the CrispLogo
MIT notice. The HEX, BIN, UF2 and ELF are local build outputs. Publishing a
distributed firmware bundle requires its own linked-input notice inventory
and immutable artifact record.
