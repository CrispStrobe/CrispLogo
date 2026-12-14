# Portable Logo / CrispLogo scope

Approved scope recorded 2026-12-03, before implementation. This document turns
the proposed portable Logo runtime and later compiler work into independent,
testable items. The implementation home is the owner's
[`CrispStrobe/CrispLogo`](https://github.com/CrispStrobe/CrispLogo) fork.

The original milestone criteria below remain the scope contract. Completed
slices retain their dated receipts; the numbered follow-ups identify the
remaining implementation, consumer acceptance and evidence work as of
13 December 2026. [PLAN.md](../PLAN.md) is the execution queue, and the
[compiler target roadmap](COMPILER-TARGETS.md) owns the detailed compiler,
ACK, CrispLLVM and distribution tasks.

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

The [compiler roadmap's CL00.2 and CL00.3](COMPILER-TARGETS.md) track
current-source distributions and admission of a selected Pico 2 UF2 package.
Rebuilding a compiler from source does not refresh an existing published
archive or a consumer's pin.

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
evidence. The [merged interpreter replay](qualification/2026-12-05-merged-interpreter-browser.md)
subsequently passed the same 13 scenarios in Linux Chromium, Firefox and
WebKit from a verified 23-file archive with no external requests. Native
Safari/mobile, installed packages and the actual consumer route retain
their own gates.

### CL03.1 Browser and installed-package cells

- **Prerequisite:** Select a named browser/OS or installed-package cell and
  an admitted runtime/compiler archive; use CL00.2 if a replacement is needed.
- **Deliverable:** Replay native Safari and selected mobile browsers, then
  a selected PWA or Tauri platform, recording each cell independently.
- **Done when:** Edited source, drawing, diagnostics, input, Stop/restart,
  disposal and stale-message refusal pass on that cell. An installed package
  also passes fresh installation, offline reload and its update/recovery path.
- **Boundary:** Linux WebKit evidence remains valid but does not qualify
  native Safari, iOS or every installed-package platform.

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

### CL04.1 Reconcile and refresh consumer pins

- **Prerequisite:** Inspect Brickwright's current merged pins and receipts;
  select the required interpreter and compiler feature sets separately.
- **Deliverable:** Adopt existing qualifying artifacts, or refresh the
  interpreter runtime pin and `logoc-browser` compiler pin independently from
  CL00.2, including staged files, notices and supplier identities.
- **Done when:** Clean package checks agree with each selected archive's
  digest and inventory, and each required profile/provider is available from
  the extracted artifact. Record which existing pins were retained or changed.
- **Boundary:** Do not replace a newer qualified pin with an older receipt.
  The existing [ACK compact route](https://github.com/CrispStrobe/brickwright/pull/2436)
  is an integration to reconcile, not evidence that every route is absent.

### CL04.2 Qualify the edited-source consumer route

- **Prerequisite:** CL04.1 and the live Code/Controller implementation;
  choose the interpreter, ACK or CrispLLVM route being claimed.
- **Deliverable:** Adopt a matching existing receipt or replay edited source
  in the assembled consumer with its selected pins.
- **Done when:** A changed literal and procedure affect output or independently
  checked Square edges and a pen-up gap; save/reopen in fresh storage preserves
  the edit; authored errors, Stop/restart and stale-run refusal pass. Recheck
  the existing Berkeley Logo profile and record the actual route used.
- **Boundary:** Supplier package checks alone do not close this journey.
  CrispLLVM browser and live-input gates are CL11.8 and CL11.9, respectively.
  For compact ACK, check console output and positioned refusals for
  unsupported forms. Square/pen-gap checks apply to a drawing-capable route;
  prompt-by-prompt Parcel input is outside compact ACK acceptance.

### CL05 — Source stepper and debugger (P1; depends CL02/CL04)

Expose source locations and procedure frames; implement step, continue,
breakpoints and variable inspection inside the Code tab. Procedure/list
evaluation and dynamic variables need clear source attribution. Acceptance:
steps visibly correspond to authored lines, nested calls and errors identify
their source, and Stop/restart never resumes a retired execution.

### CL05.1 Authored-source stepping

- **Prerequisite:** CL04.2 runs edited source through a selected execution
  profile, with stable source locations and procedure identity.
- **Deliverable:** Implement or complete the Code-tab stepping adapter,
  breakpoints and frame/variable inspection for that profile.
- **Done when:** Step into, over and out through a nested procedure and loop;
  inspect a dynamically scoped variable; stop on an authored breakpoint and
  error; Stop/restart never resumes the retired run.
- **Boundary:** Positioned error messages alone are not a debugger, and a
  qualified interpreter stepper does not qualify each compiler backend.

### CL06 — Native graphics and desktop packages (P1; depends CL00/CL02)

Add an SDL host adapter for turtle graphics, keyboard/mouse and optional audio
without pulling platform UI into `core/`. Preserve the text-only CLI. First
qualify Linux, then macOS and Windows builds and architectures independently.
Acceptance: rendered geometry and input behavior, clean quit, restart,
relocatable install, notice completeness and execution on each claimed host.
Signing/notarization and installer polish follow working artifacts.

The [Linux x86-64 SDL slice](LINUX-SDL.md) is complete: the relocated
seven-file installation passed rendered Square/pen-gap checks, typed input,
resize, F5 replacement during a pending read and Escape from an occupied loop.
The SDL-enabled build passed all 86 CTest entries. Preserve this result.

### CL06.1 macOS and Windows SDL packages

- **Prerequisite:** Select one OS/architecture, SDL dependency and packaging
  format, using the existing Linux adapter and CL00 admission rules.
- **Deliverable:** Adapt and package the interpreter on that desktop cell;
  record its runtime libraries and notices.
- **Done when:** The extracted, relocated install draws the checked Square
  and pen-up gap, accepts input, resizes, reloads edited source during a pending
  read, reports an authored error and exits an occupied loop cleanly.
- **Boundary:** Console compiler qualification does not qualify SDL graphics.
  Mouse/audio, signing and additional drawing modes remain separately scoped;
  do not reopen the completed Linux slice.

### CL07 — GPIO, sensors and robot host adapters (P1)

Use explicit capabilities and the common device contract. Unsupported
operations produce useful diagnostics. Start with simulated GPIO/sensors and
a deterministic robot/turtle adapter in Brickwright, then measured firmware
and physical-board runs. Include pin ownership, reset/Stop state and resource
limits; no blanket promise that every primitive fits every board.

### CL07.1 Simulated GPIO

- **Prerequisite:** Select a consumer board adapter, pin map and capability
  contract; use CL04.2 if the controls live in the Code/Controller route.
- **Deliverable:** Connect one write/read GPIO exercise to deterministic
  simulated pin state and useful unsupported-pin diagnostics.
- **Done when:** A learner writes and reads the selected pin, sees the expected
  state, receives an authored error for an invalid pin, and Stop/reset releases
  ownership before a fresh run.
- **Boundary:** Simulation does not qualify electrical behavior, physical
  sensors or another board's GPIO provider.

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

[CL08.1 in the compiler roadmap](COMPILER-TARGETS.md) records the remaining
optional-provider matrix work by reporter, supplier revision and execution
profile. Existing bindings and their per-provider receipts remain completed;
do not infer all combinations from a default no-provider toolchain run.

### CL09 — Standalone application bundling (P1; depends CL00/CL06)

Bundle a program with a qualified native or offline WASM runtime and its
assets, input contract and notices. Qualify reproducible package identity,
relocation and execution without a development checkout. Describe it as an
interpreter bundle; an executable file alone is not evidence of Logo-to-native
compilation.

The [interpreted Parcel package for Linux x86-64](qualification/receipts/2026-12-05-interpreted-parcel/README.md)
already satisfies that named slice: two builds produced the same 12-file ZIP,
all four transcripts passed after relocation, prompts preceded replies, and
the launcher executed an edit to the packaged Logo source.

### CL09.1 Compiled Parcel standalone package

- **Prerequisite:** Qualify current rich-C99 Parcel with the Linux x86-64
  console host and selected distribution inputs; apply CL00 admission to
  the generated application's actual link and package inputs.
- **Deliverable:** Package the generated Parcel executable with the runtime
  inputs, reviewed source, input contract and notices it actually needs.
- **Done when:** Two clean builds reproduce the declared archive; its
  extracted executable runs without the development checkout or compiler;
  all four transcripts match after relocation; prompts precede replies;
  explicit EOF and a fresh run work. Record hashes, dependencies and the
  difference between editing source and rebuilding this compiled package.
- **Boundary:** Preserve both the completed interpreted Parcel package and
  the [compiled compact-console Linux package](qualification/receipts/2026-12-05-compact-linux/README.md).
  This task adds the rich compiled game on one host. Graphics, other OS/ABI
  packages and offline-Wasm distribution each need their own receipt.

### CL10 / CL11 — Shared Logo frontend and executable compiler targets

The [compiler guide](LOGO-COMPILER.md) defines the admitted grammar, resource
limits and host callbacks. CL11 includes a positioned frontend, C99
emitter and runtime for console and a single turtle. The
[qualification record](qualification/2026-12-04-native-compiler.md) covers
relocated execution, observable errors, dynamic scope, recursion and drawing.

The [13 December toolchain record](qualification/2026-12-13-toolchains.md)
qualifies current-source compact C89 with the pinned ACK EM44, Linux/i386 and
EM22 routes, and all 15 required rich-C99 cases through CrispLLVM v0.6.1.
Native MCS51 emission is a fourth target with its own restricted integer
profile; the browser compiler API still exposes C89, C99 and JavaScript.
These are named profiles, not full interpreter or all-backend coverage.

| Area | Completed baseline and remaining scope |
| --- | --- |
| CL11 dialect coverage | Shipped hello and square execute unchanged. The [square qualification](qualification/2026-12-04-compiler-square.md) covers `LOCALMAKE`, `COUNT`, predicates, clear and visibility. The [parcel receipt](qualification/2026-12-04-compiler-parcel.md) covers multiline procedure blocks and one-based `ITEM`. The [computed-list receipt](qualification/2026-12-04-compiler-computed-lists.md) covers variable-arity `SENTENCE`, bounded retained lists and all four parcel prompts. The [whole-game receipt](qualification/2026-12-04-compiled-parcel-game.md) covers scripted input and branching for all four outcomes. The [stars replay](qualification/2026-12-05-compiled-stars.md) covers seeded randomness, absolute position, palette state and the final switch to wrap. The [viewport qualification](qualification/2026-12-05-compiled-wrap.md) compares pen-up and pen-down crossings, including corners and repeated wraps. [Compiler regressions](../tests/test_compiler.py) cover deferred unary results and explicit refusal of self-tail calls whose dynamic scope cannot be preserved. [CL11.11 word endings and unchanged `pfs.trim`](qualification/2026-12-13-language-slices.md), the later parent/extension/MIME/head helpers and [CL11.17 raw markup/navigation](qualification/2026-12-14-startup-drawing-http-element.md) are implemented. The next scoped page work is bounded quoted UTF-8 and directory/file-row execution. |
| CL05 compiler locations | Positioned diagnostics already exist. [CL05.1](#cl051-authored-source-stepping) adds authored ranges, stable statements/frames and consumer stepping for the selected profile. |
| CL10 ES module | [CL10.1–2](COMPILER-TARGETS.md#browser-execution-and-export) are complete: static modules, real-browser workers and edited-source export. FS/FULLSCREEN and WINDOW are implemented. [CL10.3 palette and CL10.4 `INT`](qualification/2026-12-13-language-slices.md), [CL10.6 `ABS`](qualification/2026-12-13-js-abs.md) and [CL10.5 `SETPOS`](qualification/2026-12-13-js-setpos.md) passed native and three-engine replay, including explicit relocated-package checks. [CL10.7 `RANDOM` and CL10.8 `SIN`](qualification/2026-12-13-js-random-sin.md), and [CL10.10 `REMAINDER`](qualification/2026-12-13-js-remainder.md), have completed native, three-engine and hosted compiler/package acceptance. [CL10.11 `WHILE`](qualification/2026-12-13-js-while.md) passes current local native, three-engine, relocated-package and offline checks, including the B128 predicate correction. [CL10.9 `WRAP`](qualification/2026-12-14-js-wrap.md) adds wrapped movements and the complete seeded Stars drawing. CL10.12–16 add startup word/list reporters and unchanged insertion/sorting; [CL10.17](qualification/2026-12-14-startup-drawing-http-element.md) adds complete arc/circle execution, independent geometry/raster checks and cancellation/restart. |
| CL11 portability | [CL11.1–2](COMPILER-TARGETS.md#desktop-and-distribution) cover desktop execution; [all six native desktop receipt sets](qualification/2026-12-14-js-wrap.md#desktop-compiler-qualification) are verified, including Apple Silicon. CL11.3 cross-build and CL11.6 application-worker/live-terminal slices remain complete. [CL11.4–5](COMPILER-TARGETS.md#generated-firmware) retain the separate physical Pico gates. |
| CL11 toolchain consumers | [CL11.7 hosted receipts](qualification/2026-12-13-language-slices.md) are verified and retained. CL11.8–10 scope the CrispLLVM browser route, live input and one additional board. The released-package replay supplies buffered input and C turtle callbacks. |
| CL12 compact targets | [CL12.1–6](COMPILER-TARGETS.md#compact-c89-and-ack) retain their completed ACK/retro receipts. [CL12.7–11](COMPILER-TARGETS.md) scope CP/M and DOS refreshes, current MCS51 execution, optional browser MCS51 and a conditional compact-profile extension decision. |

### CL12 — Compact C89 and constrained targets

The [compact console compiler](COMPACT-C89.md) and [target receipts](qualification/2026-12-04-compact.md)
qualify the bounded profile on Linux, through ACK EM44/EM22 and for two
8080 CP/M applications. [CL12.5](qualification/2026-12-04-cpm-stack.md)
adds per-program stack sizing and measures six programs at a 2,048-byte
reservation, including 16 simultaneous procedure calls and the error path.

[CL12.6](qualification/2026-12-05-compact-dos.md) also qualified two compact
programs on the DOS 8086/80186/286 routes. Fresh SDK replays preserve those
historical results while qualifying the new supplier identity. The
[MCS51 profile](COMPACT-C89.md#mcs-51-firmware) now emits native firmware C;
its SDCC/provider replay and any browser API exposure have separate CL12.9–10
gates. Default compact C89's integer and storage limits remain deliberate;
CL12.11 opens an extension only for a named workload and measured target need.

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

### CL13.1 First editable Academy lesson

- **Prerequisite:** CL04.2 proves run/edit/save/reopen for the chosen profile,
  with reviewed lesson/source attribution.
- **Deliverable:** One turtle lesson in the existing curriculum flow that
  changes a measurable drawing property and includes its expected result.
- **Done when:** A learner opens, edits, runs, saves and reopens the lesson;
  the rendered result reflects the edit, source errors are understandable,
  and Stop/restart works with the actual admitted runtime/compiler pin.
- **Boundary:** One qualified lesson does not establish a complete curriculum
  or support for the same source on every language profile.

## 3. Platform qualification tiers

The [language-slice qualification](qualification/2026-12-13-language-slices.md)
retains current-source ACK, CrispLLVM and three-engine browser reports,
closing CL11.7. It also retains five native desktop receipt sets from
[run 49141290499](https://github.com/CrispStrobe/CrispLogo/actions/runs/49141290499);
the Apple Silicon job on that run was cancelled. The
[14 December desktop verification](qualification/2026-12-14-js-wrap.md#desktop-compiler-qualification)
closes CL11.2 with all six native targets on one source revision. Earlier
qualifications remain valid for their stated sources.

| Platform | Recorded baseline | Remaining named gate |
| --- | --- | --- |
| Linux x64 CLI / serial sessions | Initial CL00/CL01/CL02 host slices implemented | Preserve [CLI](HOST-CLI.md) and [session](HOST-SESSIONS.md) qualification; broader system-library/portability admission remains separate |
| Linux ARM64 / ARMv7 | [Native ARM64 compiler and four C99 applications qualified](qualification/2026-12-04-desktop-arm64.md) | Host-session qualification on ARM64 and native build/run on ARMv7 |
| macOS ARM64 / x64 | Native Intel and Apple Silicon compiler, driver, application and ABI reports are verified | CL00.2 distributions and CL06.1 SDL packages |
| Windows x64 / ARM64 | Current-source native ABI/driver/application reports are inspected and retained | CL00.2 distribution and CL06.1 SDL gates |
| Browser / WASM / Web Worker | [Interpreter evidence](qualification/2026-12-13-language-slices.md#browser-and-packaged-compiler-checks) and [current compiler/application checks](qualification/2026-12-14-js-wrap.md#browser-and-package-checks) cover the named Linux engines | CL03.1 native/mobile/installed cells; CL04.1–2 consumer reconciliation and acceptance; CL11.8–9 CrispLLVM browser/live input |
| PWA / Tauri | Desktop browser receipts are available as prerequisites | CL03.1 selects and qualifies each installed/offline platform |
| RP2350 Pico 2 / Pico 2 W / Pico Plus 2 W | CL11.3 Pico 2 Hello cross-build and linked-input inventory complete; upstream presets also exist | CL11.4 physical execution; CL00.3 chosen UF2 distribution; wireless/other boards require their own features and receipts |
| ESP32 / C3 / S3, STM32, micro:bit v2, PyBadge | Candidates | Device adapters, SDK/license review and measured RAM/flash; individual qualification |
| RP2040 | Generated Hello and Parcel have [simulator receipts](qualification/2026-12-05-generated-pico-uart.md) | CL11.5 physical original-Pico image, execution and memory measurements |
| STC89C52RC / MCS51 | Native restricted integer emitter and documented SDCC/provider calling convention | CL12.9 current image replay and budgets; CL12.10 browser exposure only if selected; physical-board evidence remains separate |
| 8080 CP/M and DOS 8086/186/286 | CL12.4–6 qualified named compact applications and runners | CL12.7–8 selected-SDK refreshes; no general interpreter or all-program fit claim |
| AVR Uno/Nano, 6502, ESP8266 and other constrained candidates | No general runtime-fit claim | Select a workload, profile, toolchain and resource budget before a scoped image/execution task |

## 4. First implementation and saving policy

Merge scope first in this fork and Brickwright's plans. Begin CL01 with an
actual failing process regression, then implement the minimum batch interface
and rerun the complete native suite. Save coherent code/test/documentation
checkpoints to the fork remotely, preserving exact source identity. Before
merging, recheck incoming branches/PRs, the candidate diff, current default
head and applicable CI; never force-move another writer's work or relax a
gate. Record observed build and execution results, with remaining gaps, in
PLAN.md and an appended dated roadmap entry.
