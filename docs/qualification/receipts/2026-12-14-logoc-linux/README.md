# Standalone Logo compiler for Linux x86-64

[Download logoc-linux-x86_64.zip](logoc-linux-x86_64.zip) (636,448 bytes).
Extract the four files together. This static compiler emits C99, compact
C89, JavaScript and MCS-51 firmware C. It includes the integrated compiler
through [d61cc856](https://github.com/CrispStrobe/CrispLogo/commit/d61cc85673d84bf5166a7f2f53dd5d7c0f408cef),
including the recent JavaScript WRAP, Stars and WHILE work, with optional
CrispLib providers disabled.

## Use the compiler

```sh
unzip logoc-linux-x86_64.zip -d crisplogo
echo 'print sum 20 22' > answer.lgo
./crisplogo/logoc answer.lgo -o answer.c
cc -std=c99 answer.c -lm -o answer
./answer
```

The output is `42`. The compiler runs without the checkout, a Logo
installation or shared C libraries. Building generated C applications
requires a separate C compiler. Use `--target js` for a standalone ES module,
`--target c89` for the compact profile, and `--target mcs51` for the integer
firmware profile. The profiles accept different language subsets; see the
[compiler guide](../../../LOGO-COMPILER.md) and
[MCS-51 guide](../../../COMPACT-C89.md#mcs-51-firmware).

The MCS-51 checks here establish emission from the extracted package and
execution of that generated C on Linux. Firmware builds, simulator or
physical-board execution and optional circuit providers have separate
qualification tasks. The [browser compiler](../2026-12-14-browser-compiler/README.md)
continues to expose C89, C99 and JavaScript.

| Artifact | Bytes | SHA-256 |
| --- | ---: | --- |
| Four-file ZIP | 636,448 | `11f79b289b56f36230cf832aeb1c0bdfd03c70e00abfe832074b77ed4fc82e28` |
| Static Linux x86-64 ELF | 620,496 | `ba3bc534e0879618fb3d8caba408d35174c14291a80f9fba7521f7d60d5debde` |

The four members are `logoc` (0755), `LICENSE`, `NOTICES.txt` and `README.txt`
(0644). Their individual sizes, hashes and modes are retained in
[acceptance.json](acceptance.json). The archive README and notices retain
their historical bytes; this record describes the expanded compiler.

## Reproducible build and linked inputs

The [admission record](admission.json) pins source revision
`d61cc85673d84bf5166a7f2f53dd5d7c0f408cef` and tree
`b5a29c894048d6d3a9d56bc781273c2107826e95`.
Clang 19.1.7 built the ordinary CMake `logoc` target with the reviewed
musl 1.2.5 headers. LLD 19.1.7 linked the static ELF. CMake 4.5.1 and Ninja
1.13.2 drove the local build; GNU ar/ranlib created intermediate archives,
and GNU readelf inspected the result. The [build environment](build-environment.json)
records package, tool, shared compiler-library and independent GCC oracle
identities. These build tools are outside the delivered archive.

Two fresh build directories from a clean checkout reproduced every file
listed in [receipt.json](receipt.json), including the ELF, objects,
libraries, normalized commands, dependencies, link ledger and map.
Packaging each executable with the same three accompanying files produced
the identical ZIP. Each build's compiler also emitted and ran Hello after
being moved to a directory containing spaces and Unicode.

The [refreshed inventory](linked-inputs.tsv) accounts for **222** direct and
extracted linker inputs: six compiler objects, three startup objects,
59 members of `liblogo_core.a`, three of `liblogo_devices.a` and 151 musl
members. The additional input since December 5 is the project-MIT
`compiler/mcs51.c.o`. Every project/generated source hash is refreshed
against [sources.json](sources.json). The musl sources, extraction symbols
and required notices are unchanged from the
[reviewed provider and notice analysis](../../../../examples/compiler/logoc-linux-notices/README.md).
The duplicate `free.lo` and `realloc.lo` extractions retain their distinct
symbols and source mappings. No compiler-rt builtins were extracted.

The emitted runtimes are also compiler data. `sources.json` records the
embedded C99/compact/JavaScript support, C99 word and sequence helpers,
number formatting, PCG code and complete license inputs. The project,
PCG, palette and musl notices remain in the shipped `NOTICES.txt`.
The ELF has no interpreter or dynamic section; its host dependency is the
Linux x86-64 system-call ABI.

The retained evidence includes [compile commands](compile.json),
[driver trace](driver.trace), [26 header identities](headers.json),
[expanded link command](link.json), [link trace](link.trace),
[extraction ledger](members.tsv), [link map](link.map.gz) and
[ELF inspection](elf.txt). Decompress the map with `gzip -dc link.map.gz`.
The displayed ELF inspection removes trailing whitespace; the receipt
authenticates the original readelf output.

## Extracted-package acceptance

The [replay script](../../../../scripts/qualify_logoc_linux_package.py)
verifies the package, extracts and moves it to `Werkzeuge für Logo`, then
compiles in a separate `Logo 程式` directory. The original installation
directory is absent. It compares with an independently GCC-built `logoc`
and uses the native interpreter plus explicit transcripts for execution.

All eleven [reviewed source files](../2026-12-04-mit-source/pico-logo-example-sources.zip)
were passed unchanged through the three general compiler profiles. All
33 combinations matched in status, exact diagnostic bytes and generated
source. Every refusal preserved a previous destination file.

| Profile | Identical generated files | Identical positioned refusals |
| --- | ---: | ---: |
| C99 | 5 | 6 |
| JavaScript | 4 | 7 |
| Compact C89 | 0 | 11 |

Three generated applications compiled with strict host C warnings and
matched both the interpreter and fixed expected output: rich-C99 Hello,
the compact-console fixture, and MCS-51 integer control flow with ordered
reporter effects. Two additional MCS-51 refusals preserved prior output
and exact authored positions. A separate package test checks MCS-51
emission and execution even when the independent oracle variables are absent.
[All observations and identities](acceptance.json).

All [85 native CTest targets](native-tests.json) and all
[10 package regression tests](tests.txt) passed.
Package tests cover the inventory/modes, altered payloads, extra members,
wrong release selection, changed build receipts, a substituted second
executable and preservation of existing archives/reports on failure.
Fresh historical builds also reproduced the original
[5 December ZIP](../2026-12-05-logoc-linux/README.md) byte for byte.

The [hosted replay](../2026-12-14-logoc-linux-hosted/README.md) independently
reproduced both compiler archives and complete build receipts. Its original
acceptance report, package test output and artifact identities are retained.
PR #104's distribution, host CI and hexadecimal-provider workflows passed.

## Verify or reproduce

Verify this download from the repository root with Python 3:

```sh
python3 scripts/package_logoc_linux.py verify logoc-linux-x86_64.zip
```

The [package workflow](../../../../.github/workflows/compact-linux-package.yml)
contains the exact source checkouts and provider downloads. It rebuilds
both the historical and current compilers, checks every pinned package
digest and retains the original hosted build and acceptance receipts.
The current compiler checkout is `release-logoc`; its two musl builds are
in `logoc-replay`. With those directories available:

```sh
python3 scripts/package_logoc_linux.py build --replay logoc-replay --output rebuilt-logoc.zip
python3 scripts/package_logoc_linux.py verify rebuilt-logoc.zip
cmp rebuilt-logoc.zip docs/qualification/receipts/2026-12-14-logoc-linux/logoc-linux-x86_64.zip
LOGOC_MUSL_REPLAY=logoc-replay LOGOC_REFERENCE=release-logoc/build-host/logoc \
  LOGO_ORACLE=release-logoc/build-host/logo LOGOC_PACKAGE_REPORT=logoc-acceptance.json \
  python3 tests/test_logoc_linux_package.py -v
```

To repeat acceptance without rebuilding the static package, build `logo`
and `logoc` from the pinned source with the ordinary host preset and run:

```sh
python3 scripts/qualify_logoc_linux_package.py \
  --reference release-logoc/build-host/logoc --oracle release-logoc/build-host/logo \
  --output logoc-acceptance.json
```

The [historical package](../2026-12-05-logoc-linux/README.md) remains available.
Use `--release 2026-12-05` on the packager's `build` or `verify` subcommand
to select its original admission record and linked-input inventory.
