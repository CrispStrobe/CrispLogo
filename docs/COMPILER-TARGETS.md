# Compiler target roadmap

## Planned NES and Amiga profiles (not yet supported)

[NES-04 / AMIGA-07 in PLAN](../PLAN.md#nes-and-amiga-native-compilation--14-december-2026) and the [shared roadmap](https://github.com/CrispStrobe/brickwright/blob/main/docs/NES-AMIGA-ROADMAP.md) reuse existing compact C89 and rich C99/turtle host generation. A named smaller NES profile must fit real NROM RAM/ROM/stack and tile/palette constraints, not just compile the desktop console runtime. Amiga starts with base-68000 bare compact output and qualified graphics/turtle provider; HUNK and richer C99 require separate runtime and memory evidence. These are new open targets, not claims about current output or interpreter support.

The hosted C11 `logoc` has four emitters: rich C99, compact C89, static
JavaScript and integer MCS-51 firmware C. They share parsing, procedure
resolution and source locations, but admit different language profiles.
The browser compiler API currently exposes C89, C99 and JavaScript. The
production file interpreter supplies the language oracle.

[PLAN.md](../PLAN.md) is the execution queue. The
[scoped follow-ups](#scoped-follow-up-tasks) below define the remaining
compiler, supplier and distribution work; the
[fork roadmap](CRISPLOGO-PLAN.md) owns consumer, UI and lesson milestones.
Completed receipts remain valid for their stated source and target. A
package refresh or a new runner needs its own acceptance result.

## Qualification on 14 December 2026

[PR #101](https://github.com/CrispStrobe/CrispLogo/pull/101) adds
[JavaScript WRAP and complete Stars execution](qualification/2026-12-14-js-wrap.md).
[All six native desktop sets](qualification/2026-12-14-js-wrap.md#desktop-compiler-qualification)
are now verified for the same source. This closes CL11.2. The ACK, CrispLLVM
and browser workflows also passed. CL00.2 now ships the qualified
[browser package](qualification/receipts/2026-12-14-browser-compiler/README.md)
and [native Linux compiler](qualification/receipts/2026-12-14-logoc-linux/README.md).

## Qualification snapshot on 13 December 2026

The [source-build receipts](qualification/2026-12-13-toolchains.md) close
the local ACK EM44/i386 and EM22 checks and all 15 released-CrispLLVM
console checks. They do not qualify every optional provider, a rendered
CrispLLVM consumer, or every target supported by either compiler.

| Evidence | Observed state | Remaining task |
| --- | --- | --- |
| Native desktop [run 49141290499](https://github.com/CrispStrobe/CrispLogo/actions/runs/49141290499), source `f4782802a62a514b05e7a0f331fdecdd5d488439` | Five native receipt sets are inspected and retained. The Apple Silicon job was subsequently cancelled before executing; it supplied no receipt. The later [SETPOS desktop run](https://github.com/CrispStrobe/CrispLogo/actions/runs/49151795903) was still queued for Apple Silicon when checked. | CL11.2: execute, retain and inspect the final Apple Silicon set. |
| ACK [job 151166596867](https://github.com/CrispStrobe/CrispLogo/actions/runs/49141290483/job/151166596867), merge source `fb2802691d3e584ca6ce010cd14de33806de09f4` | Both EM44/i386 fixtures and all six EM22 cases passed, with ABI/startup/memory controls. Original reports and artifact identities are retained. | CL11.7 complete for the stated compact profile. |
| CrispLLVM [job 151173658866](https://github.com/CrispStrobe/CrispLogo/actions/runs/49141290483/job/151173658866), same merge source | All 15 required cases passed with the pinned v0.6.1 package and verified manifest. The original report is retained. | CL11.7 complete; rendered browser acceptance remains CL11.8. |
| Browser [run 49141291728](https://github.com/CrispStrobe/CrispLogo/actions/runs/49141291728), source `f4782802a62a514b05e7a0f331fdecdd5d488439` | Package verification/relocation, three-engine compiler and application checks, and Chromium edited/downloaded exports passed. Original reports and package manifests are retained. | CL11.7 complete; this Emscripten workflow does not close CL11.8. |

These are observations of the linked code revisions. The PR merge source
and source head have the same tree. The [durable evidence index](qualification/2026-12-13-language-slices.md)
records original report hashes and artifact identities; later source,
supplier or package changes need their own qualification.

The later [PR #97 refresh](qualification/2026-12-13-js-random-sin.md#hosted-c-toolchain-and-desktop-refresh)
retains successful original ACK/CrispLLVM receipts from
[run 49156368570](https://github.com/CrispStrobe/CrispLogo/actions/runs/49156368570):
the same two EM44/i386 fixtures, six EM22 cases and 15 CrispLLVM cases.
Its tested merge `5b20d4c` and head `270e74b` share tree
`763bac33850ddbb4b99faa26aa85483721876c75`. The separate
[desktop run 49155660916](https://github.com/CrispStrobe/CrispLogo/actions/runs/49155660916)
tested the head directly; Linux/Windows x64/ARM64 and Intel macOS originals
are inspected and retained. At the 21:51 CET inspection, Apple Silicon
remained queued. The dedicated [browser/compiler/package run](https://github.com/CrispStrobe/CrispLogo/actions/runs/49156368628)
passed, with both 16/16 worker suites, three-engine application/compiler
reports and eleven offline exports inspected. This closes CL10.7–8;
PR #97 merged as `0bcd852` with the same qualified tree. CL11.2 was still open
at that inspection. The #101 run above supplies the full set.

## Starting point and order

| Source inspected on 2026-12-04 | Evidence available to reuse |
| --- | --- |
| [Main through #23](https://github.com/CrispStrobe/pico-logo/commit/432938d37139f5ef4ea885141437dd202051dbba) | Unchanged `hello` and `square` execute as Linux x86-64 applications and as application Wasm in Node and three Linux browser engines. The parcel excerpt selects weights 2, 3, 4 and 5. [Square](qualification/2026-12-04-compiler-square.md) · [Parcel excerpt](qualification/2026-12-04-compiler-parcel.md) |
| [Computed lists, #24](https://github.com/CrispStrobe/pico-logo/pull/24) and [parcel, #25](https://github.com/CrispStrobe/pico-logo/pull/25) | Merged through [main 818f187](https://github.com/CrispStrobe/pico-logo/commit/818f1874577cc151018736ac91eb727841746465), with #25 originally based on #24. At `3b0b7cf` three of eleven reviewed programs compile unchanged. All four full-game transcripts match on Linux, Node/WASI and Chromium, Firefox and WebKit workers on Linux. The input for each browser run is supplied before execution. Use this exact source or its integrated successor for parcel. Its next language milestone is the seeded `samples/stars` drawing. [Parcel receipt](https://github.com/CrispStrobe/pico-logo/blob/3b0b7cf8829a3e47f219b7288da625658523fa5c/docs/qualification/2026-12-04-compiled-parcel-game.md) |
| [RP2350 interpreter builds](https://github.com/CrispStrobe/pico-logo/blob/f5fa0f97c2a985d1ff8194f12e88bf17c5a650b4/docs/qualification/receipts/2026-12-04-distribution/README.md) | Three image builds used Pico SDK 2.3.0 and Arm GNU 14.2.1. Their UF2 checks and notice records are precedents for the generated-program builds below. |

The [macOS and Linux ARM64 desktop runs](qualification/2026-12-04-desktop-arm64.md) are complete. The [Pico UART build](qualification/2026-12-05-generated-pico-uart.md) supplies an offline Pico 2 Hello image using Arm GNU. The [CL11.3 Arm Clang build and linked-input inventory](qualification/2026-12-05-pico2-arm-clang.md) qualify the same Hello source for RP2350 Arm Secure.
The compact profile has its own [executed console fixtures](qualification/2026-12-04-compact.md). Bring in the qualified parcel source when a task
first needs byte input or computed lists. The [stars receipt](qualification/2026-12-05-compiled-stars.md) adds seeded drawing to CL11. The [WRAP qualification](qualification/2026-12-05-compiled-wrap.md) compares compiled movement with the PicoCalc framebuffer and exercises the SVG viewport in native and browser applications.
The unchecked items below are open. Close a task by linking its receipt here.

### Evidence for each claimed result

Record source, fixture and output identities, the command or replay script,
tool versions, target ABI, runner and independent expected observations. Keep
native, translated/emulated and physical runs identifiable. For failures,
record where the user sees the authored error and what happens to the run or
prior output. A package claim additionally needs the CL00 inventory below.
Doing this per target lets another maintainer reproduce exactly one cell.

## Desktop and distribution

**CL00.1, compact-console application on Linux x86-64.** The
[package and rebuild record](qualification/receipts/2026-12-05-compact-linux/README.md)
covers the linked startup objects, all 32 extracted musl members, tool roles
and the shipped notices. Two clean builds and a relocated run reproduced
the archive.

**CL00.1, standalone Linux x86-64 compiler.** The [download and build
record](qualification/receipts/2026-12-05-logoc-linux/README.md) covers the
static `logoc`, including its C99, compact C89 and JavaScript emitters. The
[notice inventory](../examples/compiler/logoc-linux-notices/README.md)
accounts for all 221 link inputs. The extracted compiler built the archived
Hello after relocation and matched the reference compiler on all eleven
reviewed sources for each target.

**CL00.2, current Linux x86-64 compiler.** The
[14 December package](qualification/receipts/2026-12-14-logoc-linux/README.md)
adds native MCS-51 emission and the integrated compiler through `d61cc856`.
Two clean builds reproduce its four-file archive. The refreshed inventory
covers 222 inputs; all 33 archived-source comparisons and the relocated
C99/compact/MCS-51 application checks pass. Historical downloads retain
their own admission and rebuild path.

- [x] **CL00.1 — Qualify a Linux x86-64 distribution toolchain.** Start with
  Clang, LLD, compiler-rt and a pinned musl sysroot as a candidate. Inventory
  build-only tools, CRT/startup objects, extracted archive members, linked
  libc/libm, host-provided loader/libraries and any tools shipped to the user.
  **Done when** the driver trace, actual link map and ELF inspection agree
  for each advertised artifact (host compiler and/or generated application).
  Record source, version, license and required notices for each input. The
  release inventory must satisfy the fork's permissive distribution policy.
  Identify any remaining GNU or unclassified component and its role before
  describing a production build as free of that dependency.
  A clean rebuild and relocated run reproduce the documented identity and
  output. A deliberately substituted disallowed runtime or extra packaged
  file fails admission. Prefer LLVM tools for production and keep historical
  GCC test receipts as comparison evidence. Apply the same inventory to each
  released Wasm module, firmware or retro image from its own link and package
  inputs. [Fork admission policy](CRISPLOGO-PLAN.md#1-baseline-and-licensing-boundary)
  · [Clang's toolchain components](https://clang.llvm.org/docs/Toolchain.html)
- [x] **CL11.1 — Qualify macOS ARM64.** [Execution record for Apple Clang 17 and SDK 15.5](qualification/2026-12-04-desktop-arm64.md). First compile the same generated C99
  with Apple Clang or a pinned LLVM installation and execute the arm64 application.
  Then build C11 `logoc` on arm64, compile fresh Logo source there and run
  the result. **Done when** a native arm64 run records OS/SDK, architecture,
  tools and dynamic dependencies, exact console bytes, fractional turtle
  trace, status and a positioned failure. Include relocated paths containing
  spaces, preservation of a previous output on compile failure and the four
  parcel replays once its source is integrated or pinned. Report application
  execution, compiler execution and package admission separately.
**CL11.2 Linux ARM64 is qualified.** On a native Ubuntu AArch64 runner,
the compiler regenerated all four C99 files byte for byte and passed seven
driver cases. Both the transferred and regenerated files passed the seven
application cases. [Execution and ABI records](qualification/2026-12-04-desktop-arm64.md).

- [x] **CL11.2 — Six-platform desktop receipt set.**
  The [14 December verification](qualification/2026-12-14-js-wrap.md#desktop-compiler-qualification)
  uses [run 49177146080](https://github.com/CrispStrobe/CrispLogo/actions/runs/49177146080)
  at `aeb1f429`. The Linux x86-64 producer supplied four C99 files and
  five native consumers regenerated all four byte for byte. Both application
  sets on each consumer passed, including the live Parcel prompts, CRLF
  replies and LF output. The driver checks cover relocated paths, aliases
  and prior-output preservation. All 50 compiler and application binaries
  have the expected ABI. [Artifact digests and per-host summary](qualification/receipts/2026-12-14-js-wrap/hosted/desktop/verification.json).
  Historical [Intel macOS](qualification/2026-12-05-intel-macos-windows-arm64.md#native-intel-macos-result)
  and [Windows x64](qualification/2026-12-05-windows-x64.md) records remain
  valid. Installers and distribution inventories belong to CL00; SDL
  rendering belongs to CL06. Native compiler execution alone closes neither.

## Generated firmware

The [Pico UART application](../examples/compiler/pico_uart/README.md) runs
generated Hello and Parcel firmware in Brickwright's RP2040 simulator and
cross-builds the Hello image for Pico 2 Arm Secure. Its qualification record
separates the simulator and build results from the physical-board milestones.

- [x] **CL11.3 — Cross-build an offline Pico 2 application.** The [ELF, BIN and UF2 checks and independent relink](qualification/2026-12-05-pico2-arm-clang.md) and the [input notice inventory](qualification/2026-12-05-pico2-clang-inputs.md) cover the build described below. CL00 owns admission of a future firmware package. Start with
  unchanged shipped `hello` on the non-wireless `pico2`, RP2350 Arm Cortex-M33.
  Pin the SDK revision, `pico_arm_clang` selection, actual target/toolchain,
  C library and flags. Wrap generated C99 with `LOGO_NO_MAIN` and call
  `logo_run` from a minimal serial board host. **Done when** a clean build
  produces ELF, map, BIN and UF2 from the identified Logo source. Check the
  machine, entry point, memory regions, RP2350 Arm-S UF2 family and complete
  payload against BIN from the linked ELF. Report flash, static RAM, stack
  reservation, heap ceiling and remaining RAM. Inspect startup, allocator,
  compiler helpers and every linked SDK library under CL00.1. Reuse the
  [UF2 payload check](../scripts/verify_firmware_assets.py) independently
  of the interpreter's embedded help, font and filesystem tests.
  [Pico SDK toolchains, §2.10](https://datasheets.raspberrypi.org/pico/raspberry-pi-pico-c-sdk.pdf#page=34)
- [ ] **CL11.4 — Run parcel and square on a physical Pico 2.** Depends on
  CL11.3 and the #25 input/list features. Build two images from the unchanged
  reviewed sources. Implement `LogoHost` byte input/output, diagnostics,
  cancellation and ordered turtle events as needed. Use an explicit end
  marker or length on the test transport to deliver EOF. A blank line is
  input and an idle UART is still open. Keep control/status framing and
  serial echo or newline conversion out of the Logo byte comparison.
  **Done when** a board receipt identifies the hardware and flashed hashes.
  On one parcel image, send each reply only after its prompt appears and
  match balanced, uneven, invalid and EOF transcripts. On the square image,
  compare four ordered 80-unit edges, `Square complete\n` and final pose
  (within 0.0001 of the origin, heading 360°, hidden, pen down). Capture
  via callbacks. Record peak stack, peak heap including allocation overhead,
  static use and measured headroom, including the error path. Exercise a
  bounded exhaustion, a positioned failure and a successful fresh run.
  Budget the generated frames, list collector, formatting, math and
  setjmp/longjmp on this image. [Transcript oracle](https://github.com/CrispStrobe/pico-logo/blob/3b0b7cf8829a3e47f219b7288da625658523fa5c/tests/fixtures/compiler/parcel-transcripts.json)
  · [Square oracle](qualification/2026-12-04-compiler-square.md)
- [ ] **CL11.5 — Qualify the original Pico separately.** Reuse the board host
  after CL11.4. Build for RP2040 Cortex-M0+ with its own Arm Clang target and
  soft-float helpers. **Done when** the RP2040 has its own checked image,
  physical console/trace receipt, measured flash/stack/heap and headroom for
  each admitted fixture. Publish any capacity limit at the first affected
  operation. An RP2040 toolchain/size blocker can be recorded independently.

## Compact C89 and ACK

[Execution record for CL12.1–4](qualification/2026-12-04-compact.md) ·
[Compile the example](COMPACT-C89.md). The checkmarks apply to each named
fixture and runner. The two CP/M images each have an independent stack trace
and target section map.

- [x] **CL12.1 — Define and implement the first compact Logo profile.**
  Keep procedure arguments, caller-visible reads and mutation, `OUTPUT`,
  procedure `STOP`, literal `IF` and `REPEAT` blocks, quoted words and printing. Start with
  bounded exact-integer arithmetic whose admitted operations agree with
  Pico binary32. State the range, coercions, call depth, name/word storage,
  available input, lists and turtle facilities. Defer general floats, lists,
  interactive input and drawing until individually qualified. **Done when**
  one original fixture runs through the interpreter and compact C89 on a
  host, with identical observations for a caller mutation, a repeat, an
  early procedure return, a numeric word such as `007` and its printed
  spelling. Check the range at operation boundaries, including lookup of a
  runtime value. Check a positioned refusal of an unsupported form and a
  bounded resource failure. A rejected source preserves any previous output.
  Compile the retained C with strict C89 diagnostics and check the regular
  C99 fixtures for regressions. Use C89-compatible value constructors,
  storage and numeric helpers in place of compound literals, designated
  initializers, flexible arrays and unavailable float-library calls.
- [x] **CL12.2 — Execute EM44 through two ACK routes.** From CL12.1, use
  ACK's ANSI C frontend to produce readable `.e` with `mes 2,4,4`. Link
  with the explicit C startup (`--model em44 --runtime c`) and identified
  Logo helpers. **Done when** the same program module runs as a linked image
  on full `em_int` and as a Linux/i386 binary (identify native or QEMU).
  Check exact output, diagnostic location and nonzero status for a failing
  fixture on both. Show that a missing C startup cannot produce a false pass.
  Record code, static data, helper contribution, stack/frame costs and
  profile limits. [ACK external EM contract](https://github.com/CrispStrobe/ack/blob/734ac2999c30323dda7d699130ee4fa4abbd3ff5/doc/EXTERNAL-EM.md)
- [x] **CL12.3 — Qualify the EM22 data model.** Regenerate with two-byte
  words/pointers (`mes 2,2,2`) and link with its C startup. Probe actual
  `int`, `long`, pointer and size widths. Audit checked allocation and index
  arithmetic, slot/reference sizes, frame depth and the error-report stack.
  In the [full runtime at #25](https://github.com/CrispStrobe/pico-logo/blob/3b0b7cf8829a3e47f219b7288da625658523fa5c/compiler/runtime.h)
  the computed-list limit `1024u * 1024u` wraps to zero on 16-bit unsigned
  int and the diagnostic scratch buffer alone occupies 512 bytes. **Done
  when** full `em_int` runs the CL12.2 cases in EM22, rejects a mixed-model
  module, and exact-limit/one-past-limit tests show deterministic outcomes
  within stated code, static storage, heap and stack budgets. Qualify decimal
  conversion, per-operation rounding and fractional geometry before extending
  the compact numeric profile. [ACK data models](https://github.com/CrispStrobe/ack/blob/734ac2999c30323dda7d699130ee4fa4abbd3ff5/doc/TARGET-DATA-MODELS.md)
- [x] **CL12.4 — Produce a CP/M-80 program.** Link EM22 for ACK's 8080
  `cpm` target. **Done when** a relocated `.COM` fits the declared transient
  program area including working storage, and a pinned CP/M runner executes
  the success and failure fixtures. Capture the expected CRLF bytes,
  distinct application result markers and a return to the command processor
  or verified guest termination within a timeout. CP/M has no guest process
  exit code. Record the image hash, map, loaded size and headroom. CL12.6 records
  the DOS `msdos86` guest termination word below. A `pc86` boot image needs
  its boot/halt framing. Each is a separate follow-up.

- [x] **CL12.5 — Bound the CP/M stack for more demanding programs.** A
  per-image reservation of 2,048 bytes covers six named programs on ACK’s
  8080 runner, including 16 active procedure calls, the positioned error
  on a 17th call, and left- and right-nested expressions. The deepest
  observed path used 1,592 bytes. The host qualifier watches the low
  16 bytes of the stack and checks SP on each instruction. Its coverage
  is specific to those programs and inputs.
  [Measurements, maps and replay](qualification/2026-12-04-cpm-stack.md).

- [x] **CL12.6 — Run compact Logo programs under MS-DOS.** The native
  compiler and pinned ACK SDK produce two raw COM programs. The documented
  direct build and the explicit EM22 link produced identical image hashes,
  which also matched the flattened section maps. DOSBox-X ran both images
  with its 8086, 80186 and 286 settings. All six runs matched separate
  stdout/stderr bytes, CRLF and the normal guest exit code (0 or 1).
  [DOS qualification and replay](qualification/2026-12-05-compact-dos.md)
  · [Build your own console program](COMPACT-C89.md#build-for-16-bit-dos).
  [PR #32](https://github.com/CrispStrobe/CrispLogo/pull/32) covers the
  browser compiler and Brickwright DOS screen separately.

Open a direct Logo-to-EM pilot only if the C89 results identify a specific
size, stack, speed or diagnostic shortfall. Write down the budget and compare
on the same fixture and target before adopting a second backend. Consider
Cowgol-style static workspace only where simultaneous activations have a
proven bound. A new bytecode VM needs its own measured use case. ACK's
`rpi` backend targets VideoCore IV. The Raspberry Pi microcontroller work
above uses the Pico SDK. [CrispBASIC C89 precedent](https://github.com/CrispStrobe/crispbasic/blob/80d53fa36c5c9874c63b3a5dd7f9f99eb8e5f9cd/COMPILATION-TARGETS.md)
· [Cowgol EM44 precedent](https://github.com/CrispStrobe/cowgol/blob/8e9d82b0be6fa39b0f815b97913a29cb8225f0b7/doc/ack-em-backend.md)

## Browser execution and export

The [worker-hosted compiler](qualification/2026-12-04-wasm-compiler.md)
already generates C89 and C99 locally in Chromium, Firefox and WebKit under
a same-origin content security policy. CL10.1–2 below cover the JavaScript
backend and learner-facing export.

- [x] **CL11.6 — Qualify the compiled application's worker lifecycle.** Reuse
  the pinned parcel and square Wasm and the current WASI import allowlist,
  byte and memory bounds. Track evidence by input mode.
  - [x] **Pre-supplied input.** The parent stops an occupied worker after
    observing a Logo write and starts Parcel immediately with fresh input.
    Chromium, Firefox and WebKit discard late output, completion and errors
    from the retired worker. The [execution record](qualification/2026-12-05-compiled-worker.md)
    identifies the application hashes, output limits, fixed Wasm memory and
    negative controls.
  - [x] **Live terminal input.** The [keyboard replay](qualification/2026-12-05-compiled-terminal.md)
    covers the compiled Parcel prompts, four transcripts, Stop during a
    pending read and EOF on a fresh run in Chromium, Firefox and WebKit.
- [x] **CL10.1 — Emit static JavaScript.** The [execution record](qualification/2026-12-05-static-javascript.md) covers the Node and three-browser acceptance cases, including the occupied worker, the archived Hello and Square programs, and five word/list reporters. Generate an ES module from the
  shared frontend with explicit host calls. **Done when** the console and
  fractional turtle fixtures match the interpreter in Node and a real
  browser, including left-to-right effects, binary32 operation rounding,
  numeric-word spelling, dynamic scope, procedure STOP, authored diagnostics
  and ordered drawing events. In a real worker, stop an occupied generated
  JavaScript loop from the parent, restart and verify that stale events are
  discarded. Run under a strict CSP without dynamic source evaluation. [Language and embedding contract](LOGO-COMPILER.md)
- [x] **CL10.2 — Compile edited Logo and export in the browser.**
  [Chromium editor, download and disconnected replay](qualification/2026-12-05-browser-js-export.md)
  · [Build and open the editor](LOGO-COMPILER.md#edit-logo-and-download-javascript).
  After
  CL10.1, run the shared compiler frontend locally in the browser and export
  the generated ES module with its admitted support files. **Done when** a
  learner edits a literal and a procedure, sees both changes in the exported
  program after a fresh offline reload, and receives the authored line and
  column for a bad edit. Run the exported result in a fresh context without
  the editor/compiler, a compiler server or a network fetch to an external
  origin. CL04 owns the Brickwright Code/Controller, save/reopen and profile
  admission journey. Installed PWA and Tauri packages have their own tests.

## Scoped follow-up tasks

Each task names a bounded deliverable and its completion evidence. An open
checkbox in [PLAN.md](../PLAN.md) can mean implementation, missing retained
evidence, a supplier dependency, or a hardware prerequisite; those states
must not be treated as interchangeable.

### CL11.7 Hosted qualification receipts

**Completed:** [current-source reports and inspection](qualification/2026-12-13-language-slices.md#hosted-ack-and-crispllvm)
retain both ACK reports, all 15 CrispLLVM cases, the original three-engine
compiler/application reports, interpreter runtime report, package manifests
and artifact hashes. Source head `f4782802` and its merge checkout
`fb280269` identify this execution. The qualification records all fixed case
sets and preserves the original bytes separately from provenance summaries.

**Prerequisite:** select the exact integrated source and recheck its hosted
jobs and artifact availability. **Deliver:** retain the original machine-readable
artifacts, their hashes, source/tool/package identities and a concise receipt
index. **Done when** hosted ACK includes both EM44/i386 fixtures, all six
EM22 cases, ABI/startup/memory controls and no silent omissions; CrispLLVM
includes all 15 required cases and verified archive/manifest identities;
the existing browser workflow records package verification, relocation,
three-engine compiler/application checks and the Chromium editor/download
export checks.
Check artifact contents, not only workflow conclusions. If a job fails,
open a task for its concrete failing case and keep successful evidence.
The completed local receipts remain complete. This task does not add
CrispLLVM live input or qualify a new consumer UI.

### CL00.2 Current-source compiler distributions

- [x] **Default browser compiler without optional providers.** Two independent
  clean builds reproduced the [16-file archive](qualification/receipts/2026-12-14-browser-compiler/README.md)
  from integrated revision `aeb1f429`. All nine outputs and 24 positioned
  refusals matched native `logoc` after relocation. The package exposes
  C89, C99 and JavaScript. The hosted variant with optional CrispLib
  providers has a separate digest and test record.
- [x] **Linux x86-64 compiler without optional providers.** Two clean builds
  reproduced the [636,448-byte archive](qualification/receipts/2026-12-14-logoc-linux/README.md)
  from integrated revision `d61cc856`. All nine generated files and 24
  positioned refusals matched an independent native compiler after relocation.
  C99, compact C89 and MCS-51 generated applications matched the interpreter;
  the MCS-51 claim covers emission and host execution, with firmware and
  optional-provider qualification retaining their separate tasks.

**Prerequisite:** select an integrated source revision and enabled provider
set with the applicable qualification receipts. **Deliver:** refresh the
standalone Linux x86-64 `logoc` archive and the browser compiler archive,
with source/tree identities, exact file inventories, hashes and notices.
Refresh the separate interpreter archive only if the selected consumer
needs its changes. **Done when** two clean builds reproduce each declared
reproducible artifact; extracted native and browser packages work after
relocation; compiled output and positioned refusals agree with a source
build; extra/unapproved files fail admission. Advertise native MCS-51 only
from an archive that contains it. Browser targets stay C89/C99/JS unless
CL12.10 is separately completed. The December 5 CL00.1 archives remain
historical qualified artifacts, not evidence that today's source was shipped.
Additional OS/ABI archives each need their own inventory and relocated run.

### CL00.3 Offline Pico 2 UF2 distribution

**Prerequisite:** select one non-wireless Pico 2 image from CL11.3 and its
exact SDK/toolchain inputs. **Deliver:** a package manifest and linked-input
notice inventory for that ELF/BIN/UF2, including startup, compiler helpers,
SDK libraries and any filesystem payload. **Done when** the checked UF2
payload matches the linked BIN, all shipped files and notices match the
allowlist, and a clean rebuild reproduces the stated image identity.
Use the [firmware inventory](EXAMPLE-PROVENANCE.md#runtime-and-board-dependencies).
Physical execution remains CL11.4; wireless firmware and other boards have
separate inputs and are outside this first package.

### CL08.1 Optional CrispLib provider matrix

**Prerequisite:** inventory the already merged reporter contracts and their
individual supplier revisions/build flags. There were no open CrispLogo PRs
at this review; do not describe all bindings as unlanded work.
**Deliver:** a per-reporter matrix of interpreter, C89, C99, JavaScript,
browser-package and MCS-51 support, with linked provider sources/notices and
the ACK/CrispLLVM routes actually exercised. **Done when** each claimed
enabled composition replays its shared vectors and one documented composed
program through its stated route, including disabled-provider, range and
capacity refusals. Preserve the existing self-contained JavaScript
`clceildiv` and `clbcddecode` support. MCS-51 `clcircuit` support does not
admit every other provider. Q8-enabled compact programs have a documented
`-32768` exception; the default compact numeric contract is unchanged.
JSON and INI compositions retain their additional dependency notices.
A default build with providers disabled does not close this matrix, and
this task does not require every reporter to support every profile.

### CL11.8 CrispLLVM browser application acceptance

**Prerequisite:** a current-source packaged `compileLogo()` worker, the
selected released CrispLLVM archive/manifest and one concrete browser
adapter with a turtle renderer. Reuse CL00.2 and CL04.1 artifacts.
**Deliver:** a browser harness that compiles edited Logo to C99, uses the
released compiler/linker/runner and executes the result in an owned worker.
**Done when** a literal edit and a procedure edit change execution; Square
renders four independently checked edges and a pen-up gap; source/runtime
errors retain authored locations; Stop interrupts occupied execution and a
fresh run rejects stale output. Record browser/OS, CSP, exact package hashes,
network observations and an offline reload after installation. Start with
one named desktop browser; record additional engines as separate cells.
Buffered stdin is sufficient here. The 15-case Node callback harness is a
reference, while live input is CL11.9 and Brickwright save/reopen is CL04.2.

### CL11.9 CrispLLVM live terminal input

**Prerequisite:** the selected CrispLLVM runner and consumer expose a
documented prompt-by-prompt input contract. Track any missing supplier API
as a prerequisite in that repository before changing the Logo adapter.
**Deliver:** wire that contract to the owned application worker and reuse
the [compiled-terminal oracle](qualification/2026-12-05-compiled-terminal.md).
**Done when** a prompt is observed before its reply is sent; idle input,
blank lines and explicit EOF remain distinct; all four Parcel transcripts
match; Stop during a pending read retires it; a fresh run cannot consume
stale input or emit stale output. Retain exact byte transcripts and package
identities. CL11.6's existing live terminal remains completed for its runner;
buffering all replies before execution does not complete this new task.

### CL12.7 Refresh ACK CP/M execution

**Prerequisite:** select an ACK SDK/source revision for the next retro
distribution, with matching external tools and a pinned CP/M runner.
**Deliver:** rebuild the six existing [CP/M stack cases](qualification/2026-12-04-cpm-stack.md)
from current `logoc`, retaining image/map hashes, tool identities and replay
commands. **Done when** successful and failing cases match the existing
output/sentinel convention, the 16-call case passes, each image's stack
reservation and measured headroom are recorded, and its code/data/stack fit
the named memory budget. Recheck startup and failure paths rather than
copying the old size measurements. CL12.4/5 remain completed for their
historical SDK; this refresh is conditional on adopting a new SDK.

### CL12.8 Refresh ACK DOS execution

**Prerequisite:** the selected ACK SDK and a pinned DOSBox-X or equivalent
runner with explicit CPU settings. **Deliver:** rebuild the two established
[DOS fixtures](qualification/2026-12-05-compact-dos.md) and retain emitted
image/map hashes, commands and guest status capture. **Done when** console
success and the positioned range failure match their expected bytes and
exit codes on 8086, 80186 and 286 settings, with code/data/stack measurements
for each advertised image. Label emulation explicitly. Preserve completed
CL12.6; this task neither qualifies native Windows execution nor adds new
Logo operations to the compact profile.

### CL12.9 Current-source MCS-51 firmware replay

**Prerequisite:** pin current native `logoc`, SDCC, the circuit provider and
the exact target/runner used by the existing STC89 examples. Preserve the
documented `--model-large --stack-auto` calling convention.
**Deliver:** rebuild the two existing firmware examples after the merged
compiler fixes and replay their wired behavior in the named simulator.
**Done when** emitted C, provider objects and executable images are
identified; expected outputs and an arithmetic failure are observed; code,
internal RAM, external data and peak stack/headroom fit the named device
budget. Add a bounded call-depth fixture and document the usable limit:
`--stack-auto` by itself is not a recursion guard. Preserve strict C checks
for unused bindings and initializer effects. Earlier image/simulator receipts
remain historical; physical STC89 measurements require separate hardware
access and must not be inferred from this replay.

### CL12.10 Optional browser MCS-51 route

**Prerequisite:** an identified browser consumer needs this profile, and
CL12.9 supplies a usable SDCC/provider route. Otherwise keep this task
deferred and describe the native-only boundary. **Deliver:** update the
`compileLogo()` target allowlist, package `PROFILES`, provider configuration,
worker interface and documentation together. **Done when** the extracted
browser package emits the same C and authored refusals as native `logoc`,
its selected downstream toolchain produces an actual image, and the named
simulator reproduces the fixture's behavior after edited source and a fresh
run. Recheck package inventory/CSP/offline behavior. Accepting a target
string or bundling the native emitter alone does not complete this route;
general browser SDCC distribution is not assumed to exist.

### CL11.10 One additional CrispLLVM board target

**Prerequisite:** first select one target with an available supplier SDK and
executable runner; record the exact CPU/ABI, C runtime, host I/O, provider
libraries, startup/linker inputs, image format and flash/RAM budget. If an
input is missing, record that concrete supplier task before implementation.
**Deliver:** one useful current-source console or turtle program and a
minimal `LogoHost` for that board. **Done when** the generated program
compiles, links and executes as the real target image; output or drawing
matches an independent oracle; a located failure and the agreed reset/Stop
behavior are captured; image, static RAM, stack and heap measurements fit
the budget. Identify simulator and physical results separately and inventory
redistributed inputs under CL00. No other board becomes qualified by this
result. The candidates below remain decisions, not a bulk porting commitment.

### CL10.3 JavaScript Stars palette commands

**Implemented:** aliases, per-run palette state, ordered events and defined
range refusals, with Node/C99/interpreter and browser/package regressions.
[Language-slice record](qualification/2026-12-13-language-slices.md).
The subsequent `SETPOS` refusal at 7:5 is handled by CL10.5 below.

**Prerequisite:** use the unchanged reviewed `samples/stars` source. The
baseline first JS refusal was `SETBG` at 3:3; `FS`/`FULLSCREEN` and `WINDOW`
already have implementation and event-order tests.
**Deliver:** implement `SETBG`/`SETBACKGROUND` and `SETPC`/`SETPENCOLOR` with
the existing palette contract. **Done when** Node and browser generated
programs match C99/interpreter palette state, subsequent stroke colors and
out-of-range diagnostics, including event order. Rerun the eleven-source
audit and record the next actual Stars blocker. Seeded randomness, absolute
position and wrapping require their own resulting slices; palette support
alone is not a claim that the complete Stars program executes as JavaScript.

### CL10.4 JavaScript startup integer reporter

**Implemented:** binary32 `INT`, numeric-word conversion and authored errors,
including parenthesized calls and the shared eight-call staging limit.
[Language-slice record](qualification/2026-12-13-language-slices.md).
The subsequent `ABS` refusal at 6:31 is handled by CL10.6 below.

**Prerequisite:** preserve the reviewed `startup` source and reduce its
baseline first JS refusal, `INT` at 6:25, to a focused fixture.
**Deliver:** implement the required integer reporter with the interpreter's
binary32/truncation and diagnostic behavior. **Done when** positive,
negative, fractional, boundary and invalid-input cases agree with the
interpreter/C99 oracle, including left-to-right input effects and authored
locations; the packaged JavaScript route passes the same cases. Rerun the
archive audit and name the next blocker. This does not promise that adding
one reporter admits the entire startup file.

### CL11.11 C99 archived path trimming helper

**Implemented:** word `LAST`, `BUTLAST` and `BL` compile the unchanged
`pfs.trim` helper. Lists receive an explicit positioned profile refusal.
[Language-slice record](qualification/2026-12-13-language-slices.md).
That slice first exposed `MEMBER` at 43:23, subsequently implemented by
CL11.12 below.

**Prerequisite:** extract the unchanged `pfs.trim` helper from reviewed
`pfs`; its baseline first refusal was `LAST` at 30:17.
**Deliver:** implement the `LAST`/`BUTLAST` word operations used by that
helper, with explicit behavior and refusals for other input forms.
**Done when** the native interpreter and generated C99 executable agree for
`/`, `/sd/` and `/sd`, including the empty/one-character word boundaries,
source diagnostics and input effects. Rerun all eleven reviewed sources and
record the next full-server failure. Filesystems, HTTP and the whole server
are outside this helper slice; list-valued support needs its own contract
if the selected implementation does not admit it.

### CL10.5 JavaScript Stars absolute position

**Completed:** [PR #95](https://github.com/CrispStrobe/CrispLogo/pull/95)
adds `SETPOS` with full C99 event and independently rasterized interpreter
comparisons. List conversion, errors, one-time effects and host rejection
are covered by the focused tests. Chromium, Firefox and WebKit compiler and
application checks passed; the extracted compiler package passed the same
explicit SETPOS/ABS replay and diagnostics. Original reports, source/package
identities and hashes are retained in the qualification record.
The subsequent `RANDOM` refusal at 7:19 is handled by CL10.7 below.
[Local and hosted qualification](qualification/2026-12-13-js-setpos.md).

**Prerequisite:** CL10.3 and the unchanged Stars source now reaching
`SETPOS` at 7:5. **Deliver:** a focused absolute-position slice using the
existing C99 coordinate-list contract. **Done when** Node and browser
modules match C99/interpreter coordinates and event order with pen up/down,
extra coordinate items, invalid or short lists, nonfinite/out-of-bounds
coordinates, one-time input effects and source errors. Re-run the archive
audit to identify the next refusal. Seeded randomness and wrapping remain
separate slices; admitting `SETPOS` alone does not qualify full Stars.

### CL10.6 JavaScript startup magnitude reporter

**Completed:** [PR #94](https://github.com/CrispStrobe/CrispLogo/pull/94)
adds binary32 magnitude, numeric-word conversion and staged calls. The
[qualification record](qualification/2026-12-13-js-abs.md) preserves browser
compiler/application results and the exact package replay. The next unchanged
startup refusal was `SIN` at 8:34, handled by CL10.8 below.

**Prerequisite:** CL10.4 and unchanged startup now reaching `ABS` at 6:31.
**Deliver:** magnitude reporting with the existing numeric conversion and
binary32 contract. **Done when** positive/negative/fractional values, signed
zero, boundary numeric words, arithmetic-produced infinities/NaN, invalid
inputs, parenthesized staging and input effects agree with interpreter/C99
in Node and the packaged browser route. Re-run the corpus audit before
opening the next reporter slice; trigonometry is not part of this task.

### CL10.7 JavaScript Stars random numbers

**Completed:** [PR #97](https://github.com/CrispStrobe/CrispLogo/pull/97),
merged as `0bcd852`,
adds exact PCG32 seeded draws, a validated host entropy callback and shared
input staging. Native interpreter/C99/Node comparisons, all three browser
engines, both 16/16 worker suites and edited/offline export replay pass;
original reports and package identities are retained. That audit identified `WRAP` at 11:3 as the next Stars refusal.
CL10.9 below now admits the complete sample.
[Qualification and remaining scope](qualification/2026-12-13-js-random-sin.md).

**Prerequisite:** CL10.5 and unchanged Stars now reaching `RANDOM` at 7:19.
**Deliver:** one-input `RANDOM` plus the existing seeded `RERANDOM` contract,
using the C99/interpreter PCG32 sequence and a documented host entropy
callback for unseeded draws. **Done when** identical seeds produce identical
bounded draws across Node, C99/interpreter and the packaged browser route;
numeric-word and fractional-bound conversion, invalid/nonfinite bounds,
input evaluation order, missing/refusing hosts and fresh-run state have
positioned regression checks. Preserve the generator's redistribution
notice. Re-audit all eleven sources and identify the next actual refusal.
Wrapping and complete Stars execution retain separate acceptance criteria.

### CL10.8 JavaScript startup sine reporter

**Completed:** [PR #97](https://github.com/CrispStrobe/CrispLogo/pull/97),
merged as `0bcd852`, adds degree-based binary32 `SIN`.
Node, Chromium, Firefox and WebKit compare 226 angles
and 453 full turtle events against C99; the maximum observed difference
is 2⁻²⁵ within the required 2⁻²⁴ tolerance. This slice moved startup to
`REMAINDER` at 29:18; CL10.10 below advances it to `WHILE` at 34:3.
Complete startup arc/circle execution retains separate acceptance. The source-built and extracted
compiler package each passed all 16 worker tests, and edited/offline SIN
export passed. [Evidence](qualification/2026-12-13-js-random-sin.md).

**Prerequisite:** CL10.6 and unchanged startup now reaching `SIN` at 8:34.
**Deliver:** degree-based `SIN` with the interpreter/C99 binary32 conversion
and arithmetic contract, including numeric words, signed zero, nonfinite
results, authored diagnostics and one-time input effects. **Done when**
Node and packaged-browser results agree with the independent native oracles
under an explicitly measured float tolerance; zero and quadrant angles,
negative/large angles, conversion boundaries, invalid inputs and supported
parenthesized staging have regressions. Re-audit the complete startup file
and qualify its arc/circle drawing only if all required operations are
admitted. No other trigonometric reporters or unrestricted math library
support is implied.

### CL10.9 JavaScript Stars wrapping

**Implemented and qualified** in [PR #101](https://github.com/CrispStrobe/CrispLogo/pull/101).
The [viewport and Stars record](qualification/2026-12-14-js-wrap.md) covers
all 857 seeded Stars events, including 250 strokes and 50 pen-up moves, and
the separate 34-event crossing example. Both drawings matched the PicoCalc
rasterizer. The extracted compiler passed the browser checks in Chromium,
Firefox and WebKit on Linux. [Run Stars](LOGO-COMPILER.md#run-stars-with-a-viewport)

<details>
<summary>Original acceptance criteria</summary>

**Prerequisite:** CL10.7 and the unchanged Stars source reaching `WRAP`
at 11:3. **Deliver:** the C99 single-turtle viewport and boundary-mode
contract in JavaScript, including switching between WINDOW and WRAP.
**Done when** Node and packaged-browser modules match the independent
interpreter/C99 stroke geometry and ordered events for every boundary,
corners, repeated crossings and pen-up movement. Missing/invalid viewports,
host rejection, cancellation and fresh runs need positioned checks.
Re-audit all eleven sources. Qualify the unchanged seeded Stars program
only after it is admitted, including all 250 coloured strokes and 50 pen-up
moves. Native Safari/mobile and consumer adoption remain separate tasks.

</details>

### CL10.10 JavaScript startup remainder reporter

**Implemented and qualified:**
[PR #99](https://github.com/CrispStrobe/CrispLogo/pull/99) admits `REMAINDER`
with signed binary32 truncation, positive-zero normalization and authored
errors. Native checks, all three local compiler/application browser engines,
both 17-test worker runs, the six package checks and edited/offline export
pass. The original source also passed hosted native CI and the complete
browser/compiler/package workflow. The complete startup source now reaches
`WHILE` at 34:3 (CL10.11).
[Original reports and source/package identities](qualification/2026-12-13-js-remainder.md).

**Prerequisite:** CL10.8 and unchanged startup reaching `REMAINDER` at
29:18. **Deliver:** the existing C99 two-input finite binary32 truncation
without narrowing to a host integer, signed remainder, positive-zero
normalization and divide-by-zero contract in JavaScript.
**Done when** Node and packaged-browser results match independent native
oracles for numeric words, signed/boundary values, a divisor that truncates
to zero, input effects, errors and supported parenthesized staging.
Re-audit the complete startup source and scope its next refusal. WHILE,
general list operations and complete arc/circle execution are separate
acceptance claims until all their required operations are admitted.

### CL10.11 JavaScript startup WHILE loops

**Implemented and qualified:** [PR #100](https://github.com/CrispStrobe/CrispLogo/pull/100)
adds literal-predicate WHILE with reevaluation, dynamic input effects,
inherited REPCOUNT, procedure returns and cancellable empty bodies. Native
interpreter/C99/Node comparisons, all three Linux browser engines, both
19-test compiler worker runs, package verification and eleven offline
exports pass. B128 fixes the direct no-output predicate diagnostic in both
emitters; nested required-output checks retain their documented profile
distinction. That slice first exposed `BEFORE?` at 35:8 (CL10.12).
[Original evidence and source identities](qualification/2026-12-13-js-while.md).

**Prerequisite:** CL10.10 and the unchanged startup source reaching `WHILE`
at 34:3. **Deliver:** reuse the frontend's literal predicate and instruction
blocks to implement the existing interpreter/C99 `WHILE` contract. Evaluate
the predicate before every iteration, validate its Boolean result before
the body, and preserve the enclosing `REPCOUNT` value.
**Done when** Node and the packaged browser route agree with independent
interpreter/C99 oracles for an initially false condition, changing dynamic
bindings, effectful predicates, nested loops, procedure `STOP`/`OUTPUT`,
and invalid/non-Boolean conditions with authored diagnostics. An empty-body
loop must remain cancellable; cancellation or failure must allow a fresh
run. Re-audit all eleven sources and record the actual next refusal.
The archived insertion/sorting helpers also use word/list reporters; this
task does not imply their admission or complete startup execution.

### CL10.12 JavaScript startup word ordering

**Implemented and qualified:** [PR #105](https://github.com/CrispStrobe/CrispLogo/pull/105)
adds `BEFORE?`/`BEFOREP` with ordered input evaluation,
Logo number spelling and positioned validation. The
[qualification record](qualification/2026-12-14-word-reporters.md) tracks
native, worker and three-engine packaged-browser acceptance. Unchanged startup now
reaches `FIRST` at 35:23; CL10.13 scopes that next operation.

**Prerequisite:** CL10.11 and unchanged startup now reaching `BEFORE?`
at 35:8. **Deliver:** the existing interpreter/C99 two-input
`BEFORE?`/`BEFOREP` comparison of printed Logo word spellings, preserving
case-sensitive lexical order and numeric-word spelling.
**Done when** Node and the packaged browser route agree with independent
native oracles for equal words, empty words, prefixes, mixed ASCII case,
numeric values and numeric words with leading zeros. Preserve one-time
left-to-right input effects, invalid-input precedence and authored
spelling/location. Re-audit all eleven sources and record the next actual
refusal. `FIRST`, `BUTFIRST`, `FPUT`, `REVERSE`, complete sorting helpers
and full startup execution retain their own measured acceptance; adding
word comparison alone does not admit those operations.

### CL11.12 C99 archived parent-path helper

**Implemented and qualified:** [PR #105](https://github.com/CrispStrobe/CrispLogo/pull/105)
admits word `MEMBER` and the unchanged `pfs.parent`
helper. The [qualification record](qualification/2026-12-14-word-reporters.md)
tracks the native, Wasm and released-toolchain comparisons. The full server
now reaches the direct `OUTPUT` self-call in `pfs.ext` at 53:6, scoped below.

**Prerequisite:** CL11.11 and full `pfs` now reaching `MEMBER` at 43:23.
**Deliver:** the word-suffix operation required by the unchanged `pfs.parent`
helper, preserving the distinction from boolean `MEMBER?`. **Done when**
the helper agrees with the interpreter for `/`, `/a`, `/a/b`, trailing and
repeated separators, empty words and no-match cases; retain word spelling,
input order, owned result storage and authored diagnostics. Define explicit
refusals for other input forms. Re-run all eleven reviewed sources and
record the next refusal. HTTP/filesystem behavior and general list `MEMBER`
remain outside this helper slice.

### CL10.13 JavaScript startup FIRST reporter

**Prerequisite:** CL10.12 and unchanged startup reaching `FIRST` at 35:23.
**Deliver:** expose the existing interpreter/C99 first-element operation in
JavaScript using the admitted word/list value model. **Done when** Node and
the extracted browser compiler agree with independent native oracles for
ordinary and numeric words, leading-zero spellings, flat and nested lists,
computed lists and empty-input errors. Preserve one-time input evaluation,
owned values, authored aliases/locations and the existing staged-input
limit for parenthesized calls. Re-audit all eleven sources and record the
next refusal. `BUTFIRST`, `FPUT`, `REVERSE`, complete sorting-helper execution
and full startup admission remain separate measured slices.

**14 December completion:** [PR #106](https://github.com/CrispStrobe/CrispLogo/pull/106)
adds the existing word/list selection rule, 34 independently expected output
lines, six native JavaScript regressions, and worker/browser/offline-export
coverage. Startup advances to `REVERSE` at 36:24. The
[qualification record](qualification/2026-12-14-first-extension.md) records
the source identity, native results, extracted-package checks, all three
browser engines and 17 edited/downloaded offline exports.

### CL11.13 C99 archived extension helper tail call

**Prerequisite:** CL11.12 and unchanged `pfs` reaching the direct `OUTPUT`
self-call in `pfs.ext` at 53:6. **Deliver:** admit that bounded helper through
an explicitly documented procedure-call rule. Decide whether to retain the
existing call-depth bound or lower this tail call iteratively; a change to
general recursion limits needs its own measured justification.
**Done when** the unchanged helper agrees with the interpreter for names
without dots, leading/trailing dots, repeated dots, mixed-case extensions,
empty words and nested calls, including a deliberate depth/resource limit
case. Preserve dynamic bindings, return ownership, one-time input effects,
source diagnostics and cancellation. Execute the helper natively and through
the selected Wasm/CrispLLVM route, then re-audit the complete server and
record its next refusal. HTTP, filesystems, general tail-call optimization
and unrestricted dynamic evaluation remain outside this helper slice.

**14 December completion:** [PR #106](https://github.com/CrispStrobe/CrispLogo/pull/106)
uses ordered inputs and empty dynamic frame links to preserve the
interpreter's retired-binding semantics and the existing 32-call budget.
The unchanged helper, deliberate 33-call failure and cancellation/restart
passed native, Wasm and released-CrispLLVM acceptance. Full `pfs` now
reaches its escaped MIME word at 66:25. The
[qualification record](qualification/2026-12-14-first-extension.md) records
the exact rule, source identity, 20-case CrispLLVM corpus, all three browser
engines, ACK and six-host desktop baseline results.

### CL10.14 JavaScript startup REVERSE reporter

**Implemented and qualified:** [PR #107](https://github.com/CrispStrobe/CrispLogo/pull/107)
adds word-byte and immutable outer-list reversal, preserving spelling,
returned values, effects, authored diagnostics and staged inputs. The
[qualification record](qualification/2026-12-14-reverse-mime.md) identifies
completed native and browser gates. Startup now reaches `FPUT` at 36:48;
CL10.15 scopes that operation.

**Prerequisite:** CL10.13 and unchanged startup reaching `REVERSE` at 36:24.
**Deliver:** expose the existing interpreter/C99 word and list reversal
operation in JavaScript using the admitted value model. **Done when**
independent interpreter/C99 and extracted browser-compiler runs agree for
empty, ordinary and numeric words, preserved leading zeros, runtime byte
words, flat/nested lists and owned computed lists. Reverse the outer list
order without reversing nested contents. Preserve one-time input effects,
returned ownership, authored diagnostics and the shared staged-input bound
for parenthesized calls. Re-audit all eleven sources and record the next
refusal. `FPUT`, `BUTFIRST`, full sorting-helper execution and full startup
admission remain separate measured slices.

### CL11.14 C99 archived MIME helper escaped word

**Implemented and qualified:** [PR #107](https://github.com/CrispStrobe/CrispLogo/pull/107)
admits one complete quoted printable-ASCII bar expression with a decoded
payload of at most 127 bytes. The unchanged `pfs.ext` and `pfs.mime` pair
matches all 42 fixture outputs, including every extension and fallback.
Other target profiles explicitly refuse this literal. The
[qualification record](qualification/2026-12-14-reverse-mime.md) records
the exact execution evidence. Full `pfs` now reaches its 151-byte page
literal at 81:22; CL11.15 scopes the required storage decision.

**Prerequisite:** CL11.13 and unchanged `pfs` reaching the quoted vertical-bar
word `"|image/svg+xml|` at 66:25. **Deliver:** define and admit the bounded
ASCII escaped-word form required by the unchanged `pfs.mime` helper,
preserving the interpreter's literal spelling and token boundaries.
**Done when** the unchanged `pfs.ext` and `pfs.mime` helpers agree with the
interpreter natively and through the selected Wasm/CrispLLVM route for all
listed extensions, mixed case, missing/empty extensions and the binary
fallback. Check spaces and metacharacters within the admitted literal form,
unterminated delimiters, length limits, authored positions and preservation
of a previous output after refusal. Keep numeric-looking escaped words as
words, and state explicit refusals for unadmitted escape/non-ASCII forms.
Re-audit the complete server and record its next refusal. Dynamic evaluation,
arbitrary Unicode/escape support, page construction, HTTP and filesystems
retain separate scope.

### CL10.15 JavaScript startup FPUT reporter

**Implemented and qualified:** [PR #108](https://github.com/CrispStrobe/CrispLogo/pull/108)
adds immutable front insertion with word spelling, nested elements, owned
returns, ordered effects, authored diagnostics and unchanged staging/list
limits. The [qualification record](qualification/2026-12-14-fput-page.md)
retains independent native results, the tested compiler package and successful
browser/toolchain/desktop acceptance. Startup
now reaches `BUTFIRST` at 39:19; CL10.16 scopes the next reporter.

**Prerequisite:** CL10.14 and unchanged startup reaching `FPUT` at 36:48.
**Deliver:** expose the existing interpreter/C99 front-insertion operation
for JavaScript lists. Preserve word, number and nested-list elements,
require a list container, and distinguish prepending from flattening.
**Done when** interpreter/C99, Node and the extracted browser compiler agree
for empty and populated containers, numeric-word spelling, nested/computed
elements, returned ownership, invalid-input diagnostics and ordered one-time
effects. Parenthesized calls must preserve the shared staged-input budget;
results must respect existing list capacities. Re-audit all eleven
sources and record the next refusal. `BUTFIRST`, full insertion/sort execution
and complete startup admission retain separate measured acceptance.

### CL11.15 C99 archived page-literal storage

**Implemented and qualified:** [PR #108](https://github.com/CrispStrobe/CrispLogo/pull/108)
admits complete quoted ASCII bar literals through 240 bytes. Only payloads
above 127 bytes consume a 4,096-byte program-owned arena; node size remains
unchanged and fixed compiler storage increases by 4,100 bytes. The
[preimplementation budget](qualification/2026-12-14-page-literal-budget.md)
and [qualification record](qualification/2026-12-14-fput-page.md) retain
measurements, exact-byte oracles and boundary checks. Full `pfs` now reaches
`LPUT` at 82:11; CL11.16 scopes the next page-construction operation.

**Prerequisite:** CL11.14 and unchanged `pfs` reaching its 151-byte quoted
HTML shell at 81:22, beyond the 127-byte compiler word limit.
**Deliver:** measure the archived page literals and hosted compiler storage,
then define a bounded literal representation that admits the required payload
without enlarging binding names or weakening existing source/line limits.
Record the storage budget and chosen capacity before implementing it.
**Done when** the unchanged first `pfs.head` expression and focused boundary
cases preserve exact bytes in interpreter, native C99 and the selected Wasm
route; cover embedded punctuation, numeric-looking words, maximum-length
payloads, one-byte overflow, source positions and previous-output preservation.
Existing emitted C and non-C99 profile refusals must remain stable outside
the declared extension. Re-audit the complete server and scope the next
actual blocker. `LPUT`, full page construction, HTTP, filesystems and general
escape/Unicode support remain separate tasks.

### CL10.16 JavaScript startup BUTFIRST reporter

**Implemented:** JavaScript now admits `BUTFIRST` and `BF`, including staged
parenthesized calls, byte-word tails and immutable nested-list tails. The
complete unchanged startup source is admitted; its unchanged `insert` and
`sort.into` helpers have independent ordering, duplicate and spelling vectors.
The [qualification record](qualification/2026-12-14-butfirst-lput.md) records
the tested compiler, execution evidence and remaining drawing acceptance.

**Prerequisite:** CL10.15 and unchanged startup reaching `BUTFIRST` at 39:19.
**Deliver:** expose the existing interpreter/C99 word and list tail operation,
including the `BF` alias, through the admitted JavaScript value model.
**Done when** interpreter/C99, Node and the extracted browser compiler agree
for ordinary and numeric words, preserved leading zeros, runtime byte words,
single-element and nested lists, computed/returned tails, and empty-input
errors. Preserve the original value, one-time effects, authored spelling
and locations, the shared staged-input budget and existing list limits.
Re-audit all eleven sources. If startup becomes admitted, execute its
unchanged `insert` and `sort.into` helpers against independent ordering,
duplicate and spelling vectors before claiming sorting support. Broader
list primitives, dynamic evaluation and additional target profiles retain
separate scope.

### CL11.16 C99 archived page-list LPUT

**Implemented:** rich C99 appends one element with the existing bounded list
builder. The complete unchanged `pfs.head` helper produces all ten pieces
in order and retains them across collection under a 4 KiB heap. No compiler
capacity or runtime heap limit increases. The
[qualification record](qualification/2026-12-14-butfirst-lput.md) preserves
the independent transcript and cross-host checks. Full `pfs` now reaches
parenthesized `http.element` at 97:20; CL11.17 scopes that pure reporter.

**Prerequisite:** CL11.15 and unchanged `pfs` reaching `LPUT` at 82:11.
**Deliver:** bounded rich-C99 `LPUT value list`, appending one word, number
or nested-list value without flattening it, and execute the unchanged
complete `pfs.head` helper. Its ten HTML/CSS pieces use 1,794 bytes of the
4,096-byte long-literal arena and fit the existing source limits.
**Done when** interpreter, native C99 and the selected Wasm/CrispLLVM route
agree on all ten ordered pieces and focused empty/populated-list,
numeric-spelling, nested/computed-value and invalid-input cases. Preserve
the original container, returned ownership across calls/collection,
left-to-right one-time input effects, authored spelling/locations and the
existing parenthesized staging, heap and list-depth bounds. Preserve explicit
refusals on unadmitted target profiles and previous output after failed
compilation. Re-audit all eleven sources and record the next actual refusal.
`HTTP.ELEMENT`, UTF-8/other escaped literals, complete page assembly, HTTP
and filesystem behavior remain separate tasks.

### CL10.17 JavaScript complete startup drawing qualification

**Status: complete.** Merged [PR #111](https://github.com/CrispStrobe/CrispLogo/pull/111)
adds ten unchanged-startup drawing cases, independent direct-circle geometry,
per-canvas raster comparison, repeated execution and cancellation/restart.
The [qualification record](qualification/2026-12-14-startup-drawing-http-element.md)
retains the exact native, package and hosted execution results.

**Prerequisite:** CL10.16 admits the full unchanged startup and qualifies
its insertion/sorting helpers. **Deliver:** execute the unchanged `arc.walk`,
`arcr`, `arcl`, `circler` and `circlel` helpers through JavaScript using the
existing host interface. **Done when** the interpreter, native C99, Node and
the extracted browser compiler agree on the selected positive, negative and
zero-sweep vectors, independently expected drawing geometry and raster,
pen-up motion, repeated same-module runs and cancellation/restart. Reuse the
existing C99 startup corpus and its stated binary32 tolerances, preserving
authored diagnostics and all archived source bytes. This is execution
qualification for already admitted syntax; new turtle APIs and consumer
adoption remain separate tasks.

### CL11.17 C99 pure HTTP.ELEMENT page helper

**Status: complete.** Merged [PR #111](https://github.com/CrispStrobe/CrispLogo/pull/111)
adds the bounded raw-markup reporter and qualifies unchanged `pfs.parentlink`.
Its 255-byte result limit and the enclosing WORD limit are preserved, with
independent boundary, byte-input, ownership and staging checks. The
[qualification record](qualification/2026-12-14-startup-drawing-http-element.md)
retains execution evidence; full `pfs` now reaches its quoted UTF-8 literal
at 131:16.

**Prerequisite:** CL11.16 completes `pfs.head`; full `pfs` reaches the
parenthesized `http.element` at 97:20. **Deliver:** admit the pure raw-markup
reporter needed by unchanged `pfs.parentlink`, preserving the interpreter's
word-only tag and attributes, word-or-list content formatted like `PRINT`,
attribute order and original numeric-word spelling. Do not add HTML escaping,
attribute quoting or automatic scalar-number conversion. The ordinary form
takes two inputs; the bounded parenthesized form allows up to sixteen inputs
(seven name/value pairs), within the existing shared staged-call budget.
**Done when** the unchanged helper and focused tag/content/attribute vectors
agree with the interpreter and selected Wasm/CrispLLVM route on exact bytes,
odd-pair and scalar-number errors, one-time ordered effects, ownership and
authored positions. Include the root path's empty list and other paths'
one-element navigation list, repeated calls and collection.

State the selected oracle memory configuration: the interpreter's nominal
element buffer is 1,024 bytes, but its default host configuration can retain
word results only through 255 bytes without auxiliary storage. The enclosing
`WORD` calls in `pfs.parentlink` separately retain their 255-byte limit; a
parent path of P bytes produces a navigation word of 54 + P bytes. Exercise
the reporter and complete-helper boundaries separately, including one-byte
overflow, before considering any storage increase. Preserve other-profile
refusals and previous outputs after failed compilation. Re-audit all eleven
sources and record the next actual blocker.
HTTP serving, sockets, filesystems, general Unicode/escape support and the
remaining page helpers retain their own scope.

### CL11.18 C99 quoted UTF-8 page literals

**Status: complete.** Merged [PR #113](https://github.com/CrispStrobe/CrispLogo/pull/113)
admits valid UTF-8 scalar encodings within complete C99 bar literals while
retaining byte-word semantics and every existing capacity. All seven
unchanged script pieces match independent bytes through native C99,
standalone Wasm, three browser engines and released CrispLLVM. B130 adds
owned high-byte FIRST/ITEM selection without READWORD; 24 focused sanitizer
executions pass. The [qualification record](qualification/2026-12-14-utf8-page-rows.md)
retains malformed/boundary checks and original reports. Full `pfs` now reaches
`PREFIX` at 143:19.

The initial [archived-byte inventory](qualification/receipts/2026-12-14-startup-drawing-http-element/utf8-literal-inventory.json)
finds 30 quoted bar literals, three containing UTF-8 bytes. The largest
payload is 232 bytes; long-literal arena use is 2,888 bytes and the longest
literal-bearing physical line is 253 bytes. These fit the existing limits.
This static inventory does not establish successful compiler admission.

**Prerequisite:** CL11.17 advances the unchanged full `pfs` source to the
ellipsis in its quoted script literal at 131:16. **Deliver:** a bounded
decision and implementation for valid UTF-8 bytes within complete quoted
bar words, sufficient for the unchanged `pfs.script` helper. Keep Logo's
existing byte-word model, with no Unicode normalization or character-based
indexing. Inventory all required literal lengths and cumulative arena use
before considering a capacity change; retain the 240-byte payload,
4,096-byte program arena and physical-line limits unless a separately
measured budget justifies an adjustment.

**Done when** unchanged script pieces and focused multibyte vectors agree
with the interpreter on exact emitted/runtime bytes through native C99 and
the selected Wasm/CrispLLVM route. Exercise byte-count boundaries, one-byte
overflows, malformed UTF-8, quoted-literal delimiter/escape restrictions,
authored diagnostics, ownership and previous-output preservation. Audit all
eleven sources and record the next actual refusal. General Unicode names,
escape syntax, JavaScript/compact adoption, browser script execution, HTTP
serving and filesystem access remain outside this task.

### CL11.19 C99 directory and file entry qualification

**Status: complete.** Merged [PR #113](https://github.com/CrispStrobe/CrispLogo/pull/113)
qualifies all three unchanged helpers without a production-code extension.
Six native test groups cover 31 interpreter/C99 execution pairs, retained
results under a 4 KiB heap and relocated applications. Twelve shared
boundary vectors distinguish inner markup from enclosing WORD limits across
native C99, standalone Wasm, three browser engines and released CrispLLVM.
The [qualification record](qualification/2026-12-14-utf8-page-rows.md)
derives the exact row lengths and retains independent raw-byte expectations,
prior output and authored failure locations.

**Prerequisite:** CL11.17 admits the pure operations used by `pfs.direntry`
and `pfs.fileentry`. **Deliver:** execute those unchanged helpers and their
required `pfs.join` dependency, with independently specified row markup.
**Done when** root/non-root directories, ordinary and numeric-word names,
empty inputs and raw punctuation match the interpreter and selected Wasm
route; repeated calls and collection retain the results. Derive and check
the separate HTTP.ELEMENT and enclosing WORD size boundaries, including the
first overflow, without changing capacities. Preserve archived source bytes
and raw unescaped attribute behavior. Full page assembly, directory listing,
downloads, deletion and HTTP requests retain separate scope.

### CL11.20 C99 pure upload UI list qualification

**Prerequisite:** CL11.18 qualifies the unchanged `pfs.script` pieces;
existing rich C99 supports `LIST`, `LPUT` and `SENTENCE`. The unchanged
`pfs.uploadui` has no filesystem or network dependency: it builds two
control/notice words and appends the seven script words. The initial [native scoping probe](qualification/receipts/2026-12-14-utf8-page-rows/scoping/report.json)
passes with a 4 KiB runtime heap; the two helpers use 1,094 bytes of
the existing literal arena and retain the current payload and line limits.

**Deliver:** preserved archive excerpts and an independent byte transcript
for the complete nine-piece `pfs.uploadui` result, including the two authored
HTML words, three UTF-8 ellipses, quotes and punctuation. Qualify this pure
list composition through native C99 and the selected released
Wasm/CrispLLVM route, including the admitted compiler package used for that
route. Add only a measured semantic correction if these checks expose one.

**Done when** all nine pieces have the expected types, order and exact
bytes; two calls compose without flattening word contents or changing the
saved first result; retained results survive repeated calls and collection
under the stated fixed heap budget; and cancellation followed by a fresh
run releases temporary state and returns the same list. Retain the source,
compiler/package identities and original reports. Keep the existing
240-byte literal, 4,096-byte compiler arena and physical-line limits. Audit
the full reviewed source and retain its actual first refusal, currently
`PREFIX` at 143:19. Executing the embedded browser script, sending uploads
or deletions, HTTP serving, filesystems, full page assembly and adoption by
JavaScript/compact profiles remain separate tasks.

### CL11.21 C99 directory-page host contract

**Prerequisite:** CL11.18/19 establish the current pure-page boundary, and
the unchanged full source has reached `PREFIX` at 143:19. The contract can
be specified while CL11.20's separate composition evidence is collected.
Scope this decision to `pfs.page`, `pfs.restore` and their existing pure
helper dependencies. A directory-page contract must account for both
directory access and the two literal-template `MAP` expressions before
implementation begins.

**Deliver:** a source-backed design and acceptance matrix for one named
read-only directory fixture or consumer host. Define the required
`PREFIX`, `SETPREFIX`, zero-argument `DIRECTORIES` and `FILES` behavior,
including root/empty/saved-prefix forms, directory existence, listing order,
word ownership and limits, and error results. Record the interpreter's
existing absent-I/O and failed-listing results and any consciously chosen
profile boundary; distinguish an unsupported compiled host from a supported
host with an empty directory in the acceptance matrix. Specify per-run state and cleanup
when Stop or an error interrupts the sequence before `pfs.restore` runs.
Scope compilation of the two one-parameter literal `MAP` templates
separately from general runtime-evaluated templates. Specify how their
bindings retain the surrounding `:dir` and how returned row words remain
owned through list composition.

**Done when** the selected host, its precise capability boundary, a measured
entry/path/heap budget, and independent expected outcomes are recorded for
root, nested and empty directories, numeric-word names, raw punctuation,
missing directories, enumeration failures and cancellation/restart. Retain
the produced-word and row-overflow limits from CL11.19 in that matrix. It
distinguishes ordinary source-led prefix restoration—including the
archived empty-prefix-to-root rule—from interrupted-run cleanup. It names
the compiler changes, optional host changes and literal-template `MAP`
changes as separately bounded implementation steps, each with executable
acceptance criteria on its named native/Wasm route. Unsupported hosts keep
an explicit capability refusal. This design task closes with a concrete
contract and scoped implementation queue; it does not mark `pfs.page` or
the full server executable. HTTP callbacks, opening/downloading files,
file writes, deletion, sockets, Wi-Fi, event handlers and browser script
execution remain outside the page contract.

### CL12.11 Conditional compact profile extension

**Prerequisite:** an actual consumer workload is blocked by the documented
compact profile, with a named target and measured resource budget.
**Deliver:** first write a decision for one required operation/capability:
its semantics, capacities, host ABI and expected flash/RAM/stack cost.
Keep the current checked integer and bounded-storage profile unless that
decision justifies a change. **Done when** the decision either retains a
clear positioned refusal or opens a separate bounded implementation task
whose oracle and ACK target-execution criteria are specified. Floating
point, general lists, live input and turtle graphics are not one combined
feature promise. Dynamic `RUN :commands`, unrestricted interpreter parity
and a direct Logo-to-EM backend remain separate design decisions; a direct
EM route requires a measured deficiency in the existing C89 route.

### Remaining reviewed-source coverage

The source-built compiler with CL10.3–17 and CL11.11–19 was audited on 14 December with
`python3 scripts/audit_compiler_examples.py --target c99` and `--target js`.
The denominator is the eleven unchanged members of the admitted source ZIP.
This is compile admission, not execution of every admitted program.
[Earlier audit and validation](qualification/2026-12-13-language-slices.md) ·
[ABS qualification](qualification/2026-12-13-js-abs.md) ·
[RANDOM/SIN audit](qualification/2026-12-13-js-random-sin.md#complete-reviewed-source-audit) ·
[REMAINDER audit](qualification/2026-12-13-js-remainder.md#complete-reviewed-source-audit) ·
[WHILE audit](qualification/2026-12-13-js-while.md#complete-source-audit-and-remaining-work) ·
[WRAP audit](qualification/2026-12-14-js-wrap.md#archive-audit) ·
[Word-reporter audit](qualification/2026-12-14-word-reporters.md#reviewed-source-audit) ·
[FIRST/extension audit](qualification/2026-12-14-first-extension.md#reviewed-source-audit) ·
[REVERSE/MIME audit](qualification/2026-12-14-reverse-mime.md#reviewed-source-audit) ·
[FPUT/page audit](qualification/2026-12-14-fput-page.md#reviewed-source-audit) ·
[BUTFIRST/LPUT audit](qualification/2026-12-14-butfirst-lput.md#reviewed-source-audit) ·
[Startup/markup audit](qualification/2026-12-14-startup-drawing-http-element.md#reviewed-source-audit) ·
[UTF-8/page-row audit](qualification/2026-12-14-utf8-page-rows.md#reviewed-source-audit-and-remaining-scope).

| Source | C99 admission / first refusal | JavaScript admission / first refusal |
| --- | --- | --- |
| `demos/graphics` | `TO` placement, 32:1 | Same |
| `demos/sound` | `PLAYING?`, 39:6 | Same |
| `games/parcel` | Admitted | Admitted |
| `network/ping` | `FOREACH`, 6:3 | Same |
| `pfs` | `PREFIX`, 143:19 — filesystem/page-host decision | Same frontend refusal; quoted bar words, `HTTP.ELEMENT`, `LPUT`, word `LAST`/`BUTLAST`/`MEMBER` and direct self-returns remain C99-only |
| `samples/hello` | Admitted | Admitted |
| `samples/square` | Admitted | Admitted |
| `samples/stars` | Admitted | Admitted |
| `samples/webturtle` | `HTTP.PATH`, 36:13 | Same frontend refusal; `HTTP.ELEMENT` remains C99-only |
| `startup` | Admitted | Admitted; CL10.16 qualifies insertion/sorting and CL10.17 adds complete startup drawing execution |
| `tools/migrate` | `DIR?`, 12:10 | Same |

Thus C99 and JavaScript each admit 5/11 in this selected corpus. Preserve
the remaining named refusals in the compatibility matrix. Before extending
one, select the required source/helper and host capability, then give it a
separate acceptance task; do not automatically add networking, filesystem,
audio or arbitrary runtime evaluation to every profile. Any new behavior
must keep previous outputs intact on a rejected compilation.

## Later target decisions

| Candidate | Evidence needed to open a scoped port |
| --- | --- |
| Pico 2 W and Pimoroni Pico Plus 2 W | Select a board feature and test it on that board. For radio builds include the precise CYW43 driver, radio firmware, CLM data and terms. [Device notices](qualification/2026-12-04-runtime-notices.md) |
| RP2350 Hazard3 | Identify a RISC-V toolchain, startup and SDK configuration for this core. Boot the board and measure the actual image before claiming the route. |
| micro:bit v2, STM32F103, PyBadge | Pick one after measuring Pico memory use. Name the MCU, host I/O, permissive runtime and flash format, then replay console or turtle on that board. |
| ESP32-C3, ESP32/S3 and ESP8266 | Review RISC-V C3 and Xtensa toolchains and SDK libraries separately. Select a board and a runtime with auditable linked inputs. |
| STC89/MCS-51 | The native integer emitter and earlier SDCC/simulator examples exist. CL12.9 refreshes current-source firmware evidence; CL12.10 gates browser exposure. Physical execution is a separate hardware prerequisite. |
| AVR Uno/Nano/Mega, other 8051 boards, 6502, 6303, PDP-11 and retro 68K | Use the compact pilot's actual code and RAM figures against a named machine budget. Review the target toolchain and helpers, then execute one useful Logo procedure on the exact image and runner. |
