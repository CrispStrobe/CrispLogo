# Computed Logo lists and parcel prompts

The [implementation](https://github.com/CrispStrobe/pico-logo/commit/b643831d0e03dccc39f796d06eb72b13c70ea81f) compiles the first ten unchanged lines of the archived parcel game, including its three-input `SENTENCE`. With the game's closing block, procedure terminator and invocation, those lines print four prompts for weights 2, 3, 4 and 5. The [eleven-program audit](receipts/2026-12-04-compiler-lists/archive.json) first encounters `READWORD` at 11:22 in the full game.

The [fixture](../../tests/fixtures/compiler/computed-lists.lgo) compares nesting, one-level splicing, numeric-word spelling, left-to-right effects, returned values and structural equality with [expected stdout](../../tests/fixtures/compiler/computed-lists.stdout). The generated program reclaims unreachable lists at statement boundaries. During a procedure call, it preserves objects that may still belong to an unfinished caller expression. The tests retain a selected numeric word and a sublist after dropping their parent and repeatedly collecting. An allocator-counting host verifies cleanup after failure and across subsequent calls.

| Execution | Observed result |
| --- | --- |
| Linux x86-64, GCC 14.2 and Clang 22 | Each passed 45 compiler process tests and five turtle tests. |
| File interpreter and packaging | 84 CTest targets, 50 CLI tests, 11 package tests, four REPL goldens and three PLE fixtures passed. |
| Node/WASI | Two pinned Emscripten builds produced 14 byte-identical module pairs. The compiled fixture and archived parcel prompts matched the interpreter. Cancellation and restart ran in one Wasm instance. [Build flags and hashes](receipts/2026-12-04-compiler-lists/node-wasi.txt) |
| Linux browser workers | The same 14 modules ran in [Chromium](receipts/2026-12-04-compiler-lists/compiled-chromium.json), [Firefox](receipts/2026-12-04-compiler-lists/compiled-firefox.json) and [WebKit](receipts/2026-12-04-compiler-lists/compiled-webkit.json). |

The two-input default and explicit arities 0–16 are supported. A seventeenth explicit input receives a source diagnostic before C output is replaced. In a stored procedure, eight explicit list reporters may simultaneously await operands. The ninth fails at execution. The staging limit spans procedure calls.

In a compiled expression, a procedure used as an input must report a value. For example, when the final operand of a file-scope `(list "left silence)` executes `STOP`, the interpreter can return a shortened list. The compiled program diagnoses the missing value at the call. The process suite preserves this difference. Executing lists as instructions and destructive list operations remain outside this compiler profile.
