# JavaScript FIRST and the C99 extension helper

## Source identity

[PR #106](https://github.com/CrispStrobe/CrispLogo/pull/106) implements CL10.13
and CL11.13 from baseline
`ce0dc93544b01ed1d0e284a7d345da5718564d3d`. Its implementation is
`ae6be7b6f539e56021d5432835b62e631f0a8e16`, tree
`53b087f4dbbf20c2ae1888ed1fdc497053e80715`.

The final qualification head is `1c8ce649a2aea6b4e1f20a11eecf5597598b8dee`,
tree `78b7aee2d4cc903074aff7e60d50a0bd784138e6`. Its only additional change
reads the browser harness's JSON result through `textContent` instead of
`innerText`, preserving repeated spaces in diagnostics. All compiler sources,
runtimes and fixtures remain byte-identical to the implementation revision.
The [native source map](receipts/2026-12-14-first-extension/native/verification.json)
binds the tested compiler binary and all 17 compiler source files to both
revisions. Documentation and retained evidence are recorded separately.

PR #106 merged as [`ac450916`](https://github.com/CrispStrobe/CrispLogo/commit/ac4509161029612fc3eaaa4136db9332069f7920),
with the identical qualified tree `78b7aee2`. All
[eight requested workflows](receipts/2026-12-14-first-extension/hosted/workflow-status.json)
passed before merge, including calendar, population-count, hexadecimal
encoding and GCD provider regressions.

## CL10.13: JavaScript FIRST

The JavaScript emitter now uses the same first-element rule as C99: `ITEM`
at index one. It evaluates the input once and preserves the existing word,
list and staged-input model.

The [shared fixture](../../tests/fixtures/compiler/startup-first.lgo) and its
[34 expected output lines](../../tests/fixtures/compiler/startup-first.stdout)
distinguish numeric values from their word spellings, including leading
zeros, exponents, binary32 rounding and computed infinities/NaN. They also
exercise flat and nested lists, computed list ownership, returned values,
ordered effects and later replacement of an input binding. The fixture
matches both the independent interpreter and native generated C99.

Six new JavaScript regressions additionally check retained byte-oriented
`READWORD` values, including tabs and high bytes; authored errors for empty
words/lists and unassigned locals; input errors; blank input versus EOF;
recovery on the same module; and the shared eight-call staged-input bound.
As with existing compiled reporters, a procedure used as an input must
return a value. The tests preserve the documented compiled required-output
rule where the interpreter can abandon the enclosing primitive instead.

## CL11.13: C99 direct OUTPUT self-calls

The [extension fixture](../../tests/fixtures/compiler/pfs-ext.lgo) contains
the unchanged `pfs.ext` helper from the admitted MIT source archive. Its
[15 expected output lines](../../tests/fixtures/compiler/pfs-ext.stdout)
cover names without dots, leading/trailing/repeated dots, empty words,
mixed case, numeric spelling, nested calls and retained results.

The compiler recognizes an unparenthesized self-call as the complete input
to `OUTPUT`/`OP`. It evaluates arguments once in order, then removes the
retired activation's parameters and locals from dynamic lookup. Empty frame
links retain the real outer/global frames and the existing 32-call budget.
Arguments can observe an inner loop's `REPCOUNT`; the restarted body sees
the procedure's entry counter, matching the interpreter's loop unwinding.
`STOP` and fallthrough without output propagate to the outer caller.

This is bounded recursion, not a change to the general resource contract.
The interpreter reuses its frame: the deliberately longer
[33-dot fixture](../../tests/fixtures/compiler/pfs-ext-depth.lgo) succeeds
there but produces `Too many nested operations in pfs.ext` at 6:6 in the
compiled profile. Thirty-two calls succeed. The
[cancellation fixture](../../tests/fixtures/compiler/pfs-ext-cancel.lgo)
uses the existing host to stop one execution and restart the same module.

Grouped recursive calls retain ordinary frames. Direct command calls in a
tail position and a direct `OUTPUT` self-call followed by an infix suffix
remain refused. JavaScript, compact C89 and MCS-51 explicitly identify the
unsupported direct self-return. Rejected compilation preserves the previous
output file.

## Native verification

| Suite | Result | Original evidence |
| --- | --- | --- |
| Native CTest | 85/85 | [Log](receipts/2026-12-14-first-extension/native/ctest.txt) |
| JavaScript export | 100/100 | [Log](receipts/2026-12-14-first-extension/native/javascript.txt) |
| Rich C99 | 99/99 | [Log](receipts/2026-12-14-first-extension/native/c99.txt) |
| Compact C89/MCS-51 | 22/22 | [Log](receipts/2026-12-14-first-extension/native/compact.txt) |
| Turtle, Stars, startup and wrap | 6 + 9 + 7 + 5 | [Log](receipts/2026-12-14-first-extension/native/applications.txt) |

The [baseline comparison](receipts/2026-12-14-first-extension/compiler-emission-preservation.json)
compiles the same relative source paths and bytes with baseline `ce0dc935`
and the final integrated compiler. All five previously admitted C99 source
outputs and both additional compact C89 fixtures are byte-identical.
Fifteen corpus refusals remain identical, and the two `pfs` frontend refusals
advance as expected. There are no unexpected changes. The receipt separately
records both new fixtures' former failures and current admission.

An [independent review corpus](receipts/2026-12-14-first-extension/independent-helper-review.json)
passed six interpreter comparisons under AddressSanitizer and UBSan with a
4 KiB heap. It checks owned nested returns, dynamic caller writes, an input
rebinding an earlier owned value, high-byte runtime words, inherited loop
state, absent output and zero-input self-calls. LeakSanitizer cannot operate
under the executor's ptrace environment and was explicitly disabled; no
leak-sanitizer result is claimed. The native suite separately verifies
allocator cleanup after cancellation and depth failure.

## Hosted qualification

### Browser compiler and applications

[Run 49220882855](https://github.com/CrispStrobe/CrispLogo/actions/runs/49220882855)
passed on the final qualification head. Both the source-built and extracted,
relocated compiler workers passed **26/26** checks, and all **6** compiler
package tests passed. Each browser reproduced all **26** native compiler
outputs, ran the 34-line FIRST fixture twice on the same module, and preserved
the exact empty-list and empty-word diagnostics. The complete compiled Wasm
and JavaScript application suites also passed in all three engines.

| Engine | Qualified version | Native-identical compiler outputs | FIRST and three extension-helper cases |
| --- | --- | --- | --- |
| Chromium | 151.0.7922.34 | 26 | Passed |
| Firefox | 153.0 | 26 | Passed |
| WebKit | 26.5 | 26 | Passed |

Node/WASI and each browser executed identical Wasm modules for `pfs-ext`,
`pfs-ext-depth` and `pfs-ext-cancel`. They matched the 15-line transcript,
the deliberate positioned depth failure, and cancellation followed by a
successful restart. **17** edited/downloaded exports, including FIRST,
each ran **twice** in disconnected Chromium with **zero network requests**.
The [verification receipt](receipts/2026-12-14-first-extension/hosted/browser/verification.json)
links these observations to exact module hashes and the original reports.

The [tested browser compiler](receipts/2026-12-14-first-extension/hosted/browser/dist/logoc-browser.tar.gz)
contains 16 files, is **235,848 bytes**, and has SHA-256
`2d287e715e09a1dd553d5968cd4b243baa2d7a7f36d76b2970fae66ccc1b3e12`.
Its source metadata identifies final head `1c8ce649` with a clean worktree.
This Emscripten 4.0.23 qualification enables the pinned `ceildiv` and
`bcd_decode` providers recorded in the receipt; it is separate from the
default-provider CL00.2 distribution. The **508,379-byte**
[original GitHub artifact ZIP](receipts/2026-12-14-first-extension/hosted/browser/original-artifact.zip)
matches GitHub's published size and digest. Its package manifest, build
metadata, reports and original job log are retained.

The [initial browser run](receipts/2026-12-14-first-extension/hosted/browser-failed-49218477673/verification.json)
is retained separately with `qualified: false`. Its JSON result was read
through `innerText`, which collapsed two spaces in the empty-word error.
The final harness reads `textContent` and keeps the exact expected message.
The compiler's JavaScript and Wasm bytes are identical across these runs.
Local Emscripten/browser execution is not claimed.

### ACK and released CrispLLVM

[Run 49220882851](https://github.com/CrispStrobe/CrispLogo/actions/runs/49220882851)
passed both toolchain jobs. It tested GitHub's synthetic PR merge
`0c54cb21d38b63945620c1b78df6a9abd6c1250a`; that commit has exactly the final
head's tree `78b7aee2`. The [toolchain receipt](receipts/2026-12-14-first-extension/hosted/toolchains/verification.json)
preserves this mapping, original report identities and verified artifact
sizes/digests.

Released **CrispLLVM 0.6.1**, through adapter **0.8.0**, matched all **20/20**
expected outcomes. The three added cases are the unchanged extension helper,
the positioned depth refusal and cancellation/restart. ACK passed the
existing compact-profile corpus: two fixtures each on EM44 and Linux i386,
six on EM22, measured EM22 limits without traps, and the missing-runtime and
mixed-model negative controls. The direct self-return extension remains
specific to rich C99; this ACK result covers the compact compatibility gate.

### Hosted native and desktop regression

[Native CI 49220882919](https://github.com/CrispStrobe/CrispLogo/actions/runs/49220882919)
passed **86/86** CTest targets, including SDL, **100** JavaScript tests,
**99** C99 tests and **22** compact tests. Its original job log and
[source verification](receipts/2026-12-14-first-extension/hosted/native/verification.json)
bind the observations to the same synthetic merge `0c54cb21` and qualified
tree `78b7aee2`.

[Desktop run 49220882868](https://github.com/CrispStrobe/CrispLogo/actions/runs/49220882868)
passed on all six native hosts at final head `1c8ce649`:

| Host | Application observations | Driver cases | Executable ABI checks |
| --- | ---: | ---: | ---: |
| Linux x86-64 | 9 | 7 | 5 |
| Linux ARM64 | 18 | 7 | 9 |
| macOS Apple Silicon | 18 | 7 | 9 |
| macOS Intel | 18 | 7 | 9 |
| Windows x64 | 18 | 8 | 9 |
| Windows ARM64 | 18 | 8 | 9 |
| **Total** | **99** | **44** | **50** |

Each of the five consumers regenerated all four Linux reference C files
byte for byte: **20/20** comparisons. The
[desktop verification receipt](receipts/2026-12-14-first-extension/hosted/desktop/verification.json)
records actual host architectures, source identities, native compiler and
executable hashes, original manifests and all seven verified artifact ZIPs.
This matrix covers the existing Hello, Square, Parcel and error corpus.
FIRST and the extension helper have the separate native, browser and
CrispLLVM coverage above.

The follow-up harness commit restarted the other requested workflows.
Earlier desktop and ACK receipts retain their original identities and
completion states in the separate initial directories. The final-head
results in this section establish completion.

## Reviewed-source audit

The eleven unchanged reviewed sources remain **5/11 C99** and **4/11
JavaScript**. These are compile-admission counts, not full-program execution
claims. [C99 audit](receipts/2026-12-14-first-extension/audit-c99.json) ·
[JavaScript audit](receipts/2026-12-14-first-extension/audit-js.json) ·
[Compact audit](receipts/2026-12-14-first-extension/audit-c89.json).

| Source | C99 first refusal | JavaScript first refusal |
| --- | --- | --- |
| `pfs` | Escaped word `"|image/svg+xml|`, 66:25 | Same frontend refusal; the C99-only word/self-return operations remain outside JavaScript |
| `startup` | Admitted | `REVERSE`, 36:24 |

All other corpus outcomes remain unchanged. The next measured language
slices are JavaScript startup `REVERSE` and the C99 MIME helper's escaped
ASCII word. `FPUT`, `BUTFIRST`, full sorting, general tail-call optimization,
filesystems and HTTP retain separate boundaries.

Brickwright's current general compiler lock still selects `8cbc25a8`, and
its interpreter lock still selects `7b9519e3`. They were checked independently
before this work. This supplier change does not constitute consumer-pin
adoption or assembled-editor qualification; CL04.1/CL04.2 remain open.
