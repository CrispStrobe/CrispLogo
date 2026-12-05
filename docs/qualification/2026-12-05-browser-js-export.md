# Edited Logo exported in the browser and run offline

The local editor in [PR #56](https://github.com/CrispStrobe/CrispLogo/pull/56)
compiles the learner's current source and downloads `lesson.mjs`.
Qualification used [2be19e1](https://github.com/CrispStrobe/CrispLogo/commit/2be19e15b2712d7f43d7b407308d9f2cf05f496e) on Linux x86-64.
[PR #55](https://github.com/CrispStrobe/CrispLogo/pull/55) supplies the
`runLogo` module and [PR #32](https://github.com/CrispStrobe/CrispLogo/pull/32)
supplies the local compiler worker. The [integration base](https://github.com/CrispStrobe/CrispLogo/commit/b1a67c6cebb3d8f3df1c8ff06ecb798a322d7fe4)
also includes the Windows driver and compiled application worker from #44 and #42.

## Integrated compiler replay on 5 December

[PR #63](https://github.com/CrispStrobe/CrispLogo/pull/63) brings the worker
compiler and both JavaScript changes together with the current interpreter.
At [`2d7fe609`](https://github.com/CrispStrobe/CrispLogo/commit/2d7fe60933bd13a6b81fceac3480dc76cdccbed2)
all 85 serial CTest targets and all 18 Node compiler and JavaScript tests
passed. Chromium 151.0.7922.34, Firefox 153.0 and WebKit 26.5 each compiled
five exports byte for byte against native `logoc`. Each engine executed seven
JavaScript applications, including the occupied-loop Stop and restart.

Chromium downloaded the three edited programs again. Each file ran twice
after removal of the compiler and produced `42`, `48` or `26` as expected.
On this Chromium version a local file could report `navigator.onLine` while
the browser was disconnected. Each replay context therefore first loaded a
text file from a listening loopback server, switched offline and verified
that Chromium rejected another request with `ERR_INTERNET_DISCONNECTED`.
The server saw no offline probe. The subsequent application loads requested
only three local files. Leaving Chromium online caused the transport check
to fail. [Source tree, compiler binaries, engine results and download hashes](receipts/2026-12-05-browser-js-export/integrated-main.json)

## Downloads and execution

The test opened the staged editor from a loopback HTTP server, typed into its
textarea, clicked Compile and downloaded the file through its visible link.
For each successful edit, native `logoc --target js` produced the identical
module bytes from the same authored filename. The file interpreter executed
the edited Logo independently.

| Source submitted in the editor | Native comparison | Editor or offline download result |
| --- | --- | --- |
| `double 21` with `output product 2 :n` | `42` | `42` on first load and reload |
| Change the input to `24` | `48` | `48` on first load and reload |
| Change the procedure to `output sum 2 :n` | `26` | `26` on first load and reload |
| Replace the body with `unknown.operation :n` | Native compiler diagnoses `lesson.lgo:2:3` | Editor shows the same diagnostic and keeps the preceding download byte for byte |

The test closed the editor browser, stopped the server and removed the compiler
assets, source and native comparison file. A new Chromium process opened each
export in a fresh offline context. A three-file directory supplied HTML, a host
script and the downloaded module. Chromium's file-access switch allowed the
HTML page to import its sibling files. Each page reported offline, ran twice,
and loaded only those three local files. Its content security policy permitted
local scripts and disabled workers and network connections. The editor
used WebAssembly during compilation. All six offline program loads used
ordinary ES module imports. [Exact download hashes and replay result](receipts/2026-12-05-browser-js-export/editor-offline.json)

## Compiler comparison

Emscripten 4.0.23 built `logoc.wasm` (483,158 bytes, SHA-256
`e7885533474cde1dc37aaf4aa5b59b6e8a6d632ac176f7c061b172cc4154f98d`)
and its 62,179-byte loader (SHA-256
`6a73c5c1d934e81454d3979badc220ba6c5bb102fb3f357dd02c76548db4d474`).
Each browser compiled the shared console-semantics and fractional-turtle
fixtures to the same JavaScript bytes as native `logoc`. Each also matched
the compact C89 console, C99 square and C99 stars, reported the invalid edit
at `edit.lgo:2:1`, and refused to compile when its policy removed WebAssembly
permission.

| Engine on Linux | Compiler comparison | Editor download and disconnected reload |
| --- | --- | --- |
| [Chromium 156.0.8078.79](receipts/2026-12-05-browser-js-export/compiler-chromium.json) | All five exports match | All three downloaded edits ran twice |
| [Firefox 153.0](receipts/2026-12-05-browser-js-export/compiler-firefox.json) | All five exports match | Chromium covered this journey |
| [WebKit 26.5](receipts/2026-12-05-browser-js-export/compiler-webkit.json) | All five exports match | Chromium covered this journey |

## Reproduce

Use the [compiler build and editor instructions](../LOGO-COMPILER.md#edit-logo-and-download-javascript).
The comparison requires the `host` build of both `logoc` and `logo`.
With Python Playwright 1.62.0 and Chromium installed, run these commands from
the checkout. Use `--browser` to select an installed executable for the engine
under test. The Node browser comparison
uses the repository's Playwright 1.62.1 test setup.

```sh
cmake --build build-logoc-wasm --target logo-browser-export
node --test tests/test_wasm_compiler.mjs
node tests/test_browser_compiler.mjs --engine chromium
node tests/test_browser_compiler.mjs --engine firefox
node tests/test_browser_compiler.mjs --engine webkit
python3 tests/test_browser_js_export.py
```

This closes CL10.2 for the local supplier example. Brickwright Code, Controller
and saved-project acceptance remain in CL04. A redistributable compiler package
retains its own dependency and notice review under CL00.
