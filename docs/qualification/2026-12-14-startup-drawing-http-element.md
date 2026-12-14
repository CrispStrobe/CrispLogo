# Complete JavaScript startup drawings and C99 raw markup

This record covers CL10.17 and CL11.17 in
[PR #111](https://github.com/CrispStrobe/CrispLogo/pull/111), merged at
[`684e9bec`](https://github.com/CrispStrobe/CrispLogo/commit/684e9bec4eef2e50480a08eb0a5d9a9c2ab815ce)
after all eight applicable workflow groups passed. All six desktop hosts,
including Apple Silicon, executed successfully on this revision.
Published implementation `1e34c1c322ffc6209d4af832d63a7692b28ba3f2` and
tested local integration `23eb9768f15a8de50c68cea9df2e711ce3f4fb52` share
tree `9c7e138ba9b5913d95d35464f79bb8802d1a80f1`. The
[final merge](https://github.com/CrispStrobe/CrispLogo/commit/684e9bec4eef2e50480a08eb0a5d9a9c2ab815ce)
and GitHub's tested synthetic merge `2c8232d0` have that same tree. The
[local provenance](receipts/2026-12-14-startup-drawing-http-element/local-provenance.json)
records production-source hashes. The independently tested C99 component
and integrated compiler are byte-identical: SHA-256
`f0d7bd72914f6df5bcd6b604c610b2359f7f2763dff2f4742d9d7b166abc8659`.

## Accepted behavior

### Complete startup drawing execution

The [drawing fixture](../../tests/fixtures/compiler/startup-drawing.lgo)
preserves the entire reviewed startup source byte for byte as its prefix.
It executes `arc.walk`, `arcr`, `arcl`, `circler` and `circlel` in ten cases:
the seven existing C99 vectors, a pen-up arc followed by drawing, a fractional
sweep, and a zero sweep preserving a moved, rotated, hidden, pen-up turtle.

Generated C99 and JavaScript agree on **687 events**. The interpreter checks
the **145 strokes**, ten final poses and ten canvases. The
[independent geometry checks](../../tests/startup_checks.mjs)
calculate each ideal vertex directly from circle equations, independently of
the helper's binary32 chord calculation and accumulated movement. Maximum
JavaScript/C99 coordinate difference is **5.96e-8**; maximum error against
ideal geometry is **4.615e-5**, within the existing **0.0002** coordinate
tolerance. Circular heading comparison uses **0.001 degrees**.

Each of the ten canvases is checked separately. Interpreter strokes, generated
strokes and ideal mathematical segments produce identical PicoCalc rasterizer
pixels. Node and extracted compiler-worker checks cover repeated execution
in the same module, cancellation, a rejected turtle-host event, a fresh rerun
and authored helper diagnostics. Browser tests add worker Stop/restart and four
forced stale deliveries; their executed results are recorded below.

### Pure C99 HTTP.ELEMENT and unchanged navigation

Ordinary `HTTP.ELEMENT tag content` calls take two inputs; parenthesized calls
admit up to sixteen inputs, or seven attribute name/value pairs. Tags and attributes must
be words, including empty words and quoted numeric words. Content is a word
or list formatted like `PRINT`: outer brackets disappear, while nested
brackets and spaces between empty elements remain. Scalar numbers are rejected.
Attribute order and original bytes are preserved; the operation adds no HTML
escaping or attribute quotes.

Inputs evaluate once from left to right. Validation checks minimum arity,
tag type, content type, complete attribute pairs and attribute types in that
order. Diagnostics retain authored spelling and position. The result owns its
bytes across return, later calls and collection. The shared staged-call budget
and existing heap/list limits are unchanged. The new
[optional runtime](../../compiler/http_runtime.h) is emitted only when used.

The selected oracle is the default host interpreter without auxiliary word
storage. Its element scratch buffer is 1,024 bytes, but it can retain words
only through **255 bytes**. Rich C99 preserves that effective bound; a 256-byte
element reports `File <authored spelling> is too big`. The unchanged
[`pfs.parentlink` fixture](../../tests/fixtures/compiler/pfs-parentlink.lgo)
preserves all three required archived helpers. The root returns an empty list;
other paths return one navigation word in a list. A parent path of P bytes
produces a navigation word of **54 + P bytes**. Thus P = 201 fits, while
P = 202 fails the enclosing `WORD` with `Out of space`. The direct element
still fits in the latter case: these are separate boundaries.

The [18-line markup transcript](../../tests/fixtures/compiler/http-element.stdout)
and [15-line navigation transcript](../../tests/fixtures/compiler/pfs-parentlink.stdout)
are independently specified. Native and Wasm cases include exact bounds,
one-byte overflows, odd pairs, bare numbers, ordered effects, owned values,
cancellation and fresh execution in the same module. JavaScript, compact C89
and MCS-51 retain positioned refusals for this reporter.

## Local execution and independent review

| Check | Result | Original evidence |
| --- | --- | --- |
| Integrated native CTest | 85/85, without optional SDL | [CTest](receipts/2026-12-14-startup-drawing-http-element/local/ctest.txt) |
| Integrated JavaScript | 122/122 | [JavaScript](receipts/2026-12-14-startup-drawing-http-element/local/javascript.txt) |
| Rich C99 | 131/131 | [C99](receipts/2026-12-14-startup-drawing-http-element/local/c99.txt) |
| Compact C89/MCS-51, GCC | 22/22 | [Compact](receipts/2026-12-14-startup-drawing-http-element/local/compact-gcc.txt) |
| Standalone Wasm applications | 39/39 | [Wasm](receipts/2026-12-14-startup-drawing-http-element/local/wasm.txt) |
| Source-built compiler worker | 48/48 | [Worker](receipts/2026-12-14-startup-drawing-http-element/local/source-worker.txt) |
| Extracted and relocated compiler worker | 48/48 | [Relocated worker](receipts/2026-12-14-startup-drawing-http-element/local/relocated-worker.txt) |
| Compiler package checks | 6/6 | [Package tests](receipts/2026-12-14-startup-drawing-http-element/local/package-tests.txt) |
| CrispLLVM package admission | 3/3 | [Admission](receipts/2026-12-14-startup-drawing-http-element/local/crispllvm-admission.txt) |

Local Wasm and the compiler package use **Emscripten 3.1.64**, with
**Node 24.24.0**. This is supplemental evidence; the hosted workflow selects
**Emscripten 4.0.23**. The retained local
[237,951-byte archive](receipts/2026-12-14-startup-drawing-http-element/local/logoc-browser.tar.gz)
has SHA-256 `45d2127fa500aeb3f5e07ef0601319918b64a042cfa4e952b4aa266c8ac66324`.
Its [manifest](receipts/2026-12-14-startup-drawing-http-element/local/compiler-manifest.json)
and [build record](receipts/2026-12-14-startup-drawing-http-element/local/compiler-build.json)
identify the published implementation and sixteen verified package files.
Package-admission tests do not establish released-CrispLLVM execution.

Independent review passed **34 additional differential vectors** under a
**4 KiB heap**, including all **253** non-NUL/non-line-ending byte values, six
255/256-byte boundaries, validation priority, ordered effects, nested empties,
collection and eight-versus-nine staged calls. The
[differential report](receipts/2026-12-14-startup-drawing-http-element/independent/independent-native.json)
and [fixture review](receipts/2026-12-14-startup-drawing-http-element/independent/fixture-review.json)
retain commands, output bytes and hashes. All three archived helper bodies
match exactly. Production and browser-lifecycle review found no blocking issue.

Local real-browser execution was unavailable: the Chromium wrapper's binary
was absent, and the download returned HTTP 403. Browser syntax checks are not
counted as execution. Graphify was not installed.

## Reviewed-source audit

The independent [35-case preservation audit](receipts/2026-12-14-startup-drawing-http-element/independent/emission-preservation.json)
compares all 33 archived source/profile combinations plus the two established
compact fixtures against the #109 compiler baseline. It records **12
byte-identical successful emissions**, **17 identical refusals**, **six intended
frontend advances** and **zero unexpected changes**. All **46** refusal
invocations preserve a binary previous-output sentinel and leave no temporary
file. Every archive source and corresponding checkout file matches the
reviewed manifest. The [audit script](receipts/2026-12-14-startup-drawing-http-element/independent/audit_emissions.py)
retains the original procedure.

Complete-source admission remains **5/11 C99**, **5/11 JavaScript** and **0/11
compact C89**. Full `pfs` reaches the non-ASCII ellipsis in its quoted script
literal at **131:16**. `samples/webturtle` reaches `HTTP.PATH` at **36:13**.
Full parsing precedes target-specific checks, so these advances occur in all
three profiles; they do not admit HTTP.ELEMENT to JavaScript or compact C89.

## Hosted qualification

All eight applicable workflow groups passed before merge. Two skipped entries
are label-trigger duplicates. Original job logs, ZIPs, extracted reports and
artifact sizes/digests are retained under
[hosted receipts](receipts/2026-12-14-startup-drawing-http-element/hosted/verification.json).
The ten artifact ZIPs retain their original bytes and match GitHub's recorded
sizes and digests. Job logs preserve the connector-returned text as UTF-8 gzip
files. The [receipt inventory](receipts/2026-12-14-startup-drawing-http-element/receipt-inventory.json)
records every retained file's size and SHA-256.

| Workflow | Result |
| --- | --- |
| [Native CI](https://github.com/CrispStrobe/CrispLogo/actions/runs/49249977117) | 86/86 CTest targets including SDL, 122/122 JavaScript, 131/131 C99 and 22/22 compact tests; drawing, CLI, packaging and provider checks also pass. |
| [Browser qualification](https://github.com/CrispStrobe/CrispLogo/actions/runs/49250231269) | Both compiler-worker suites pass 48/48; package checks pass 6/6; all three engines pass compiler/application replay; 22 edited exports each load twice offline with zero network requests. |
| [ACK and CrispLLVM](https://github.com/CrispStrobe/CrispLogo/actions/runs/49249977069) | ACK's existing EM44/i386 and EM22 corpus passes. Released CrispLLVM v0.6.1, adapter 0.8.0, passes 36/36 outcomes, including the nine new markup/navigation cases. |
| [Native desktop compiler](https://github.com/CrispStrobe/CrispLogo/actions/runs/49249977074) | Linux, macOS and Windows pass natively on x86-64 and ARM64, including actual Apple Silicon execution. These are the established desktop baseline applications. |
| Four CrispLib suppliers | [GCD](https://github.com/CrispStrobe/CrispLogo/actions/runs/49249977094), [calendar](https://github.com/CrispStrobe/CrispLogo/actions/runs/49249977089), [hexadecimal encoding](https://github.com/CrispStrobe/CrispLogo/actions/runs/49249977004) and [population count](https://github.com/CrispStrobe/CrispLogo/actions/runs/49249977080) all pass. |

Chromium **151.0.7922.34**, Firefox **153.0** and Linux WebKit **26.5** each
reproduce **41 compiler output hashes** and **65 JavaScript module hashes**.
Their startup drawing reports retain 687 events, 145 strokes, 39 pen-up
pose events, the independent geometry checks and two repeated module executions.
The report field `penUpMoves` counts poses, including heading and visibility
updates; it does not mean 39 pen-up translations.
Worker Stop returns `AbortError` after one stroke; a fresh worker produces
the full 687 events, and four stale deliveries cannot disturb it.
All 22 offline connectivity probes are rejected.

The six desktop receipts contain **99 application observations**, **44 driver
observations** and **50 ABI-inspected binaries**. Application results agree
after CRLF normalization; the original receipts retain their original line
endings. The Apple Silicon receipt confirms `hardware_arm64=1`,
`proc_translated=0` and arm64 Mach-O binaries.

From a checkout containing the implementation commit, reproduce the hosted
receipt inspection with:

```bash
python3 docs/qualification/receipts/2026-12-14-startup-drawing-http-element/hosted/verify_receipts.py .
```

The three C99 browser reports cover their **30 established Wasm modules**.
The new markup/navigation cases execute in the **39-application standalone
Wasm suite** and the **36-outcome released-CrispLLVM suite**; those cases are
not counted as additions to the 30-module browser set. Linux WebKit results
do not establish native Safari or mobile acceptance.

### Exact hosted compiler package

The retained [compiler archive](receipts/2026-12-14-startup-drawing-http-element/hosted/browser/pico-logo-browser-1e34c1c322ffc6209d4af832d63a7692b28ba3f2/dist/logoc-browser.tar.gz)
is **237,370 bytes**, SHA-256
`474fa026c0285026dc2e64470499d09d79e6d8131c2b236d83d75a7d39ebc799`.
It identifies clean implementation `1e34c1c3`, tree `9c7e138b` and pinned
**Emscripten 4.0.23**. Package verification checks all sixteen files.
The original browser artifact ZIP is **518,899 bytes**, SHA-256
`9dc96965d227072d08d507739c7857954882ae12b229de4cb020118735de47bf`,
matching GitHub's artifact metadata. The separate interpreter package is
178,449 bytes, SHA-256
`4da4f084d4428ac7456189166fddafda7eb83760254b04639916fd634e214780`.
Both archives and their original extraction bytes are retained.

The owner's instruction allowed progress through runner-capacity shortages.
That instruction was used to close #109 with an explicit Apple Silicon gap;
this newer implementation subsequently obtained all six desktop runners and
passed them. Its six-host result is established by its own receipts, without
changing the historical #109 record into an unobserved pass.

## Remaining scope

Bounded UTF-8 bytes in the archived page's quoted literals and execution of
the already-admitted directory/file-row helpers have separately scoped tasks.
The initial [UTF-8 literal inventory](receipts/2026-12-14-startup-drawing-http-element/utf8-literal-inventory.json)
finds 30 quoted bar spans, three with non-ASCII bytes: maximum payload 232
bytes, long-literal arena use 2,888 bytes and maximum literal-bearing line
253 bytes. Those byte totals fit current limits; the inventory does not
claim compiler admission or justify raising a capacity.
Complete page assembly, HTTP serving, filesystems, general Unicode/escape
support, native Safari/mobile and physical hardware remain outside this slice.

The [consumer-pin recheck](receipts/2026-12-14-startup-drawing-http-element/consumer-pins.json)
still identifies Brickwright interpreter `7b9519e`,
general compiler `8cbc25a` and separate circuit compiler `3ce85fa`. No consumer
artifact was adopted. Recorded distribution snapshots retain their own source
versions; adopting a new compiler is still a separate consumer task.
