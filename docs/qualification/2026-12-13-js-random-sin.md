# JavaScript random numbers and sine — 13 December 2026

[PR #97](https://github.com/CrispStrobe/CrispLogo/pull/97) completed
CL10.7 (`RANDOM`/`RERANDOM`) and CL10.8 (`SIN`) and merged as
`0bcd8520ecde374a8a8fa1336f3f2f66d0e22ac5` after its successful hosted
browser/compiler/package gate and original artifact inspection.
The implementation source is
`3a7c1fd494e662c6f0808a7ad8b8c1af011515a4`; the validation follow-up
`f2e17f357bea63063c9f949536ffe2b71adddef0` separates an empty quoted word
from its closing parenthesis in a test. It changes no runtime or emitter.
The remotely published equivalent is `270e74b44bc59d5e6108818ee74d730b53eeb333`: both
commits have tree `763bac33850ddbb4b99faa26aa85483721876c75`. The local
comparison receipt retains the original local commit identity.

## Runtime contracts

The JavaScript emitter admits the same one-input `RANDOM` and zero/one-input
`RERANDOM` forms as C99. Before seeding, `host.randomU32()` provides one exact
uint32 Number. Missing, invalid and throwing callbacks produce authored
Logo diagnostics. The browser application worker uses
`crypto.getRandomValues` for that callback. After seeding, an exact BigInt
translation of the shared fixed-stream PCG32 generator supplies the draws.
Every emitted module includes the complete upstream MIT grant and credits.

Numeric conversion occurs before range checks and before entropy requests.
Bounds are truncated only after their binary32 value is checked against
1 and INT_MAX. Each accepted call consumes one draw, including bound 1.
The modulo result is converted back to binary32, preserving C99's rounding
at large integer boundaries. Seeds are finite binary32 numbers reduced
modulo 2³² and truncated to uint32. Each invocation starts unseeded.

`SIN` uses the native binary32 degree-to-radian constant and multiplication,
then rounds the sine result to binary32. Tests cover signed zero, numeric
words, nonfinite arithmetic results, authored mixed-case diagnostics,
input evaluation effects and the shared eight-call staging limit.
The comparison allows a measured absolute tolerance instead of promising
identical math-library bits for every possible angle.

## Native execution

The [native results](receipts/2026-12-13-js-random-sin/native-results.json)
record the source/tree, executable identities, build flags, tool versions,
successful log hashes and retained original report hashes.

| Suite | Passed |
| --- | ---: |
| Native CTest targets | 85/85 |
| Standalone JavaScript Node tests | 67/67 |
| C99 compiler tests | 80/80 |
| Compact C89/MCS-51 compiler tests | 22/22 |
| Turtle applications | 6/6 |
| C99 Stars | 9/9 |
| C99 startup | 7/7 |
| C99 wrapped movement | 5/5 |

Node runs the generated ES modules after relocation and source removal.
The seeded fixture agrees byte for byte with the interpreter and C99;
four independently retained full-width native PCG vectors are also checked
after bounded draws. Tests distinguish host entropy, explicit seeding,
re-seeding, result rounding and state reset after a failed run. They check
once-only input effects, invalid inputs, callbacks and staging overflow.

The sine trace compares **226 angles and 453 complete turtle events**, twice
through the same imported module. Its maximum raw difference from C99 was
**2⁻²⁵ (2.9802322387695312e-8)**, below the required
**2⁻²⁴ (5.960464477539063e-8)**. Runtime numeric-word console output had
maximum difference zero. The raw comparison happens before PRINT's
six-significant-digit formatting; the separate console bound is 1e-6.
The tested angles include quadrants, negative/large values, rounding
boundaries and subnormal input. This finite set does not establish a bound
for every binary32 input or every platform math library.

The execution environment went offline during the initial baseline build.
Work was preserved through GitHub, then checked out and built in the
recovered environment. The earlier direct V8 runtime/syntax checks were
supplemental; the table above records actual completed compiler execution.
Graphify was unavailable and no generated graph was present.

## Local Chromium and WebKit application replay

The [original report](receipts/2026-12-13-js-random-sin/javascript-chromium-local.json)
records Chromium **158.0.8127.0** with Playwright **1.62.1** on Linux.
It passed seeded draws, two executions of the same imported module,
three deterministic host words, absent/invalid/throwing hosts, and authored
`SIN`, `RANDOM` and `RERANDOM` errors. A test-only worker bootstrap injects
a fixed uint32 into the production worker's actual entropy callback and
checks that it requested exactly one word.

The same browser compared all 453 sine events to the native C99 trace,
with maximum difference 2⁻²⁵. This check uses the native-generated module;
the actual browser compiler and extracted package have separate acceptance
below.

A subsequent unchanged replay passed in Linux **WebKit 26.5**, using
Playwright 1.62.1 and its pinned WebKit revision 2336. The
[original WebKit report](receipts/2026-12-13-js-random-sin/javascript-webkit-local.json)
has exactly the same observations and generated-module hashes as Chromium,
apart from the engine and version fields. This includes all 453 sine events,
seeded and host-supplied draws, the production worker, authored errors,
cancellation and fresh invocations. Its maximum sine difference was also
2⁻²⁵. The [provenance](receipts/2026-12-13-js-random-sin/webkit-local-provenance.json)
records the original report hash, command, compiler hash, launcher, actual
MiniBrowser executable and WebKit library identities. This is Linux WebKit
application execution; native Safari remains separate. The later Wasm
compiler/package results are recorded below.

## Browser compiler and packaged acceptance

The [hosted run](https://github.com/CrispStrobe/CrispLogo/actions/runs/49156368628)
completed successfully on head `270e74b44bc59d5e6108818ee74d730b53eeb333`.
The merged commit has the same complete tree
`763bac33850ddbb4b99faa26aa85483721876c75`. The original artifact, all
inventoried package files and the following reports were inspected before
closing CL10.7 and CL10.8. The earlier queued state is superseded by this
execution; the cancelled predecessor supplies no evidence.

| Hosted check | Verified result |
| --- | --- |
| Source-built Wasm compiler worker | 16/16 tests, zero failures |
| Extracted compiler package after relocation | 16/16 tests, zero failures |
| Compiler package admission | 6/6 tests |
| Actual browser compiler and generated JavaScript | Chromium 151.0.7922.34, Firefox 153.0 and Linux WebKit 26.5 |
| Sine application trace in every engine | 226 angles, 453 events; maximum difference 2⁻²⁵ within 2⁻²⁴ |
| Edited/downloaded Chromium exports | Eleven exports, each loaded twice offline; zero offline network requests |

The original [compiler reports](receipts/2026-12-13-js-random-sin/hosted/browser/compiler-chromium.json)
and [application reports](receipts/2026-12-13-js-random-sin/hosted/browser/javascript-chromium.json)
are retained for all three engines in the
[browser provenance index](receipts/2026-12-13-js-random-sin/hosted/browser/provenance.json).
Their observations agree apart from engine/version. They cover native/Wasm
module identity, seeded draws, two executions of the same imported module,
three deterministic host words, missing/invalid/throwing hosts, the real
production worker's single-word entropy callback and authored
`SIN`/`RANDOM`/`RERANDOM` diagnostics.

The 16-file compiler package has archive SHA-256
`50cda038be6ca549926f57c3d1038ccb25fe2cdbef9c8f53f9c7fd4c6f0ed9b1`
and [manifest](receipts/2026-12-13-js-random-sin/hosted/browser/compiler-manifest.json)
SHA-256 `d7475085729b15d34ca27ce6475a25d059142c82c32b03ae6635a8b7e952e9c5`.
The manifest and [build receipt](receipts/2026-12-13-js-random-sin/hosted/browser/compiler-build.json)
both name the clean qualified source. Every inventoried file's size, mode
and hash matches the original archive. The worker replay after extraction
and relocation is retained in the original
[timestamped job excerpt](receipts/2026-12-13-js-random-sin/hosted/browser/compiler-package-checks.log).

The [offline export result](receipts/2026-12-13-js-random-sin/hosted/browser/offline-export.json)
is the original JSON printed by the successful job, with only timestamp
prefixes removed. Its [unaltered timestamped log excerpt](receipts/2026-12-13-js-random-sin/hosted/browser/offline-export.log)
is retained alongside the extraction provenance. It includes the RANDOM
and SIN fixtures, preserves the previous export after a failed edit and
records eleven rejected connectivity probes. The run includes the selected
CrispLib ceiling-division and packed-BCD providers; their exact pins are
recorded without extending acceptance to every optional combination.

The same artifact retains the 23-file interpreter package and its original
13-scenario Chromium report, plus three-engine compiled-C99 application
reports. Both package inventories and all 111 interpreter build-input hashes
were verified against the qualified revision. This Emscripten workflow does
not close the separate CrispLLVM browser/live-input tasks, native Safari,
consumer adoption or new distribution releases. No REMAINDER result from
PR #99 is used to qualify PR #97.

## Hosted C toolchain and desktop refresh

The [ACK/CrispLLVM run](https://github.com/CrispStrobe/CrispLogo/actions/runs/49156368570)
completed successfully after this record's initial native replay. Its
original reports and revision files are retained unchanged. The
[provenance and inspection index](receipts/2026-12-13-js-random-sin/hosted/provenance.json)
records the eight downloaded C toolchain/desktop artifact hashes, every
member's size and hash, fixture/report consistency checks, workflow jobs
and the remaining queue.
Receipt inspection here is separate from the original hosted execution.

| Source identity | Value |
| --- | --- |
| PR #97 head; desktop `source.txt` | `270e74b44bc59d5e6108818ee74d730b53eeb333` |
| Synthetic PR merge; ACK/CrispLLVM revision files | `5b20d4c6c69a1f3fb43639a70b812a09afd3fd2b` |
| Complete tree shared by both revisions | `763bac33850ddbb4b99faa26aa85483721876c75` |

GitHub commit metadata identifies the synthetic merge's parents as main
`88b6e71d7afae103b21436ec08ed27fe8caf64fd` and the PR head, and gives both
the same tree. This establishes that the two workflow checkout policies
tested the same source tree. It does not substitute a later commit identity
into any original receipt.

| Route | Preserved execution result |
| --- | --- |
| Compact C89, ACK `9314c7160650612a94a2ef047fa7de18faf96174` | [Both EM44/i386 fixtures](receipts/2026-12-13-js-random-sin/hosted/ack/ack-em44-i386.json) and [all six EM22 cases](receipts/2026-12-13-js-random-sin/hosted/ack/ack-em22.json), with expected output/status, ABI and memory measurements, startup omission and mixed-model rejection. |
| Rich C99, CrispLLVM 0.6.1 / adapter 0.8.0 | [15/15 required checks](receipts/2026-12-13-js-random-sin/hosted/crispllvm/crispllvm.json): all four Parcel paths, edited input/source, located failures, Square callbacks, cancellation/restart and dynamic-`RUN` refusal. |

Both toolchain reports identify native `logoc` SHA-256
`f2e9b6ff48d957b427e18c30f90835fd2d5791ebd110b9fa18314ce508e6a744`.
The seven compiler-source hashes in the ACK report match the PR head.
CrispLLVM's source remains `3092ee5f34b8a6a2df91f9eff43df1aa3d7ce6c3`;
the successful job log verifies archive SHA-256
`67b42b0f7b1151ef65936c572721d9c8b9358fe3ef4592053cbe106125a03966`
and manifest SHA-256
`3165971c11cc11074bc7c68db43978ad981bf5d6e400a19de6e99c1dbb53da55`.
These are new executions for the existing C profiles. They do not execute
the JavaScript emitter or close the CrispLLVM browser/live-input tasks.

The separate [desktop run](https://github.com/CrispStrobe/CrispLogo/actions/runs/49155660916)
has five completed, inspected receipt sets for the PR head:

| Native host | Original receipt set | Inspected result |
| --- | --- | --- |
| Linux x86-64, Ubuntu Clang 18.1.3 | [Application report](receipts/2026-12-13-js-random-sin/hosted/desktop/linux-x86_64/applications/report.json), driver and ABI reports | Nine application observations, seven driver cases and five ELF64 executable identities. |
| Intel macOS, Apple Clang 17.0.0, SDK 15.5 | [Transferred applications](receipts/2026-12-13-js-random-sin/hosted/desktop/macos-x86_64/transferred/report.json), [native regeneration](receipts/2026-12-13-js-random-sin/hosted/desktop/macos-x86_64/native/report.json), driver and ABI reports | Both nine-observation application sets, seven driver cases and nine Mach-O x86-64 executable identities. |
| Linux ARM64, Ubuntu Clang 18.1.3 | [Transferred applications](receipts/2026-12-13-js-random-sin/hosted/desktop/linux-arm64/transferred/report.json), [native regeneration](receipts/2026-12-13-js-random-sin/hosted/desktop/linux-arm64/native/report.json), driver and ABI reports | Both nine-observation application sets, seven driver cases and nine ELF64 AArch64 executable identities. |
| Windows ARM64, LLVM-MinGW Clang 21.1.5 / UCRT | [Transferred applications](receipts/2026-12-13-js-random-sin/hosted/desktop/windows-arm64/transferred/report.json), [native regeneration](receipts/2026-12-13-js-random-sin/hosted/desktop/windows-arm64/native/report.json), driver and ABI reports | Both nine-observation application sets, eight driver cases and nine PE32+ ARM64 executable identities; native ARM64 process/host fields are retained. |
| Windows x64, LLVM-MinGW Clang 21.1.5 / UCRT | [Transferred applications](receipts/2026-12-13-js-random-sin/hosted/desktop/windows-x64/transferred/report.json), [native regeneration](receipts/2026-12-13-js-random-sin/hosted/desktop/windows-x64/native/report.json), driver and ABI reports | Both nine-observation application sets, eight driver cases and nine PE32+ x86-64 executable identities; native process/host fields are retained. |

All four generated-C hashes in each consumer's native manifest match the
Linux producer. The original generated-C archive was also inspected against its
[retained manifest](receipts/2026-12-13-js-random-sin/hosted/desktop/generated/manifest.json)
and the source fixtures. The application reports preserve fractional SVG
geometry, positioned failure, all four Parcel outcomes, Ctrl-Z handling and
four prompt-before-reply exchanges with CRLF replies. Driver reports retain
the previous output after failure, reject three input aliases, leave no
temporary files and replace the output after a successful compilation.
Windows additionally rejects a case-only input alias and a locked output
replacement; its original CRLF SVG and driver diagnostics are preserved.

At the **13 December, 21:51 CET** inspection, Apple Silicon was the only
desktop job still queued without executed steps; CL11.2 remains open.
The general host CI job was also queued. The dedicated browser/compiler/
package gate passed and its inspected results close CL10.7 and CL10.8.
Older receipt sets remain valid for their named revisions and do not supply
the missing Apple Silicon result. No consumer pin or downloadable release
was changed by this receipt update.

## C output preservation and pre-implementation checks

The [independent baseline comparison](receipts/2026-12-13-js-random-sin/c-output-parity-and-preimplementation.json)
builds `88b6e71` separately and compares it with `f2e17f3`.
All **22** C89/C99 archive combinations retain identical return codes,
stdout, diagnostics and generated bytes or absence. The five admitted C99
programs are byte-identical. Two additional successful compact C89 fixtures
also emit identical bytes. This establishes local emission preservation;
it is not a new ACK or CrispLLVM target replay.

The baseline rejects the new random fixture at `RERANDOM` 3:4, the sine
fixture at `SIN` 4:24, the angle fixture at `SIN` 4:29 and an isolated
`RANDOM` call at 1:7. The current compiler admits all four. This separately
confirms that the new coverage exercises capabilities missing before the
implementation.

## Complete reviewed-source audit

The original [JavaScript audit](receipts/2026-12-13-js-random-sin/javascript-archive.json)
and [C99 audit](receipts/2026-12-13-js-random-sin/c99-archive.json) cover the
eleven unchanged members of the admitted source archive.

| Profile/source | Observed result |
| --- | --- |
| JavaScript complete sources | 3/11 admitted |
| C99 complete sources | 5/11 admitted |
| JavaScript `samples/stars` | Next refusal: `WRAP`, 11:3 — CL10.9 |
| JavaScript `startup` | Next refusal: `REMAINDER`, 29:18 — CL10.10 |

The other first refusals remain unchanged. Full Stars/startup JavaScript
execution, startup's complete arc/circle helpers, native Safari/mobile,
consumer adoption, downloadable releases and desktop closeout retain
their own criteria. Apple Silicon desktop qualification is still open;
the old queued job was cancelled before executing and supplied no receipt.

## Consumer and supplier pin handoff

The [read-only inventory](receipts/2026-12-13-js-random-sin/consumer-supplier-pins.json)
records Brickwright main at `af089ee0e073cfdf6db6e29d29aad44a9cd05860`
and CrispLogo main at `88b6e71`. It preserves immutable links and full
source/tree/archive/manifest/build/Wasm identities for the next CL04.1 task.

| Consumer input | Source | Distinction to preserve |
| --- | --- | --- |
| `pico-logo-browser.lock.json` | `7b9519e` | Interpreter runtime package, independently pinned. |
| `crisplogo-compiler.lock.json` | `8cbc25a` | General compiler package. |
| `overlay/scratch-gui/static/ack-circuit/logo/build.json` | `3ce85fa` | Newer, separate compiler built with `LOGO_ENABLE_CIRCUIT=ON`. |

All three snapshots predate this change. A general compiler update must
preserve the separate circuit configuration and interpreter pin. No consumer
artifact was replaced during this work. The observed CrispLogo compatibility
workflow retains ACK `9314c716` and CrispLLVM `v0.6.1`; their exact selected
archive and manifest hashes are in the inventory. The inventory itself
records prerequisites, not an adoption or package release. The later
[hosted refresh](#hosted-c-toolchain-and-desktop-refresh) records the new
executions against those same selected suppliers.
