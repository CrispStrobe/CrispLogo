# CrispLogo work plan

## NES and Amiga native compilation — 14 December 2026

Open **NES-04, AMIGA-07, RETRO-02/04** supplier tasks in the [shared NES/Amiga roadmap](https://github.com/CrispStrobe/brickwright/blob/main/docs/NES-AMIGA-ROADMAP.md). Reuse native/browser logoc, compact C89 console, rich C99 and existing turtle host callbacks, and the ACK/CrispLLVM/CrispLib integrations. Compact C89 is console-only today; its CP/M footprint and stack reservation already show why a standard NES must not inherit the whole runtime.

- [ ] **NES-04 — Explicit compact NES subset (P1; NES-01/03).** Inventory generated C89 runtime, signed16 checked values, word storage, stack/recursion, static state and dependencies against 2 KiB CPU RAM; choose a measured smaller profile, not silently reduced existing semantics. Route through qualified MOS NROM compiler and CrispLib tile/text/controller/tone API. First 42->48 original console/tile fixture; turtle/tile movement only if documented and fits, otherwise refuse. Use exact coordinate/integer limits and original source map; compare admitted behavior against interpreter/host exporter, measure PRG/CHR/RAM/ZP/stack/cycles, reject unsupported procedure/word/drawing or oversized image. Real .nes guest replay and native/browser supplier and consumer qualification.
- [ ] **AMIGA-07 — Base-68000 and rich turtle (P1; AMIGA-02/04/05).** Compile existing compact C89 subset via qualified ACK first; optional M68k Clang rich C99 only after runtime/ABI/math support and bounded memory. Use existing turtle event/host-callback semantics with OCS graphics/input/tone provider; preserve wrap/fence/coordinate/pen and timing behavior within explicit profile. Bare artifact and later true OS HUNK are separate. Reuse turtle transcript and pixel/event fixtures, 42->48 source edit, memory/stack/endian and failure checks; compare interpreter/desktop oracle and actual emulated guest.
- [ ] **RETRO-02/04 — Debug and packages.** Compose existing original-source/generated-C mapping with compiler relocated metadata; verify actual source step/breakpoint and invalid map rejection in Code, bounded Stop/reset and artifact export. Publish immutable supplier, exact licenses/linked runtime and actual guest/cross-host/browser receipts, not source generation alone. Optional resident Logo interpreter/expanded RAM belongs to AMIGA-09 or measured cartridge profile; it does not gate compiled output.

Preserve CL10/CL11 compiler corpus, modern compiled app and existing circuit/EM targets. Do not require all future interpreter features on the first guest.

Check [open PRs](https://github.com/CrispStrobe/CrispLogo/pulls) and the
current consumer/supplier pins before starting a task. Push coherent
checkpoints to the working branch. When a task lands, move its result and
exact evidence to [HISTORY.md](HISTORY.md).

This queue was reconciled on **14 December 2026** through CL10.17/CL11.19,
including bounded C99 UTF-8 literals and unchanged directory/file rows.
Their [qualification record](docs/qualification/2026-12-14-utf8-page-rows.md)
retains the current implementation and execution evidence. The preceding
PR #109 merged at `75268d34` with five desktop hosts validated.
All three Apple Silicon attempts ended before runner execution. The owner
authorized progress despite runner-capacity shortages; Apple Silicon remains
unvalidated for #109, and its workflow remains enabled. PR #111 subsequently
passed all six desktop hosts, including Apple Silicon. Each linked
task defines its prerequisite, deliverable, completion criteria and scope
boundary. An unchecked task may be implementation, evidence preservation,
a supplier dependency or hardware work; its description says which.

## Completed baseline to preserve

- **ACK and CrispLLVM:** the qualified compact C89 source passed ACK EM44,
  Linux/i386 and EM22; rich C99 passed all 15 released-CrispLLVM console
  cases. Original hosted receipts are retained with verified artifact and
  supplier identities (CL11.7). The #97 source tree also passed the same
  fixed cases; its [new hosted receipts](docs/qualification/2026-12-13-js-random-sin.md#hosted-c-toolchain-and-desktop-refresh)
  preserve the distinct merge/head identities.
  The [#101 replay](docs/qualification/2026-12-14-js-wrap.md#ack-and-crispllvm)
  passed the same ACK and CrispLLVM cases.
  [Hosted evidence](docs/qualification/2026-12-13-language-slices.md#hosted-ack-and-crispllvm) ·
  [Source-build receipts](docs/qualification/2026-12-13-toolchains.md) ·
  [Supported profiles](docs/TOOLCHAIN-COMPATIBILITY.md)
- **Desktop (CL11.2)** is complete for the #101 implementation. All six
  native Linux, macOS and Windows x64/ARM64 hosts passed. The
  [desktop record](docs/qualification/2026-12-14-js-wrap.md#desktop-compiler-qualification)
  retains all seven artifact identities, 20 regenerated-file matches,
  99 application observations, 44 driver cases and 50 ABI inspections.
- **Existing browser work:** static JavaScript export, `FS`/`FULLSCREEN`,
  `WINDOW`, `WRAP`, palette commands, `INT`, `ABS`, `SETPOS`, `WHILE` and the compiled live terminal are
  implemented. Current compiler/application checks passed Chromium,
  Firefox and WebKit; package manifests and original receipts are retained
  (CL11.7). [Browser evidence](docs/qualification/2026-12-14-js-wrap.md#browser-and-package-checks).
  [ABS qualification](docs/qualification/2026-12-13-js-abs.md) records its
  separate compiler/package and browser replay. [SETPOS qualification](docs/qualification/2026-12-13-js-setpos.md)
  retains its current three-engine results and explicit relocated-package checks.
  [RANDOM/SIN qualification](docs/qualification/2026-12-13-js-random-sin.md#browser-compiler-and-packaged-acceptance)
  closes CL10.7–8 with all three engines, both 16/16 worker suites and
  eleven edited/downloaded offline exports.
  The CrispLLVM-specific browser/live-input tasks below have separate criteria.
- **Existing product slices:** Linux SDL, the interpreted Linux Parcel
  package and native MCS-51 emission have landed. Follow-ups qualify new
  packages, hosts or current-source firmware rather than reopen those slices.

## 1. Qualified compiler package snapshots

These distributions retain their recorded source versions. Later compiler
features require their own admitted package before a consumer-pin update;
the word-reporter qualification also retains its separately tested archive.

- [x] **[CL00.2 · Default browser compiler](docs/qualification/receipts/2026-12-14-browser-compiler/README.md).**
  Two clean builds reproduced the same archive. The relocated package
  matched native output or positioned diagnostics for all 33 combinations.
- [x] **[CL00.2 · Native Linux x86-64 compiler](docs/qualification/receipts/2026-12-14-logoc-linux/README.md).**
  Two clean builds reproduced the static compiler and four-file archive.
  All 33 relocated source/profile comparisons matched; C99, compact C89 and
  MCS-51 generated applications matched the interpreter. The 222-input
  inventory and original historical package remain separately reproducible.

## 2. Qualify the actual consumer route

- [ ] **[CL04.1 · Reconcile runtime and compiler pins](docs/CRISPLOGO-PLAN.md#cl041-reconcile-and-refresh-consumer-pins).**
  Check Brickwright's current state first. Treat the interpreter lock and
  compiler package as separate artifacts; adopt only needed qualified
  updates, staged files and notices. Preserve a newer valid consumer pin.
  The [14 December inventory](docs/qualification/2026-12-14-word-reporters.md#consumer-inventory-and-follow-up-boundaries)
  identifies the separate circuit compiler, the older interpreter's missing
  runtime notices and the actual compact ACK consumer route.
- [ ] **[CL11.8 · CrispLLVM in a real browser](docs/COMPILER-TARGETS.md#cl118-crispllvm-browser-application-acceptance).**
  Compile edited Logo through the admitted worker and released toolchain,
  render Square and a pen-up gap, and verify errors, Stop/restart, stale-run
  refusal and an offline reload on the named browser. Buffered input is
  sufficient for this slice.
- [ ] **[CL04.2 · Code/Controller acceptance](docs/CRISPLOGO-PLAN.md#cl042-qualify-the-edited-source-consumer-route).**
  Qualify the selected interpreter or ACK/CrispLLVM compiler route in the
  assembled editor: edited source, independent output/drawing checks,
  source errors, Stop/restart and save/reopen from fresh storage. Record
  each route separately and preserve the existing Berkeley Logo profile.
- [ ] **[CL08.1 · Optional provider matrix](docs/COMPILER-TARGETS.md#cl081-optional-crisplib-provider-matrix).**
  Inventory merged CrispLib reporters by supplier pin and supported profile;
  replay the enabled combinations actually claimed through ACK, CrispLLVM
  and browser packages. Default-provider checks do not prove every optional
  combination. Preserve existing JS ceildiv/BCD and MCS-51 circuit support.

## 3. Implement the next measured language slices

JavaScript `WRAP`, palette commands, `INT`, `ABS`, `SETPOS`, `RANDOM`/`RERANDOM`, `SIN`,
`REMAINDER`, `WHILE`, `BEFORE?`/`BEFOREP`, `FIRST`, `REVERSE`, `FPUT` and `BUTFIRST`/`BF`, and rich-C99 word
`LAST`/`BUTLAST`/`MEMBER`, bounded direct `OUTPUT` self-calls and complete
quoted UTF-8 bar literals, list `LPUT` and pure `HTTP.ELEMENT` are implemented
with interpreter/C99 parity regressions. See
[the language-slice record](docs/qualification/2026-12-13-language-slices.md)
and [HISTORY.md](HISTORY.md) for CL10.3–11 and CL11.11.
The [RANDOM/SIN record](docs/qualification/2026-12-13-js-random-sin.md)
retains the qualified native, three-engine and relocated-package results.
The [REMAINDER record](docs/qualification/2026-12-13-js-remainder.md)
adds all three local compiler/application engines, a verified and relocated
compiler package, edited/downloaded offline replay and the original hosted
native/browser receipts. The [WHILE record](docs/qualification/2026-12-13-js-while.md)
adds current local native, three-engine, clean-package and offline checks,
including the B128 direct-predicate correction.
The [WRAP record](docs/qualification/2026-12-14-js-wrap.md) adds the complete
seeded Stars drawing, the PicoCalc canvas comparison and the viewport tests
in Chromium, Firefox and WebKit.
The [word-reporter record](docs/qualification/2026-12-14-word-reporters.md)
closes CL10.12/CL11.12 with ordered word comparison, owned word suffixes and
the unchanged parent-path helper. All three browser engines, the 17-case
CrispLLVM corpus, ACK and the six-host desktop baseline replay passed.

The [FIRST/extension record](docs/qualification/2026-12-14-first-extension.md)
closes **CL10.13/CL11.13**, merged in
[#106](https://github.com/CrispStrobe/CrispLogo/pull/106). FIRST preserves the
word/list value model. The unchanged extension helper uses retired local
bindings and the existing 32-call budget. Native checks, all three browsers,
17 offline exports, the 20-case CrispLLVM corpus, ACK and all six desktop
baseline hosts passed; original reports and the tested package are retained.

The [REVERSE/MIME record](docs/qualification/2026-12-14-reverse-mime.md)
closes **CL10.14/CL11.14**, merged in
[#107](https://github.com/CrispStrobe/CrispLogo/pull/107). REVERSE preserves
word bytes and outer-list order without changing nested values. Rich C99
admits a complete quoted ASCII bar expression within the existing 127-byte
payload limit, enabling unchanged MIME-helper execution. All eight applicable
hosted workflows pass; the 31-case compiler-worker suites, three browser
engines, 18 offline exports, 22-case CrispLLVM corpus, ACK and six-host
desktop baseline have retained original evidence.

The [FPUT/page-literal record](docs/qualification/2026-12-14-fput-page.md)
covers **CL10.15/CL11.15** in
merged [#108](https://github.com/CrispStrobe/CrispLogo/pull/108). FPUT preserves
single-element insertion, nested values, spelling, returned ownership,
input effects and existing limits. Rich C99 admits 240-byte quoted ASCII
bar literals with only 4,100 additional fixed compiler bytes. The first
unchanged page expression matches the interpreter. Native checks and an
independent 35-case emission comparison pass. All eight hosted workflows
passed before merge: both 36-case worker suites, three browser engines,
19 offline exports, 24 CrispLLVM outcomes, ACK and all six desktop hosts.
The record retains original evidence and the exact tested compiler package.

The [BUTFIRST/LPUT record](docs/qualification/2026-12-14-butfirst-lput.md)
covers **CL10.16/CL11.16** in
[PR #109](https://github.com/CrispStrobe/CrispLogo/pull/109). JavaScript preserves
byte-word and immutable list tails, including the `BF` alias, authored errors
and shared staging limits. The complete unchanged startup now compiles; its
`insert` and `sort.into` helpers pass independent ordering, duplicate and
spelling vectors. Rich C99 appends one element without flattening and executes
all ten pieces of the unchanged `pfs.head` helper, retaining results under a
4 KiB heap. Native CI passes 86 CTest targets, including SDL. Both 43-case
compiler-worker suites, all three browser engines, 21 offline exports, all
27 released-CrispLLVM outcomes, ACK and the four supplier workflows pass.
The original reports and exact tested compiler package are retained. The
desktop baseline passes on five hosts. All three Apple Silicon attempts ended
without an assigned runner or executed test steps. The implementation merged
with this explicit validation gap under the owner's capacity instruction.

The [startup/markup record](docs/qualification/2026-12-14-startup-drawing-http-element.md)
covers **CL10.17/CL11.17** in
merged [PR #111](https://github.com/CrispStrobe/CrispLogo/pull/111). Ten unchanged-startup
drawing cases compare 687 events between JavaScript and native C99, with
interpreter checks for 145 strokes and ten final poses, independent circle
geometry and ten separate raster canvases.
Rich C99 adds raw `HTTP.ELEMENT` and unchanged `pfs.parentlink`, preserving
word-only tags/attributes, ordered effects, owned results and both 255-byte
boundaries. Native CTest, JavaScript, C99, compact, compiler-worker and
standalone-Wasm suites pass; exact hosted results and limitations are retained
in the record. All eight hosted groups pass, including three browser engines,
36 released-CrispLLVM outcomes and all six desktop hosts. The 35-case emission
audit finds no unexpected changes.

The [UTF-8/page-row record](docs/qualification/2026-12-14-utf8-page-rows.md)
closes **CL11.18/CL11.19** in
merged [PR #113](https://github.com/CrispStrobe/CrispLogo/pull/113). Complete C99 bar
literals accept valid UTF-8 within the existing byte capacities. All seven
unchanged `pfs.script` pieces and the unchanged `pfs.join`, `pfs.direntry`
and `pfs.fileentry` helpers have independent byte oracles, owned-result
checks and separate reporter/WORD boundary vectors. B130 fixes FIRST/ITEM
selection of a high literal byte without enabling READWORD. Native, Wasm,
three browser engines and all 51 released-CrispLLVM outcomes pass; the
record retains original receipts: five desktop hosts passed, while Apple
Silicon remained queued without a runner at merge.
The 35-case emission audit finds no unexpected change, and 24 focused
signed/unsigned-char sanitizer executions pass. Full `pfs` now reaches the
filesystem-prefix operation at 143:19. Capacities and consumer pins stay
unchanged.

- [ ] **[CL11.20 · Pure upload UI list](docs/COMPILER-TARGETS.md#cl1120-c99-pure-upload-ui-list-qualification).**
  Qualify unchanged `pfs.uploadui` plus `pfs.script` as nine exact word pieces,
  including composition, retained ownership, fixed budgets and a fresh run
  after cancellation through the selected native/Wasm/CrispLLVM route.
- [ ] **[CL11.21 · Directory-page host contract](docs/COMPILER-TARGETS.md#cl1121-c99-directory-page-host-contract).**
  Specify one bounded read-only directory host for `pfs.page`/`pfs.restore`:
  prefix/listing semantics, literal-template MAP, path/entry/heap budgets,
  errors, prefix restoration and interrupted-run cleanup. Close this design
  with separate implementation tasks and executable acceptance criteria.

The [current eleven-source matrix](docs/COMPILER-TARGETS.md#remaining-reviewed-source-coverage)
admits **5/11 C99** and **5/11 JavaScript** programs. It records the other
first refusals explicitly; compile admission alone is not execution coverage.

## 4. Supplier and target follow-ups

- [ ] **[CL11.9 · CrispLLVM live input](docs/COMPILER-TARGETS.md#cl119-crispllvm-live-terminal-input)**
  — depends on a live-input runner/consumer contract. Observe prompts before
  replies, distinguish idle/blank/EOF, replay all four Parcel paths and test
  Stop while awaiting input plus a fresh restart.
- [ ] **[CL12.7 · ACK CP/M refresh](docs/COMPILER-TARGETS.md#cl127-refresh-ack-cpm-execution)**
  — when a new retro SDK is selected, rebuild/replay the six existing cases,
  including 16 calls, per-image stack reservations and measured headroom.
- [ ] **[CL12.8 · ACK DOS refresh](docs/COMPILER-TARGETS.md#cl128-refresh-ack-dos-execution)**
  — for that selected SDK, replay both established fixtures on 8086/80186/286
  with exact output, guest exit status and image/memory measurements.
- [ ] **[CL12.9 · Current MCS-51 firmware](docs/COMPILER-TARGETS.md#cl129-current-source-mcs-51-firmware-replay)**
  — rebuild the two existing examples with pinned SDCC/providers and the
  required calling convention; execute them and capture code/RAM/stack
  budgets and failure behavior. Physical STC89 evidence remains separate.
- [ ] **[CL11.10 · One additional CrispLLVM board](docs/COMPILER-TARGETS.md#cl1110-one-additional-crispllvm-board-target)**
  — first choose an available target, host/runtime, executable runner and
  memory budget, then qualify one generated image through execution.
- [ ] **[CL12.10 · Browser MCS-51](docs/COMPILER-TARGETS.md#cl1210-optional-browser-mcs-51-route)**
  — deferred until a consumer needs it and a downstream SDCC/image route is
  available. Update the API, package metadata and provider configuration
  together; native emission alone does not close browser support.
- [ ] **[CL12.11 · Compact extension decision](docs/COMPILER-TARGETS.md#cl1211-conditional-compact-profile-extension)**
  — conditional on one blocked workload and a measured target budget.
  Define semantics, capacity and execution criteria before opening a feature
  task. General lists, floating point, graphics and dynamic evaluation are
  outside the default compact profile, not an unbounded “full support” task.

Historical CP/M/DOS and existing live-terminal milestones stay completed
for their stated SDKs/runners. Each refresh records its own source identity.

## 5. Product and hardware prerequisites

| Task | Start when | Finish the first slice when |
| --- | --- | --- |
| [CL00.3 · Offline Pico 2 UF2 package](docs/COMPILER-TARGETS.md#cl003-offline-pico-2-uf2-distribution) | A CL11.3 image is selected | Linked inputs/notices and shipped files are inventoried; UF2/BIN and rebuild identity match. |
| [CL03.1 · Browser and installed environments](docs/CRISPLOGO-PLAN.md#cl031-browser-and-installed-package-cells) | A concrete browser/device or PWA/Tauri package and pin are chosen | That cell passes loading, drawing/input, errors, lifecycle and offline/relaunch checks. Linux WebKit evidence does not establish native Safari/mobile. |
| [CL05.1 · Code-tab stepping](docs/CRISPLOGO-PLAN.md#cl051-authored-source-stepping) | CL04.2 runs edited source | Step into/over/out of nested calls, inspect dynamic state, and Stop/restart on authored lines. |
| [CL06.1 · macOS/Windows SDL packages](docs/CRISPLOGO-PLAN.md#cl061-macos-and-windows-sdl-packages) | Select one OS/ABI and qualified native inputs | Extracted package draws/accepts input, reloads/quits cleanly and has complete notices; each ABI has its own receipt. Linux SDL remains complete. |
| [CL07.1 · Simulated GPIO](docs/CRISPLOGO-PLAN.md#cl071-simulated-gpio) | A Brickwright board adapter is selected | One program writes/reads a pin; unsupported access has a source diagnostic and Stop resets ownership. |
| [CL09.1 · Compiled Parcel package](docs/CRISPLOGO-PLAN.md#cl091-compiled-parcel-standalone-package) | Current rich-C99 Parcel and the Linux x86-64 distribution inputs are qualified | Extracted package runs without the checkout/compiler and passes four transcripts, live input/EOF and relocated execution. Existing compact-console and interpreted Parcel packages remain complete. |
| [CL11.4 · Physical Pico 2](docs/COMPILER-TARGETS.md#generated-firmware) | Board and serial capture are available | Four Parcel transcripts, Square's four edges, positioned failure and measured stack/heap headroom are captured. |
| [CL11.5 · Original Pico](docs/COMPILER-TARGETS.md#generated-firmware) | CL11.4 supplies the board host and RP2040 hardware is available | Its own RP2040 image, physical output/trace and memory limits pass. |
| [CL13.1 · First Academy lesson](docs/CRISPLOGO-PLAN.md#cl131-first-editable-academy-lesson) | CL04.2 save/reopen works | An attributed turtle lesson can be edited, run, saved and reopened on its named profile. |

[Fork milestone scope](docs/CRISPLOGO-PLAN.md) ·
[Compiler task criteria](docs/COMPILER-TARGETS.md) ·
[Upstream feature history](docs/roadmap.md) · [Interpreter defects](docs/bugs.md)
