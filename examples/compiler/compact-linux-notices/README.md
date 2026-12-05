# Notices for the compact Linux x86-64 application

This review covers the executable generated from
[compact-console.lgo](../../../tests/fixtures/compiler/compact-console.lgo).
The reviewed ELF has SHA-256
`821cffc17f5d56b1cd4e4a95899a50b152bd8f6b0cb80183b2b98d55a9d833ce`.
Two texts accompany it.

- [CrispLogo-MIT.txt](CrispLogo-MIT.txt) retains the MIT terms and both Logo
  copyright notices from the generated C89 source. The fixture and the
  [embedded runtime](../../../compiler/compact_runtime.h) credit the Pico
  Logo fork contributors. The generated source also carries the repository's
  notice for Blair Leduc. The file preserves the separate, dated MIT
  attribution on musl's x86-64 thread setup routine.
- [musl-COPYRIGHT](musl-COPYRIGHT) reproduces the musl 1.2.5 upstream
  `COPYRIGHT` file byte for byte. It includes Rich Felker and the contributors,
  the MIT terms, and the additional permission for public headers and startup
  sources. Its upstream list of third-party components covers musl as a whole.
  The table below identifies the components present in this executable.

## Source and binary providers

Debian supplied the startup files, static library and compiler headers in
`musl-dev_1.2.5-3.1~deb13u1_amd64.deb`, SHA-256
`a3f7d47e452129bb65aae201d6c115abf4d5d3efb136b38b7c6b4fa03ec065e9`.
The upstream tarball and Debian patches were extracted before checking source
paths and notices. The public `stdio.h` matches the Debian-patched copy.
The patch adds GNU-extension declarations for `renameat2`. The application
uses standard C89 and links no `renameat2` member.
[Package sources](https://sources.debian.org/src/musl/1.2.5-3.1~deb13u1/)
· [Debian copyright](https://sources.debian.org/src/musl/1.2.5-3.1~deb13u1/debian/copyright/)
· [Upstream copyright](https://git.musl-libc.org/cgit/musl/tree/COPYRIGHT?h=v1.2.5).

| Reviewed source input | SHA-256 |
| --- | --- |
| [Debian source descriptor](https://deb.debian.org/debian/pool/main/m/musl/musl_1.2.5-3.1~deb13u1.dsc) | `972970614ed9159b04343b7f85bdf16f565b4a903f05d97e57dc730c7b0b8066` |
| [Upstream source tarball](https://deb.debian.org/debian/pool/main/m/musl/musl_1.2.5.orig.tar.gz) | `a9a118bbe84d8764da0ea0d28b3ab3fae8477fc7e4085d90102b8596fc7c75e4` |
| [Debian packaging and patches](https://deb.debian.org/debian/pool/main/m/musl/musl_1.2.5-3.1~deb13u1.debian.tar.xz) | `46fdfb271edc2f035d8d4063ff2e299734409693e781e69e4b77e0a9a495072e` |

## Linked and compiled inputs

The LLD extraction ledger and map identify 32 `.lo` members from
`libc.a`. The musl Makefile gives an x86-64 assembly source precedence over
the generic C implementation where both exist. For the first nine rows,
each name is both the archive member stem and the source filename stem.

| musl source files | Members or other inputs | Coverage |
| --- | --- | --- |
| `src/env/*.c` | `__environ`, `__init_tls`, `__libc_start_main`, `__stack_chk_fail` | musl MIT |
| `src/errno/*.c` | `__errno_location` | musl MIT |
| `src/exit/*.c` | `_Exit`, `exit` | musl MIT |
| `src/internal/*.c` | `defsysinfo`, `libc`, `syscall_ret` | musl MIT |
| `src/stdio/*.c` | `__lockfile`, `__overflow`, `__stdio_close`, `__stdio_exit`, `__stdio_seek`, `__stdio_write`, `__stdout_write`, `__towrite`, `fflush`, `fputc`, `fputs`, `fwrite`, `ofl`, `stderr`, `stdout` | musl MIT |
| `src/string/*.c` | `strcmp`, `strlen` | musl MIT |
| `src/string/x86_64/*.s` | `memcpy` | musl MIT, x86-64 port |
| `src/thread/*.c` | `__lock`, `default_attr` | musl MIT |
| `src/thread/x86_64/*.s` | `__set_thread_area` | Explicit 2011–2012 Nicholas J. Kain MIT notice |
| `src/unistd/lseek.c` | `lseek.lo` | musl MIT |
| `crt/crt1.c` and `arch/x86_64/crt_arch.h`, `crt/x86_64/crti.s`, `crt/x86_64/crtn.s` | `crt1.o`, `crti.o`, `crtn.o` | musl MIT and explicit startup attribution permission |
| `include/` public headers | `features.h`, `limits.h`, `stdio.h`, `stdlib.h`, `string.h`, generated `bits/alltypes.h` | musl MIT and public-header attribution permission. The generated file matched the result of musl's `tools/mkalltypes.sed` on `arch/x86_64/bits/alltypes.h.in` and `include/alltypes.h.in`. |

The selected `memcpy` uses the x86-64 assembly implementation and `strlen`
uses the generic C implementation. Neither source carries a separate notice.
The thread setup assembly carries Nicholas J. Kain's dated notice in its
first line. The map includes no math, crypt, regex, smoothsort, Arm assembly
or Debian-added FTS member. All three startup objects and all 32 members
are visible in the extraction trace or map. The
[previous compact link ledger](../../../docs/qualification/receipts/2026-12-04-compact/musl/members.tsv)
has the same selection.

## Build and host inputs

`logoc` generates the program. The native file interpreter supplies the test
oracle. Debian Clang and LLD 19.1.7 (LLVM, Apache-2.0 with LLVM Exceptions)
compile and link it. LLD received `libclang_rt.builtins-x86_64.a` but
extracted zero members. GNU readelf 2.44 (Binutils, GPLv3+) inspects the
completed ELF. Debian uses GCC to build the musl provider objects. Host
libraries such as glibc, libstdc++ and libgcc_s support build tools.
The application archive ships the executable and its notices. The ELF runs
against the Linux x86-64 system call ABI and has no dynamic interpreter or
runtime library dependency.
