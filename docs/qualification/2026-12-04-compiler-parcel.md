# Compiling the parcel weight loop

The [compiler implementation](https://github.com/CrispStrobe/pico-logo/commit/957335b8a7fee96bb5e8cf8d29501137eae26f5f)
handles open square brackets across physical lines inside a procedure and
one-based `ITEM` lookup. The source interpreter used for comparison was
the native file CLI. The reviewed ZIP contains eleven Logo programs.
`samples/hello` and `samples/square` still compile and execute unchanged.

## What advances in the shipped game

The audit reads `games/parcel` directly from the ZIP and checks its source
SHA-256, `243910342533ee7cc2f1bddab50938f620d29e9d22e475fc7792a68630183c1f`.
Each column below is a one-based byte column in the authored line.

| Compiler | First diagnostic | Meaning |
| --- | --- | --- |
| Main at `8a44925` | 8:13, physical end of line | The outer `REPEAT 4 [` requires a continuation. |
| Multiline parser with `ITEM` omitted in a local comparison build | 9:23, `item` | The compiler reaches the weight lookup inside the loop. |
| Combined implementation | 10:12, `sentence` | The game's first prompt constructs a list with a parenthesized three-input reporter. |

The other ten rows keep their earlier results. The [archive audit](receipts/2026-12-04-compiler-parcel/archive.json)
records the complete inventory. In a separate [process test](../../tests/test_compiler.py),
the first nine source lines come verbatim from the ZIP. One observation
instruction, `print :weight`, replaces the interactive remainder of the loop.
The closing bracket, procedure terminator and invocation come from the ZIP.
The interpreter and relocated C99 executable produce the following output.

```text
Four parcels weigh 2 3 4 5. Balance the two shelves.
2
3
4
5
```

## Language and diagnostics

- Newlines inside an open procedure block separate tokens. Nested `IF` and
  `REPEAT`, grouped arithmetic, comments, empty lines, LF and CRLF all have
  comparisons with the file interpreter. After the closing bracket, a missing
  input cannot consume a separate instruction on the following physical line.
- A stored literal list may occupy several lines. Nested lists keep their
  structure. A semicolon comment in such a list contributes one word,
  including its spaces and any brackets it contains. The same syntax in
  executable instructions skips the rest of its line.
- The [index fixture](../../tests/fixtures/compiler/item.lgo) selects words,
  nested lists, empty lists, and individual characters. A selected word keeps
  its spelling through procedure return and variable assignment. For ordinary
  numeric indices the interpreter truncates toward zero. The generated runtime
  checks for an unrepresentable integer before conversion. The interpreter's
  corresponding open issue is [B121](../bugs.md#b121--item-converts-an-unrepresentable-index-to-int).
- The file host checks the five-byte closing reserve even on `END`. A procedure
  with 4,091 stored bytes before its terminator executes. One more stored byte
  causes both tools to refuse it. Empty physical lines within an open bracket
  consume storage. Empty body lines outside the bracket do not. A failed build
  preserves the previous generated C and its executable remains runnable.

The diagnostic fixture prints the repeat counts `1` and `2` before division
by zero in procedure `weigh`. The file interpreter names the invocation on
line 9. The generated application names the division operator on line 5,
byte column 15. Both report the same cause, output and exit status.

## Execution checks

| Route | Local result |
| --- | --- |
| Native C99, Linux x86-64 | GCC 14.2 and Clang 22 compiled relocated applications. Each ran all 38 compiler process tests and five drawing tests. |
| Interpreter regression | 84 CTest targets, 50 host CLI cases, 11 host package cases, four REPL goldens and three PLE fixtures passed. |
| Application Wasm, Node/WASI | Two builds produced twelve byte-identical modules. The suite ran them and compared console output, error locations, drawing output and cancellation behavior. |
| Browser workers, Linux | The same module bytes passed in Chromium 151.0.7922.34, Firefox 153.0 and WebKit 26.5. Each engine also rendered the three SVG drawings and exercised restart, output limits and import rejection. |

The [Node/WASI output](receipts/2026-12-04-compiler-parcel/node-wasi.txt)
records the build flags, versions, module sizes and hashes. The
[Chromium](receipts/2026-12-04-compiler-parcel/compiled-chromium.json),
[Firefox](receipts/2026-12-04-compiler-parcel/compiled-firefox.json) and
[WebKit](receipts/2026-12-04-compiler-parcel/compiled-webkit.json) reports
include per-module hashes and pixel observations. The two builds used
Emscripten revision `7a5d93b50f6a3a35e85a0d2fc9e667b8498e6aed` and Node
24.22.3.

Replay after the host build, with Emscripten and the matching Playwright
browsers installed.

```sh
python3 tests/test_compiler.py --compiler build-host/logoc --oracle build-host/logo
python3 scripts/audit_compiler_examples.py --compiler build-host/logoc
python3 tests/test_compiled_wasm.py --compiler build-host/logoc --oracle build-host/logo --keep-modules /tmp/logo-parcel-modules
for engine in chromium firefox webkit; do
  node tests/test_compiled_browser.mjs --modules /tmp/logo-parcel-modules --engine "$engine"
done
```

## Whole-game acceptance for the next milestones

These outcomes were observed on the unchanged game under the file interpreter.
They give the expected transcripts for compiled runs once computed lists,
console input and the remaining shelf-selection operations are available.

| Input, one reply per line | Final lines |
| --- | --- |
| `bLuE`, `gold`, `gold`, `BLUE` | `Blue 7 Gold 7`, then `Balanced delivery!` |
| Four replies of `blue` | `Blue 14 Gold 0`, then `Uneven delivery.` |
| `red` | `Delivery ended. Enter parcel to start again.` |
| End of input at a prompt | `Delivery ended.` |
