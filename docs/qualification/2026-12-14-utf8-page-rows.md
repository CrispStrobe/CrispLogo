# C99 UTF-8 page literals and unchanged PFS rows

This record covers CL11.18 and CL11.19 in
[PR #113](https://github.com/CrispStrobe/CrispLogo/pull/113).
It merged as `dcd7e2b1a11ac3a205bacbe9b6eb6cbfba449673` with the same tested
implementation tree and an explicit Apple Silicon runner-capacity gap.
Published implementation `e84cfffcc8bee771185268044e9db4dbe63d7f97` and tested
local integration `1da1ba1ee613f0601ed4ce280f9b6dbbf2c6b2ca` have the same tree,
`37aba34a579cfa7e6ca0593e7176b564b3cd586e`. The
[provenance record](receipts/2026-12-14-utf8-page-rows/local-provenance.json)
retains production-source hashes. The independently tested component and
integrated native compilers are byte-identical, with SHA-256
`0d39481c7bb78ecfdb6f9f470e118d9432c0088fb50995c6069143de200e596a`.

## Accepted behavior

### Bounded UTF-8 literals

Rich C99 now accepts valid UTF-8 scalar encodings inside one complete quoted
bar word. This enables all seven pieces of the unchanged `pfs.script`
helper, including its three ellipses. The
[fixture](../../tests/fixtures/compiler/pfs-script.lgo) preserves the archived
helper bytes, checks each piece against an independently specified transcript
and retains the list across later allocations and repeated calls.

The [prior byte inventory](receipts/2026-12-14-startup-drawing-http-element/utf8-literal-inventory.json)
remains sufficient: 30 bar literals, three containing UTF-8, at most 232
payload bytes, 2,888 bytes of long-literal storage and a longest
literal-bearing physical line of 253 bytes. No capacity changes are needed.
The compiler retains a **240-byte literal payload**, **4,096-byte program
arena** and **255-byte physical-line limit**. Payloads through 127 bytes stay
inline; each longer occurrence uses its payload plus one NUL in the arena.

Validation rejects stray or truncated continuations, overlong encodings,
surrogates and encodings above U+10FFFF. Backslashes, ASCII control bytes,
partial or concatenated bar runs and trailing text remain refused. Ordinary
words, names and data-list atoms retain their existing restrictions.
JavaScript, compact C89 and MCS-51 still refuse this literal form, including
inside an unused procedure.

Logo words retain exact **byte semantics**. `COUNT` counts bytes; selection,
tails and reversal may produce incomplete UTF-8 encodings. There is no
Unicode normalization or case folding. Fixed three-digit octal escapes in
generated C keep the literal independent of the downstream C source encoding.
The [shared byte fixture](../../tests/fixtures/compiler/utf8-word.lgo) prints
both valid multibyte words and directly selected/reversed bytes. Its
194-byte expected transcript deliberately contains incomplete encodings.
Native and compiler-worker checks compare buffers, the CrispLLVM receipt
uses Latin-1 as a reversible byte representation, and browser application
checks compare byte arrays.

The new route exposed **B130**: `FIRST`/`ITEM` could index the printable-ASCII
table with a high byte when the program did not use `READWORD`. The compiler
now selects its existing bounded heap when a UTF-8 literal and a byte selector
coexist; the runtime owns that one-byte result under computed-word support.
Heap-free ASCII programs retain their feature selection. The fix does not
enable `READWORD` or introduce an input-host requirement.

### Directory and file rows

The [row fixture](../../tests/fixtures/compiler/pfs-rows.lgo) preserves unchanged
`pfs.join`, `pfs.direntry` and `pfs.fileentry` from the reviewed MIT archive.
Its 25 independently specified output lines cover root and non-root paths,
empty inputs, numeric-word spelling, trailing separators, raw punctuation,
changed source variables, discarded containers and retained results after
200 later row calls. Native applications execute with a **4 KiB heap**, after
relocation and removal of the authored Logo and generated C files, with an
empty executable search path. No production change was needed for these rows.

Let N be the name's byte length and D the byte length of a non-root directory.
The independent markup specification gives:

| Result | Root | Non-root |
| --- | --- | --- |
| Directory row | 71 + 2N bytes | 71 + D + 2N bytes |
| File row | 120 + 3N bytes | 120 + D + 3N bytes |

Root directory names of 92 bytes and file names of 45 bytes produce exactly
255-byte rows. The next name byte overflows. Exact 255-to-256-byte transitions
also vary the directory path while holding the name constant. The inner
anchor has its own 255-byte `HTTP.ELEMENT` boundary; two scenarios print that
complete anchor before the enclosing `WORD` fails, preserving prior output.
All twelve shared [boundary vectors](../../tests/fixtures/compiler/pfs-rows-boundaries.json)
run through native C99, standalone Wasm, browser application execution and
the released-CrispLLVM corpus.

The dedicated native suite also checks the 255-byte `pfs.join` boundary,
failure while appending the directory slash, and the delete button's separate
56 + N byte size. The direct button fits through N = 199; the full file
helper encounters its anchor limit earlier. Authored helper line/column and
the first failing operation are checked independently. Markup and attributes
remain raw and unescaped, matching the interpreter.

## Local execution and independent review

| Check | Result | Original evidence |
| --- | --- | --- |
| Integrated CTest | 85/85, without optional SDL | [CTest](receipts/2026-12-14-utf8-page-rows/local/ctest.txt) |
| Rich C99 | 141/141 | [C99](receipts/2026-12-14-utf8-page-rows/local/c99.txt) |
| Dedicated row qualification | 6/6 methods; 31 interpreter/C99 execution pairs | [Rows](receipts/2026-12-14-utf8-page-rows/local/pfs-rows.txt) |
| JavaScript | 122/122 | [JavaScript](receipts/2026-12-14-utf8-page-rows/local/javascript.txt) |
| Compact C89/MCS-51 | 22/22 | [Compact](receipts/2026-12-14-utf8-page-rows/local/compact.txt) |
| Standalone Wasm applications | 54/54 | [Wasm](receipts/2026-12-14-utf8-page-rows/local/wasm.txt) |
| Source-built compiler worker | 51/51 | [Worker](receipts/2026-12-14-utf8-page-rows/local/source-worker.txt) |
| Extracted, relocated compiler worker | 51/51 | [Relocated worker](receipts/2026-12-14-utf8-page-rows/local/relocated-worker.txt) |
| Compiler package checks | 6/6 | [Package tests](receipts/2026-12-14-utf8-page-rows/local/package-tests.txt) |
| CrispLLVM package admission | 3/3 | [Admission](receipts/2026-12-14-utf8-page-rows/local/crispllvm-admission.txt) |
| Chromium compiler | 44 generated-file matches and 10 exact refusals; CSP restriction checked | [Compiler](receipts/2026-12-14-utf8-page-rows/local/compiler-chromium.json) |
| Chromium compiled applications | 45 modules, including byte-output and row-boundary cases | [Applications](receipts/2026-12-14-utf8-page-rows/local/compiled-chromium.json) |

Local Wasm uses **Emscripten 3.1.64**, **Node 24.24.0** and **Chromium
158.0.8127.0**. This is supplemental to the hosted Emscripten 4.0.23 route.
The exact local [238,176-byte compiler archive](receipts/2026-12-14-utf8-page-rows/local/logoc-browser.tar.gz)
has SHA-256
`04592d9d6065dfb1cdab0b004bc3fa3190d7bf152163121abd4dfc262681c258`.
Its [manifest](receipts/2026-12-14-utf8-page-rows/local/compiler-manifest.json)
and [build receipt](receipts/2026-12-14-utf8-page-rows/local/compiler-build.json)
identify the clean local implementation and all sixteen admitted files.
Package-admission tests alone do not establish released-CrispLLVM execution.

The first baseline CTest run failed the timing-only grouping-parenthesis
ratio while concurrent work was running. The final complete suite passed
without changing the test or interpreter. Both logs are retained. The first
local standalone-Wasm attempt lacked `crt1.o` in a reused frozen cache;
building that dependency in a separate cache enabled the complete successful
replay. Neither event was treated as a successful test. Graphify was unavailable.

Independent review checked scalar validation, feature selection, ownership,
source locations and cross-target byte transport, and independently derived
all twelve row boundaries. The [35-case preservation audit](receipts/2026-12-14-utf8-page-rows/independent/report.json)
compares all 33 archived source/profile combinations plus the two established
compact fixtures against `ccd5e82`. Five successful C99 sources differ only by
the exact three-line runtime comment/guard replacement; seven successful
JavaScript/compact outputs are byte-identical. Twenty refusal diagnostics
are unchanged, and three PFS refusals advance exactly to `PREFIX`.
There are **zero unexpected changes**. All **46 refusals** preserve the
pre-existing output, and all 70 invocations preserve source files and leave
no temporary output. The [standalone audit script](receipts/2026-12-14-utf8-page-rows/independent/audit_emissions.py)
and [review](receipts/2026-12-14-utf8-page-rows/independent/review.md) retain the
method and input identities; the comparison does not broadly normalize C.

The focused [B130 sanitizer replay](receipts/2026-12-14-utf8-page-rows/independent/byte-sanitizers.md)
passes **24/24 final executions**: six independent byte-output cases under
signed and unsigned plain `char`, each with UBSan/bounds and with
ASan/UBSan/bounds. Every application uses a 4 KiB heap without READWORD.
The cases include inline and 240-byte arena literals, the 255-byte source
line, the shared byte fixture and unchanged `pfs.script`. All output bytes,
exit statuses and empty diagnostic streams match. The initial ASan attempts
hit the environment's LeakSanitizer/ptrace refusal. Those receipts remain;
the twelve ASan cases passed with only leak detection disabled. No
LeakSanitizer coverage is claimed. Original per-invocation source and output
files are retained in [audit-cases.tar.gz](receipts/2026-12-14-utf8-page-rows/independent/audit-cases.tar.gz)
and [byte-sanitizer-cases.tar.gz](receipts/2026-12-14-utf8-page-rows/independent/byte-sanitizer-cases.tar.gz),
with [archive hashes](receipts/2026-12-14-utf8-page-rows/independent/archive-inventory.json).

## Hosted qualification

Browser and desktop workflows check the published implementation
`e84cfffcc8bee771185268044e9db4dbe63d7f97`. The toolchain workflow checks the
synthetic merge `a68a5abbcbf09682fa00ae07c6ee997ec3060c00`; its tree is the same
`37aba34a579cfa7e6ca0593e7176b564b3cd586e` as the published and locally tested
implementation. Original GitHub metadata, reports and downloaded artifacts
are retained under [hosted](receipts/2026-12-14-utf8-page-rows/hosted/).
Artifact sizes and SHA-256 digests are checked before accepting their results.

### Native CI and optional suppliers

[Native run 49263598597](https://github.com/CrispStrobe/CrispLogo/actions/runs/49263598597)
completed successfully, executing all 43 steps in its host job. The checkout
was the same-tree synthetic merge named above. Its [verification record](receipts/2026-12-14-utf8-page-rows/hosted/native/verification.json)
and original compressed log retain **86/86 CTest targets including SDL**,
**141 C99 tests**, **6 row groups**, **122 JavaScript tests**, **22 compact
tests**, turtle/Stars/startup/WRAP replay, **61 CLI tests**, four PLE and four
end-to-end cases, eleven host-packaging and seven Parcel-packaging checks.
The relocated SDL application passed X11 drawing, resizing, keyboard input,
F5 reload and busy quit. The conditional firmware job was skipped; this
revision does not claim a new firmware replay. Native artifact metadata is
retained, while large SDL/interpreter binary artifacts were not downloaded.

All four [optional supplier workflows](receipts/2026-12-14-utf8-page-rows/hosted/suppliers/verification.json)
completed with successful executed jobs: hexadecimal encoding
([49263598655](https://github.com/CrispStrobe/CrispLogo/actions/runs/49263598655)),
calendar ([49263598449](https://github.com/CrispStrobe/CrispLogo/actions/runs/49263598449)),
GCD ([49263598458](https://github.com/CrispStrobe/CrispLogo/actions/runs/49263598458))
and population count ([49263598635](https://github.com/CrispStrobe/CrispLogo/actions/runs/49263598635)).

### Browser and exact compiler package

[Run 49263598620](https://github.com/CrispStrobe/CrispLogo/actions/runs/49263598620)
and [job 151563532935](https://github.com/CrispStrobe/CrispLogo/actions/runs/49263598620/job/151563532935)
completed successfully on Linux. The [verification record](receipts/2026-12-14-utf8-page-rows/hosted/browser/verification.json)
checks the original artifact, all fourteen members, the compiler package's
sixteen files, cross-engine module hashes and the new byte/boundary cases.

| Hosted browser check | Result |
| --- | --- |
| Interpreter and worker | 68/68 tests; 13 harness scenarios |
| Compiler workers | 51/51 source-built and 51/51 extracted/relocated |
| Standalone Wasm | 54/54 applications |
| Chromium 151.0.7922.34 | 44 compiler hashes, 10 exact refusals, 45 compiled Wasm modules and 65 JavaScript modules |
| Firefox 153.0 | Same compiler/application corpus |
| WebKit 26.5 | Same compiler/application corpus |
| Edited/downloaded offline exports | 22 exports loaded twice, zero network requests |

Each engine directly executes `pfs-script`, `utf8-word`, `pfs-rows` and all
twelve shared row-boundary modules. Raw-byte comparisons do not assume that
the selected output is valid UTF-8. Existing startup drawing, Stop/restart,
provider and live-terminal checks also remain in the successful workflow.

The original browser artifact is **521,102 bytes**, SHA-256
`f93e78973ffa79605ae43bd7d3933c543f6b41046bc682c879d437781ca3670e`.
Its exact tested [logoc-browser.tar.gz](receipts/2026-12-14-utf8-page-rows/hosted/browser/pico-logo-browser-e84cfffcc8bee771185268044e9db4dbe63d7f97/dist/logoc-browser.tar.gz)
is **237,655 bytes**, SHA-256
`410cb9466278a49f1c6d03fa496c131fe5b5a00bd1e054f4f8594949b6bd5635`.
It identifies the clean published implementation and **Emscripten 4.0.23**;
its distinct identity is not substituted with the local supplemental build.
The separately triggered labeled duplicate, run `49263599166`, was still
queued at the preserved browser snapshot and contributes no test results.
The successful run above supplies the complete browser qualification.

### Released toolchains and desktop baseline

[Toolchain run 49263598653](https://github.com/CrispStrobe/CrispLogo/actions/runs/49263598653)
passed both jobs. It uses ACK source `9314c7160650612a94a2ef047fa7de18faf96174`
and released CrispLLVM **0.6.1**, adapter **0.8.0**. The CrispLLVM archive SHA-256 is
`67b42b0f7b1151ef65936c572721d9c8b9358fe3ef4592053cbe106125a03966`,
and its verified manifest SHA-256 is
`3165971c11cc11074bc7c68db43978ad981bf5d6e400a19de6e99c1dbb53da55`.
All **51 outcomes pass**: **50 exact native/WASI comparisons** and one
positioned compile refusal preserving the previous output. This includes
the three new shared fixtures and twelve separate row boundaries. The
[original collection and artifact identities](receipts/2026-12-14-utf8-page-rows/hosted/collection.md)
and [verified observations](receipts/2026-12-14-utf8-page-rows/hosted/verification.json)
retain source-tree equality and supplier provenance.

ACK passes both EM44 fixtures, both Linux/i386 executions and all six EM22
cases, including positioned failures, range/depth checks, target widths,
startup controls and mixed-model rejection. The original ACK reports retain
the measured compact-runtime stack and heap results. These compact checks
preserve the existing integer profile; they do not enable C99 UTF-8 literals
or page helpers in that profile.

[Desktop run 49263598598](https://github.com/CrispStrobe/CrispLogo/actions/runs/49263598598)
qualifies the established hello, squares, positioned-error and Parcel
baseline, with separate transferred/generated C and native-driver checks.
Linux x86-64/ARM64, Intel macOS and Windows x64/ARM64 have passed **81
application observations**, **37 driver observations** and **41 ABI binary
inspections**. This baseline does not claim that every new UTF-8/PFS fixture
was executed natively on each desktop host. Feature-specific execution is
recorded in the native, Wasm, three-engine and released-CrispLLVM routes.

At this collection snapshot, Apple Silicon remains queued without an
assigned runner. A runner that never executes is an explicit validation
gap. The owner's instruction permits continued work despite runner
acquisition shortages; existing workflows remain enabled.

## Reviewed-source audit and remaining scope

The [C99](receipts/2026-12-14-utf8-page-rows/local/source-audit-c99.json),
[JavaScript](receipts/2026-12-14-utf8-page-rows/local/source-audit-js.json) and
[compact](receipts/2026-12-14-utf8-page-rows/local/source-audit-c89.json) audits
retain the first actual diagnostic for each of the eleven unchanged sources.
Complete-source admission remains **5/11 C99** and **5/11 JavaScript**.
Unchanged `pfs` now stops at **`PREFIX`, line 143, column 19**. The common
frontend reaches that host operation in all three profiles; this does not
admit C99 bar literals or markup reporters into JavaScript/compact profiles.

The accepted pieces do not execute the embedded browser script or perform
uploads, deletion, directory listing or HTTP requests. Complete page assembly
still needs a scoped filesystem/listing host contract and the remaining
language operations. Existing desktop CI qualifies its established
hello/squares/error/Parcel baseline; feature-specific UTF-8/PFS acceptance is
recorded separately. Linux WebKit execution does not establish native Safari
or mobile acceptance. Consumer pins and previously qualified distribution
snapshots retain their recorded identities.

## Consumer inventory

The inventory was checked at Brickwright commit
[`2609c1159c041fabc35b6fb8bfb5a2ab02fb98e5`](https://github.com/CrispStrobe/Brickwright/commit/2609c1159c041fabc35b6fb8bfb5a2ab02fb98e5).
The distinct interpreter, general compiler and circuit compiler remain
separate adoption decisions under CL04.1; this change does not update them.

| Consumer artifact | Observed source |
| --- | --- |
| [Interpreter lock](receipts/2026-12-14-utf8-page-rows/hosted/consumer/interpreter-lock.json) | `7b9519e3cd0ae07a7d1cd9ec80775d30af6254b4` |
| [General compiler lock](receipts/2026-12-14-utf8-page-rows/hosted/consumer/compiler-lock.json) | `8cbc25a8b578d63c6765de0e4d55624f8d30ee95` |
| [Circuit compiler build](receipts/2026-12-14-utf8-page-rows/hosted/consumer/circuit-build.json) | `3ce85fae1feb00a73d9cd7b5ba60c7b4f567babd` |

The [runtime package inventory](receipts/2026-12-14-utf8-page-rows/hosted/consumer/runtime-package-inventory.json)
retains the independent ACK, EMVM and CrispLLVM identities. Its CrispLLVM
0.4.0/adapter 0.7.0 consumer pin is distinct from the 0.6.1/adapter 0.8.0
supplier used by this qualification. The new admitted compiler archive is
available for a scoped consumer refresh with its own edited-source,
save/reopen, offline and lifecycle acceptance.
