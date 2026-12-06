# Notices for the Linux x86-64 `logoc` compiler

The [linked-input inventory](linked-inputs.tsv) covers the 579,520-byte static
compiler with SHA-256 `4b87a5900a4f62b1eec51a856ae4fac81742f0c95970941ba35a1bc9a74d3e6c`.
The archive supplies the [project MIT license](../../../LICENSE) and
[NOTICES.txt](NOTICES.txt) alongside the executable. The [build and link
receipt](../../../docs/qualification/receipts/2026-12-05-logoc-linux/) records
its provider inputs and reproducible build.

## Reading the inventory

Each row identifies one input in LLD's `--trace`, the source used for it,
its source-file SHA-256 and the applicable notices. For an archive member,
`extraction_symbol` is the symbol that caused LLD to extract it. The linker
reported five driver objects, three startup objects, 59 members of
`liblogo_core.a`, three members of `liblogo_devices.a` and 151 members of
musl `libc.a`. The totals count both instances of `free.lo` and both of
`realloc.lo`. Their external API wrappers and `mallocng` implementations
have separate source files and extraction symbols. The link map shows text
from all four. `--gc-sections` can discard individual sections from any
extracted member.

`CrispLogo/` paths are relative to the source checkout, `generated/` to a
clean build tree and `musl/` to the patched source described below.
`crt1.c` also includes `arch/x86_64/crt_arch.h`. For musl object names,
the upstream Makefile gives x86-64 implementations precedence over generic
sources and selects the `mallocng` allocator. The [packager](../../../scripts/package_logoc_linux.py)
compares the actual link inputs and extraction symbols against the inventory.

## Code and data carried in the compiler

| Linked input | Content and attribution |
| --- | --- |
| `compiler/emit.c.o`, `compact.c.o`, `js_emit.c.o` | The [embedding script](../../../compiler/embed_runtime.cmake) stores the C99, compact C89 and JavaScript runtime sources and the project MIT grant inside `logoc`. The C99 emitter also stores the number formatter, N-notation parser and PCG code and grant. It emits the PCG text for programs using the seeded generator. |
| `random.c.o` and `emit.c.o` | The [PCG32 header](../../../third_party/pcg/README.md) credits Melissa O'Neill and contributors for 2014–2019. The separate MIT grant carries the 2014–2017 attribution. Both are in the distributed notices. |
| `primitives_turtle.c.o` | The link map retains `palette_24bit`. Slots 16–175 come from Tailwind CSS 3.4.17 and carry its [MIT grant](../../../third_party/tailwindcss/LICENSE). |
| `help_data.c.o` and `phonemes.c.o` | The help data is generated from the [MIT-licensed reference](../../../reference/Pico_Logo_Reference.md). The [speech implementation](../../../core/phonemes.h) credits the letter-to-sound rules in U.S. Naval Research Laboratory Report 7948 (1976). |
| `console.c.o`, `io.c.o`, `stream.c.o` | These project sources are the three device archive members in the link. Ninja compiled the littlefs sources and adapters for that archive. Only those unselected objects included the littlefs headers. |

The archive delivers a tool that emits new source files. The extracted executable
contains the runtime texts available to its emitters. The compiler's static
musl objects stay in the compiler. A user building generated C selects the
C toolchain, libraries and host sources for that application.

## musl provider and source review

The [Debian source descriptor](https://deb.debian.org/debian/pool/main/m/musl/musl_1.2.5-3.1~deb13u1.dsc)
identifies both source archives. The review applied `debian/patches/series`
to musl 1.2.5 before computing the source hashes. In particular, Debian's
smoothsort correction is present in the reviewed `src/stdlib/qsort.c`.

| Input | SHA-256 |
| --- | --- |
| `musl-dev_1.2.5-3.1~deb13u1_amd64.deb` | `a3f7d47e452129bb65aae201d6c115abf4d5d3efb136b38b7c6b4fa03ec065e9` |
| `musl_1.2.5-3.1~deb13u1.dsc` | `972970614ed9159b04343b7f85bdf16f565b4a903f05d97e57dc730c7b0b8066` |
| `musl_1.2.5.orig.tar.gz` | `a9a118bbe84d8764da0ea0d28b3ab3fae8477fc7e4085d90102b8596fc7c75e4` |
| `musl_1.2.5-3.1~deb13u1.debian.tar.xz` | `46fdfb271edc2f035d8d4063ff2e299734409693e781e69e4b77e0a9a495072e` |

All 26 musl headers in the compile receipt matched their source bytes,
including `stdio.h` with Debian's `renameat2` declarations. The generated
`bits/alltypes.h` matched `sed -f tools/mkalltypes.sed` applied to
`arch/x86_64/bits/alltypes.h.in` and `include/alltypes.h.in` in that order.
The upstream `COPYRIGHT` in the distributed notices includes musl's MIT
terms and its permission for public headers and startup files.

The math functions are in `libc.a`. The separate `libm.a` supplied for
`-lm` is an empty archive. The file-specific notices cover the SunPro and
SunSoft routines, the 2004 tangent kernel, Arm's exponential/logarithm/power
code and table headers, Valentin Ochs's smoothsort and Nicholas J. Kain's
x86-64 setjmp, longjmp and thread setup sources. LLD received compiler-rt's
builtins archive and extracted zero members. Clang, LLD, CMake, Ninja and
readelf are build or inspection tools.
