# Compact console on Linux x86-64 with static musl

The [original fixture](../../../../../tests/fixtures/compiler/compact-console.lgo)
ran as a native static ELF on Linux x86-64. Two clean builds using
[reconciled implementation fdba3a0](https://github.com/CrispStrobe/pico-logo/commit/fdba3a0ad9b6029d899b324254c4b85fbb482383)
produced identical C, object, link map and executable. Each executable was
moved to a directory named `relocated Größe` and run there. Both wrote
`5\n40\n007\n9\ndone\n`, matching the file interpreter, with exit status
zero and empty stderr.

| Strict C89 application build | ELF bytes | Extracted musl members |
| --- | ---: | ---: |
| Earlier compact runtime using printf/fprintf | 36,856 | 45 |
| Compact integer output and diagnostic writer | 20,448 | 32 |

The earlier executable had SHA-256
`afdc3501eeb541b783744fedb17209cc2168f46c63e5169dfda75b600118fc81`.
The comparison used the same fixture filename, flags, tools, libc and startup
objects. Calling `fputs` and `fputc` for decimal output allowed LLD to omit
the general format parser, floating conversions and wide-character output.
The final ELF has SHA-256
`e448d507e1ab4c16dba59854f8c47f14139157900bd83b43ffdeb083bcf7d408`.

## Link and tool inputs

Debian Clang 19.1.7 compiled the source with `-std=c89 -pedantic-errors
-Wall -Wextra -Werror` using only the supplied musl include directory. Debian LLD 19.1.7
linked the resulting `application.o` directly with musl 1.2.5 startup
objects `crt1.o`, `crti.o`, `crtn.o` and 32 members of musl's `libc.a`.
It examined the explicitly supplied compiler-rt builtins archive and
extracted zero members. Readelf observed an ELF64 little-endian x86-64
executable with no program interpreter or dynamic section. The generated
application needs the Linux x86-64 system call ABI.

The [map](application.map) identifies the sections and symbols from each
linked object. The [extraction ledger](members.tsv) names the symbol that
caused each member to be selected. The [input trace](link.trace),
[compiler driver trace](driver.trace) and [ELF inspection](elf.txt) capture
the remaining build evidence. Two path prefixes in the driver trace and
tool paths in the [receipt](receipt.json) are replaced by placeholders.

The receipt gives SHA-256 identities for the generated C, object, ELF,
stdout, linked inputs, six headers, provider tools and seven Debian provider
packages. The startup objects, headers and libc came from
`musl-dev 1.2.5-3.1~deb13u1`. The compiler-rt archive came from
`libclang-rt-19-dev 1:19.1.7-3+b1`. Clang and LLD on the build machine
dynamically used host libraries including glibc, libstdc++ and libgcc_s.
GNU readelf 2.44 inspected the linked result. CL00.1 tracks the outstanding
per-input notice review and the release admission checks for any executable
or toolchain package.

## Replay

Use the host build's `logoc` and `logo`. Point `MUSL_PROVIDER` at the
extracted Debian provider's `usr` directory. Supply a new output directory.
The script checks the expected 16 bytes, reconciles the linker ledgers,
checks ELF properties and compares the two builds. The recorded package,
input and executable hashes identify this specific provider and result.

```sh
python3 scripts/qualify_compact_musl.py \
  --logoc build-host/logoc --oracle build-host/logo \
  --clang "$MUSL_PROVIDER/lib/llvm-19/bin/clang" \
  --lld "$MUSL_PROVIDER/lib/llvm-19/bin/ld.lld" \
  --musl-root "$MUSL_PROVIDER" \
  --builtins "$MUSL_PROVIDER/lib/llvm-19/lib/clang/19/lib/linux/libclang_rt.builtins-x86_64.a" \
  --readelf /usr/bin/readelf --output compact-musl-replay
```

The checked-in ELF inspection omits trailing display padding from readelf.
