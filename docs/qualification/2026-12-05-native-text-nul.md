# B124 · Native text input at an embedded NUL

[PR #58](https://github.com/CrispStrobe/CrispLogo/pull/58) targets the
[READWORD overflow repair in #52](https://github.com/CrispStrobe/CrispLogo/pull/52).
The implementation is pinned at
[`907c2e3`](https://github.com/CrispStrobe/CrispLogo/commit/907c2e3c26de3fa8e58920acfe75e862fc56e5c2)
and the complete process and Wasm regressions at
[`08810be`](https://github.com/CrispStrobe/CrispLogo/commit/08810bea330c545bf53366d2597ba916d3e3e9c5).

## Reproduce the file-cursor failure

Create an eight-byte file and run this Logo program in the same directory.

```sh
printf 'x\000y\nnext\n' > input.bin
```

```logo
open "input.bin
setread "input.bin
catch "error [print readword]
print first error
print readpos
print readword
```

On the fixed native host this prints `75`, `4` and `next` on separate lines.
The original host on `da5e7d8` returned `x` on its first read. A second
read returned an empty word. The position after each read was 1. Native
stdio consumed the entire record, but the file adapter advanced the Logo
cursor using the C string length before NUL.

Both native text reporters now consume the failed record and preserve the next
one. The reader polls for Stop while discarding successive chunks. A NUL
encountered during that discard takes precedence over a length error. On
stdin and redirected files the native text limits are 255 bytes for a word
and 1,023 for a list, excluding LF or CRLF. The file tests check exact byte
positions and exercise NUL separately through the character readers.

## Observations

| Entry point | Before | With the repair |
| --- | --- | --- |
| File and piped stdin, `READWORD` and `READLIST` | A malformed record could print its prefix and report success. | An uncaught NUL reports error 75 on the calling source line. After a catch, the next read returns the following record or EOF. |
| Native prompt | A command prefix could execute, or the next input could be taken into an unfinished definition. | The prompt discards the rejected input and any pending expression or definition, then reads the next physical line. |
| `LOAD` and `POFILE` | The process could loop on the same file position. | The file closes on the malformed chunk. Earlier complete lines stay effective. A failed replacement definition preserves the old procedure and skips the file's startup callback. |
| `EDITFILE` | A mock editor received partial contents and saved 12 replacement bytes over the file. | The editor never starts. The test checks the original bytes, including the NUL, and that the stream closed. |
| Raw Wasm ABI, supplied input pointer and byte count | The #52 Wasm returned success for the malformed word. | Both reporters produce the positioned diagnostic. Catching error 75 preserves the following line. |

The public JavaScript session checks source and input before it creates a
worker and rejects NUL at that interface. The Wasm ABI regression supplies
the counted bytes directly. The three browser replays exercise the public
runtime's existing 13 scenarios in each engine.

## Verification

| Local run | Passed |
| --- | ---: |
| Linux x86-64, GCC 14.2.0, CTest targets | 85/85 |
| Actual host CLI tests | 61/61 |
| REPL golden cases and native package tests | 4/4 and 11/11 |
| C99 and compact C89 compiler suites using the native interpreter as oracle | 56/56 and 16/16 |
| Node, worker and Wasm adapter cases | 68/68 |
| Browser package cases | 18/18 |
| Relocated package in Chromium 151.0.7922.34, Firefox 153.0 and WebKit 26.5 | 13/13 per engine |

All three engines loaded the same local package and made zero external
requests. The Emscripten 4.0.23 Wasm at the implementation revision was
287,637 bytes, SHA-256
`0c17cd40a0160d213695c6c4a6f4b03a9500fb4ce08d0941a79e16550c69fb5e`.
The verified 23-file browser archive was 177,740 bytes, SHA-256
`2c9ba71e294e5c10d374cc5fcba79e0ad200b3cd62aec9e127eab08a4f3f9a0e`.

A separate Linux build merged `main` at `6f1cf93`, the existing
[four-fix integration](https://github.com/CrispStrobe/CrispLogo/commit/696e6d5be7c2e95c24ca12c28c487c98ddf98769)
and the #58 implementation. With the CLI test file from `08810be`, all
85 CTest targets and 61 process tests passed on that combined source.

The [merged browser replay](2026-12-05-merged-interpreter-browser.md) records the three-engine run and the raw Wasm adapter tests after all five interpreter fixes landed together in #62.
