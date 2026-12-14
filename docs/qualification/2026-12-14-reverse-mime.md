# JavaScript REVERSE and the C99 MIME helper

This record covers CL10.14 and CL11.14 in
[PR #107](https://github.com/CrispStrobe/CrispLogo/pull/107), based on
`de9f789f460f30ad27283ce5261539ba1ba4a531`. The implementation is
`e09b2322e5f9398c6786015728fa5266d90b3482`, with tree
`ec582fcd372046b05600c0916b7b2354a60ce7e6`.
The locally tested commit `ba4a974069e6f6ac842f29050ad59c4c79a59451`
has exactly that tree. It was published through the GitHub connector after
the executor's unauthenticated Git push could not proceed. Tree equality
was verified before publication and again after fetching the remote branch.
The PR merged as `669941bd3109d0a2247d8a8b0aabf77be4f6514d`, whose tree
also matches the tested implementation exactly.

[Source-file identities and original local receipt hashes](receipts/2026-12-14-reverse-mime/provenance.json)
cover all 23 implementation, test, fixture and guide files at that commit.
Later guide links, roadmap, bug-tracker and qualification changes do not
alter the tested code or fixtures.

## Accepted behavior

### JavaScript REVERSE

`REVERSE` accepts the existing word/list value model. Numbers first use
Logo's printed spelling; quoted numeric words retain their spelling.
Empty words and lists retain distinct types. Runtime words reverse bytes,
including bytes above 127. Lists reverse their outer order while preserving
nested contents. The returned array is immutable and does not change the
original list; computed nested values survive the producing procedure.

Input expressions execute once. The existing required-output rule applies
to reporter inputs. An unassigned local, nested failure or exhausted
staged-input budget reports the authored location. Parenthesized calls share
the existing eight-call staging budget across procedure boundaries.
No new runtime capacity or dependency is introduced.

The [shared fixture](../../tests/fixtures/compiler/startup-reverse.lgo)
has an independently specified
[40-line transcript](../../tests/fixtures/compiler/startup-reverse.stdout).
Native differential tests also cover 255-byte runtime words, empty input
versus EOF, list ownership, one-time effects, authored case and source
positions, nested input failures and eight accepted/nine rejected staged
calls. This does not claim that the entire archived sorting helpers compile.

### Rich-C99 quoted bar words and MIME helper

The shared parser recognizes a quoted expression literal consisting of one
complete vertical-bar run, such as `"|image/svg+xml|`. The payload contains
zero through 127 printable ASCII bytes. Quotes, spaces, semicolons, brackets,
parentheses and arithmetic punctuation inside it are data. Numeric-looking
payloads remain words. The C99 emitter and runtime are unchanged.

A source-form flag makes this literal explicitly unavailable in JavaScript,
compact C89 and MCS-51, including unused procedures. Bindings and literal
data-list atoms retain their previous escape restrictions. Backslashes,
control/non-ASCII bytes, incomplete or concatenated runs and text outside
the enclosing run remain refused. The interpreter permits broader forms;
the balanced-run rule is a bounded compiler profile, not a language change.
Failed compilation preserves previous output bytes.

The [MIME fixture](../../tests/fixtures/compiler/pfs-mime.lgo) contains
unchanged `pfs.ext` and `pfs.mime` procedures from the reviewed MIT archive.
Its [42-line transcript](../../tests/fixtures/compiler/pfs-mime.stdout)
covers all 13 extension spellings, case variations, missing and empty
extensions, binary fallback, repeated separators and retained return values.
The separate [bar-word fixture](../../tests/fixtures/compiler/bar-word.lgo)
has [22 expected lines](../../tests/fixtures/compiler/bar-word.stdout).
Additional native tests check 127/128-byte boundaries, metacharacters,
CRLF, a missing final newline, ownership under collection, authored errors,
explicit non-C99 profile refusals and atomic preservation of previous output.

## Local execution

The combined implementation passes these original local runs. Exact tool
versions and hashes are in the provenance.

| Gate | Result | Original evidence |
| --- | --- | --- |
| Native CTest | 85/85 | [CTest](receipts/2026-12-14-reverse-mime/local/ctest.txt) |
| JavaScript exporter | 106/106 | [JavaScript](receipts/2026-12-14-reverse-mime/local/javascript.txt) |
| Rich C99 | 107/107 | [C99](receipts/2026-12-14-reverse-mime/local/c99.txt) |
| Compact C89/MCS-51 | 22/22 | [Compact](receipts/2026-12-14-reverse-mime/local/compact.txt) |
| Turtle, Stars, startup, wrap | 6/6, 9/9, 7/7, 5/5 | [Turtle](receipts/2026-12-14-reverse-mime/local/turtle.txt), [Stars](receipts/2026-12-14-reverse-mime/local/stars.txt), [startup](receipts/2026-12-14-reverse-mime/local/startup.txt), [wrap](receipts/2026-12-14-reverse-mime/local/wrap.txt) |
| Explicit host CLI | 61/61 | [CLI](receipts/2026-12-14-reverse-mime/local/host-cli.txt) |
| Inherited end-to-end goldens | 4/4 | [Goldens](receipts/2026-12-14-reverse-mime/local/e2e.txt) |
| CrispLLVM package admission | 3/3 | [Admission](receipts/2026-12-14-reverse-mime/local/crispllvm-admission.txt) |
| Actual Chromium application replay | Passed | [Browser report](receipts/2026-12-14-reverse-mime/local/javascript-chromium.json) |

The local Chromium 158.0.8127.0 run uses modules emitted by the native
compiler. It compares the new 40-line transcript against a generated-C99
executable, then executes the same module twice. A separate raw-byte input
program agrees with native C99 through the production browser worker and
two direct replays, preserving high bytes and distinguishing blank input
from EOF. Its unassigned-local diagnostic retains authored whitespace,
case, line and column. Existing drawings, Stop/restart and retired
worker-delivery checks also pass.

The three admission tests above validate the CrispLLVM package checker;
actual released-toolchain execution is recorded separately below.

## Hosted qualification

All eight applicable workflows completed successfully before merge:
[native CI](https://github.com/CrispStrobe/CrispLogo/actions/runs/49225763949),
[standalone browser](https://github.com/CrispStrobe/CrispLogo/actions/runs/49225776642),
[ACK/CrispLLVM](https://github.com/CrispStrobe/CrispLogo/actions/runs/49225764073),
[six native desktop hosts](https://github.com/CrispStrobe/CrispLogo/actions/runs/49225764011),
and the calendar, GCD, population-count and hexadecimal-encoder provider
workflows. The initial unlabelled browser run and label-only general CI run
were intentionally skipped; neither is counted as a pass.

Native CI passes **86/86 CTest targets**, including SDL, plus **106/106
JavaScript**, **107/107 C99** and **22/22 compact** tests. The original host
and browser logs are retained losslessly as `host-job.log.gz` and
`browser-job.log.gz`; decompress them to reproduce the original log hashes
used by the extracted-evidence provenance.

### Packaged compiler and browser execution

Both the source-built and extracted/relocated compiler worker suites pass
**31/31**, including REVERSE byte words, exact errors, staged-call limits,
and C99 literal-boundary/profile-refusal comparisons. Compiler package
admission passes all six tests. In each real engine, **29 native compiler
outputs** match their worker-generated counterparts:

| Engine | Version | Compiler | JavaScript applications | C99/Wasm applications |
| --- | --- | --- | --- | --- |
| Chromium | 151.0.7922.34 | [Report](receipts/2026-12-14-reverse-mime/hosted/browser/dist/browser-evidence/compiler-chromium.json) | [Report](receipts/2026-12-14-reverse-mime/hosted/browser/dist/browser-evidence/javascript-chromium.json) | [Report](receipts/2026-12-14-reverse-mime/hosted/browser/dist/browser-evidence/compiled-chromium.json) |
| Firefox | 153.0 | [Report](receipts/2026-12-14-reverse-mime/hosted/browser/dist/browser-evidence/compiler-firefox.json) | [Report](receipts/2026-12-14-reverse-mime/hosted/browser/dist/browser-evidence/javascript-firefox.json) | [Report](receipts/2026-12-14-reverse-mime/hosted/browser/dist/browser-evidence/compiled-firefox.json) |
| Linux WebKit | 26.5 | [Report](receipts/2026-12-14-reverse-mime/hosted/browser/dist/browser-evidence/compiler-webkit.json) | [Report](receipts/2026-12-14-reverse-mime/hosted/browser/dist/browser-evidence/javascript-webkit.json) | [Report](receipts/2026-12-14-reverse-mime/hosted/browser/dist/browser-evidence/compiled-webkit.json) |

All three execute packaged-compiler REVERSE modules, byte-input worker and
same-module replays, and authored errors. Their C99/Wasm application sets
execute both the MIME and bar-word fixtures. The existing drawing and
worker lifecycle acceptance remains green.

[Eighteen edited/downloaded exports](receipts/2026-12-14-reverse-mime/hosted/edited-offline-export.json)
each run twice offline, with **zero network requests** and 18 rejected
connectivity probes. The set includes REVERSE and both selected optional
providers. The exact timestamped JSON excerpt and its extraction provenance
are retained beside the report. A failed edit preserves the previous export.

The original browser artifact is **510,651 bytes**, SHA-256
`a10700f5f066bed637860a4430c84c6b6fe4537dc1ccb57198511db8b05f0ada`.
It contains the [tested compiler archive](receipts/2026-12-14-reverse-mime/hosted/browser/dist/logoc-browser.tar.gz),
which is **236,205 bytes**, SHA-256
`228d435ad5a12d02a8483c4d310e37c177c21bd6b658c127f07104ac776d610c`.
That archive has 16 members and identifies the clean implementation head.
It retains the workflow's selected ceildiv/BCD providers. This is a tested
compiler snapshot; earlier default distribution downloads retain their own
source versions and feature sets.
[Browser, package and original-log verification](receipts/2026-12-14-reverse-mime/hosted/browser-verification.json)
records the checks of every archived payload and all three-engine outputs.

### Released C toolchain and desktop baseline

The [released CrispLLVM report](receipts/2026-12-14-reverse-mime/hosted/crisplogo-crispllvm-6a8846eb95530cf3e829304176d0f866b4c0c9bf/crispllvm.json)
passes **22/22** expected outcomes, including the two new MIME/bar-word
cases. It uses package **v0.6.1**, source
`3092ee5f34b8a6a2df91f9eff43df1aa3d7ce6c3`, and manifest SHA-256
`3165971c11cc11074bc7c68db43978ad981bf5d6e400a19de6e99c1dbb53da55`.
ACK passes two EM44/i386 fixtures and six EM22 cases at the existing
`9314c7160650612a94a2ef047fa7de18faf96174` supplier pin.

Toolchain execution used synthetic merge
`6a8846eb95530cf3e829304176d0f866b4c0c9bf`. Its fetched tree is the same
`ec582fcd372046b05600c0916b7b2354a60ce7e6` as the implementation and actual
merge. Original receipt revision strings remain unchanged.

All six existing desktop baseline cells pass: Linux, macOS and Windows
on x86-64 and ARM64. The retained reports account for 20 independently
regenerated file matches, 99 application observations, 44 driver cases
and 50 ABI inspections. This is the established desktop baseline; the new
MIME helper's dedicated execution evidence is the native C99 suite,
three-engine C99/Wasm replay and released CrispLLVM corpus.
[Artifact and source verification](receipts/2026-12-14-reverse-mime/hosted/toolchain-desktop-verification.json)
records all nine original toolchain/desktop ZIP sizes and hashes.

## Reviewed-source audit

Independent review compared all 33 archived source/profile combinations
against the preserved baseline compiler, plus the two established compact
C89 fixtures. The
[complete comparison](receipts/2026-12-14-reverse-mime/local/compiler-emission-preservation.json)
contains exact diagnostics, source/compiler hashes, emitted byte counts and
digests, including previous-output sentinel checks.

| Observation | Count |
| --- | ---: |
| Identical positioned refusals | 20 |
| Byte-identical C outputs | 7 |
| JavaScript changes confined to the embedded runtime; emitted program unchanged | 4 |
| Intended full-`pfs` refusal advancement | 3 |
| Intended JavaScript startup advancement | 1 |
| Unexpected changes | 0 |

The seven unchanged C outputs comprise five admitted archived C99 sources
and two compact C89 fixtures. All failed compilations preserve a previous
output sentinel without leaving temporary files. Complete-source admission
remains **5/11 C99** and **4/11 JavaScript**.

Startup now reaches `FPUT` at **36:48**. Full `pfs` reaches a
**151-byte decoded page literal at 81:22**, beyond the unchanged 127-byte
word bound. That frontend diagnostic appears in all three audited targets
because full parsing precedes target-specific validation; it does not mean
that other targets accept quoted bar words.

## Remaining work

- [CL10.15](../COMPILER-TARGETS.md#cl1015-javascript-startup-fput-reporter)
  scopes JavaScript `FPUT`. `BUTFIRST`, full insertion/sorting execution and
  complete startup admission remain separate measured acceptance.
- [CL11.15](../COMPILER-TARGETS.md#cl1115-c99-archived-page-literal-storage)
  scopes the page-literal storage budget and the first unchanged HTML
  expression. `LPUT`, full page construction, HTTP, filesystems and general
  escapes remain outside this MIME slice.
- [B129](../bugs.md#b129--c99-sum-type-diagnostics-lose-the-authored-case)
  records a pre-existing C99 `SUM` diagnostic-case discrepancy found during
  testing. An unescaped minimal reproduction confirms it is independent
  of this literal feature; it is not claimed fixed.
- Consumer-pin updates, the actual Brickwright edited-source route,
  CrispLLVM live browser input and distribution refreshes retain their
  separate roadmap criteria. The current work does not change a consumer
  lockfile or publish a release tag. Linux browser-engine results do not
  establish native Safari or mobile qualification.

The repository's requested `graphify update .` could not execute because
Graphify is absent from the environment. No generated graph was committed.
