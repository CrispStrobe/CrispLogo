# Compiler language slices — 13 December 2026

This change implements CL10.3, CL10.4 and CL11.11 from the scoped compiler
queue. The admitted example ZIP and its Logo sources are unchanged.

## Behavior and boundaries

| Slice | Implemented behavior | Boundary retained |
| --- | --- | --- |
| CL10.3 JavaScript palette | `SETBG`/`SETBACKGROUND`, `SETPC`/`SETPENCOLOR`; per-run state in every event, aliases, fractional conversion, ordered color changes, host rejection and clean replay | The defined C99 numeric ranges are enforced before conversion; this does not add palette redefinition, `SETPOS`, randomness or wrapping |
| CL10.4 JavaScript integer reporter | Binary32 conversion followed by truncation toward zero; numeric words, large/nonfinite numeric results, input effects, positioned errors and parenthesized calls | No signed-32 narrowing; quoted `inf`/`nan` remain invalid numeric words; parenthesized calls in procedures share the interpreter's eight pending-input slots |
| CL11.11 rich-C99 word endings | `LAST`, `BUTLAST`, `BL`; numeric spelling, owned result storage, empty/single-character boundaries and the unchanged `pfs.trim` helper | List-valued inputs receive an explicit located profile refusal; the other compiler profiles continue to reject these reporters |

`SETBG` requires a finite input in `[0, 254]` before truncation. `SETPC`
requires a finite input strictly between −1 and 65,536, then truncates and
retains the low byte. The interpreter's unchecked `SETPC` conversion outside
that range is not used as an oracle; the generated C99 profile supplies the
defined refusal. Ordinary palette behavior is compared with both C99 event
traces and the interpreter using the PicoCalc rasterizer.

The palette fixture covers every alias, pen 255, fractional colors, low-byte
narrowing, `CLEARSCREEN` retaining colors and visible pixels after clearing.
Each replay begins again at pen 254/background 255. `INT` additionally
checks binary32 rounding before truncation (`"1.99999999` becomes 2), values
beyond signed 32-bit range, runtime input words, infinity/NaN produced by
arithmetic, invalid inputs and diagnostic restoration after effectful calls.

## Native execution

The [machine-readable record](receipts/2026-12-13-language-slices/native-validation.json)
identifies the implementation commit and compiler subtree used for the
Linux x86-64 runs. The local CMake generator was Unix Makefiles; all host
and test inputs came from this checkout.

| Check | Result |
| --- | --- |
| `ctest --preset=tests` | 85/85 native targets passed |
| `python3 tests/test_compiler.py --compiler build-host/logoc --oracle build-host/logo` | 80/80 C99 tests passed |
| `python3 tests/test_compact_compiler.py --compiler build-host/logoc --oracle build-host/logo --cc cc` | 22/22 compact/MCS-51 tests passed |
| `node --test tests/test_js_export.mjs` | 41/41 JavaScript tests passed |

The C99 suite extracts `pfs.trim` unchanged from the reviewed ZIP and checks
`/`, `/sd/`, `/sd`, empty and one-character words, repeated trailing slashes,
numeric spelling, 255-byte input, retained results after collection, input
effects and exact authored diagnostics. Other profiles reject word-ending
operations while preserving an existing output file.

## Browser and packaged compiler checks

The browser workflow is the required hosted acceptance for these changes;
this local environment did not contain a usable Emscripten SDK or browser
binary. The added cases run in the existing workflow as follows:

- [WASM compiler tests](../../tests/test_wasm_compiler.mjs) compare native
  output with the worker compiler, run the generated palette/INT modules
  twice and check authored runtime errors. The workflow repeats these tests
  after extracting and relocating the admitted compiler archive.
- [Browser compiler tests](../../tests/test_browser_compiler.mjs) compare
  palette/INT exports byte for byte with the native compiler in Chromium,
  Firefox and WebKit.
- [Browser application tests](../../tests/test_javascript_browser.mjs)
  compare the complete palette event stream with a separately compiled C99
  executable, replay the same module and verify `INT` output plus invalid
  list/background/pen inputs under the existing strict content policy.
- [Edited/downloaded exports](../../tests/test_browser_js_export.py) include
  the `INT` fixture in Chromium's edited-source, native-parity and
  disconnected execution/reload checks.

Hosted check results and downloadable browser receipts belong to the merge
PR's **Standalone browser qualification** run. The separate ACK/CrispLLVM
workflow retains its pinned suppliers and established case sets. Adding
rich-C99 reporters does not extend the compact ACK profile.

## Updated eleven-source audit

The two committed JSON receipts preserve every admitted source and exact
first diagnostic:
[C99](receipts/2026-12-13-language-slices/c99-audit.json) ·
[JavaScript](receipts/2026-12-13-language-slices/js-audit.json).

| Source/profile | Previous first refusal | New first refusal |
| --- | --- | --- |
| `samples/stars`, JavaScript | `SETBG`, 3:3 | `SETPOS`, 7:5 |
| `startup`, JavaScript | `INT`, 6:25 | `ABS`, 6:31 |
| `pfs`, C99 | `LAST`, 30:17 | `MEMBER`, 43:23 |

Whole-program compile admission remains **5/11 C99** and **3/11 JavaScript**.
The complete `pfs` source encounters the frontend `MEMBER` refusal before
JavaScript backend validation; isolated `LAST`/`BUTLAST` calls still receive
their explicit JavaScript-profile refusal. Execution of the selected helpers
does not qualify the full server or all archived programs.

The next work is scoped as CL10.5 (`SETPOS`), CL10.6 (`ABS`) and CL11.12
(`pfs.parent` word `MEMBER`) in the [compiler task definitions](../COMPILER-TARGETS.md).
