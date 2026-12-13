# Compiler language slices — 13 December 2026

This change implements CL10.3, CL10.4 and CL11.11 from the scoped compiler
queue. The admitted example ZIP and its Logo sources are unchanged.

## Source and receipt identities

[PR #92](https://github.com/CrispStrobe/CrispLogo/pull/92) was qualified at
source head `f4782802a62a514b05e7a0f331fdecdd5d488439`, tree
`c1aa58a9132e49e2d2daa322b647e9bc487a617f`. The desktop and browser workflows
checked out that head. The toolchain workflow checked out GitHub's PR merge
revision `fb2802691d3e584ca6ce010cd14de33806de09f4`, which has the same tree.
The earlier native validation record identifies implementation commit
`f1218163138fcbedf87ed4814e00171157cfefa0`; the following head commit added
documentation and audit records without changing compiler code.

Original reports and manifests below retain their exact artifact bytes.
The provenance and inspection JSON files are derived indexes: they identify
the originating run, archive member, file size and SHA-256, and describe
the checks performed against those originals. Downloaded artifact ZIP
digests were independently compared with GitHub's artifact metadata.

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

The [hosted browser run](https://github.com/CrispStrobe/CrispLogo/actions/runs/49141291728)
passed every required step with Emscripten 4.0.23. The
[workflow record](receipts/2026-12-13-language-slices/browser-workflow.json)
retains the successful steps, including extracted-package relocation and
the Chromium editor/download checks. The added cases ran as follows:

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

| Browser engine on Linux | Compiler receipt | Compiled application receipt | JavaScript receipt |
| --- | --- | --- | --- |
| Chromium 151.0.7922.34 | [Original](receipts/2026-12-13-language-slices/browser/compiler-chromium.json) | [Original](receipts/2026-12-13-language-slices/browser/compiled-chromium.json) | [Original](receipts/2026-12-13-language-slices/javascript-chromium.json) |
| Firefox 153.0 | [Original](receipts/2026-12-13-language-slices/browser/compiler-firefox.json) | [Original](receipts/2026-12-13-language-slices/browser/compiled-firefox.json) | [Original](receipts/2026-12-13-language-slices/javascript-firefox.json) |
| WebKit 26.5 | [Original](receipts/2026-12-13-language-slices/browser/compiler-webkit.json) | [Original](receipts/2026-12-13-language-slices/browser/compiled-webkit.json) | [Original](receipts/2026-12-13-language-slices/javascript-webkit.json) |

All three JavaScript receipts identify the same 18 generated modules. Each
retains the complete 27-event palette trace, two same-module replays,
expected `INT` output and three positioned invalid-input failures. All
three compiled-application receipts agree on 21 module identities and cover
the four Parcel paths, drawing, live-input lifecycle and restart controls.
The extracted interpreter package passed
[13/13 runtime scenarios](receipts/2026-12-13-language-slices/browser/browser.json)
with zero external requests. Linux WebKit evidence does not establish a
native Safari or mobile result.

| Verified archive | Bytes | Inventoried files | SHA-256 |
| --- | ---: | ---: | --- |
| `dist/logoc-browser.tar.gz` | 234,084 | 16 | `662c3a713d3eba8c91ced720830fc0e1611dd68ff471ad71d1368e898f7e655b` |
| `dist/pico-logo-browser.tar.gz` | 178,453 | 23 | `12e84e2cf59b6dd930c7dbed31a1a5dad573ea6a0611110a061ac844e23de34a` |

The [browser provenance index](receipts/2026-12-13-language-slices/browser/provenance.json)
links artifact `16688112013` to all original reports, build receipts,
package manifests and their verified inventories. Its source/tree checks
cover the legacy runtime-manifest repository URL without rewriting that
original manifest. This completes the current-browser part of CL11.7.
The separate CrispLLVM browser application task, CL11.8, remains open.

## Hosted ACK and CrispLLVM

The [toolchain workflow](https://github.com/CrispStrobe/CrispLogo/actions/runs/49141290483)
passed on the same source tree. The
[toolchain provenance index](receipts/2026-12-13-language-slices/toolchain-provenance.json)
records job and artifact identities, supplier/package pins and hashes of
the original reports.

| Route | Preserved result | Inspected boundaries |
| --- | --- | --- |
| Compact C89 through ACK `9314c7160650612a94a2ef047fa7de18faf96174` | [Both EM44/i386 fixtures](receipts/2026-12-13-language-slices/ack-compact.json) and [all six EM22 cases](receipts/2026-12-13-language-slices/ack-em22.json) passed | Compiler/tool hashes, output/status, ABI and memory measurements, missing-startup rejection and mixed-model rejection |
| Rich C99 through released CrispLLVM 0.6.1, adapter 0.8.0 | [15/15 required cases](receipts/2026-12-13-language-slices/crispllvm.json) passed | Native/WASI observations agree; all four Parcel paths, changed source/input, located errors, byte-input failures, Square callbacks, cancellation/restart and dynamic-RUN refusal are present |

The CrispLLVM package comes from source
`3092ee5f34b8a6a2df91f9eff43df1aa3d7ce6c3`. The downloaded package archive
is pinned to SHA-256
`67b42b0f7b1151ef65936c572721d9c8b9358fe3ef4592053cbe106125a03966`;
its verified manifest is
`3165971c11cc11074bc7c68db43978ad981bf5d6e400a19de6e99c1dbb53da55`.
The original LLVM job stopped during an external apt repository update,
before compilation. Retrying that job alone passed all 15 checks without a
source or supplier change; the successful ACK result was retained.

These retained reports complete the ACK/CrispLLVM part of CL11.7. The
language additions do not enlarge the compact ACK profile, and the Node
WASI result does not qualify a rendered CrispLLVM browser application or
live terminal input.

## Native desktop receipts

The [desktop workflow](https://github.com/CrispStrobe/CrispLogo/actions/runs/49141290499)
uses Linux x86-64 to produce four C99 programs, then transfers them to five
native consumers. Each consumer also rebuilds `logoc`, regenerates all four
C files and executes that second application set.

The retained [original reports and artifact identities](receipts/2026-12-13-language-slices/desktop/provenance.json)
and [per-platform inspection](receipts/2026-12-13-language-slices/desktop/inspection.json)
currently cover Linux x86-64/ARM64, Windows x64/ARM64 and Intel macOS.
Apple Silicon is still queued; CL11.2 remains open until its original
receipt set is inspected.

Every available consumer's four generated-C hashes match the producer.
Each application set has nine observations, including the four Parcel
transcripts, four prompt-before-reply exchanges with CRLF replies, Ctrl-Z
handling, positioned failure and SVG drawing. Driver receipts preserve the
previous output on failure, reject input aliases, leave no temporary files
and successfully replace output afterward. The producer's five and each
consumer's nine executable inspections identify the intended native ABI.
Windows observations retain their original LF console and CRLF SVG output.
Both Windows hosts report native execution, and Intel macOS records an
Intel host with no translation. Package installers and SDL rendering
remain separately scoped.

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
