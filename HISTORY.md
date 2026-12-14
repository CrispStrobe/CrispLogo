# CrispLogo implementation history

The fork began at upstream Pico Logo commit `9fc26ed`, with its C11 text interpreter and RP2350 board presets. The initial entries cover work integrated through [`c779058`](https://github.com/CrispStrobe/CrispLogo/commit/c7790582093716bf5c471ab14df56d718be3ad72). [Current tasks](PLAN.md) · [Previous plan and checkpoint log](https://github.com/CrispStrobe/CrispLogo/blob/c7790582093716bf5c471ab14df56d718be3ad72/PLAN.md) · [Upstream feature history](docs/roadmap.md)

## 3 December 2026

- **Native CLI and packaging (CL00–01).** File, eval and batch modes separated program input from Logo source and returned errors to the caller. The Linux build passed 88 CTest targets, 39 CLI cases, 11 package cases and four REPL goldens. [Host guide](docs/HOST-CLI.md) · [Build and relocation](docs/qualification/2026-12-03-portable-host.md)
- **Hosted sessions (CL02).** Each run received a fresh workspace, tagged callbacks, latched Stop and resource limits. Eighteen same-process tests exercised cancellation, cleanup, storage and restart, including fixes B111–113. [Session contract](docs/HOST-SESSIONS.md) · [Test results](docs/qualification/2026-12-03-host-sessions.md)

## 4 December 2026

- **Standalone browser interpreter (CL03).** The packaged Wasm worker passed 13 Chromium scenarios covering turtle pixels, Stop/restart, disposal, resource limits and source errors. The original browser receipt identifies its subsequently withdrawn archive. Brickwright pinned an earlier supplier package in [#2208](https://github.com/CrispStrobe/brickwright/pull/2208). [Browser guide](docs/BROWSER-HARNESS.md) · [Initial qualification](docs/qualification/2026-12-04-browser.md)
- **Distributable material (CL00).** The default ZIP contains eleven reviewed Logo programs and their MIT notice. The fork replaced the board font and the 430-entry native/firmware help text. The eight-file native and 23-file browser packages include the palette and PCG notices. [Example and device-image inventory](docs/EXAMPLE-PROVENANCE.md#which-source-programs-may-ship) · [Runtime notices](docs/qualification/2026-12-04-runtime-notices.md)
- **Dialect compatibility (CL08).** The loader, editor and interpreter report a nameless `TO` on its own line. Word-valued `FOR` bounds and grouped arithmetic across deferred calls were repaired. Of three unchanged MIT PLE fixtures, two matched their output and one identified an `IFELSE` dialect difference. [Loader repair](https://github.com/CrispStrobe/CrispLogo/pull/7) · [Procedure title checks](docs/qualification/2026-12-04-procedure-titles.md) · [PLE fixtures](docs/qualification/2026-12-04-ple.md) · [Grouped arithmetic](docs/qualification/2026-12-04-grouped-infix.md)
- **C99 compiler (CL11).** Generated applications drew Square and ran the complete archived Parcel game. All four Parcel transcripts matched across the file interpreter, native application, Node/WASI and three browser engines with pre-supplied input. [Square](docs/qualification/2026-12-04-compiler-square.md) · [Multiline blocks and ITEM](docs/qualification/2026-12-04-compiler-parcel.md) · [Computed lists](docs/qualification/2026-12-04-compiler-computed-lists.md) · [Parcel transcripts](docs/qualification/2026-12-04-compiled-parcel-game.md)
- **Desktop and compact targets (CL11–12).** Native macOS ARM64 and Linux ARM64 compilers reproduced the Linux x86-64 reference C. Compact C89 applications ran on Linux, ACK EM44/EM22, i386 under QEMU and CP/M-80. Six CP/M fixtures fit a measured 2,048-byte stack reservation per image. [Desktop replay](docs/qualification/2026-12-04-desktop-arm64.md) · [Compact profile](docs/qualification/2026-12-04-compact.md) · [CP/M stack](docs/qualification/2026-12-04-cpm-stack.md)

## 5 December 2026

- **Compiled startup helpers (CL08/11).** The fifth unchanged archive member compiles as C99. The native application and standalone Wasm ran the sorting and divisibility helpers and matched the interpreter’s 140 arc and circle strokes. [Execution and replay](docs/qualification/2026-12-05-compiled-startup.md)
- **Interpreter and compiler fixes (CL08/11).** B119 preserved unary minus on a returning reporter. B120–121 aligned numeric exponents and `ITEM` indices. B123–124 repaired oversized `READWORD` input and recovery after a NUL in native text. B93 kept a 25,000-element list intact across 5,000 separately parsed `REPEAT` commands. [Negation](docs/qualification/2026-12-05-deferred-negation.md) · [Numeric bounds](docs/qualification/2026-12-05-numeric-boundaries.md) · [READWORD](docs/qualification/2026-12-05-readword.md) · [NUL](docs/qualification/2026-12-05-native-text-nul.md) · [REPEAT](docs/qualification/2026-12-05-repeat-literal-cells.md)
- **Merged interpreter replay (CL03).** The integrated 23-file package (178,393 bytes) passed the same 13 scenarios in Chromium, Firefox and WebKit on Linux, with zero external requests. [PR #66](https://github.com/CrispStrobe/CrispLogo/pull/66) · [Package hash and three browser reports](docs/qualification/2026-12-05-merged-interpreter-browser.md)
- **Browser compiler and exports (CL10).** The worker compiled Logo locally to C89, C99 and static JavaScript. Chromium replayed three downloaded JavaScript programs after edits and removal of the compiler. [PR #63](https://github.com/CrispStrobe/CrispLogo/pull/63) · [Worker compiler](docs/qualification/2026-12-04-wasm-compiler.md) · [Static JavaScript](docs/qualification/2026-12-05-static-javascript.md) · [Offline downloads](docs/qualification/2026-12-05-browser-js-export.md)
- **Compiled drawings and worker lifecycle (CL11).** Hello, Square, Stars and Parcel compiled unchanged from the eleven reviewed examples. Stars produced 250 coloured edges and 50 pen-up moves. Wrapped strokes matched the 320 × 320 PicoCalc canvas. With pre-supplied stdin, three browser engines stopped an occupied worker and started a fresh Parcel game. [Stars](docs/qualification/2026-12-05-compiled-stars.md) · [WRAP](docs/qualification/2026-12-05-compiled-wrap.md) · [Stop/restart](docs/qualification/2026-12-05-compiled-worker.md)
- **Windows x64 (CL11.2).** Native `logoc.exe` regenerated four C99 sources byte for byte. Windows Server 2022 executed the applications from both sets of sources and inspected nine PE files. [PR #65](https://github.com/CrispStrobe/CrispLogo/pull/65) · [Native execution](https://github.com/CrispStrobe/CrispLogo/actions/runs/47504049963/job/145657170734) · [Archived results](docs/qualification/2026-12-05-windows-x64.md)
- **Pico targets (CL11.3).** Arm GNU cross-built Hello for the offline Pico 2. Hello and Parcel ran in the RP2040 simulator. Arm Clang and LLD reproduced a 20,716-byte RP2350 Hello flash image with an itemized linker inventory. [Firmware and simulator](docs/qualification/2026-12-05-generated-pico-uart.md) · [Arm Clang image](docs/qualification/2026-12-05-pico2-arm-clang.md)
- **Linux x86-64 compiler distribution (CL00.1).** Two clean builds reproduced the standalone `logoc` and its four-file ZIP. The extracted compiler generated byte-identical output to a native reference across the reviewed examples and ran Hello after relocation. [Compiler download and replay](docs/qualification/receipts/2026-12-05-logoc-linux/README.md) · [Linked sources and notices](examples/compiler/logoc-linux-notices/README.md)
- **Compact distribution and DOS (CL00.1/12.6).** Two Linux x86-64 builds reproduced the compact console's static ELF and four-file ZIP. DOSBox-X ran the console and range-error images on its 8086, 80186 and 286 settings with exact output and guest exit codes. [Linux application package](docs/qualification/receipts/2026-12-05-compact-linux/README.md) · [DOS execution](docs/qualification/2026-12-05-compact-dos.md)
- **Optional CrispLib reporters.** The native interpreter, C compiler profiles and browser build gained CRC-16, signed-16 search and sort, explicit-state PRNG, hexadecimal decoding, JSON tokenization, INI lookup and signed Q8.8 multiplication. [Reporter contracts and build options](docs/LOGO-COMPILER.md#optional-crisplib-checksum-reporters) · [Merged CrispLib integrations](https://github.com/CrispStrobe/CrispLogo/pulls?q=is%3Apr+is%3Amerged+head%3Awork%2F)
- **CrispLib greatest common divisor.** The opt-in `crispgcd` reporter computes the GCD of two nonnegative integers in interpreted and compiled Logo. [Contract and replay](docs/CRISPLIB-GCD.md)
- **CrispLib hexadecimal encoding.** The interpreter and both C compiler profiles encode up to 63 bytes as lowercase ASCII. [Contract and replay](docs/CRISPLIB-HEX-ENCODE.md)
- **CrispLib population count.** `clpopcount16` counts the set bits in two input bytes across the interpreter and both C compiler profiles. [Contract and replay](docs/CRISPLIB-POPCOUNT16.md)
- **Interpreted Parcel for Linux x86-64 (CL09).** The downloadable game includes the reviewed Logo source and the qualified native interpreter. Two builds produced the same 12-file ZIP. After relocation, all four game transcripts matched, prompts arrived before each reply, and the launcher ran an edit to the packaged source. [PR #73](https://github.com/CrispStrobe/CrispLogo/pull/73) · [Download, input contract and replay](docs/qualification/receipts/2026-12-05-interpreted-parcel/README.md)
- **CL11.6 · Live keyboard input.** Compiled Parcel accepted replies after each prompt in Chromium, Firefox and WebKit. Stop retired a pending read and the fresh run accepted EOF. [Terminal qualification](docs/qualification/2026-12-05-compiled-terminal.md)

## 6 December 2026

- **Linux SDL2 interpreter (CL06, Linux x86-64).** The extracted seven-file installation drew the four edges of the shipped square and left the pen-up gap clear. The X11 replay typed `blue`, resized the window to 800 × 480, reloaded edited source with F5 during a pending read, and closed an empty `FOREVER` loop with Escape. The SDL-enabled build passed all 86 CTest entries. [PR #74](https://github.com/CrispStrobe/CrispLogo/pull/74) · [Build, controls and replay](docs/LINUX-SDL.md)
- **Migration path helper (CL08/CL11, rich C99).** The `pathcat` procedure from the reviewed `tools/migrate` source now compiles unchanged. The interpreter and generated executable both print `/hello` and `/sd/hello`. The eleven-source audit still admits five complete programs. The full migration utility reaches `DIR?` on line 12, column 10. [Archive regression](tests/test_compiler.py) · [WORD contract](docs/LOGO-COMPILER.md#language-accepted-by-the-native-pilot)

## 14 December 2026

- **C99 UTF-8 page literals and unchanged PFS rows (CL11.18/CL11.19).**
  [PR #113](https://github.com/CrispStrobe/CrispLogo/pull/113), merged at
  `dcd7e2b1`, accepts valid UTF-8 scalar encodings in complete C99 bar words
  within the existing 240-byte payload, 4,096-byte arena and 255-byte source
  line. All seven unchanged `pfs.script` pieces and the unchanged `pfs.join`,
  `pfs.direntry` and `pfs.fileentry` helpers have independent byte oracles,
  retained ownership under a 4 KiB heap, exact 255/256-byte boundaries and
  authored failure checks. B130 fixes FIRST/ITEM high-byte selection when
  READWORD is absent without adding input support. Hosted native CI passes
  86 CTest targets with SDL, 141 C99 tests, six row groups with 31 execution
  pairs, 122 JavaScript and 22 compact tests. Both 51-case compiler-worker
  suites, 54 standalone Wasm applications and three browser engines pass;
  each engine matches 44 compiler hashes and ten refusals and executes 45
  compiled modules. Twenty-two exports reload twice offline with zero
  requests. Released CrispLLVM passes all 51 outcomes, ACK passes its EM22,
  EM44 and i386 corpus, and all four supplier workflows pass. Five desktop
  hosts pass 81 application observations, 37 driver cases and 41 ABI checks.
  Apple Silicon remains queued without a runner at the recorded snapshot;
  merge proceeds with that explicit validation gap under the owner's
  capacity instruction. No workflow is disabled. The 35-case emission audit
  finds zero unexpected changes; all 46 refusals preserve previous output.
  All 24 focused signed/unsigned-char sanitizer executions pass; the
  environment's initial LeakSanitizer refusal is retained separately.
  The exact 237,655-byte hosted compiler archive and original reports are
  retained. Full `pfs` now reaches `PREFIX` at 143:19; full-source admission
  remains 5/11 C99 and 5/11 JavaScript. Consumer pins remain unchanged.
  [Qualification and original receipts](docs/qualification/2026-12-14-utf8-page-rows.md)
- **Complete startup drawings and pure C99 markup (CL10.17/CL11.17).**
  [PR #111](https://github.com/CrispStrobe/CrispLogo/pull/111), merged at
  `684e9bec`, qualifies ten
  unchanged-startup drawing cases, 687 events and 145 strokes against
  independent circle geometry and ten separate PicoCalc raster canvases.
  Rich C99 adds bounded `HTTP.ELEMENT` and unchanged `pfs.parentlink`, retaining
  raw word/list formatting, attribute order, authored errors, ownership,
  staging and the existing 255-byte result/WORD limits. Local validation
  passes 85 CTest targets, 122 JavaScript, 131 C99, 22 compact, 39 standalone
  Wasm applications, both 48-case compiler-worker suites and six package
  checks. All eight hosted workflow groups pass: native CI includes SDL at
  86/86; three browser engines match 41 compiler outputs and pass startup
  replay; 22 exports load twice offline with zero requests; released CrispLLVM
  passes 36 outcomes; ACK, all four suppliers and all six desktop hosts pass.
  The exact 237,370-byte pinned compiler archive is retained. Independent review passes
  34 differential vectors and exact markup/navigation transcripts; the
  35-case emission audit finds zero unexpected changes and preserves every
  previous output on refusal. Full `pfs` now reaches the UTF-8 script literal
  at 131:16; webturtle reaches `HTTP.PATH` at 36:13. Admission remains 5/11
  for C99 and JavaScript. No capacities, dependencies or consumer pins change.
  [Qualification, source identities and original reports](docs/qualification/2026-12-14-startup-drawing-http-element.md)
- **JavaScript BUTFIRST and C99 page-list LPUT (CL10.16/CL11.16).**
  [PR #109](https://github.com/CrispStrobe/CrispLogo/pull/109), merged at
  `75268d34`, preserves
  byte-word spelling, immutable list tails, returned values, one-time effects,
  authored diagnostics and staged-input limits for BUTFIRST/BF. The full
  unchanged startup compiles; its `insert` and `sort.into` helpers pass
  independent ordering, duplicate and spelling vectors. Rich C99 appends one
  element without flattening and executes all ten unchanged `pfs.head` pieces,
  retaining results across collection under a 4 KiB heap. Local suites pass
  85 CTest targets, 120 JavaScript, 122 C99, 22 compact, 27 drawing/startup and
  61 CLI cases, four end-to-end goldens and three CrispLLVM package-admission
  checks. Hosted CTest also passes SDL at 86/86. Both compiler-worker suites
  pass 43/43 and the compiler package passes six checks. Chromium, Firefox
  and WebKit match 37 generated-file hashes and six complete refusals each,
  then replay tails, sorting, byte input and authored failures through the
  packaged Wasm compiler. Twenty-one exports each load twice offline with zero
  requests. The new C99 page/LPUT helpers execute in Node-hosted standalone
  Wasm and released CrispLLVM, which passes 27/27; the three-engine C99
  application reports retain their 30 established modules. ACK passes its
  existing compact corpus. Independent corpora agree on 213 JavaScript-related and
  135 LPUT output lines; the 35-case emission audit finds no unexpected changes.
  Complete-source admission is now 5/11 in both profiles. Full `pfs` reaches
  parenthesized `http.element` at 97:20. CL10.17 scopes combined startup drawing
  execution; CL11.17 scopes the bounded pure markup helper. Seven applicable
  hosted workflows pass. Five desktop hosts pass 81 application observations,
  37 driver cases and 41 ABI inspections. Three Apple Silicon attempts were
  cancelled before execution; the first two preserved annotations identify
  hosted-runner acquisition failure and macOS ARM64 capacity constraints.
  The third attempt has no assigned runner or test steps. The owner explicitly
  authorized progress despite runner-capacity shortages, so this revision
  merged with Apple Silicon execution still unvalidated. No workflow was
  disabled, and these results do not claim six-host acceptance.
  Published implementation `776033a4` and synthetic merge `acbe69a1` match the
  tested local tree. The exact 236,674-byte compiler package and original
  reports are retained; existing distribution and consumer pins are unchanged.
  [Qualification, original receipts and tested compiler](docs/qualification/2026-12-14-butfirst-lput.md)
- **JavaScript FPUT and bounded C99 page literals (CL10.15/CL11.15).**
  [PR #108](https://github.com/CrispStrobe/CrispLogo/pull/108) merged as
  `f17f2234`. FPUT preserves nested elements, word spelling, returned values,
  ordered input effects, authored diagnostics and existing resource limits.
  Rich C99 admits 240-byte quoted ASCII bar literals using a 4,096-byte
  program-owned arena; node size remains unchanged and fixed compiler
  storage grows by 4,100 bytes. The first unchanged `pfs.head` expression
  matches the interpreter. Local tests pass 85 CTest targets, 112 JavaScript,
  113 C99, 22 compact, 27 drawing/startup and 61 CLI cases; hosted CTest
  also passes SDL. Both compiler-worker suites pass 36/36. Chromium,
  Firefox and WebKit match 32 compiler outputs and four literal diagnostics
  each, then replay the new fixtures. Nineteen exports each run twice offline
  with zero requests. Released CrispLLVM passes 24/24; ACK and all six native
  desktop baseline hosts pass. All eight applicable workflows were green
  before merge. A corrected test expectation retains the full existing
  diagnostic; a cancelled queued Apple Silicon job passes on retry without
  source changes. The independent 35-case comparison finds no unexpected
  emission/refusal changes. Startup now reaches `BUTFIRST` at 39:19
  (CL10.16), and `pfs` reaches `LPUT` at 82:11 (CL11.16). Complete-source
  admission remains 4/11 JavaScript and 5/11 C99.
  [Qualification, original receipts and tested compiler](docs/qualification/2026-12-14-fput-page.md)
- **JavaScript REVERSE and the C99 MIME helper (CL10.14/CL11.14).**
  [PR #107](https://github.com/CrispStrobe/CrispLogo/pull/107) merged as
  `669941bd`. REVERSE preserves word bytes, outer-list order, returned
  values, input effects and the existing staging budget. Rich C99 admits
  complete quoted ASCII bar literals within the 127-byte decoded limit;
  unchanged `pfs.ext` and `pfs.mime` match all 42 fixture outputs. Local
  suites pass 85 CTest targets, 106 JavaScript, 107 C99, 22 compact,
  27 drawing/startup and 61 host CLI tests. Hosted CTest also passes SDL.
  Source-built and relocated compiler workers each pass 31 tests; Chromium,
  Firefox and WebKit match 29 compiler outputs and pass application replay.
  Eighteen edited exports each run twice offline with zero requests.
  Released CrispLLVM passes all 22 outcomes; ACK and all six desktop
  baseline hosts pass. All eight applicable workflows were green before
  merge. Seven established C outputs remain byte-identical to baseline.
  Startup now reaches `FPUT` at 36:48 (CL10.15); `pfs` reaches a 151-byte
  page literal at 81:22 (CL11.15). Complete-source admission remains
  4/11 JavaScript and 5/11 C99. B129 separately records an existing SUM
  diagnostic-case discrepancy discovered during testing.
  [Qualification, original receipts and tested compiler](docs/qualification/2026-12-14-reverse-mime.md)
- **JavaScript FIRST and the C99 extension helper (CL10.13/CL11.13).**
  [PR #106](https://github.com/CrispStrobe/CrispLogo/pull/106) merged at
  `ac450916`. FIRST preserves word spelling, list ownership and ordered
  effects. Rich C99 admits bounded direct `OUTPUT` self-calls with retired
  local bindings, preserving the existing 32-call budget and enabling the
  unchanged `pfs.ext` helper. Local tests pass 85 CTest targets, 100 JavaScript,
  99 C99, 22 compact and 27 drawing/startup checks; hosted CTest also passes
  the 86th SDL target. Source-built and relocated compiler workers each pass
  26 checks. Chromium, Firefox and WebKit reproduce 26 compiler outputs and
  pass application replay, including the helper's depth and cancellation
  cases. Seventeen edited exports each run twice offline with zero requests.
  Released CrispLLVM passes all 20 expected outcomes; ACK and all six native
  desktop baseline targets pass. A browser JSON-transport test correction
  preserves diagnostic whitespace, with both failed and successful original
  evidence retained. All eight requested workflows passed before merge.
  Startup now reaches `REVERSE` at 36:24 (CL10.14); `pfs` reaches an escaped
  MIME word at 66:25 (CL11.14). Complete-source admission remains 4/11
  JavaScript and 5/11 C99.
  [Qualification, tested package and source identities](docs/qualification/2026-12-14-first-extension.md)
- **JavaScript word ordering and C99 word suffixes (CL10.12/CL11.12).**
  [PR #105](https://github.com/CrispStrobe/CrispLogo/pull/105) implements
  `BEFORE?`/`BEFOREP` with Logo spelling, ordered effects and authored errors,
  and word `MEMBER` with owned result storage. The unchanged `pfs.parent`
  helper matches 12 path cases. Integrated tests pass 85 local CTest targets,
  94 JavaScript, 90 C99 and 22 compact tests; hosted CTest also passes its
  86th SDL target. Source-built and relocated compiler workers each pass
  24 checks. Chromium, Firefox and WebKit reproduce 24 compiler outputs,
  run the new fixtures and preserve diagnostics. Sixteen edited exports each
  run twice offline with zero requests. The released CrispLLVM corpus passes
  all 17 cases, including both new C99 fixtures; ACK and all six native
  desktop baseline targets pass. Verified original artifacts and the tested
  compiler package are retained. The next refusals are startup `FIRST` at
  35:23 (CL10.13) and `pfs.ext`'s direct `OUTPUT` self-call at 53:6 (CL11.13).
  Complete-source admission remains 4/11 JavaScript and 5/11 C99.
  [Qualification, source identities and consumer inventory](docs/qualification/2026-12-14-word-reporters.md)
- **Native Linux compiler distribution (CL00.2).** Two clean builds at
  `d61cc856` reproduced the 620,496-byte static compiler and 636,448-byte ZIP.
  The updated inventory covers 222 linker inputs. All 33 relocated corpus
  comparisons matched an independent compiler, and C99, compact C89 and
  MCS-51 generated programs matched the interpreter. All 85 native CTest
  targets and 10 package tests passed. The original December 5 archive is
  preserved and freshly reproduced through explicit release selection.
  [Download, notices, receipts and replay](docs/qualification/receipts/2026-12-14-logoc-linux/README.md)
  · [PR #104](https://github.com/CrispStrobe/CrispLogo/pull/104)
  · [Verified original hosted receipts](docs/qualification/receipts/2026-12-14-logoc-linux-hosted/README.md)
- **Browser compiler distribution (CL00.2).** Two clean checkouts reproduced
  the same 235,184-byte archive. The extracted worker matched all nine
  generated files and all 24 positioned errors across the eleven-source
  corpus. [Download, example and replay](docs/qualification/receipts/2026-12-14-browser-compiler/README.md)
- **JavaScript WRAP and Stars (CL10.9).** [PR #101](https://github.com/CrispStrobe/CrispLogo/pull/101)
  adds wrapped movement to standalone JavaScript and browser workers.
  The unchanged Stars procedure drew 250 strokes with 50 pen-up moves.
  Both Stars and the crossing fixture matched the interpreter's complete
  320 × 320 canvas. Four of eleven reviewed programs now compile as JavaScript.
  [Run Stars](docs/LOGO-COMPILER.md#run-stars-with-a-viewport) ·
  [Native, browser and toolchain checks](docs/qualification/2026-12-14-js-wrap.md)
- **Six native desktop targets (CL11.2).** The same revision passed on
  Linux, macOS and Windows on x86-64 and ARM64. Five consumers each reproduced
  all four Linux reference files byte for byte. The six hosts passed 99
  application observations, 44 driver cases and 50 executable ABI checks.
  [Desktop results and original reports](docs/qualification/2026-12-14-js-wrap.md#desktop-compiler-qualification)

## 13 December 2026

- **JavaScript WHILE loops (CL10.11) and predicate diagnostics (B128).**
  [PR #100](https://github.com/CrispStrobe/CrispLogo/pull/100) adds literal
  predicate reevaluation, Boolean validation, dynamic input effects,
  inherited REPCOUNT, procedure returns and cancellation of empty bodies.
  Both emitters now diagnose an absent direct predicate result at WHILE;
  nested reporter inputs retain their required-output check. Local validation
  passed 85 CTest targets, 81 JavaScript, 83 C99 and 22 compact tests, plus
  all existing C99 turtle/Stars/startup/wrap suites. Chromium, Firefox and
  Linux WebKit passed compiler identity and application replay; source-built
  and relocated workers each passed 19/19, and package checks passed 6/6.
  Eleven edited exports each ran twice offline with zero network requests.
  The clean published-source package and original receipts are retained.
  All 24 C89/C99 baseline comparisons are identical. Startup advances from
  WHILE at 34:3 to BEFORE? at 35:8; admission remains 3/11 JavaScript and
  5/11 C99. CL10.12 scopes word ordering, while full sorting helpers and
  Stars wrapping remain open. Hosted workflow states are recorded separately.
  [Qualification and boundaries](docs/qualification/2026-12-13-js-while.md)
- **JavaScript remainder (CL10.10).**
  [PR #99](https://github.com/CrispStrobe/CrispLogo/pull/99) adds the
  interpreter/C99 finite binary32 `REMAINDER` contract, preserving signed
  truncation, positive zero, ordered effects and authored errors. The
  original hosted source passed 86 CTest targets (including SDL), 72
  JavaScript, 80 C99 and 22 compact tests. Both 17/17 worker suites, six
  package checks and Chromium/Firefox/WebKit compiler/application replay
  passed. Twelve hosted exports each ran twice offline with zero network
  requests. Separate local validation covers six additional computed
  infinity/NaN cases, a default-provider compiler package and 199,376
  independent exact-arithmetic comparisons. Original local and hosted
  reports, source mappings and package identities are retained. The next
  unchanged startup refusal is `WHILE` at 34:3, scoped as CL10.11; Stars
  remains at `WRAP` at 11:3. Complete-source admission remains 3/11
  JavaScript and 5/11 C99.
  [Qualification and boundaries](docs/qualification/2026-12-13-js-remainder.md)
- **JavaScript random numbers and sine (CL10.7–8).** Merged
  [PR #97](https://github.com/CrispStrobe/CrispLogo/pull/97) at `0bcd852`.
  `RANDOM`/`RERANDOM` preserve PCG32 seeded draws, host entropy and input
  staging; `SIN` preserves the degree-based binary32 contract. The native
  85/67/80/22 suites and application oracles passed. The dedicated hosted
  gate passed both 16/16 Wasm worker suites, including the relocated
  compiler package, six package checks and Chromium/Firefox/WebKit
  compiler/application replay. All three engines matched the 226-angle,
  453-event sine trace within 2⁻²⁴; maximum observed difference was 2⁻²⁵.
  Eleven edited/downloaded exports each ran twice offline with zero network
  requests. Original reports, package manifests/build receipts and job-log
  excerpts are retained. The same source tree also passed ACK/CrispLLVM
  replay and five desktop receipt sets; Apple Silicon remains queued.
  Complete JavaScript Stars and startup still reach `WRAP` at 11:3 and
  `REMAINDER` at 29:18 respectively; admission remains 3/11 JavaScript
  and 5/11 C99. [Qualification and boundaries](docs/qualification/2026-12-13-js-random-sin.md)
- **JavaScript absolute position (CL10.5).** Merged
  [PR #95](https://github.com/CrispStrobe/CrispLogo/pull/95) at `bfab374`.
  `SETPOS` consumes the first two list coordinates with binary32 conversion,
  preserves pen-up gaps and line/pose ordering, and reports authored errors.
  Native checks passed 85 CTest targets, 52 JavaScript tests, 80 C99 tests
  and 22 compact/MCS-51 tests. Chromium, Firefox and WebKit agreed on all
  15 SETPOS events, three located failures and repeated module execution.
  Both worker suites passed 12/12, including the extracted compiler package
  and the ABS follow-up. Original reports and package/source hashes are
  retained. The next Stars refusal is `RANDOM` at 7:19; whole-program
  admission remains 3/11 JavaScript and 5/11 C99.
  [Qualification and remaining scope](docs/qualification/2026-12-13-js-setpos.md)
- **JavaScript magnitude reporter (CL10.6).** Reviewed and merged
  [PR #94](https://github.com/CrispStrobe/CrispLogo/pull/94) at `3a9aec9`.
  `ABS` matches binary32 conversion and signed-zero behavior, including
  numeric words, nonfinite results, one-time effects and parenthesized staging.
  Three browser engines passed native/compiler identity and application
  replay; the exact relocated compiler package passed a separate local ABS
  replay. Original reports, manifests, build receipts and artifact hashes
  are retained. The complete startup source now reaches `SIN` at 8:34;
  JavaScript admission remains 3/11.
  [Qualification and boundaries](docs/qualification/2026-12-13-js-abs.md)
- **Hosted receipt closeout (CL11.7).** Inspected and retained the original
  reports from #92's current-source ACK, CrispLLVM and browser runs. The
  fixed two EM44/i386 and six EM22 cases passed with their ABI/startup/memory
  controls; the verified CrispLLVM v0.6.1 package passed all 15 cases.
  Chromium 151, Firefox 153 and WebKit 26.5 passed compiler/application
  checks, including the new palette and `INT` exports, and Chromium passed
  edited/downloaded offline replay. Original package manifests, build
  receipts, report bytes and artifact hashes are now durable. These
  Emscripten browser receipts leave CL11.8's CrispLLVM browser route open.
  [Evidence and identities](docs/qualification/2026-12-13-language-slices.md)
- **Measured compiler language slices (CL10.3, CL10.4, CL11.11).** Standalone
  JavaScript gained `SETBG`/`SETBACKGROUND`, `SETPC`/`SETPENCOLOR` and binary32
  `INT`, including parenthesized staging. Rich C99 gained word `LAST`,
  `BUTLAST` and `BL`, compiling the unchanged archived `pfs.trim` helper.
  Regression coverage compares interpreter output, C99 state/events and
  real board-rasterizer pixels; browser/package checks include repeated runs
  and authored errors. The eleven-source audit retains 5/11 C99 and 3/11
  JavaScript admissions, with the next refusals now `MEMBER` (43:23),
  `SETPOS` (7:5) and `ABS` (6:31). [PR #92](https://github.com/CrispStrobe/CrispLogo/pull/92)
  · [Validation and boundaries](docs/qualification/2026-12-13-language-slices.md)
  · [Follow-up tasks](PLAN.md#3-implement-the-next-measured-language-slices)
- **Roadmap reconciliation.** The current queue now separates evidence closeout, current-source distribution, consumer/browser acceptance, optional-provider combinations, named corpus fixes and conditional target work. All six [native desktop jobs](https://github.com/CrispStrobe/CrispLogo/actions/runs/49136162044) and the [main ACK/CrispLLVM jobs](https://github.com/CrispStrobe/CrispLogo/actions/runs/49136615819) had passed at review time; original artifact inspection/archival remains open, alongside the queued current browser result. JavaScript fullscreen/window implementation is preserved as completed, with [event-order regressions](tests/test_js_export.mjs) and [browser checks](tests/javascript_browser_page.mjs). A fresh eleven-source audit admits 5 C99 and 3 JavaScript programs; the next scoped language slices are JS palette, C99 `pfs.trim` and JS `INT`. [Task definitions and dated status](docs/COMPILER-TARGETS.md#scoped-follow-up-tasks) · [Execution queue](PLAN.md)
- **ACK and CrispLLVM compatibility (CL11–12).** A freshly built `logoc` passed compact C89 execution on a clean ACK `9314c716` build: two fixtures each on EM44 and Linux/i386 under QEMU, and six EM22 cases with ABI, startup and memory-boundary controls. The qualification now creates its measured object explicitly and recognizes current ACK's missing-startup rejection. Rich C99 applications passed all 15 required checks against the verified CrispLLVM v0.6.1 package, including Parcel input/EOF, turtle callbacks, runtime errors and cancellation/restart. The new CI workflow builds the current compiler and pins both suppliers. [PR #89](https://github.com/CrispStrobe/CrispLogo/pull/89) · [Execution record and receipts](docs/qualification/2026-12-13-toolchains.md) · [Supported profiles and remaining work](docs/TOOLCHAIN-COMPATIBILITY.md)
- **Native MCS-51 integer compiler.** The new `--target mcs51` profile emits direct C99 for the SDCC firmware route. Review fixed unused parameters and local bindings breaking strict C compilation, while preserving initializer effects. The integrated compiler passed 22 compact/MCS-51 tests, 74 C99 tests and 85 native CTest targets. The documented SDCC calling convention remains `--stack-auto`; the browser compiler API still exposes C89, C99 and JavaScript. [PR #88](https://github.com/CrispStrobe/CrispLogo/pull/88) · [Profile guide](docs/COMPACT-C89.md#mcs-51-firmware)
