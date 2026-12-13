# CrispLogo work plan

Check [open PRs](https://github.com/CrispStrobe/CrispLogo/pulls) and the
current consumer/supplier pins before starting a task. Push coherent
checkpoints to the working branch. When a task lands, move its result and
exact evidence to [HISTORY.md](HISTORY.md).

This queue was reconciled on **13 December 2026**, through the #100
WHILE implementation and its completed local native, three-engine compiler
and application, relocated-package and offline-export acceptance. Hosted
workflow states are recorded separately in its qualification record. Each linked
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
  [Hosted evidence](docs/qualification/2026-12-13-language-slices.md#hosted-ack-and-crispllvm) ·
  [Source-build receipts](docs/qualification/2026-12-13-toolchains.md) ·
  [Supported profiles](docs/TOOLCHAIN-COMPATIBILITY.md)
- **Desktop:** the #97 source has fresh retained Linux/Windows x64/ARM64
  and Intel macOS receipt sets. Apple Silicon is still queued and lacks
  a completed receipt under CL11.2. The earlier cancelled Apple Silicon
  job supplied no receipt.
  [Dated CI snapshot](docs/COMPILER-TARGETS.md#qualification-snapshot-on-13-december-2026)
- **Existing browser work:** static JavaScript export, `FS`/`FULLSCREEN`,
  `WINDOW`, palette commands, `INT`, `ABS`, `SETPOS`, `WHILE` and the compiled live terminal are
  implemented. Current compiler/application checks passed Chromium,
  Firefox and WebKit; package manifests and original receipts are retained
  (CL11.7). [Browser evidence](docs/qualification/2026-12-13-language-slices.md#browser-and-packaged-compiler-checks).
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

## 1. Close evidence and ship current compiler packages

- [ ] **[CL11.2 · Desktop receipt closeout](docs/COMPILER-TARGETS.md#desktop-and-distribution).**
  Complete and inspect the current-source Apple Silicon receipt set;
  the other five sets are retained for the qualified #97 source tree. Preserve
  four C regeneration comparisons, both application sets, driver behavior
  and ABI checks.
- [ ] **[CL00.2 · Current-source distributions](docs/COMPILER-TARGETS.md#cl002-current-source-compiler-distributions).**
  Rebuild and admit the native Linux compiler and browser compiler archives
  from a selected qualified revision. Check inventories, hashes, notices,
  relocation and source-build parity. Older downloads do not acquire the
  new native MCS-51 emitter just because it has merged.

## 2. Qualify the actual consumer route

- [ ] **[CL04.1 · Reconcile runtime and compiler pins](docs/CRISPLOGO-PLAN.md#cl041-reconcile-and-refresh-consumer-pins).**
  Check Brickwright's current state first. Treat the interpreter lock and
  compiler package as separate artifacts; adopt only needed qualified
  updates, staged files and notices. Preserve a newer valid consumer pin.
  The [13 December inventory](docs/qualification/2026-12-13-js-random-sin.md#consumer-and-supplier-pin-handoff)
  also identifies the separate, newer circuit-enabled compiler.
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

JavaScript palette commands, `INT`, `ABS`, `SETPOS`, `RANDOM`/`RERANDOM`, `SIN`,
`REMAINDER` and `WHILE`, and rich-C99 word `LAST`/`BUTLAST`,
are implemented with interpreter/C99 parity regressions. See
[the language-slice record](docs/qualification/2026-12-13-language-slices.md)
and [HISTORY.md](HISTORY.md) for CL10.3–8, CL10.10–11 and CL11.11.
The [RANDOM/SIN record](docs/qualification/2026-12-13-js-random-sin.md)
retains the qualified native, three-engine and relocated-package results.
The [REMAINDER record](docs/qualification/2026-12-13-js-remainder.md)
adds all three local compiler/application engines, a verified and relocated
compiler package, edited/downloaded offline replay and the original hosted
native/browser receipts. The [WHILE record](docs/qualification/2026-12-13-js-while.md)
adds current local native, three-engine, clean-package and offline checks,
including the B128 direct-predicate correction. Other queued workflows
remain unqualified.

- [ ] **[CL10.9 · JavaScript Stars wrapping](docs/COMPILER-TARGETS.md#cl109-javascript-stars-wrapping).**
  The new first Stars refusal is `WRAP` at 11:3. Port the C99 viewport,
  boundary events and wrapped geometry, then qualify the complete seeded
  drawing if the unchanged source is admitted.
- [ ] **[CL10.12 · JavaScript startup word ordering](docs/COMPILER-TARGETS.md#cl1012-javascript-startup-word-ordering).**
  The next startup refusal is `BEFORE?` at 35:8. Implement case-sensitive
  comparison of Logo word spellings with input effects and authored errors,
  then re-audit before selecting the next list operation. Complete startup
  and sorting-helper execution remain separate.
- [ ] **[CL11.12 · C99 parent-path helper](docs/COMPILER-TARGETS.md#cl1112-c99-archived-parent-path-helper).**
  Implement the word `MEMBER` behavior needed by unchanged `pfs.parent`,
  then compare root/nested paths and record the next full-server refusal.
  General list support, filesystems and HTTP retain separate scope.

The [current eleven-source matrix](docs/COMPILER-TARGETS.md#remaining-reviewed-source-coverage)
admits **5/11 C99** and **3/11 JavaScript** programs. It records the other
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
