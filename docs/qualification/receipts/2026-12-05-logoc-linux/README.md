# Standalone Logo compiler for Linux x86-64

This is the historical 5 December package. The [14 December
package](../2026-12-14-logoc-linux/README.md) includes the later compiler
changes and native MCS-51 emission.

[Download logoc-linux-x86_64.zip](logoc-linux-x86_64.zip). Extract the four
files together. The static compiler translates a Logo file to C99, compact
C89 or JavaScript. To build and run a native C application, install a C
compiler such as GCC or Clang.

```sh
unzip logoc-linux-x86_64.zip -d crisplogo
echo 'print sum 20 22' > answer.lgo
./crisplogo/logoc answer.lgo -o answer.c
cc -std=c99 answer.c -lm -o answer
./answer
```

The output is `42`. Use `--target c89` for the compact subset or
`--target js` for a JavaScript module. The [compiler
guide](../../../LOGO-COMPILER.md) documents each target's language coverage.

| Artifact | Bytes | SHA-256 |
| --- | ---: | --- |
| Four-file ZIP | 595,472 | `dc5c7f6e75340bdde34c3aee880561dbe2b8432cd6e38edd6ef7e4a8c80518f5` |
| Static Linux x86-64 ELF | 579,520 | `4b87a5900a4f62b1eec51a856ae4fac81742f0c95970941ba35a1bc9a74d3e6c` |

## Build and execution

The [release record](admission.json) pins the compiler source at
[`c9e996c`](https://github.com/CrispStrobe/CrispLogo/tree/c9e996c8bcead7f13db3012e3ccb35320c9dcf24).
Clang 19.1.7 built the ordinary CMake `logoc` target with the pinned musl
1.2.5 headers. LLD 19.1.7 linked the static ELF. GNU ar and ranlib created
the intermediate project archives. GNU readelf inspected the final ELF,
which runs on the Linux x86-64 system call ABI. The [notice
inventory](../../../../examples/compiler/logoc-linux-notices/README.md) maps
each of the 221 direct and extracted inputs to its source and required notices.
The four shipped files are `logoc` (0755), `LICENSE`, `NOTICES.txt` and
`README.txt` (0644).

Two clean builds produced identical ELF files, and packaging their checked
results reproduced the ZIP. Repeating the builds from a source checkout
under a different path containing spaces and non-ASCII characters reproduced
the [complete receipt](receipt.json). Debian CMake 3.31.6 with Ninja 1.12.1
and CMake 4.5.1 with Ninja 1.13.2 produced the same receipt.

| Execution check | Observed result |
| --- | --- |
| Each independently built compiler, moved before execution | The PLE fixture compiled to C99 and its executable printed `Hello, World!` followed by LF. |
| Compiler extracted from the ZIP, moved to a Unicode directory, using the [reviewed source archive](../2026-12-04-mit-source/pico-logo-example-sources.zip) | The emitted C for `samples/hello`, saved as `hello.lgo`, matched an independently built GCC-hosted `logoc` byte for byte (SHA-256 `d7da73c7703ea8e409d643900a858726d49b422ae806e7dffceea62652d866b3`). Its native executable printed `Hello from Pico Logo` followed by LF. |
| Eleven archived programs through each of the three compiler targets | All 33 combinations matched the reference compiler in status, diagnostics and emitted bytes or absence of output. C99 accepted Hello, Square, Stars and Parcel. JavaScript accepted Hello and Square. Compact C89 rejected all eleven. |
| Dedicated [compact-console fixture](../../../../tests/fixtures/compiler/compact-console.lgo) | Both compilers emitted the same C89. The application printed `5`, `40`, `007`, `9` and `done` on separate lines. |
| Package and provider checks | An extra file, altered executable, changed mode, edited receipt and substituted second executable failed verification. A failed rebuild preserved the existing ZIP. Substituting the host glibc archive for the pinned compiler runtime was rejected before the build directory was created. |

## Verify or reproduce

Verify a download against this checkout with Python 3:

```sh
python3 scripts/package_logoc_linux.py verify --release 2026-12-05 logoc-linux-x86_64.zip
```

The [Linux package workflow](../../../../.github/workflows/compact-linux-package.yml)
contains the Debian package pins, downloads and build commands. It checks out
the compiler source revision separately and passes the pinned Clang, LLD,
musl, compiler-rt and readelf files to the [qualification
script](../../../../scripts/qualify_logoc_musl.py). With its
`historical-logoc-replay/` directory available, reproduce the archive and
compare its bytes from the repository root:

```sh
python3 scripts/package_logoc_linux.py build --release 2026-12-05 \
  --replay historical-logoc-replay --output rebuilt.zip
python3 scripts/package_logoc_linux.py verify --release 2026-12-05 rebuilt.zip
cmp rebuilt.zip docs/qualification/receipts/2026-12-05-logoc-linux/logoc-linux-x86_64.zip
```

The replay preserves the [compile commands](compile.json), [driver
trace](driver.trace), [source identities](sources.json), [expanded link
command](link.json), [link trace](link.trace), [archive extraction
ledger](members.tsv) and [full linker map](link.map.gz). Decompress the map
with `gzip -dc link.map.gz` to reproduce its original bytes. The [ELF
inspection](elf.txt) omits trailing display padding. The receipt pins the
unmodified readelf output and all 26 musl header hashes.
