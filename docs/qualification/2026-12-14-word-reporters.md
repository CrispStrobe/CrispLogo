# Word reporters and archived path helpers — 14 December 2026

[PR #105](https://github.com/CrispStrobe/CrispLogo/pull/105) implements
CL10.12, JavaScript `BEFORE?`/`BEFOREP`, and CL11.12, rich-C99 word `MEMBER`.
The new fixtures exercise word ordering, suffixes and the unchanged
`pfs.parent` helper. Complete startup and file-server execution retain
separate measured tasks.

## Source identity

| Identity | Value |
| --- | --- |
| Baseline main | `26ea8d122f10953ce2fa0272ed431871cc6650c0` |
| Published implementation | `c64f7074b959754d553dac0ac2e3ec6c0a531329` |
| Locally tested implementation | `b5d9aae22f27e84e0af15afec8575f608088789d` |
| Hosted toolchain test merge | `b3ca03f754beb99c3820e15cb15ee778ce1c25e5` |
| Merged on main | `037006bffc1160968b460f1a36765f5b66c04ce8` |
| Identical local/published tree | `4796bd8cb1b66730cb244c2a656689e237d31fae` |

The local commits were published through the GitHub connector, whose
resulting tree exactly matches the local tree. Local native runs identify
the original local commit; they have not been relabelled as hosted runs.
Documentation edits in the working tree did not change production or test
inputs. The baseline reproductions retain the original
[compiler refusals](receipts/2026-12-14-word-reporters/baseline.json),
[atomic JavaScript refusal checks](receipts/2026-12-14-word-reporters/before-baseline.json)
and [C99 MEMBER test failures](receipts/2026-12-14-word-reporters/member-baseline.txt).
The [GitHub test-merge object](receipts/2026-12-14-word-reporters/hosted/test-merge.json)
also identifies the same tree; its distinct commit identity is preserved.

## JavaScript word ordering

`BEFORE?` and `BEFOREP` compare case-sensitive Logo word spellings. Equal
words are not before one another; an empty word precedes a nonempty word.
Numbers use Logo's binary32 formatter, while quoted or input numeric words
retain leading zeros and other original spelling. For example, both
`before? 10 2` and `before? "007 "02` report true.

The [shared source](../../tests/fixtures/compiler/startup-before.lgo) and
[33-line transcript](../../tests/fixtures/compiler/startup-before.stdout)
cover equal/empty/prefix words, ASCII case, numeric notation, arithmetic
infinity/NaN, aliases and input effects. Native differential tests add
Latin-1 input bytes, 255-byte words, unassigned locals, invalid operands,
source locations and the eight-pending-call staging boundary. Both input
expressions run once, left to right, before their values are validated.
An invalid left value takes precedence over an invalid right value, while
an error during the second expression still occurs before word validation.

The existing compiled required-output rule remains explicit: a procedure
used as an input must return a value. The new test compares C99 and
JavaScript for the resulting `didn't output` diagnostic at that call.
It does not claim interpreter equivalence for that diagnostic precedence;
the interpreter can leave the containing procedure in the tested case.

## C99 word suffixes and the original parent helper

`MEMBER needle word` finds the first nonempty ASCII-case-insensitive match
and returns that suffix with the container's spelling intact. An empty or
nonmatching needle returns an empty word. Numeric values use their printed
Logo spelling. A list or unassigned local used as the needle cannot match a
word and also produces the empty word, matching the interpreter.

Every matching suffix owns its storage; empty results use the static empty
word. Tests retain suffixes of a 255-byte input word and a suffix of a
formatted numeric temporary through later input evaluation,
procedure returns and collection with a constrained 2 KiB heap. Both input
expressions run once in order, and runtime failures retain the authored
operation spelling, filename, line, column and procedure name.

The [parent-helper fixture](../../tests/fixtures/compiler/pfs-parent.lgo)
copies `pfs.trim` and `pfs.parent` unchanged from the admitted archive; the
native regression verifies those bytes before execution. Its
[12 expected paths](../../tests/fixtures/compiler/pfs-parent.stdout) cover
root, nested paths, repeated/trailing separators, empty words and names
without separators. The separate [word fixture](../../tests/fixtures/compiler/word-member.lgo)
has [17 expected output lines](../../tests/fixtures/compiler/word-member.stdout).
Both fixtures are now required by the Wasm application and released
CrispLLVM harnesses, as well as native/worker/browser compiler comparisons.

Boolean `MEMBER?`/`MEMBERP` is unchanged. A list container receives the
positioned `MEMBER on lists is outside the compiled word profile` refusal.
JavaScript, compact C89 and MCS-51 still refuse the suffix operation and
preserve a previous output file after failed compilation. General list
`MEMBER`, HTTP and filesystems are outside this helper slice.

## Integrated local validation

The combined implementation passed on Linux x86-64 with GCC 14.2.0,
CMake 4.5.1 and Node 24.24.0. Optional CrispLib providers and the SDL CTest
target were disabled in this local configuration.

| Suite | Passed | Original result |
| --- | ---: | --- |
| Native CTest targets | 85/85 | [Log](receipts/2026-12-14-word-reporters/native/ctest.txt) |
| JavaScript exporter | 94/94 | [Log](receipts/2026-12-14-word-reporters/native/javascript.txt) |
| Rich-C99 compiler | 90/90 | [Log](receipts/2026-12-14-word-reporters/native/c99.txt) |
| Compact C89/MCS-51 compiler | 22/22 | [Log](receipts/2026-12-14-word-reporters/native/compact.txt) |
| C99 turtle / Stars / startup / wrapping | 6/6 · 9/9 · 7/7 · 5/5 | [Turtle](receipts/2026-12-14-word-reporters/native/turtle.txt) · [Stars](receipts/2026-12-14-word-reporters/native/stars.txt) · [Startup](receipts/2026-12-14-word-reporters/native/startup.txt) · [Wrap](receipts/2026-12-14-word-reporters/native/wrap.txt) |
| Host CLI | 61/61 | [Log](receipts/2026-12-14-word-reporters/native/host-cli.txt) |
| Inherited end-to-end groups | 4/4 | [Log](receipts/2026-12-14-word-reporters/native/e2e.txt) |
| CrispLLVM package admission | 3/3 | [Log](receipts/2026-12-14-word-reporters/native/crispllvm-admission.txt) |

The [command and exit-status record](receipts/2026-12-14-word-reporters/native-results.json)
contains every integrated invocation. Independent read-only review reran
all 13 new feature tests plus the JavaScript archive audit and found no
blocking issue.

The local environment lacks Emscripten and an executable browser behind
its Chromium launcher, so no local browser execution is claimed. Hosted
workflow results below supply that separate gate. The repository-requested
`graphify update .` command was attempted, but Graphify was unavailable;
no generated graph is committed.

## Hosted qualification

All eight applicable pre-merge workflows completed successfully. The extra
unlabelled browser and label-only native runs were intentionally skipped;
the requested browser run and original native run below both passed.

| Workflow | Result and retained evidence |
| --- | --- |
| [Native CI](https://github.com/CrispStrobe/CrispLogo/actions/runs/49214207786) | 86 CTest targets including SDL, 94 JavaScript, 90 C99 and 22 compact tests, plus the workflow's existing provider and packaging checks. [Verification](receipts/2026-12-14-word-reporters/hosted/native-verification.json) · [Decoded job log, gzip](receipts/2026-12-14-word-reporters/hosted/native-job.log.gz) |
| [ACK and CrispLLVM](https://github.com/CrispStrobe/CrispLogo/actions/runs/49214207909) | ACK's two EM44/i386 fixtures and six EM22 cases pass. CrispLLVM v0.6.1 passes 17/17, including the 17-line word fixture and 12-path parent helper. Original reports, source identities and both verified artifact ZIPs are [indexed here](receipts/2026-12-14-word-reporters/hosted/toolchains/README.md). |
| [Native desktop compiler](https://github.com/CrispStrobe/CrispLogo/actions/runs/49214207826) | Linux, macOS and Windows pass natively on x86-64 and ARM64: 20 regenerated-file matches, 44 driver cases, 50 ABI inspections and 99 application observations. All seven original ZIPs match GitHub's sizes and digests. [Verification](receipts/2026-12-14-word-reporters/hosted/desktop/verification.json) |
| [Packaged browser](https://github.com/CrispStrobe/CrispLogo/actions/runs/49214208997) | Both 24/24 compiler-worker suites, all six compiler-package checks, three-engine compiler/application replay and 16 offline exports pass. [Verification](receipts/2026-12-14-word-reporters/hosted/browser/verification.json) · [Decoded job log, gzip](receipts/2026-12-14-word-reporters/hosted/browser/job.log.gz) |

The desktop workflow replays its established Hello, Square, runtime-error
and Parcel corpus with this compiler. It proves that baseline on each host;
execution of the newly added helpers is established by the separate native
Linux and Wasm/CrispLLVM suites. Consumer C99 regeneration is evidenced by
the workflow byte comparisons and native manifests; the producer's original
C99 files are retained in its artifact. Windows SVG-host source hashes
reflect a verified LF-to-CRLF checkout transformation recorded in the
desktop verification.

### Three-engine compiler and application checks

| Linux browser engine | Compiler | JavaScript | Generated C99/Wasm |
| --- | --- | --- | --- |
| Chromium 151.0.7922.34 | [Report](receipts/2026-12-14-word-reporters/hosted/browser/dist/browser-evidence/compiler-chromium.json) | [Report](receipts/2026-12-14-word-reporters/hosted/browser/dist/browser-evidence/javascript-chromium.json) | [Report](receipts/2026-12-14-word-reporters/hosted/browser/dist/browser-evidence/compiled-chromium.json) |
| Firefox 153.0 | [Report](receipts/2026-12-14-word-reporters/hosted/browser/dist/browser-evidence/compiler-firefox.json) | [Report](receipts/2026-12-14-word-reporters/hosted/browser/dist/browser-evidence/javascript-firefox.json) | [Report](receipts/2026-12-14-word-reporters/hosted/browser/dist/browser-evidence/compiled-firefox.json) |
| WebKit 26.5 | [Report](receipts/2026-12-14-word-reporters/hosted/browser/dist/browser-evidence/compiler-webkit.json) | [Report](receipts/2026-12-14-word-reporters/hosted/browser/dist/browser-evidence/javascript-webkit.json) | [Report](receipts/2026-12-14-word-reporters/hosted/browser/dist/browser-evidence/compiled-webkit.json) |

Each engine reproduces **24 native compiler outputs**, including the three
new fixtures. The passing JavaScript harness compares the word-order
transcript to the independent native C99 result, replays the same module
twice and checks both input-error positions. Its original JSON records
module hashes and diagnostic observations; the success transcript is
enforced by assertions rather than copied into that JSON. The
[edited/offline export report](receipts/2026-12-14-word-reporters/hosted/browser/edited-offline-export.json)
retains the actual word-order stdout. All **16 exports** run twice offline,
with **zero network requests**. The C99 browser suite executes the
`word-member` and `pfs-parent` Wasm modules against the independent expected
transcripts. These Linux engine results do not qualify native Safari or
mobile browsers.

### Tested browser compiler archive

The [retained compiler package](receipts/2026-12-14-word-reporters/hosted/browser/dist/logoc-browser.tar.gz)
has **16 files**, **235,853 bytes**, and SHA-256
`5bae895de5eac9627a0658ecd5705eef7ae00479ac4cf8d2adb524e9e4bea67c`.
Its [manifest](receipts/2026-12-14-word-reporters/hosted/browser/compiler-manifest.json)
and [build record](receipts/2026-12-14-word-reporters/hosted/browser/compiler-build.json)
identify clean source `c64f7074` and tree `4796bd8c`, built with the pinned
Emscripten 4.0.23 SDK. This workflow enables its pinned ceiling-division and
BCD providers; it is distinct from the earlier default-provider distribution.
Local verification of the downloaded archive also passes its manifest,
file-inventory and notice checks.

The [original browser artifact ZIP](receipts/2026-12-14-word-reporters/hosted/browser/original-artifact.zip)
is 506,756 bytes and matches GitHub's SHA-256
`1ba6ffe567b9d5e9b588d92e0f47d698f8dba80f882658a8ec484126381d0f23`.
The package and extracted reports retain their original bytes; none is
relabeled as a later main-branch build. This qualification archive does not
change the standalone Linux distribution or any consumer pin.

## Reviewed-source audit

All eleven unchanged, hash-checked archive members were audited for
[C99](receipts/2026-12-14-word-reporters/audit-c99.json),
[JavaScript](receipts/2026-12-14-word-reporters/audit-js.json) and
[compact C89](receipts/2026-12-14-word-reporters/audit-c89.json).
C99 still admits **5/11** complete sources and JavaScript **4/11**.
Compilation admission is distinct from execution of every admitted source.

| Source/profile | Previous first refusal | Current first refusal |
| --- | --- | --- |
| JavaScript `startup` | `BEFORE?`, 35:8 | `FIRST`, 35:23 — CL10.13 |
| Rich-C99 `pfs` | `MEMBER`, 43:23 | Direct `OUTPUT` self-call in `pfs.ext`, 53:6 — CL11.13 |

The shared frontend also advances the full `pfs` refusal for JavaScript and
compact C89. That does not admit their word `MEMBER` operation; focused
other-profile refusals are tested independently.

The [33-combination comparison](receipts/2026-12-14-word-reporters/emission-comparison.json)
retains old/new status, diagnostics and generated-file digests. Twenty-four
combinations are byte-identical. The other nine are the three `pfs`
diagnostic advances, the JavaScript startup diagnostic advance, the four
successful JavaScript modules embedding the new runtime, and C99 startup
embedding the extended sequence runtime. The existing execution suites
passed for those admitted programs.

## Consumer inventory and follow-up boundaries

Brickwright remote main was inspected and rechecked at
[`f3fc39772440b05f8d7de6f3a0900aad1d398ba4`](https://github.com/CrispStrobe/brickwright/commit/f3fc39772440b05f8d7de6f3a0900aad1d398ba4).

| Consumer artifact | Supplier identity | Remaining work |
| --- | --- | --- |
| [Interpreter lock](https://github.com/CrispStrobe/brickwright/blob/f3fc39772440b05f8d7de6f3a0900aad1d398ba4/pico-logo-browser.lock.json) | `7b9519e3cd0ae07a7d1cd9ec80775d30af6254b4`, 21 files | Refresh independently to a qualified package with the Tailwind/PCG notices. |
| [General compiler lock](https://github.com/CrispStrobe/brickwright/blob/f3fc39772440b05f8d7de6f3a0900aad1d398ba4/crisplogo-compiler.lock.json) | `8cbc25a8b578d63c6765de0e4d55624f8d30ee95`, 16 files | Select/adopt the required qualified compiler snapshot and replay the actual route. |
| [Circuit compiler](https://github.com/CrispStrobe/brickwright/blob/f3fc39772440b05f8d7de6f3a0900aad1d398ba4/overlay/scratch-gui/static/ack-circuit/logo/build.json) | `3ce85fae1feb00a73d9cd7b5ba60c7b4f567babd`, circuit enabled | Preserve this separate qualified variant when refreshing the general compiler. |
| [CrispLLVM inventory](https://github.com/CrispStrobe/brickwright/blob/f3fc39772440b05f8d7de6f3a0900aad1d398ba4/overlay/scratch-gui/src/lib/runtime-package-inventory.mjs) | v0.4.0, source `e0f6f4d26daa6726a1182ef1d2cdc2ad0c3c863f` | Distinct from this supplier's v0.6.1 qualification; no Logo-to-CrispLLVM browser route is registered. |

The current [language registry](https://github.com/CrispStrobe/brickwright/blob/f3fc39772440b05f8d7de6f3a0900aad1d398ba4/overlay/scratch-gui/src/lib/bw-matrix/code-languages.js)
exposes the compact ACK EM44/EM22 route and the Berkeley DOS guest.
It does not yet expose the permissive interpreter drawing or Logo/CrispLLVM
route. The existing compact tests establish useful compiler/runner behavior,
but do not complete the production-browser edited-source and fresh-storage
save/reopen journey. The compact work was incorporated through the merged
batch [#2250](https://github.com/CrispStrobe/brickwright/pull/2250); #2436 was
closed without a direct merge.

CL04.1, CL04.2 and CL11.8 remain open. No consumer pin or consumer source was
changed by this work. CL10.13 and CL11.13 define the next language slices;
the existing releases retain their original source identities and feature
sets until separately refreshed.
