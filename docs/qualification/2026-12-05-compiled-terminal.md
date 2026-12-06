# Live keyboard input for compiled Logo applications

The compiled Parcel game accepts keyboard replies after each prompt in
Chromium 151.0.7922.34, Firefox 153.0 and WebKit 26.5 on Linux x86-64.
The runs covered the current compiler and the previously qualified Parcel
binary. Both matched the interpreter's full output on all four recorded
paths. [Play the game locally](../LOGO-COMPILER.md#play-parcel-with-live-keyboard-input)
· [Module identities and observations](receipts/2026-12-05-compiled-terminal.json)

## What happened on screen

The browser selected a local Wasm file and entered its expected SHA-256. The
test waited for the displayed weight and enabled input field before typing
each reply. The terminal reported exit status 0 for every row. It displayed
the exact prompts, intermediate scores and final text from the
[transcript fixtures](../../tests/fixtures/compiler/parcel-transcripts.json).

| Keyboard input | Final output | Total stdout |
| --- | --- | ---: |
| `bLuE`, `gold`, `gold`, `BLUE` | `Blue 7 Gold 7` followed by `Balanced delivery!` | 276 bytes |
| Four replies of `blue` | `Blue 14 Gold 0` followed by `Uneven delivery.` | 275 bytes |
| `red` | `Delivery ended. Enter parcel to start again.` | 135 bytes |
| **End input (EOF)** at the first prompt | `Delivery ended.` | 106 bytes |

Stop interrupted Parcel while an unfinished line was still in the field.
The next run reopened at the first prompt with an empty field. A separate
runner test delivered the old input promise after the replacement requested
input. The stopped run rejected with `AbortError` and the new run produced
the exact EOF transcript. A 4,096-byte UTF-8 line plus its LF exceeded the
terminal's limit. The field remained editable, and a corrected reply advanced
the game. A separate replay with a wrong digest displayed zero program bytes.

Parcel itself ends with the same text on a blank line and EOF. The additional
Logo fixture `repeat 2 [print list? readword]` printed `false` for Enter
on an empty field and `true` for the EOF button. The file interpreter and
generated application in Node/WASI agreed. In a disposable Chromium copy,
mapping blank Enter to EOF made the new assertion fail.

## Worker reads and hosting

The [runner](../../examples/compiler/compiled_runner.mjs) asks for a new
chunk only when the guest has consumed the previous one. A [WASI test
program](../../tests/fixtures/compiler/live-input.c) checked the bytes of
4,096-byte and 3-byte replies across 67-byte scatter reads. The parent
received three requests including EOF. Invalid destinations and zero-length
reads left the input untouched, and the second read at EOF returned
immediately. A callback rejection and invalid chunk types or sizes ended
their runs. The following run succeeded.

The previous scripted-input and Stop/restart suites passed on a page
without cross-origin isolation. Requesting live input there produced a
diagnostic before requesting a reply. The terminal used a cross-origin
isolated page and worker. The [loopback server](../../examples/compiler/serve_terminal.py)
also ran from a directory outside the repository. Chromium opened the
printed URL, accepted a reply and stopped during the next read.

## Compiler and application identities

The [tested implementation and regression suite](https://github.com/CrispStrobe/CrispLogo/commit/efc04ed7fb422fdaccd9fef57dd931d6f119d141)
used Emscripten 4.0.23, Node 24.22.3 and Playwright 1.62.1. Each engine
ran 21 compiled applications plus two stdin probes. A second run used the
18 applications built by the [previously qualified compiler](https://github.com/CrispStrobe/CrispLogo/commit/1238f6419a15eab9c842dabb9b2b6a882303ebf7),
supplemented by the three newer fixtures and the live input probe. Parcel,
Square and the occupied-loop program reproduced all three earlier published
digests. Square rendered the four expected edges and passed at its exact
359-byte output budget. The guest retained its original WASI imports.

| Wasm application | Current compiler | Earlier compiler |
| --- | ---: | ---: |
| Parcel | 57,199 bytes | 57,362 bytes |
| Square | 51,031 bytes | 51,184 bytes |
| Occupied loop | 22,696 bytes | 22,647 bytes |

Native checks passed all 85 CTest targets, 61 file-host CLI tests, 11
package tests, four REPL goldens and four PLE checks. Compiler checks
passed 64 C99, 19 compact C89, six turtle, nine Stars and five WRAP tests.

## Integration replay on 6 December 2026

After the Linux compiler package, C99 startup helpers and SDL host landed on
`main`, the [integrated terminal revision](https://github.com/CrispStrobe/CrispLogo/commit/fd1abee170ffa8dd02022df57aaac3970a846bd9)
rebuilt the 21 Wasm applications and two input probes with Emscripten 4.0.23.
Chromium 151.0.7922.34, Firefox 153.0 and WebKit 26.5 each
stopped Parcel while it was waiting at “Parcel weight 2 Choose blue or gold.”
A late reply was ignored. Fresh runs accepted four typed choices for both the
balanced and uneven games, one invalid choice, and EOF before the first reply.
The blank-line and EOF probe printed `false` and `true` respectively. The tests
also checked the complete output of every transcript. The rebuilt Parcel
application's SHA-256 was `38fb6612404f07bd41fa724690ad64d555f69884e9ba63196eaa35bd4a855b4b`.

## Replay

Build the host preset. With Emscripten 4.0.23, Node and the three Playwright
browsers installed, run these commands at the tested revision. The
[browser workflow](../../.github/workflows/browser.yml) installs the pinned
tools. Set `PLAYWRIGHT_MODULE` when Playwright is outside Node's module path.

```sh
cmake --preset=host
cmake --build --preset=host --target logoc logo
python3 tests/test_compiled_wasm.py --compiler build-host/logoc --oracle build-host/logo --keep-modules /tmp/logo-apps
for engine in chromium firefox webkit
do
    node tests/test_compiled_browser.mjs --engine "$engine" --modules /tmp/logo-apps --report "/tmp/logo-live-$engine.json"
done
```

For the earlier binaries, run the same build and Wasm generation commands
from the previous compiler revision, writing into a separate module
directory. Copy `boundary-item.wasm`, `boundary-n.wasm`,
`terminal-readword.wasm` and `browser-probes/live-input.wasm` from the
current directory to their matching paths in that directory. Run the
current browser test against the combined directory. The [earlier
receipt](receipts/2026-12-05-compiled-worker.json) gives the historical
Parcel, Square and occupied-loop hashes for comparison.
