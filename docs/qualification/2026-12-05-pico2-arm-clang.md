# Compiled Logo Hello on Pico 2 with Arm Clang and LLD

The offline Pico 2 cross-build produces an RP2350 Arm Secure UF2 from the
reviewed `samples/hello` program. The checked-in `examples/portable/hello.lgo`
is byte-identical to that ZIP member. Native `logoc` generated the C99 used by
the existing UART host. The native interpreter printed `Hello from Pico Logo`
followed by LF. Physical-board execution is the next milestone, CL11.4.

Two clean builds in separate directories, a clean build with link auditing
disabled and an independent relink of the captured inputs reproduced the
same ELF, BIN and UF2. A fifth run from an exported PR tree moved both
the project and the SDK to new paths, rebuilt native `logoc` and reproduced
all three files and the normalized input inventory. The raw map digest
changed because LLD records paths. All five runs used Clang/LLD 19.1.5. The earlier
[Arm GNU build and RP2040 simulator results](2026-12-05-generated-pico-uart.md)
have their own target and fixtures.

## Firmware and memory

| Checked property | Result |
| --- | --- |
| ELF and entry | ELF32 little-endian ARM, Cortex-M33, Thumb entry `0x1000014d` |
| Flash image | 20,716 bytes from the ELF |
| UF2 | 41,984 bytes, 81 Arm Secure payload pages and one RP2350-E10 workaround block |
| UF2 SHA-256 | `dc235e038730915d4369f7ce3f495c6a05974aa36fc59b95c4ced68b87682d05` |
| Static SRAM including alignment | 1,132 bytes |
| Reserved stack | 4,096 bytes on core 0, zero on core 1 |
| Main SRAM available to the heap | 523,156 bytes from `0x2000046c` to the exclusive ceiling `0x20080000` |
| Other unreserved SRAM | 4,096 bytes in scratch X |
| Total unreserved SRAM including heap capacity | 527,252 bytes |

These figures describe the linker layout. Stack high-water mark and live
allocator use require execution. The [image receipt](receipts/2026-12-05-pico2-clang/image.json)
includes the source, C, ELF, map, BIN and UF2 digests. The verifier compares
the complete BIN with a fresh extraction from the ELF and checks all UF2
payload bytes, the final page padding, addresses and family identifiers.

## Reproduce the build

Use the [build and verification commands](../../examples/compiler/pico_uart/README.md#reproduce-the-pico-2-arm-clang-hello-image)
with the following downloads.

| Input | Archive SHA-256 |
| --- | --- |
| [Pico SDK 2.2.0, commit a1438dff](https://codeload.github.com/raspberrypi/pico-sdk/tar.gz/a1438dff1d38bd9c65dbd693f0e5db4b9ae91779) | `440c8a3b2078ede71c700631da273a4b06cb784f2171d1466785f3bdeca67217` |
| [LLVM Embedded Toolchain for Arm 19.1.5, Linux x86-64](https://github.com/ARM-software/LLVM-embedded-toolchain-for-Arm/releases/download/release-19.1.5/LLVM-ET-Arm-19.1.5-Linux-x86_64.tar.xz) | `34ee877aadc78c5e9f067e603a1bc9745ed93ca7ae5dbfc9b4406508dc153920` |
| [picotool 2.3.1 release source](https://github.com/raspberrypi/picotool/releases/download/2.3.1/picotool-2.3.1.tar.gz) | `1e343345b6dbabea20cf52f755fac96b32d7fa2074e50e2094a623110f1eb9b9` |

The starting fork revision was `6f1cf93fefc4dcd34c34fb2acd6a29a7fa8ea75b`.
The [audit option](https://github.com/CrispStrobe/CrispLogo/commit/75786eea2d1c97f5227aeb20f93f95ef17b202da)
adds LLD's extraction trace and reproducer to the target. Linux x86-64 used
CMake 4.5.1, Ninja 1.13.2 and GCC 14.2.0 for the native tools. The SDK
resolved `pico_arm_clang` to its Cortex-M33 toolchain and used
`--target=armv8m.main-none-eabi -mcpu=cortex-m33 -march=armv8m.main+fp+dsp
-mfloat-abi=softfp`. Its selected library directory was
`armv8m.main_soft_nofp`. The toolchain supplied picolibc 1.8.6 and LLVM
compiler-rt. GNU-built tools ran only on the build host.

## Link inputs and independent replay

LLD opened 57 object files, six archives and two linker scripts. Its map
assigned flash or SRAM bytes to 28 direct objects. It extracted 88 members
from picolibc and 25 from compiler-rt. Twelve picolibc members and two
compiler-rt helpers contributed device bytes. The math, C++, C++ ABI and
unwind archives supplied zero members. Debug sections in the ELF have their
own offsets and are excluded from those device counts. The machine-readable
[inventory](receipts/2026-12-05-pico2-clang/link-inputs.json) identifies each
opened file by SHA-256, names each extracted member, and gives its referrer,
symbol and mapped byte count. The [source and notice review](2026-12-05-pico2-clang-inputs.md)
describes the retained inputs and the scope of the redistribution evidence.

To repeat the independent link on the same Linux host, start with a fresh
directory. Set `build` to the absolute path of the audited build, `llvm` to
the extracted toolchain root and `picotool` to the absolute host executable.

```sh
mkdir replay && cd replay
tar -xf "$build/logo_pico.link.tar"
cd logo_pico.link
mkdir -p CMakeFiles/logo_pico.dir
"$llvm/bin/ld.lld" @response.txt
"$llvm/bin/llvm-objcopy" -O binary logo_pico.elf logo_pico.bin
"$picotool" uf2 convert --quiet logo_pico.elf logo_pico.uf2 \
    --platform rp2350 --family rp2350-arm-s --abs-block
cmp logo_pico.elf "$build/logo_pico.elf"
cmp logo_pico.bin "$build/logo_pico.bin"
cmp logo_pico.uf2 "$build/logo_pico.uf2"
```

The captured response gives LLD a new lookup root. Removing only the
captured UART host object made the link fail while the original build tree
remained available. Restoring the object reproduced the three hashes.

## Regression results

All 85 native CTest targets passed with host Clang 19.1.7. The GCC host build
passed all 50 CLI cases, four REPL golden scripts and 11 host packaging tests.
With GCC, the 84 other CTest targets passed and the timing benchmark passed in isolation.
Full GCC runs intermittently exceeded its procedure-scan or expression-timing
threshold. The benchmark and interpreter sources were unchanged in this PR.

The seven image tests check the Arm Secure payload, workaround page and SRAM
accounting. The four input-inventory tests cover discarded debug sections,
map and extraction consistency, archive referrers and unclassified inputs.
On copies of the real build, replacing the configured toolchain, generated C,
BIN data, map entry, ELF producer record or ELF program data caused the
image verifier to reject the result.
