# Portable Logo / CrispLogo scope

Approved scope recorded 2026-12-03, before implementation. This document turns
the proposed portable Logo runtime and later compiler work into independent,
testable items. The implementation home is the owner's existing
[`CrispStrobe/pico-logo`](https://github.com/CrispStrobe/pico-logo) fork.

## 1. Baseline and licensing boundary

Initial source: Blair Leduc's Pico Logo at
`9fc26ed547e9d5153a3cc8b415e81e6460536287`, identical to the fork's initial
`main`. The interpreter is C11 and MIT-licensed; bundled littlefs has its own
BSD-3-Clause notice. Preserve both notices. The native host build is text-only
and uses POSIX host facilities. Upstream RP2350 support does not establish a
Windows, browser, RP2040 or AVR port.

The [example provenance record](EXAMPLE-PROVENANCE.md) identifies the admitted programs, removed ports and artifact-specific terms. Running `./dist.sh` builds a reproducible MIT example ZIP. Use `./dist.sh --device` for local firmware builds. The current Linux and WASM package inventories include the [Tailwind and PCG notices](qualification/2026-12-04-runtime-notices.md). Consumers with the previous WASM pin need a qualified replacement. The native and board targets generate help from the fork's original reference. PicoCalc also uses the new 128-glyph font. The [firmware dependency review](EXAMPLE-PROVENANCE.md#runtime-and-board-dependencies) records the additional terms for each target.

CL00 owns an explicit packaging allowlist and notice inventory, using core,
selected host/device code and reviewed dependencies only. Excluded inherited
material remains identifiable in source history; it does not enter new
runtime archives, browser payloads, bundled lessons or firmware images merely
because it is checked in. Separate build tools from redistributed runtime
dependencies, and inspect each selected target's SDK libraries as it is added.
Normal product paths must contain no NC or copyleft runtime, source, examples,
fonts or assets. Optional external reference tools may be used for testing
without being bundled or linked into that path.

Joshua Bell's [`jslogo`](https://github.com/inexorabletash/jslogo) at
`26dfcac41daa4477182ce7c1a00acbd913ab5fd5` is an Apache-2.0 candidate for an
independent browser implementation or comparison reference. Admission still
requires a file/dependency provenance check, including attributed snippets,
and a strict-CSP check. It is not automatically equivalent to the LCSI-derived
Pico dialect. Prefer one qualified C runtime across native/WASM hosts unless
the alternative demonstrates a concrete advantage; do not silently maintain
two incompatible production languages under one profile.

## 2. Scoped delivery and acceptance

### CL00 — Runtime and package admission (P0)

Record exact supplier revisions, selected files and licenses. Build a minimal
portable artifact that contains only the executable or selected source,
notices, and original reviewed examples. Acceptance: unpacked file inventory
and hashes match the manifest; required notices are present; forbidden or
unreviewed paths are absent; build-only tools are listed separately. A test
which injects an unapproved path must fail the package check.

### CL01 — Native CLI (P0; first implementation)

Add explicit execution modes suitable for shell tools and future integration:
evaluate source text, run a source file, and read a source stream. Retain the
interactive REPL's existing prompts and recovery mode. Batch execution does
not read an ambient startup file. Keep source input distinct from runtime
`readword`/`readlist` input when a file or expression supplies the source.

Program output goes to stdout. Usage, source-read, parse and evaluation errors
go to stderr and return a nonzero process status; successful execution returns
zero. Stop after the first uncaught batch error. Unfinished procedures/lists,
too-long input and stream read failures must not be reported as success or
silently truncated. Preserve filenames in host diagnostics where available.

Acceptance uses the actual built executable, not an output-only mock: file,
expression and stdin success; recursive procedures/dynamic scope/list results;
program input; unknown procedures; divide by zero; incomplete input; missing
files; startup isolation; and a failing source followed by an observable
statement which must not run. Run all native unit tests and inherited e2e
tests. The initial local target is Linux x64; macOS/Windows/ARM support needs
its own build and run result.

### CL02 — Host/session contract (P1; depends CL01)

Separate reusable initialization, execution and cleanup from the CLI only as
needed by real consumers. Define output, errors, input, time/randomness,
turtle operations, stop requests and resource limits through the existing
device abstraction. Verify two successive sessions, error recovery, stop of
a nonterminating program and no stale output after a run is retired. The core
currently has global state: do not advertise concurrent or reentrant sessions
until they are actually supported. Preserve C11, 32-bit float semantics and
the firmware's constrained memory budgets.

**2026-12-03 implementation:** [PR #4](https://github.com/CrispStrobe/pico-logo/pull/4)
supplies the initial synchronous Linux session library and adopts it in the
explicit CLI paths. The [contract](HOST-SESSIONS.md) specifies borrowed
devices, fresh interpreter state per run, session-local output IDs, latched
cancellation, initialization/retirement callbacks and cooperative resource
limits. Eighteen real same-process cases cover the lifecycle rather than
resetting state through the existing test scaffold. See the
[source-bound receipt](qualification/2026-12-03-host-sessions.md) for all
results, recovered negative controls and platform limits. Those CL02 results
alone do not qualify a worker/browser implementation; blocking host calls,
concurrency, input suspension and asynchronous message ownership require
separate implementation and evidence.

### CL03 — WASM/browser runtime (P1; depends CL00/CL02)

Compile the admitted C runtime to WASM with a small host adapter. Keep it off
the UI thread in an owned worker. Pin and hash all loader/runtime files,
preserve notices, and support offline loading with a clear missing-package
diagnostic. Acceptance: real browser execution and turtle output, source
errors, bounded output, Stop on an infinite loop, immediate restart, route
changes, disposal, and no stale messages or filesystem leakage across runs.
Node-only WASM execution is useful intermediate evidence, not browser proof.

**2026-12-04 qualification:** [PR #5](https://github.com/CrispStrobe/pico-logo/pull/5)
is merged at `d6e62de4f5109a927fb688609970e2d33e9766ff`. Clean source
`7b9519e3cd0ae07a7d1cd9ec80775d30af6254b4` passed all 13 real-browser
scenarios in Linux Chromium 151.0.7922.34 against its extracted 21-file package.
The pinned Emscripten build, parent-owned Stop/replacement, native-run identity,
independent turtle/message bounds and rendered canvas are qualified for this
standalone profile. See the [harness guide](BROWSER-HARNESS.md) and
[hosted receipt](qualification/2026-12-04-browser.md). The earlier
[blocked local attempt](qualification/2026-12-03-browser.md) remains historical
evidence. Local-only HTTP serving is established; other browser engines,
installed PWA caching and CL04 consumer availability retain their own gates.

### CL04 — Brickwright Code and turtle integration (P0 consumer; depends CL03)

Brickwright owns profile registration, language selection, source documents,
import/export and examples. A distinct permissive Logo profile preserves the
existing optional Berkeley Logo DOS guest. Run targets Controller/turtle
output with existing run/stop ownership and source autosave. Define geometry,
heading, origin, pen state, multiple turtles and screen modes explicitly.
Acceptance includes a square with independently checked edges, pen-up gaps,
recursion, edited-source rerun, save/reopen, error display, cancellation and
existing profile regressions. Do not mark the profile available before its
supplier package and end-to-end route are qualified.

The supplier gate is satisfied for the initial Chromium profile.
[Brickwright PR #2208](https://github.com/CrispStrobe/brickwright/pull/2208)
stages that exact archive and its notices. Reconcile Brickwright's live shared Code IDE, Run and
example-selection lanes before editing their UI paths. Package staging alone
does not close the authored-source, save/reopen or rendered-consumer criteria.

### CL05 — Source stepper and debugger (P1; depends CL02/CL04)

Expose source locations and procedure frames; implement step, continue,
breakpoints and variable inspection inside the Code tab. Procedure/list
evaluation and dynamic variables need clear source attribution. Acceptance:
steps visibly correspond to authored lines, nested calls and errors identify
their source, and Stop/restart never resumes a retired execution.

### CL06 — Native graphics and desktop packages (P1; depends CL00/CL02)

Add an SDL host adapter for turtle graphics, keyboard/mouse and optional audio
without pulling platform UI into `core/`. Preserve the text-only CLI. First
qualify Linux, then macOS and Windows builds and architectures independently.
Acceptance: rendered geometry and input behavior, clean quit, restart,
relocatable install, notice completeness and execution on each claimed host.
Signing/notarization and installer polish follow working artifacts.

### CL07 — GPIO, sensors and robot host adapters (P1)

Use explicit capabilities and the common device contract. Unsupported
operations produce useful diagnostics. Start with simulated GPIO/sensors and
a deterministic robot/turtle adapter in Brickwright, then measured firmware
and physical-board runs. Include pin ownership, reset/Stop state and resource
limits; no blanket promise that every primitive fits every board.

### CL08 — Compatibility and corpus curation (P0/P1)

Keep Pico Logo's language reference authoritative; document differences from
Berkeley/jslogo (dynamic scope, higher-order inputs, numbers, arrays, list
mutation and tail calls). Start with original permissive fixtures and reviewed
Pico tests. Optional independent interpreters are references, not dependencies
of distributed execution.

The first original CL08 regression fixes B110 in procedure titles. The
[native and browser receipt](qualification/2026-12-04-procedure-titles.md) records
the failure, the title-line diagnostic and recovery in the public input paths.

The private research corpus initially reports 2,286 files: 3 permissive, 272
copyleft, 2,011 unclear. Its broad `.l` collection includes 1,755 non-Logo Lisp
files among 2,010 RosettaCodeData entries. Curate by actual language/content
and preserve exclusions/provenance before quoting a compatibility percentage.
No bulk publication or vendoring of that corpus is authorized by this scope.
The [three public MIT examples](../tests/fixtures/ple/README.md) from
`rtoal/ple` at `eb6af6b549121c3fa39f570624f156548fe2a139` are now pinned
with their original notice and file hashes. Their native and WASM tests check
two exact successful outputs and one specified dialect refusal. The
[qualification receipt](qualification/2026-12-04-ple.md) records their scope
and the `FOR` defect exposed by the unchanged triples program.

Acceptance: each admitted fixture has an explicit license/source and expected
behavior; each dialect exclusion or unsupported program has a reason;
coverage reports state both the selected denominator and execution mode.
Fixing a discovered interpreter defect requires a focused failing regression
and an entry in `docs/bugs.md`.

### CL09 — Standalone application bundling (P1; depends CL00/CL06)

Bundle a program with a qualified native or offline WASM runtime and its
assets, input contract and notices. Qualify reproducible package identity,
relocation and execution without a development checkout. Describe it as an
interpreter bundle; an executable file alone is not evidence of Logo-to-native
compilation.

### CL10 / CL11 — Shared Logo frontend and executable compiler targets

The [compiler guide](LOGO-COMPILER.md) defines the admitted grammar, resource
limits and host callbacks. CL11 now includes a positioned frontend, C99
emitter and runtime for console and a single window-mode turtle. The
[qualification record](qualification/2026-12-04-native-compiler.md) covers
relocated execution, observable errors, dynamic scope, recursion and drawing.

| Next item | Acceptance |
| --- | --- |
| CL11 dialect coverage | Shipped hello and square execute unchanged. The [square qualification](qualification/2026-12-04-compiler-square.md) covers `LOCALMAKE`, `COUNT`, predicates, clear and visibility. The [parcel receipt](qualification/2026-12-04-compiler-parcel.md) covers multiline procedure blocks and one-based `ITEM`. The [computed-list receipt](qualification/2026-12-04-compiler-computed-lists.md) covers variable-arity `SENTENCE`, bounded retained lists and all four parcel prompts. The [whole-game receipt](qualification/2026-12-04-compiled-parcel-game.md) covers scripted input and branching for all four outcomes. The [stars replay](qualification/2026-12-05-compiled-stars.md) covers seeded randomness, absolute position, palette state and the final switch to wrap. The [viewport qualification](qualification/2026-12-05-compiled-wrap.md) covers pen-up and pen-down crossings, including corners and repeated wraps. Tail-call and deferred unary behavior still need separate fixtures. |
| CL05 compiler locations | Extend operation starts into authored ranges with stable statement and procedure IDs. Demonstrate step into, over and out through a nested call and loop. |
| CL10 ES module | Emit a static module from the same frontend. Compare the console and fractional turtle fixtures in Node and a real browser. Exercise occupied-loop Stop, stale-run refusal and restart in a worker. |
| CL11 portability | [CL11.1–2](COMPILER-TARGETS.md#desktop-and-distribution) qualify generated applications and hosted compilers by desktop ABI. [CL11.3–5](COMPILER-TARGETS.md#generated-firmware) cover generated Pico firmware. [CL11.6 and CL10.1–2](COMPILER-TARGETS.md#browser-execution-and-export) cover the application worker, static ES module and local compilation of edited source. |
| CL12 compact targets | [CL12.1–4](COMPILER-TARGETS.md#compact-c89-and-ack) qualify a compact Logo profile through ACK C89, full EM44 and Linux/i386, then full EM22 and an 8080 CP/M program. Measurements determine whether to open a direct EM backend. |

### CL12 — Compact C89 and constrained targets

The [compact console compiler](COMPACT-C89.md) and [target receipts](qualification/2026-12-04-compact.md)
qualify the bounded profile on Linux, through ACK EM44/EM22 and for two
8080 CP/M applications. [CL12.5](qualification/2026-12-04-cpm-stack.md)
adds per-program stack sizing and measures six programs at a 2,048-byte
reservation, including 16 simultaneous procedure calls and the error path.

Measure a compact runtime and its admitted Logo operations before designing
a bytecode VM. Generated C99 firmware on Pico 2 has its own CL11.3–4 tasks.
Static limits, float support, stack usage, code/data size, file I/O
and turtle capabilities are part of each profile. Acceptance requires a real
compiled/linked image and executed workload under the named hardware or
emulator, with explicit limitations. Do not infer fit from CPU instruction
set support alone.

### CL13 — Academy lessons (P1 consumer)

Use original or explicitly permissive lessons progressing through turtle
geometry, loops, procedures, recursion, list processing and robotics. Track
source/asset attribution independently from runtime licensing. Validate every
shipped example on its named profile, keep import/edit/save flows, and reuse
Brickwright's existing curriculum model.

## 3. Platform qualification tiers

| Platform | Initial status | Required work before a support claim |
| --- | --- | --- |
| Linux x64 CLI / serial sessions | Initial CL00/CL01/CL02 host slices implemented | Preserve [CLI](HOST-CLI.md) and [session](HOST-SESSIONS.md) qualification; broader system-library/portability admission remains separate |
| Linux ARM64 / ARMv7 | [Native ARM64 compiler and four C99 applications qualified](qualification/2026-12-04-desktop-arm64.md) | Host-session qualification on ARM64 and native build/run on ARMv7 |
| macOS ARM64 / x64 | [Native ARM64 compiler and four C99 applications qualified](qualification/2026-12-04-desktop-arm64.md) | Intel execution, desktop packaging and optional signing |
| Windows x64 / ARM64 | Port work | Replace/adapt POSIX assumptions; real build/run and package |
| Browser / WASM / Web Worker | Initial Linux Chromium CL03 qualified; subsequent CL08 build also verified in Linux Firefox | Preserve the [original CL03 receipt](qualification/2026-12-04-browser.md) and the [two-engine CL08 receipt](qualification/2026-12-04-ple.md). Safari, mobile, installed offline and consumer integration remain open |
| PWA / Tauri | Consumer packaging planned | Qualified browser/native runtime, lifecycle and offline checks |
| RP2350 Pico 2 / Pico 2 W / Pico Plus 2 W | Existing upstream board presets | Preserve builds; separately audit firmware dependencies and filesystem contents |
| ESP32 / C3 / S3, STM32, micro:bit v2, PyBadge | Candidates | Device adapters, SDK/license review and measured RAM/flash; individual qualification |
| RP2040 / ESP8266 | Constrained research | Current RP2350 memory use is not evidence of fit; reduce/measure profile first |
| AVR Uno/Nano, STC89C52RC, Z80/8080 CP/M, 6502, DOS 8086/186/286 | Subset/VM research | CL12 with explicit memory/runtime contract, emitted image and real/emulated run |

## 4. First implementation and saving policy

Merge scope first in this fork and Brickwright's plans. Begin CL01 with an
actual failing process regression, then implement the minimum batch interface
and rerun the complete native suite. Save coherent code/test/documentation
checkpoints to the fork remotely, preserving exact source identity. Before
merging, recheck incoming branches/PRs, the candidate diff, current default
head and applicable CI; never force-move another writer's work or relax a
gate. Record observed build and execution results, with remaining gaps, in
PLAN.md and an appended dated roadmap entry.
