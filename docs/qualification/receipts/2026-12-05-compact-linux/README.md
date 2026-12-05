# Run the compact Logo console example on Linux x86-64

[Download compact-console-linux-x86_64.zip](compact-console-linux-x86_64.zip).
Extract it and run `./compact-console`. It runs on the Linux x86-64 system
call ABI and requires no installed Logo runtime or shared C library.

```sh
unzip compact-console-linux-x86_64.zip -d compact-logo
./compact-logo/compact-console
```

The five output lines are `5`, `40`, `007`, `9` and `done`, each terminated
by LF. The exit status is zero and stderr is empty. The original
[Logo program](https://github.com/CrispStrobe/CrispLogo/blob/6f1cf93fefc4dcd34c34fb2acd6a29a7fa8ea75b/tests/fixtures/compiler/compact-console.lgo)
shows why the third line keeps its two leading zeros. The quoted ticket
retains its spelling when printed, then supplies a numeric value to `SUM`.

| Artifact | Bytes | SHA-256 |
| --- | ---: | --- |
| Four-file ZIP | 28,822 | `cf8cba10289300cc954eda44e91ea03f7739dc79a8d22fecd67711af0b98c2df` |
| Static ELF, `compact-console` | 20,448 | `821cffc17f5d56b1cd4e4a95899a50b152bd8f6b0cb80183b2b98d55a9d833ce` |

## What was linked

Debian Clang 19.1.7 compiled the generated strict C89 with six musl headers.
LLD 19.1.7 linked the resulting object, three musl startup objects and
32 members of the musl 1.2.5 static library. It extracted zero members
from the compiler-rt builtins archive. The [link map](application.map)
and [ELF inspection](elf.txt) show the contributors and ELF64 x86-64
executable. There is no dynamic interpreter or dynamic section. The map,
object and binary have new hashes since the
[earlier build](../2026-12-04-compact/musl/README.md). The two builds used
the same reviewed provider and extracted the same archive members.

The ZIP contains the application with Unix mode 0755, the usage README,
the Logo MIT license including Nicholas J. Kain's x86-64 assembly notice,
and the upstream musl COPYRIGHT. The [source and notice ledger](../../../../examples/compiler/compact-linux-notices/README.md)
maps the musl archive members, startup files and headers to their source.
It also identifies GNU readelf and the build tools' host dependencies.
The [admission record](admission.json) pins this release's compiler source,
generated C, application object, map, ELF, notices and complete ZIP. The
[provider receipt](../2026-12-04-compact/musl/receipt.json) supplies the
unchanged package, header, tool and library identities. The displayed ELF
inspection omits readelf's trailing padding. The admission record hashes
its original bytes.

## Reproduce and verify

The [package workflow](../../../../.github/workflows/compact-linux-package.yml)
contains the Debian trixie amd64 setup, exact provider downloads, digests
and complete build commands. It checks out the compiler and program at
the revision recorded in `admission.json`, builds `logoc` and the native
interpreter there, and runs the current qualification script with
`--check-provider`. This keeps a historical package reproducible as the
compiler gains new features.

With the workflow's `replay/` and extracted provider still present, run
these commands from the repository root.

```sh
python3 scripts/package_compact_linux.py build --replay replay --output compact-console.zip
python3 scripts/package_compact_linux.py verify compact-console.zip
COMPACT_MUSL_REPLAY=replay python3 tests/test_compact_linux_package.py -v
```

Verification of a downloaded ZIP requires only Python and this checkout.
The build command also reads the actual files from both build directories.
It checks the generated C and object, the headers and linker inputs,
the normalized compiler trace, the LLD map and extraction ledger, the
ELF inspection, executable and stdout. It replaces the output ZIP only
after the complete archive matches its reviewed digest.

In two clean builds the generated C, object, ELF, map and output matched.
Both executables ran after relocation. The archive test then extracted
the packaged executable, preserved its Unix mode, moved it to a directory
named `relocated Größe` and compared its complete output and exit status
with the fixture oracle.

Substituting the system GCC `libgcc.a` for the unused compiler-rt archive
left the ELF byte-identical in the exploratory build. The pinned build
rejected that provider before creating its output directory. Package tests
also refused an edited linker record, a modified second ELF, altered
license or executable bytes, a changed mode and an extra archive member.
A denied rebuild preserved an existing verified ZIP. This qualification
covers the one generated application. Distribution of the host compiler
and of other generated programs needs its own inventory and replay.
