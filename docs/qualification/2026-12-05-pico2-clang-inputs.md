# Pico 2 Arm Clang Hello input notices

This review covers the non-wireless `pico2` UART Hello build. It follows
the inputs from the Logo program to the flash payload. A firmware release
also needs a notice file tied to the exact binary and package.

## Sources and build tools

| Input | Use and notice source |
| --- | --- |
| CrispLogo | The [example](../../examples/portable/hello.lgo) declares MIT. The [UART host](../../examples/compiler/pico_uart/main.c) credits the CrispStrobe contributors, and the [embedded C99 runtime](../../compiler/runtime.h) credits the Pico Logo fork contributors. Retain these attributions with the [project MIT license](../../LICENSE). |
| Raspberry Pi Pico SDK 2.2.0 | The vendored [BSD-3-Clause notice](../../third_party/pico-sdk/LICENSE.TXT) matches the [pinned SDK notice](https://github.com/raspberrypi/pico-sdk/blob/a1438dff1d38bd9c65dbd693f0e5db4b9ae91779/LICENSE.TXT) byte for byte (SHA-256 `483f865953435b66c443dee7558debe3cc3cf8fcbb6a112fd9fc6a795d53f1f6`). Check individual sources for other holders or terms. |
| LLVM Embedded Toolchain for Arm 19.1.5 | The Linux x86-64 release archive has SHA-256 `34ee877aadc78c5e9f067e603a1bc9745ed93ca7ae5dbfc9b4406508dc153920`. Its `VERSION.txt` pins the [toolchain build recipe](https://github.com/ARM-software/LLVM-embedded-toolchain-for-Arm/tree/e6c3ec6fbb2de56d917db566d45c0b47165a7d8f), [LLVM sources](https://github.com/llvm/llvm-project/tree/ab4b5a2db582958af1ee308a790cfdb42bd24720) and [picolibc sources](https://github.com/picolibc/picolibc/tree/e434fa1f41a83a888d6498922ab7f140011933d1). Clang, LLD and LLVM object utilities run on the build host. |
| picotool 2.3.1 | The build host runs the [BSD-3-Clause packager](https://github.com/raspberrypi/picotool/blob/2.3.1/LICENSE.TXT). Its [ELF-to-UF2 encoder](https://github.com/raspberrypi/picotool/blob/2.3.1/elf2uf2/elf2uf2.cpp) writes headers, padding, and the RP2350-E10 family-independent workaround block when requested. Those framing bytes are accounted for separately from ELF flash sections. |

The SDK's [RP2350 linker script](https://github.com/raspberrypi/pico-sdk/blob/a1438dff1d38bd9c65dbd693f0e5db4b9ae91779/src/rp2_common/pico_crt0/rp2350/memmap_default.ld)
attributes its layout to the GCC ARM embedded samples. LLD reads this script
to lay out the image. The reference to the samples identifies script
provenance and does not establish linkage to a GNU runtime.

## Which inputs reached the target

The [source inventory](receipts/2026-12-05-pico2-clang/source-notices.tsv)
lists all 57 explicit objects and all 113 archive members extracted by LLD.
Its byte column sums each input's retained sections in flash and RAM,
including zero-initialized storage. A zero means all its target sections
were discarded. An empty byte field continues the source list for the
preceding member. Totals per member also appear in the linker receipt.
The file paths are relative to the pinned SDK, picolibc or LLVM tree.

| Input to final link | Supplied or extracted | With retained target sections |
| --- | ---: | ---: |
| Application object (UART host, generated Hello and C99 runtime) | 1 | 1 |
| SDK translation units | 55 | 27 |
| Generated, padded `boot2_w25q080.S` object | 1 | 0 |
| picolibc `libc.a` | 88 | 12 |
| LLVM `libclang_rt.builtins.a` | 25 | 2 |
| `libm.a`, `libc++.a`, `libc++abi.a`, `libunwind.a` | 4 archives searched | 0 |

The SDK supplies reset and vector code from `pico_crt0/crt0.S`. Its
`pico_malloc/malloc.c` and the picolibc malloc, realloc, calloc and free
members contribute zero target bytes. Several math routines were extracted
from `libc.a` and then discarded. These observations apply to Hello with
this exact compiler, link configuration and SDK. The [earlier Arm GNU
build](2026-12-05-generated-pico-uart.md) has its own inputs.

### SDK

Ninja's dependency records identify 180 files under the SDK root for this
build, including startup assembly includes and board and register headers.
173 declare BSD-3-Clause. Their notices credit Raspberry Pi (Trading) Ltd.,
Raspberry Pi Ltd. and, on `pico_atomic/include/stdatomic.h`, Stephen Street.
Carry the dates and holders from the pinned sources with the BSD terms.

The retained SDK `pico_printf/printf.c` contributes 7,436 mapped bytes.
It and its public header credit Marco Paland, 2014–2019, under MIT. The
directory also contains the [2014 MIT notice](https://github.com/raspberrypi/pico-sdk/blob/a1438dff1d38bd9c65dbd693f0e5db4b9ae91779/src/rp2_common/pico_printf/LICENSE).
The other five files without SPDX headers are `datetime.c`,
`runtime_init_stack_guard.c`, the startup assembly includes
`embedded_start_block.inc.S` and `embedded_end_block.inc.S`, and the
memory layout script identified above. The first two translation units
contributed zero mapped bytes. The assembly includes are part of the
BSD-3-Clause [SDK startup](https://github.com/raspberrypi/pico-sdk/blob/a1438dff1d38bd9c65dbd693f0e5db4b9ae91779/src/rp2_common/pico_crt0/crt0.S).

### C library

The two upstream notice indexes supplied with this Arm archive match
[picolibc's per-file notices](https://github.com/picolibc/picolibc/blob/e434fa1f41a83a888d6498922ab7f140011933d1/COPYING.picolibc)
and its [Newlib notices](https://github.com/picolibc/picolibc/blob/e434fa1f41a83a888d6498922ab7f140011933d1/COPYING.NEWLIB)
byte for byte. The short keys such as `Other-16` in the source inventory
refer to the full texts in `COPYING.picolibc`. Where a source declares
SPDX, its declaration precedes the index key in the table. The review
matched archive member names to the pinned sources and cross-checked
included C bodies against DWARF source records where available.

| Retained picolibc routines (1,124 mapped bytes in total) | Source notices to retain |
| --- | --- |
| Arm `__aeabi_memset`, `bzero`, `memcpy`, `memset`, `strlen` | ARM Ltd.'s BSD terms (`BSD3-8`). The `memcpy` body comes from `memcpy-armv7m.S`. The `bzero` and `memset` wrappers compile the generic implementations from `libc/string`. Those files carry the Cygnus Support 1994 notice (`Other-16`) and require the accompanying materials to acknowledge development at Cygnus Support, Inc. [Arm memcpy](https://github.com/picolibc/picolibc/blob/e434fa1f41a83a888d6498922ab7f140011933d1/newlib/libc/machine/arm/memcpy-armv7m.S) · [Generic bzero](https://github.com/picolibc/picolibc/blob/e434fa1f41a83a888d6498922ab7f140011933d1/newlib/libc/string/bzero.c) · [Generic memset](https://github.com/picolibc/picolibc/blob/e434fa1f41a83a888d6498922ab7f140011933d1/newlib/libc/string/memset.c) |
| Arm `setjmp` / `longjmp` | The [assembly](https://github.com/picolibc/picolibc/blob/e434fa1f41a83a888d6498922ab7f140011933d1/newlib/libc/machine/arm/setjmp.S) credits Nick Clifton, Cygnus Solutions, 1997. The file's entry in the upstream index identifies `Default-1`. The included Arm `acle-compat.h` has its own 2014 Arm BSD terms. |
| Init and fini array traversal | CodeSourcery, LLC (2004) and CodeSourcery, Inc. (2010). Each source grants use and distribution with its copyright and permission notice (`Other-15`). [Init](https://github.com/picolibc/picolibc/blob/e434fa1f41a83a888d6498922ab7f140011933d1/newlib/libc/misc/init.c) · [Fini](https://github.com/picolibc/picolibc/blob/e434fa1f41a83a888d6498922ab7f140011933d1/newlib/libc/misc/fini.c) |
| Arm TLS pointer, TLS setup and exit | `read_tp.S` and `tls.c` credit Keith Packard and Stephen Street under BSD-3-Clause. `arm_tls.h` and `pico-exit.c` credit Keith Packard under the same license. [Arm TLS](https://github.com/picolibc/picolibc/tree/e434fa1f41a83a888d6498922ab7f140011933d1/newlib/libc/picolib/machine/arm) · [Exit](https://github.com/picolibc/picolibc/blob/e434fa1f41a83a888d6498922ab7f140011933d1/newlib/libc/stdlib/pico-exit.c) |
| `fputc` | The [AVR-libc-derived source](https://github.com/picolibc/picolibc/blob/e434fa1f41a83a888d6498922ab7f140011933d1/newlib/libc/tinystdio/fputc.c) and local `stdio_private.h` credit Joerg Wunsch under BSD terms (`BSD3-13` for `fputc.c`). |

The same source tree contains a standalone AGPL build helper
(`scripts/GeneratePicolibcCrossFile.sh`) and GPL test files
(`test/printf-tests.c`, `test/testcases.c`). None is an input to this
firmware link.

### Compiler helpers and release scope

The two retained compiler-rt members implement [Arm EABI unsigned
division](https://github.com/llvm/llvm-project/blob/ab4b5a2db582958af1ee308a790cfdb42bd24720/compiler-rt/lib/builtins/arm/aeabi_uldivmod.S)
and [64-bit unsigned quotient and remainder](https://github.com/llvm/llvm-project/blob/ab4b5a2db582958af1ee308a790cfdb42bd24720/compiler-rt/lib/builtins/udivmoddi4.c).
Their input sections occupy 20 and 660 bytes respectively. Both sources
declare `Apache-2.0 WITH LLVM-exception`. Use the [compiler-rt notice
including its exceptions](https://github.com/llvm/llvm-project/blob/ab4b5a2db582958af1ee308a790cfdb42bd24720/compiler-rt/LICENSE.TXT).

The checked input list identifies the source and notice obligations of
the linked components for Hello. Distribution still needs a package
containing the applicable full license texts, source-specific credits
and the Cygnus acknowledgment alongside a hash-checked firmware image.
Admission must check that package after extraction. An ELF containing
non-loadable sections or a package that includes host tools or source
archives has a different set of contents to review.
