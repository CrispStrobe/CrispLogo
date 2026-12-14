# JavaScript BUTFIRST and C99 page-list LPUT

This record covers implementation and qualification of CL10.16 and
CL11.16 in [PR #109](https://github.com/CrispStrobe/CrispLogo/pull/109), on
14 December 2026. Published implementation
[`776033a4dc3819e582b6a195d8eb2c4d3ed1b055`](https://github.com/CrispStrobe/CrispLogo/commit/776033a4dc3819e582b6a195d8eb2c4d3ed1b055)
and tested local integration `47f4fc3568685fd8bba6390c4147a49bdb8f7f0f` share
tree `199c2a2388a3da6d4faafec7f3b9875bc63dd3af`, based on
`28557a3849e7ff4f14a741f663fb2b8401d7017d`. The
[local provenance inventory](receipts/2026-12-14-butfirst-lput/local-provenance.json)
records those identities and the hashes of the preserved local reports.
Native CI and the toolchain receipts name GitHub's synthetic merge
`acbe69a1ca07e984b30b8042540095386f7e396d`, which has that same implementation
tree; their original source IDs are preserved in the
[hosted identity record](receipts/2026-12-14-butfirst-lput/hosted/source-identities.json).

**Seven applicable hosted workflow groups pass.** Native CI, packaged browser
execution, ACK/CrispLLVM and the four supplier workflows are successful.
Five native desktop hosts also pass. All three Apple Silicon attempts ended
before any test steps executed; the final job has no assigned runner.
PR #109 merged as
[`75268d34`](https://github.com/CrispStrobe/CrispLogo/commit/75268d34f42d467e90b9300c3a63c0201a3ed12a)
under the owner's explicit instruction that runner capacity must not block
ongoing work. Apple Silicon remains unvalidated for this revision. The
[workflow snapshot](receipts/2026-12-14-butfirst-lput/hosted/workflows.json)
records the current outcomes; Apple Silicon is excluded from completed totals.
The [receipt inventory](receipts/2026-12-14-butfirst-lput/receipt-inventory.json)
identifies every retained file by byte count and SHA-256.

## Accepted behavior

### JavaScript tails and unchanged startup sorting

`BUTFIRST` and its `BF` alias remove one Logo byte from a nonempty word or
one outer element from a nonempty list. Numeric inputs first use Logo's
printed spelling; quoted words retain leading zeros and original bytes.
A singleton produces an empty value of the same word/list kind. Empty words,
empty lists and unassigned locals report the authored primitive spelling and
position. Nested input failures retain their own positions; procedure inputs
keep the compiled profile's existing required-output rule.

The result preserves nested values and leaves the original input unchanged.
Removing a list head creates a new immutable outer list, so subsequent
capacity checks measure the retained tail separately. Parenthesized calls
share the existing eight-pending-call budget across procedure boundaries.
The limits remain 64 list levels and 65,535 occurrence-cells, counting each
appearance of a shared sublist. No capacity or dependency changes.

The [tail fixture](../../tests/fixtures/compiler/startup-butfirst.lgo)
agrees with its independently specified
[44-line transcript](../../tests/fixtures/compiler/startup-butfirst.stdout)
in the interpreter, native C99 and repeated JavaScript executions. Focused
tests add 255-byte input, bytes above 127, removal of one byte from a multibyte
sequence, blank/EOF distinctions, ordered effects, returned ownership,
authored aliases, staged-call limits and exact list-capacity boundaries.

The complete archived startup is now admitted. The
[sorting fixture](../../tests/fixtures/compiler/startup-sort.lgo) preserves
that entire source byte for byte as its prefix. Its unchanged `insert` and
`sort.into` helpers match a separately specified
[25-line transcript](../../tests/fixtures/compiler/startup-sort.stdout)
covering lexical ordering, duplicate inputs, numeric-word spelling, empty
words/lists, unchanged original containers and retained returned results.
Combined execution of the archived drawing helpers has its own CL10.17 task.

### Rich-C99 append and complete page head

`LPUT value list` appends one word, number or nested-list value without
flattening it. Both inputs evaluate once from left to right. Validation checks
the list container before the element, preserving authored spelling and
source location. A numeric element becomes a word using Logo's formatting.
The existing list builder owns a fresh outer result while retaining nested
storage; callers can keep the result or a selected child across later calls
and collection. Parenthesized staging, the configured heap budget and the
64-level list limit remain unchanged.

The [LPUT fixture](../../tests/fixtures/compiler/list-lput.lgo) and its
[expected output](../../tests/fixtures/compiler/list-lput.stdout) cover
empty/populated containers, nested and computed elements, numeric spelling,
input order and ownership. Native tests also exercise blank input versus EOF,
runtime byte words, invalid inputs, wrong arity, staged-call exhaustion,
heap/depth exhaustion, cleanup and reruns. JavaScript, compact C89 and MCS-51
retain positioned refusals for LPUT; failed compilation preserves prior output.

The [complete page-head fixture](../../tests/fixtures/compiler/pfs-head.lgo)
contains unchanged `pfs.head`. Its [13-line transcript](../../tests/fixtures/compiler/pfs-head.stdout)
contains the count, all ten ordered HTML/CSS pieces and retention checks
after collection. Interpreter and native C99 agree under a 4 KiB application
heap. Independent inspection verifies every piece's exact bytes and the
unchanged helper. Its long literals use 1,794 bytes of the existing
4,096-byte compiler arena; no compiler or application memory limit increases.

## Local execution

| Gate | Result | Original evidence |
| --- | --- | --- |
| Native CTest | 85/85 | [CTest](receipts/2026-12-14-butfirst-lput/local/ctest.txt) |
| JavaScript exporter | 120/120 | [JavaScript](receipts/2026-12-14-butfirst-lput/local/javascript.txt) |
| Rich C99 | 122/122 | [C99](receipts/2026-12-14-butfirst-lput/local/c99.txt) |
| Compact C89/MCS-51 | 22/22 | [Compact](receipts/2026-12-14-butfirst-lput/local/compact.txt) |
| C99 turtle / Stars / startup / wrap | 6/6, 9/9, 7/7, 5/5 | [Turtle](receipts/2026-12-14-butfirst-lput/local/turtle.txt), [Stars](receipts/2026-12-14-butfirst-lput/local/stars.txt), [Startup](receipts/2026-12-14-butfirst-lput/local/startup.txt), [Wrap](receipts/2026-12-14-butfirst-lput/local/wrap.txt) |
| Explicit host CLI | 61/61 | [CLI](receipts/2026-12-14-butfirst-lput/local/host-cli.txt) |
| End-to-end goldens | 4/4 | [Goldens](receipts/2026-12-14-butfirst-lput/local/e2e.txt) |
| CrispLLVM package admission | 3/3 | [Admission](receipts/2026-12-14-butfirst-lput/local/crispllvm-admission.txt) |
| Chromium application replay | Passed | [Chromium](receipts/2026-12-14-butfirst-lput/local/javascript-chromium.json) |

Chromium **158.0.8127.0** executes native-emitted modules under the existing
strict content policy. The 44-line tail and 25-line sorting fixtures each run
twice in the same module. Raw-byte tails run through the production worker
and two direct replays. Empty-list, empty-word and unassigned-local failures
retain their authored aliases and positions. Existing drawing, Stop/restart
and retired-worker-delivery checks also pass. The three package-admission
tests concern package intake. Released-CrispLLVM application execution has
separate hosted evidence below.

## Reviewed-source audit

The independent comparison uses all 33 archived source/profile combinations
and both established compact C89 fixtures against baseline `28557a3`.
The [complete report](receipts/2026-12-14-butfirst-lput/local/compiler-emission-preservation.json)
records **zero unexpected changes**:

- 20 identical positioned refusals.
- Six byte-identical C outputs.
- Five changes confined to embedded runtimes: four JavaScript programs and
  the C99 startup program.
- Three intended advances of the complete `pfs` frontend refusal.
- One new JavaScript admission of the complete unchanged startup.

Every refusal preserves the previous-output sentinel and leaves no temporary
file. The report retains the reviewed archive and compiler input hashes;
the [emitted files](receipts/2026-12-14-butfirst-lput/local/emission-outputs.tar.gz)
preserve the actual compared outputs.

The [independent runtime corpus](receipts/2026-12-14-butfirst-lput/local/independent-javascript.json)
adds 38 tail cases, 36 sorting vectors and 253 distinct non-NUL, non-line-ending
input byte values. Its **213 output lines** agree with the interpreter,
baseline/current C99 and three JavaScript runs. A separate
[44-case LPUT corpus](receipts/2026-12-14-butfirst-lput/local/independent-c99.json)
plus byte-input coverage agrees on **135 lines** with the interpreter, the
candidate C99 program and a baseline-C99 construction using already admitted
operations. The [independent page report](receipts/2026-12-14-butfirst-lput/local/independent-page-pieces.json)
verifies all ten pieces and their 1,794-byte arena use.

The C99 corpus replays pass AddressSanitizer and UndefinedBehaviorSanitizer
with a 4 KiB heap. LeakSanitizer could not run under the executor's ptrace
environment and was disabled; these results do not claim leak-detector
coverage. The [independent review](receipts/2026-12-14-butfirst-lput/local/independent-review.json)
records this limitation and verifies the tested production-source hashes
against the integrated checkout.

Complete-source admission is now **5/11 C99 and 5/11 JavaScript**. Full `pfs`
reaches parenthesized `http.element` at **97:20**. Full parsing precedes
target-specific checks, so all profiles observe that next frontend refusal.
This does not admit LPUT, quoted bar words, word suffix reporters or direct
self-returns in JavaScript. The [coverage matrix](../COMPILER-TARGETS.md#remaining-reviewed-source-coverage)
retains the remaining positioned refusals.

## Hosted qualification

### Native and packaged browser execution

[Native CI](https://github.com/CrispStrobe/CrispLogo/actions/runs/49239291828)
passes **86/86 CTest targets**, including SDL, **120/120 JavaScript**,
**122/122 rich C99** and **22/22 compact** tests. The drawing/startup, CLI,
golden and packaging suites also pass. The
[native verification](receipts/2026-12-14-butfirst-lput/hosted/native/verification.json)
retains the source/tree identity, counts and SHA-256 of the
[original log](receipts/2026-12-14-butfirst-lput/hosted/native/host-tests.log.gz).

The [browser workflow](https://github.com/CrispStrobe/CrispLogo/actions/runs/49239292759)
passes the source-built and extracted/relocated compiler-worker suites at
**43/43 each**, the compiler-package checks at **6/6**, the interpreter
package at **19/19**, and runtime/worker checks at **68/68**. All **21**
edited/downloaded exports load twice offline with **zero network requests**;
21 connectivity probes are rejected. The
[independent browser verification](receipts/2026-12-14-butfirst-lput/hosted/browser/verification.json)
checks those results against the complete
[original job log](receipts/2026-12-14-butfirst-lput/hosted/browser/browser-job.log.gz).
The [log receipt](receipts/2026-12-14-butfirst-lput/hosted/browser/job-log-verification.json)
records 425,542 uncompressed bytes and its exact digest.

Every browser reproduces **37 generated-file hashes** and **six complete
positioned refusals**. The tail and sorting fixtures execute through the
packaged Wasm compiler, match their 44- and 25-line transcripts, and each run
twice in the same JavaScript module. Raw-byte tails, authored empty-word/list
and unassigned-local errors, Stop/restart and retired deliveries pass.

| Engine on Linux | Version | Compiler report | JavaScript application report |
| --- | --- | --- | --- |
| Chromium | 151.0.7922.34 | [Compiler](receipts/2026-12-14-butfirst-lput/hosted/browser/pico-logo-browser-776033a4dc3819e582b6a195d8eb2c4d3ed1b055/dist/browser-evidence/compiler-chromium.json) | [JavaScript](receipts/2026-12-14-butfirst-lput/hosted/browser/pico-logo-browser-776033a4dc3819e582b6a195d8eb2c4d3ed1b055/dist/browser-evidence/javascript-chromium.json) |
| Firefox | 153.0 | [Compiler](receipts/2026-12-14-butfirst-lput/hosted/browser/pico-logo-browser-776033a4dc3819e582b6a195d8eb2c4d3ed1b055/dist/browser-evidence/compiler-firefox.json) | [JavaScript](receipts/2026-12-14-butfirst-lput/hosted/browser/pico-logo-browser-776033a4dc3819e582b6a195d8eb2c4d3ed1b055/dist/browser-evidence/javascript-firefox.json) |
| WebKit | 26.5 | [Compiler](receipts/2026-12-14-butfirst-lput/hosted/browser/pico-logo-browser-776033a4dc3819e582b6a195d8eb2c4d3ed1b055/dist/browser-evidence/compiler-webkit.json) | [JavaScript](receipts/2026-12-14-butfirst-lput/hosted/browser/pico-logo-browser-776033a4dc3819e582b6a195d8eb2c4d3ed1b055/dist/browser-evidence/javascript-webkit.json) |

The three C99 browser-application reports cover **30 established modules**.
They do not execute the new `pfs-head` or `list-lput` applications directly
in those browsers. Those helpers pass standalone-Wasm execution under Node
in the original browser job, and the separate released-CrispLLVM route below.
Their compiler emissions are included in the three-engine equality checks.
The browser verification records this boundary explicitly. These Linux engine
results also leave native Safari and mobile acceptance separate.

### Exact tested compiler package

The retained [compiler archive](receipts/2026-12-14-butfirst-lput/hosted/browser/pico-logo-browser-776033a4dc3819e582b6a195d8eb2c4d3ed1b055/dist/logoc-browser.tar.gz)
is **236,674 bytes**, SHA-256
`19fab05c49edfc9691c51568f8c4a8c3ff4e881f1fdaa8ba365fea86311be096`.
Its 16-file inventory passes the independent
[package verifier](receipts/2026-12-14-butfirst-lput/hosted/browser/package-verification.txt).
The manifest and build receipt identify clean source `776033a4` and tree
`199c2a23`. Emscripten **4.0.23** builds it with fixed **32 MiB memory**, a
**1 MiB stack**, no memory growth and no dynamic execution.

GitHub artifact **16728534696** is the original **516,531-byte ZIP**, SHA-256
`4a624fcf948b6f77ceddbd408cda2e37cf29d7d6a6652c0e95cf86840de9e194`.
The [verification](receipts/2026-12-14-butfirst-lput/hosted/browser/verification.json)
matches its bytes and digest to the
[GitHub metadata](receipts/2026-12-14-butfirst-lput/hosted/browser/github-artifacts.json)
and checks all 14 extracted members without rewriting them. It also checks
the distinct interpreter runtime package: 111 source hashes, two generated
outputs and 23 shipped files. This is a retained qualification snapshot;
existing default distributions and consumer pins keep their recorded versions.

### ACK and released CrispLLVM

The [toolchain workflow](https://github.com/CrispStrobe/CrispLogo/actions/runs/49239291913)
passes with the existing supplier pins. Released CrispLLVM **v0.6.1**,
adapter **0.8.0**, passes **27/27 recorded outcomes**: 26 native-versus-Wasm
output/stderr/exit comparisons and an intentional compile refusal that
preserves prior output. New `pfs-head` and `list-lput` transcripts match
their independently specified expected bytes; the LPUT container-error case
also passes its native-versus-Wasm comparison.

The [original CrispLLVM report](receipts/2026-12-14-butfirst-lput/hosted/toolchains/crisplogo-crispllvm-acbe69a1ca07e984b30b8042540095386f7e396d/crispllvm.json)
retains package source `3092ee5f34b8a6a2df91f9eff43df1aa3d7ce6c3` and
manifest SHA-256 `3165971c11cc11074bc7c68db43978ad981bf5d6e400a19de6e99c1dbb53da55`.
This establishes Node/WASI execution of the generated C99 applications.

ACK `9314c7160650612a94a2ef047fa7de18faf96174` passes both compact fixtures
on EM44 and i386 and all six EM22 cases, with the established model/startup
rejection checks. Its [EM44/i386 report](receipts/2026-12-14-butfirst-lput/hosted/toolchains/crisplogo-ack-acbe69a1ca07e984b30b8042540095386f7e396d/ack-em44-i386.json)
and [EM22 report](receipts/2026-12-14-butfirst-lput/hosted/toolchains/crisplogo-ack-acbe69a1ca07e984b30b8042540095386f7e396d/ack-em22.json)
qualify the existing compact profile; LPUT remains outside it.

The [toolchain verification](receipts/2026-12-14-butfirst-lput/hosted/toolchains/verification.json)
checks the exact new transcripts and qualification script. Original reports
retain the synthetic merge source `acbe69a1`, whose tree matches the tested
implementation. The [artifact metadata](receipts/2026-12-14-butfirst-lput/hosted/toolchains/github-artifacts.json)
records ACK artifact **16728587145** and CrispLLVM artifact **16727224714**;
both original ZIPs are preserved beside their extracted reports.

### Desktop baseline and supplier gates

The [desktop workflow](https://github.com/CrispStrobe/CrispLogo/actions/runs/49239291830)
has successful receipts for five native hosts. Four consumers reproduce all
four Linux reference C files byte for byte: **16 regenerated-file matches**,
**81 application observations**, **37 driver cases** and **41 ABI inspections**.
Every available host identifies implementation head `776033a4`.

| Host | Regenerated C matches | Application observations | Driver cases | ABI inspections |
| --- | ---: | ---: | ---: | ---: |
| Linux x86-64, reference producer | — | 9 | 7 | 5 |
| Linux ARM64 | 4 | 18 | 7 | 9 |
| macOS Intel | 4 | 18 | 7 | 9 |
| Windows x64 | 4 | 18 | 8 | 9 |
| Windows ARM64 | 4 | 18 | 8 | 9 |
| macOS Apple Silicon | Unvalidated: no runner acquired in three attempts | — | — | — |

The first Apple Silicon job was observed queued and later concluded cancelled,
with no steps or downloadable job log. GitHub's original
[annotations](receipts/2026-12-14-butfirst-lput/hosted/apple-initial-annotations.json)
report failure to acquire a hosted runner after multiple attempts and macOS
ARM64 capacity constraints. The first retry was also cancelled before
execution, with the same failure and capacity notice in its
[annotations](receipts/2026-12-14-butfirst-lput/hosted/apple-retry-annotations.json).
A second retry also ended cancelled, with `runner_id: 0`, an empty runner
name and no steps. Its
[original job metadata](receipts/2026-12-14-butfirst-lput/hosted/apple-final-attempt.json)
establishes that tests never ran. The final attempt's annotations could not
be retrieved through the available connector; no annotation result is inferred.
The
[retry record](receipts/2026-12-14-butfirst-lput/hosted/desktop-retry.json)
retains all three completed attempts and the two available annotation digests.
On 14 December the owner explicitly authorized progress without blocking on
runner capacity. The implementation merged with this recorded validation gap;
the Apple Silicon workflow remains enabled. This record does not claim
all-six-host acceptance for this implementation.

The [desktop verification](receipts/2026-12-14-butfirst-lput/hosted/desktop/desktop-verification.json)
checks original ZIP/extraction bytes, source IDs, reference-C hashes, driver
outcomes and ABI reports against the
[GitHub artifact metadata](receipts/2026-12-14-butfirst-lput/hosted/desktop/github-artifacts.json).
Original Windows CRLF is preserved. These are the established Hello, Square,
Parcel and error-baseline cases; the new page fixtures have separate native,
Node/Wasm and released-CrispLLVM acceptance above.

All four supplier workflows pass:
[GCD](https://github.com/CrispStrobe/CrispLogo/actions/runs/49239291851),
[calendar](https://github.com/CrispStrobe/CrispLogo/actions/runs/49239291929),
[hexadecimal encoding](https://github.com/CrispStrobe/CrispLogo/actions/runs/49239291822)
and [population count](https://github.com/CrispStrobe/CrispLogo/actions/runs/49239291915).
Together with native CI, browser qualification and ACK/CrispLLVM, these are
the seven successful applicable workflow groups. Firmware remains outside
this PR's executed gates.

## Remaining scope

[CL10.17](../COMPILER-TARGETS.md#cl1017-javascript-complete-startup-drawing-qualification)
qualifies combined startup arc/circle execution using the existing APIs.
[CL11.17](../COMPILER-TARGETS.md#cl1117-c99-pure-httpelement-page-helper)
first specifies the bounded pure `HTTP.ELEMENT` operation needed by unchanged
`pfs.parentlink`: raw markup and word-only tags/attributes, with no automatic
HTML escaping, quoting or numeric coercion. Its argument forms and effective
output bounds must be recorded before implementation. Complete page assembly, HTTP serving, filesystems, general
Unicode/escaped literals and other target profiles retain separate scope.

The Brickwright pin recheck still identifies interpreter `7b9519e` and general
compiler `8cbc25a`. No consumer artifact was adopted. Consumer qualification,
distribution refreshes, native Safari/mobile and hardware evidence keep their
separate criteria. `graphify update .` could not run because Graphify is not
installed; no generated graph was committed.
