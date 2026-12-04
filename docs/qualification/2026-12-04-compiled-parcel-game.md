# The complete archived parcel game

`games/parcel` now compiles from the [reviewed source ZIP](receipts/2026-12-04-mit-source/pico-logo-example-sources.zip) without edits. Its SHA-256 is `243910342533ee7cc2f1bddab50938f620d29e9d22e475fc7792a68630183c1f`. The [runtime and compiler](https://github.com/CrispStrobe/pico-logo/commit/5a7bb113059408672618977e3627e60bad89111d) implement `READWORD/RW`, `LOWERCASE`, `MEMBER?/MEMBERP`, `NOT` and two literal instruction blocks for `IFELSE`. These use the [computed lists](2026-12-04-compiler-computed-lists.md) to build prompts and score lines.

## Observed transcripts

For each row, the file interpreter, relocated native executable, Node/WASI and three Linux browser workers produced identical stdout, empty stderr and exit status 0. The [shared fixture](../../tests/fixtures/compiler/parcel-transcripts.json) contains every prompt and intermediate total.

| Replies | Last lines | Stdout bytes |
| --- | --- | ---: |
| `bLuE`, `gold`, `gold`, `BLUE` | `Blue 7 Gold 7` and `Balanced delivery!` | 276 |
| Four replies of `blue` | `Blue 14 Gold 0` and `Uneven delivery.` | 275 |
| `red` | `Delivery ended. Enter parcel to start again.` | 135 |
| EOF at the first prompt | `Delivery ended.` | 106 |

The native executable flushes its prompt while stdin is still open. The browser runner takes a pre-supplied `Uint8Array` of replies. Each run has its own stdin cursor. Blank input produces an empty word, and EOF produces an empty list. Native coverage also checks CRLF, an unterminated final word, high bytes, cancellation, errors and restart. The compiled profile diagnoses NUL input and a word longer than 255 bytes at its reporter. The file interpreter's oversized-word behavior is tracked in [B123](../bugs.md#b123--readword-can-return-an-empty-word-for-oversized-input).

## Execution evidence

| Route | Result |
| --- | --- |
| Native Linux x86-64 | GCC 14.2 and Clang 22 each passed 52 compiler process tests and five turtle tests. Both used strict C99 and `-O2`. |
| Interpreter and package regression | 84 CTest targets, 50 host CLI cases, 11 packaging cases, four REPL goldens and three PLE fixtures passed. |
| Standalone application Wasm | Two pinned Emscripten 4.0.23 builds reproduced all 15 application modules and a separate stdin ABI probe. The parcel module is 57,353 bytes with SHA-256 `0178d6b6b0f57e37e32335176ed60f711ed21854c80cdb4270ab1459b4e17a48`. Node 24.22.3 ran the four transcripts. [Flags, versions and module hashes](receipts/2026-12-04-compiled-parcel-game/node-wasi.txt) |
| Browser workers | The same parcel module ran in [Chromium 151](receipts/2026-12-04-compiled-parcel-game/compiled-chromium.json), [Firefox 153](receipts/2026-12-04-compiled-parcel-game/compiled-firefox.json) and [WebKit 26.5](receipts/2026-12-04-compiled-parcel-game/compiled-webkit.json). Reports include outputs and module identities. |

The parcel module imports `fd_read`, `fd_write`, `fd_seek`, `fd_close` and `proc_exit` from WASI Preview 1. Reads use descriptor zero. The three browser runs check short reads, EOF, closed descriptors and range validation. Modules without input retain their original import allowlist. A supplemental comparison of 122 input streams included every four-choice blue/gold combination, early exits and LF/CRLF input.

## Replay

After building the host preset, extract the game and play the compiled executable.

```sh
unzip -p docs/qualification/receipts/2026-12-04-mit-source/pico-logo-example-sources.zip games/parcel > parcel.lgo
build-host/logoc parcel.lgo -o parcel.c
cc -std=c99 -O2 parcel.c -lm -o parcel
printf 'bLuE\ngold\ngold\nBLUE\n' | ./parcel
```

The [native process suite](../../tests/test_compiler.py) builds an executable once and feeds all four transcripts to that same executable. To replay across Wasm engines with the pinned SDK and Playwright browsers installed:

```sh
python3 tests/test_compiled_wasm.py --compiler build-host/logoc --oracle build-host/logo --keep-modules /tmp/logo-game-modules
for engine in chromium firefox webkit; do
  node tests/test_compiled_browser.mjs --modules /tmp/logo-game-modules --engine "$engine"
done
```

The [archive audit](receipts/2026-12-04-compiled-parcel-game/archive.json) admits three of eleven reviewed programs: hello, square and parcel. It records the first source diagnostic for each of the other eight.
