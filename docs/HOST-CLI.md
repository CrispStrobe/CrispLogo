# Native host CLI and minimal package

The host build executes Logo programs as a native **text interpreter**. The
portable CLI is the first implemented part of [CL01](CRISPLOGO-PLAN.md).
It does not provide the PicoCalc graphics, audio or editor, a WASM/browser
adapter, or a Logo-to-native compiler.

## Build

A C compiler, CMake, Ninja and the existing help-generator shell tools are
enough for the host preset; the Pico SDK is not needed.

```sh
cmake --preset=host
cmake --build --preset=host
```

The first qualification is on Linux x86-64. macOS, Windows, other CPU
architectures and graphical packages remain separate planned qualifications.
The current host storage implementation uses POSIX facilities.
See the [2026-12-03 qualification record](qualification/2026-12-03-portable-host.md)
for the exact source, environment, test results and package hashes.

## Execute source

```sh
./build-host/logo examples/portable/hello.lgo
./build-host/logo --eval 'print sum 20 22'
printf 'repeat 3 [print repcount]\n' | ./build-host/logo --batch
./build-host/logo --help
```

Pass `--` before a filename beginning with a dash:

```sh
./build-host/logo -- -lesson.logo
```

With **no arguments**, the existing REPL remains available, including its
recovering error behavior and `/Logo/startup` handling. Explicit file,
`--eval` and `--batch` modes do not load an ambient startup file and do not
print prompts, banners or procedure-definition confirmations.

| Exit status | Meaning |
| --- | --- |
| `0` | Source completed successfully |
| `1` | Source open/read error, parse/evaluation error, unsupported interactive operation, or output failure |
| `2` | Invalid command-line arguments |

Program output goes to stdout. Uncaught errors go to stderr with the source
name and physical line (the beginning of an accumulated multiline unit).
Execution stops after the first uncaught error. A Logo `catch "error` can
still handle an error normally. An uncaught `throw`, including `"toplevel`,
fails a batch run instead of restarting a REPL. A bare reported value is an
error, as it is in the ordinary REPL.

The CLI is not a sandbox: explicitly executed Logo file operations can read
or change files using the host adapter and the process's permissions. Batch
relative paths resolve against the process working directory, independently
of where the source file lives. Running an external program should use a
working directory appropriate for that program.

## Source input and program input

File and expression modes keep stdin available to the program. For example:

```sh
printf 'Chris\n' | ./build-host/logo --eval 'print readword'
```

`--batch` uses stdin for **source**, so runtime console reads see EOF. Thus
`readword` cannot consume a subsequent source instruction as input. Use a
source file or `--eval` for a program that needs stdin data.

`PAUSE` and `STEP` are interactive debugger operations and fail in explicit
batch modes before reading input. Ordinary interpreted procedure calls,
recursion, dynamic scope, lists, `RUN` and caught errors retain the core's
semantics. No concurrent or reentrant session API is claimed.

## Input limits and diagnostics

For program input, `readword` and `rw` accept up to 255 bytes of text per
word, excluding LF or CRLF. This also applies to a final line without a
terminator. A longer word raises Logo error 74, `READWORD input exceeds 255
bytes`. If the program catches the error, its next read starts on the next
line. A blank line returns an empty word. EOF before any input returns an
empty list.

Native `readlist` accepts a physical line of up to 1,023 text bytes. A
longer line raises error 76. Both `readlist` and `readword` raise error 75
(`NUL byte in text input`) on an embedded zero byte, including one found
while discarding an oversized line. After a catch, the next read starts
after the LF or CRLF, or sees EOF if the file ended there. On a redirected
file, `readpos` includes every consumed byte. Use `readchar` or `readchars`
to read individual bytes including zero.

The interactive prompt also checks its full 255-byte source line. A NUL or
an oversized line cancels the current input, including a pending procedure
definition or bracketed expression. The next physical line starts at a fresh
prompt. `load` and `pofile` close a file on a malformed text chunk.
`editfile` reports the error before starting the editor or saving the file.

The batch reader uses the existing 255-byte physical-line limit (excluding
LF/CRLF) and 4096-byte multiline/procedure buffer capacity, including the
terminator and procedure-closing reserve. Long source must be split across
appropriate physical lines. Logo's `LOAD` applies the same 255-byte limit.
An oversized line raises Logo error 73 (`Source line too long`) before any
part of that line runs. Earlier complete instructions have already run.
An unfinished replacement definition leaves the previous definition available.

Embedded NUL, too-long input, read failures, unmatched delimiters and EOF
inside an unfinished procedure/list/parenthesized expression fail explicitly.
Newlines are preserved in accumulated expressions so a semicolon comment
cannot swallow the following source line. Parentheses inside list data
remain valid. Existing language limitations in [the bug tracker](bugs.md)
and the reference still apply; this CLI is not a new dialect.

## Package only the admitted runtime

```sh
python3 scripts/package_host.py build \
  --binary build-host/logo \
  --output dist/pico-logo-linux-x86_64.tar.gz
python3 scripts/package_host.py verify dist/pico-logo-linux-x86_64.tar.gz
```

`build` packages the **already-built supplied executable**. It does not
compile it and refuses to replace an existing output. The archive is
deterministic for identical payload and source-checkout metadata. It contains
eight files.

| Path | Purpose |
| --- | --- |
| `bin/logo` | Linux x86-64 text interpreter |
| `licenses/pico-logo-MIT.txt` | Original MIT license notice |
| `licenses/tailwindcss-MIT.txt` | Tailwind Labs notice for the colour table compiled into the turtle primitives |
| `licenses/pcg-MIT.txt` | Melissa O’Neill and PCG Project contributors’ notice for random number generation |
| `licenses/littlefs-BSD-3-Clause.txt` | Bundled littlefs notice |
| `examples/hello.lgo` | Original minimal MIT example |
| `README.md` | Package usage and actual host requirements |
| `manifest.json` | Payload hashes, sizes, modes, source metadata and ELF dependency metadata |

The separate `./dist.sh` source ZIP contains the reviewed device programs and their MIT notice.

The verifier checks the fixed inventory, regular-file types and modes,
payload hashes, exact reviewed notice texts and ELF target metadata. It
rejects unapproved, missing, duplicate, symlink or traversal members. It also
accepts an extracted package directory:

```sh
mkdir extracted
tar -xzf dist/pico-logo-linux-x86_64.tar.gz -C extracted
python3 scripts/package_host.py verify extracted
./extracted/bin/logo extracted/examples/hello.lgo
```

Verify an archive before extracting it. Its manifest is integrity metadata;
authenticate the archive using the external SHA-256 from the relevant trusted
build or release record. Checkout revision and binary hash do not by
themselves prove the executable was built from that revision; the manifest
states that explicitly. The qualification run ties the real build and tested
package together.

The initial binary dynamically uses the host's Linux loader, libc and libm.
Those system libraries are recorded from the ELF file and are **not shipped**
in the archive. This is not a statically self-contained binary, a complete
toolchain/system-library license audit, or a minimum-glibc portability claim.

## Generated native help

The current executable embeds HELP from the [fork-authored reference](../reference/Pico_Logo_Reference.md). Older binary receipts identify the help and code of their original revisions. Rebuild the interpreter and package it from the same source revision to ship the revised help, palette notice and PCG implementation. See the [runtime provenance record](qualification/2026-12-04-runtime-notices.md).

## Verification

```sh
cmake --preset=tests
cmake --build --preset=tests
ctest --preset=tests
tests/e2e/run_e2e.sh
python3 tests/test_host_cli.py build-host/logo
python3 tests/test_package_host.py --binary build-host/logo -v
python3 scripts/check_reference_anchors.py
```

The full native suite protects the existing interpreter and board-facing
contracts. Golden scripts preserve the no-argument REPL. Independent process
tests exercise explicit CLI success, failures, source/input isolation and
limits; package tests extract, relocate and execute the real artifact and
inject invalid contents. CI performs the same host checks before packaging.

## Reusable hosted execution

Explicit file/eval/batch modes now use the
[serial session API](HOST-SESSIONS.md). Their command-line syntax, exit codes,
stdin separation and no-startup-file behavior stay as described above. The
CLI does not impose the library's optional poll/time/output limits by default.
The no-argument REPL keeps its interactive, recovering workspace lifecycle.
See the [session qualification receipt](qualification/2026-12-03-host-sessions.md)
for the combined native and actual-process regressions.
