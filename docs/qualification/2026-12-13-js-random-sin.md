# JavaScript random numbers and sine — 13 December 2026

[PR #97](https://github.com/CrispStrobe/CrispLogo/pull/97) implements
CL10.7 (`RANDOM`/`RERANDOM`) and CL10.8 (`SIN`). The implementation source is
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
application execution; native Safari and the Wasm compiler/package gates
remain separate.

## Browser compiler and packaged acceptance

Hosted acceptance is pending. The committed tests require native and Wasm
compilers to generate identical RANDOM/SIN modules; both source-built and
relocated compiler packages must execute the fixtures and authored errors.
Chromium, Firefox and WebKit compare the complete sine trace, run seeded
and host-randomness cases, and exercise the real production worker.
The edited/downloaded offline export matrix includes both console fixtures.
CL10.7 and CL10.8 remain open until those hosted results are inspected.

The current [hosted run](https://github.com/CrispStrobe/CrispLogo/actions/runs/49156368628)
targets `270e74b44bc59d5e6108818ee74d730b53eeb333`. At the latest check on
13 December it was queued without a runner or executed steps; no hosted
success is inferred from that state. Its predecessor was cancelled by the
ready-for-review event before running. Inspect the successful job, original
engine reports and extracted-package results before merging PR #97 and
closing these two tasks.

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
archive and manifest hashes are in the inventory. This records prerequisites,
not an adoption, package release or new supplier execution.
