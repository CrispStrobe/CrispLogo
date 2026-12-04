# B110 procedure titles on Linux native and standalone WASM

**Archive withdrawn.** The browser binary measured here predates the palette and random-generator notice review. The recorded hashes identify that historical build. Use the current [browser packaging guide](../BROWSER-HARNESS.md) for new builds.

A procedure name must appear on the same physical line as `TO`. At clean
source `500981c3ffe13113566b7f236ade101c4a6ea22c`, a nameless title
reports `Not enough inputs to to` immediately. The file CLI and WASM stop
at that line. The interactive REPL and editor can accept the next command.
An explicitly named procedure such as `to end print 13 end` remains valid.
Inside a continued list, `to` remains data. All execution figures below
were measured locally on Linux x86-64. [Tested source](https://github.com/CrispStrobe/pico-logo/tree/500981c3ffe13113566b7f236ade101c4a6ea22c) · [PR #7 and hosted status](https://github.com/CrispStrobe/pico-logo/pull/7/checks)

| Execution route | Measured result |
| --- | --- |
| Native host | All 89 CTest targets passed in one serial run (184.06 s). All 44 CLI process tests, four REPL golden cases and 11 native package tests also passed. The native suite includes direct parser, edited-buffer and file-loading tests. |
| Actual WASM module and workers in Node | 59 tests passed. A new run accepts a valid procedure immediately after a rejected title. |
| Chromium 151.0.7922.34 and Firefox 153.0 | Each passed all 13 standalone scenarios, including the B110 assertion. Both received the same nine recorded input hashes and issued zero external requests. |
| Package and documentation | 18 browser-package tests passed. The reference checker resolved all local anchors across 455 headings. |

In both browsers, a program that prints 7, submits an empty `to` on line 2,
then submits `end` and `po "end`, produced only `7\n`. The session returned
a source error naming line 2. The test then ran `print 9` successfully.
The reports contain the actual worker messages, stream bytes, turtle events,
HTTP requests and remaining scenarios. [Chromium report](receipts/2026-12-04-procedure-titles/browser.json.gz) · [Firefox report](receipts/2026-12-04-procedure-titles/firefox.json.gz)

## Regression controls

With the original interpreter, the native editor created a procedure named
`end`. Both new LOAD cases returned success, including a nameless title at end
of file. The focused CLI/REPL checks recorded five failed assertions. The
tests-only checkpoint `624ad56dda0759be4dcd6db84b54950ca9e07304` compiled
the unchanged core to WASM. Its direct-module title test failed and Chromium
passed 12 of 13 scenarios, failing the title-line assertion in `errors`.
[Before-fix browser report](receipts/2026-12-04-procedure-titles/baseline-chromium.json.gz) · [Native and WASM logs](receipts/2026-12-04-procedure-titles/)

## Reproducing the artifacts

Two builds from the clean tree `f9c46795247f82b994c9b2b6c82f893028178892`
with Emscripten 4.0.23 at `7a5d93b50f6a3a35e85a0d2fc9e667b8498e6aed`
produced identical loader, WASM and build-manifest bytes. The WASM module is
286,630 bytes. The package verifier checked the archive and the extracted
directory before both browsers ran it from an HTTP path containing spaces
and λ. The earlier Brickwright package admission has its own immutable pin.

| Tested archive | Bytes | SHA-256 |
| --- | ---: | --- |
| Browser package | 176,697 | `6b1e14292cd97bffbbc2516d774e7a6fb42d23ca1a043f25105daa9d39c4a0f0` |
| Linux x86-64 CLI (historical measurement) | 268,496 | `72749c56263f1d99d0bedd8a25735f1a0a1b582c3603ad79a2f8d3470743cecc` |

The retained browser package was built with the empty help table in
`devices/wasm/wasm_help.c`. Its toolchain notices travel with the package.
The native executable embedded the earlier manual. Its size and digest above
identify the tested output; the archive has been removed from this tree.

The tested revision's native and browser workflows contain the build and test
commands. Playwright 1.62.1 launched the Chromium headless shell. The Firefox
run used the same harness and package with its launcher entry point bound to
Playwright Firefox and its explicit executable. The browser report JSON files
use lossless gzip compression. [Build identities](receipts/2026-12-04-procedure-titles/identity.json) · [Native commands](https://github.com/CrispStrobe/pico-logo/blob/500981c3ffe13113566b7f236ade101c4a6ea22c/.github/workflows/ci.yml) · [Browser commands](https://github.com/CrispStrobe/pico-logo/blob/500981c3ffe13113566b7f236ade101c4a6ea22c/.github/workflows/browser.yml)

For Firefox replay, supply a module that re-exports Playwright's Firefox
launcher under the import used by this revision of the test. With Playwright
1.62.1 installed next to the temporary module, run the following from the source checkout.

```sh
printf "%s\n" "export {firefox as chromium} from 'playwright';" > firefox-engine.mjs
PLAYWRIGHT_MODULE="$PWD/firefox-engine.mjs" node tests/test_browser.mjs \
  --root 'relocated package λ' --browser "$FIREFOX_EXECUTABLE" \
  --report firefox.json --screenshot firefox.png
```
