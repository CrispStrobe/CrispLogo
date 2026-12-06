# Compiler target roadmap

Keep the hosted C11 `logoc` and its source-positioned frontend. Emit C99 for
desktops, application WebAssembly and the first Pico firmware. Add a compact
C89 emitter and runtime for a measured ACK pilot. A static ES module is the
first export to try for learners who edit and compile Logo in a browser.
All three emitters share the compiler's parsing, procedure resolution and
source locations. The production file interpreter supplies the language oracle.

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

- [ ] **CL11.2 — Extend the desktop matrix one ABI at a time.** The [Intel macOS job](qualification/2026-12-05-intel-macos-windows-arm64.md#native-intel-macos-result)
  passed both application sets, seven driver checks and nine x86-64 Mach-O
  inspections on macOS 15.7.9. Windows ARM64 remains open. Linux x86-64
  supplies the comparison corpus. [The native Windows x64 job](https://github.com/CrispStrobe/CrispLogo/actions/runs/47504049963/job/145657170734)
  passed on Windows Server 2022 at `688db30`. LLVM-MinGW UCRT (Clang
  21.1.5) regenerated Hello, Squares, Runtime Error and Parcel byte for
  byte, executed both sets of applications and inspected the nine PE files.
  The [seven-file receipt archive](qualification/receipts/2026-12-05-windows-x64/desktop-windows-x64-receipts.zip)
  has SHA-256 `3858e132f6166f3a65d410e94241d8766c42c89b8d060ad54017dc4c0c975028`. The [Windows x64 implementation](LOGO-COMPILER.md#windows-x64-source-build)
  uses LLVM-MinGW UCRT, Unicode paths, handle-based file identity and
  same-directory output replacement. **Done per cell when** the generated
  application and local compiler each have an execution record, with input
  alias protection, preserved prior output and removal of failed temporary
  files tested through the real CLI. On Windows, send LF and CRLF input
  through byte pipes and observe a parcel prompt before supplying its reply.
  Record any emulation alongside the
  architecture actually executed. Admit installers/packages under CL00 when
  supplied. CL06 owns the SDL user interface. [Driver](../compiler/main.c)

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

## Later target decisions

| Candidate | Evidence needed to open a scoped port |
| --- | --- |
| Pico 2 W and Pimoroni Pico Plus 2 W | Select a board feature and test it on that board. For radio builds include the precise CYW43 driver, radio firmware, CLM data and terms. [Device notices](qualification/2026-12-04-runtime-notices.md) |
| RP2350 Hazard3 | Identify a RISC-V toolchain, startup and SDK configuration for this core. Boot the board and measure the actual image before claiming the route. |
| micro:bit v2, STM32F103, PyBadge | Pick one after measuring Pico memory use. Name the MCU, host I/O, permissive runtime and flash format, then replay console or turtle on that board. |
| ESP32-C3, ESP32/S3 and ESP8266 | Review RISC-V C3 and Xtensa toolchains and SDK libraries separately. Select a board and a runtime with auditable linked inputs. |
| AVR Uno/Nano/Mega, 8051, 6502, 6303, PDP-11 and retro 68K | Use the compact pilot's actual code and RAM figures against a named machine budget. Review the target toolchain and helpers, then execute one useful Logo procedure on the exact image and runner. |
