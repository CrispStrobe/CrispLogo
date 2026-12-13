# JavaScript REMAINDER qualification — 13 December 2026

[PR #99](https://github.com/CrispStrobe/CrispLogo/pull/99) implements CL10.10:
the existing interpreter/C99 two-input `REMAINDER` contract in standalone
JavaScript. This record preserves completed local native, browser-compiler,
application, package and offline-export executions, together with the
successful hosted native and browser gates. Other queued workflows are not
counted as passes.

## Behavior and regression coverage

The emitter evaluates both inputs once, left to right, then restores the
reporter's authored location. The runtime validates finite binary32 numbers
in input order, truncates both toward zero without converting through a
fixed-width integer, rejects a truncated zero divisor, and computes the
signed remainder. Every zero result is normalized to positive zero.
Parenthesized calls share the existing eight pending-input-frame limit.

The [startup fixture](../../tests/fixtures/compiler/startup-remainder.lgo)
copies the archived `divisor?` helper unchanged and exercises signed and
fractional operands, numeric words, values beyond signed 32-bit range and
ordered effects. [Compiled regressions](../../tests/test_js_export.mjs)
compare the interpreter, generated C99 and repeated relocated JavaScript
execution. They cover runtime input words, binary32 boundaries, invalid
types, zero divisors, nested explicit-arity staging, and positive zero in
raw turtle coordinates. Six additional cases cover arithmetic-produced
positive/negative infinity and NaN in either operand, including an invalid
second operand after a nonfinite first operand to preserve error precedence.

An independent exact-integer probe of the actual JavaScript runtime matched
**199,376** finite binary32 operand pairs with nonzero truncated divisors
against `BigInt` remainder, using `Object.is` to observe the zero sign.
Nine direct runtime diagnostic probes also passed. The
[scripts, raw outputs and provenance](receipts/2026-12-13-js-remainder/independent/README.md)
label their preservation reruns explicitly; these arithmetic probes are
separate from the compiled application and package tests below.

## Source and build identities

| Identity | Value |
| --- | --- |
| Original implementation and native/browser production source | `59e52d252ba1849dda40baa3bec60f28f561b60e` |
| Original implementation tree | `2ed6b7411848aae343495ec2b5f5841d8d56ae9f` |
| Published six-case regression addition; clean package source | `41e6b7ca6280fdb874ed52a117709960784316e1` |
| Regression-addition/package source tree | `febef99b4a0654c43d5bdfd4dcd62270edc77a87` |
| Local test commit with the same complete tree | `a2a30ad516765d958a2a105da36cd324119eff2c` |
| Native `logoc` SHA-256 | `2f45db0e0a4e98164bf27cb7b770bb9566803972337459082d4e8aec0b0a397f` |
| Native interpreter SHA-256 | `7720fe94193fbcfc8efc88d46ad043da357a50aa76752f0b8648fda9ac5a6e32` |

Only `tests/test_js_export.mjs` changes between the implementation and the
regression-addition tree. Production sources, browser tests and fixtures
are identical. Browser tests ran while that test-only edit was present;
the original browser provenance records this instead of claiming a clean
checkout. Packaging ran from the clean published regression commit. Later
qualification/roadmap edits do not change the compiler or runtime.

The build used GCC 14.2.0 for native binaries, the workflow-pinned emsdk
revision `7e1b0f258bba6269d03a505fb448f9eb91aa31ab`, and Emscripten 4.0.23
(`7a5d93b50f6a3a35e85a0d2fc9e667b8498e6aed`) for the Wasm compiler.
No optional CrispLib providers or SDL test target were enabled. The
[local evidence index](receipts/2026-12-13-js-remainder/local-validation.json)
records commands, tool identities, output hashes and the source mapping.

## Completed native and package validation

| Suite | Passed |
| --- | ---: |
| Native CTest | 85/85 |
| JavaScript exporter, including the six added diagnostic cases | 72/72 |
| Rich-C99 compiler | 80/80 |
| Compact C89/MCS-51 compiler | 22/22 |
| C99 turtle | 6/6 |
| C99 Stars | 9/9 |
| C99 startup | 7/7 |
| C99 wrapping | 5/5 |
| Source-built Wasm compiler worker | 17/17 |
| Compiler-package integrity/admission tests | 6/6 |
| Extracted and relocated Wasm compiler worker | 17/17 |
| Relocated standalone export in Chromium | 1/1 |

The [original logs](receipts/2026-12-13-js-remainder/native/) and browser
records retain the observations. The package was extracted into a path
containing spaces and Unicode. Its worker regenerated the same C89/C99/JS
outputs as native `logoc`, executed reporter fixtures twice, preserved
diagnostics and passed cancellation/restart checks. Both the archive and
the extracted tree passed inventory, notice, size, mode and digest checks.

| Retained compiler archive | Bytes | Members including manifest | SHA-256 |
| --- | ---: | ---: | --- |
| [logoc-browser.tar.gz](receipts/2026-12-13-js-remainder/package/logoc-browser.tar.gz) | 234,722 | 16 | `2e996e8534588f64554bf1437264d0c9079210ec3e30228463159a0a5ae01286` |

The [original manifest](receipts/2026-12-13-js-remainder/package/manifest.json)
and [build receipt](receipts/2026-12-13-js-remainder/package/build.json)
identify the clean source and the actual tested loader/Wasm bytes. This
archive is a qualification artifact. It is not a new release, a refreshed
native compiler distribution, or a downstream consumer-pin update.

## Three-engine compiler and application execution

| Linux browser engine | Original compiler report | Original application report |
| --- | --- | --- |
| Chromium 158.0.8127.0 | [Compiler](receipts/2026-12-13-js-remainder/browser/compiler-chromium.json) | [Applications](receipts/2026-12-13-js-remainder/browser/javascript-chromium.json) |
| Firefox 153.0 | [Compiler](receipts/2026-12-13-js-remainder/browser/compiler-firefox.json) | [Applications](receipts/2026-12-13-js-remainder/browser/javascript-firefox.json) |
| WebKit 26.5 | [Compiler](receipts/2026-12-13-js-remainder/browser/compiler-webkit.json) | [Applications](receipts/2026-12-13-js-remainder/browser/javascript-webkit.json) |

Every engine generated **18 byte-identical C89/C99/JavaScript outputs**
relative to the native compiler, preserved the authored compiler error and
refused compilation without the required Wasm CSP permission. Application
reports match across engines apart from their names/versions. They include
the REMAINDER transcript and source-positioned type and zero-divisor errors
at line 2, column 9, plus existing worker lifecycle checks. The generated
JavaScript module for authored filename `startup-remainder.lgo` has SHA-256
`284c083967a74d0dd9dc1d4df4226186fb6e93b16c7498a5a4bc865a580a8663`.

The extended source also replays RANDOM/SIN: all 453 sine events for 226
angles remain within absolute tolerance 2⁻²⁴ of C99, with maximum difference
2⁻²⁵. This local replay does not relabel PR #97's queued hosted job.

The [edited/downloaded export report](receipts/2026-12-13-js-remainder/browser/edited-offline-export-chromium.json)
records **10 exports**, including REMAINDER, with two offline executions
each, **zero offline network requests**, ten rejected connectivity probes
and preservation of the previous download after a failed edit. The
[browser provenance](receipts/2026-12-13-js-remainder/browser/validation-full-browser.json)
preserves commands, browser versions, tested asset hashes and the initial
environment-only launch/argument failures separately from successful runs.
Linux WebKit does not establish native Safari or mobile acceptance.

## Hosted native and browser acceptance

The original implementation passed
[host CI run 49160418637](https://github.com/CrispStrobe/CrispLogo/actions/runs/49160418637)
and the complete
[browser run 49160463310](https://github.com/CrispStrobe/CrispLogo/actions/runs/49160463310).
The host workflow tested synthetic merge
`1005d8e5397d1104587a0ba9914de38bacb66e63`; the browser workflow checked out
head `59e52d252ba1849dda40baa3bec60f28f561b60e`. Both have the original
implementation tree `2ed6b7411848aae343495ec2b5f5841d8d56ae9f`.
The later six diagnostic-test rows have the separate completed local replay
described above; no hosted receipt is rewritten to name that later source.

Original reports, manifests, build receipts and timestamped log excerpts
are inventoried in the [hosted provenance index](receipts/2026-12-13-js-remainder/hosted/provenance.json).
The hosted native suite includes SDL and passes **86/86** CTest targets;
the local configuration above has 85. Its **72 JavaScript, 80 C99 and 22
compact tests** also pass. The hosted compiler/package workflow
passes both **17/17** worker suites, package checks, three-engine compiler
identity/application execution, disconnected edited exports and the
standalone interpreter harness. Its optional-provider configuration is
separate from the default local build, so the two compiler package hashes
are expected to differ. The hosted edited/exported matrix includes those
two provider fixtures: **12 exports**, each loaded twice offline, with zero
offline network requests and twelve rejected connectivity probes. The local
ten-export run above covers the default configuration.

The browser artifact `16696940570` contains **501,130 bytes**, matching the
advertised SHA-256
`b3ad4a230e650d164f972de0b53b519e6a55e7d8d15677f4044e08b6b6751fee`.
Its 235,167-byte compiler archive has SHA-256
`39e7b88bc3b9418a54b3316cb45a80fcfd561db0f7b59cff21559bcd46c6b769`;
the 178,452-byte interpreter archive has SHA-256
`cba1dfd7d41f31bac2617302104972b97f89c04a553b28fe73ad99d27be318fe`.
Both source receipts identify the clean original implementation head and
tree. The preserved inspection index records all inner-member hashes and
exact execution/source identities.

## Complete reviewed-source audit

All audits read the unchanged, hash-checked eleven-source archive:
[JavaScript](receipts/2026-12-13-js-remainder/audit-js.json),
[C99](receipts/2026-12-13-js-remainder/audit-c99.json), and
[compact C89](receipts/2026-12-13-js-remainder/audit-c89.json).

| Profile/source | Result at the qualified source |
| --- | --- |
| JavaScript complete sources | 3/11 admitted |
| C99 complete sources | 5/11 admitted |
| JavaScript startup | `WHILE`, line 34, column 3; previously `REMAINDER`, 29:18 |
| JavaScript Stars | `WRAP`, line 11, column 3 |
| C99 file server | `MEMBER`, line 43, column 23 |

CL10.11 now scopes the existing literal-predicate WHILE contract, including
reevaluation, Boolean validation, procedure return, inherited repeat count,
empty-loop cancellation and a fresh run afterward. Its exact next refusal
must be measured after implementation. The archived sorting helpers also
use word/list reporters, so whole startup execution remains separate.

## Integration boundary

The review order is RANDOM/SIN (#97), its qualification record (#98), then
REMAINDER (#99). CL10.10's implementation, local acceptance and original
hosted native/browser gates are complete. The six added test cases and
later documentation do not change production code. No ACK/CrispLLVM
execution is inferred for the newer REMAINDER commit from #97's retained
toolchain receipts.
Optional providers, whole Stars/startup, native Safari/mobile, release
packaging and consumer adoption retain their individual criteria.
