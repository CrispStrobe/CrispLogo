# ACK and CrispLLVM replay — 13 December 2026

The current native `logoc` passed the compact C89 checks against a fresh ACK
source build and the rich C99 checks against the released CrispLLVM v0.6.1
package. These are execution results for the named profiles, fixtures and
runners. The [compatibility guide](../TOOLCHAIN-COMPATIBILITY.md) gives the
replay commands and remaining target boundaries.

## Source and compiler identities

| Component | Identity |
| --- | --- |
| CrispLogo native and CrispLLVM replay | `be3f96746ba2da15b1d380866d6e6c4205888cae` |
| CrispLogo ACK replay | `4097e0f3ba66d60b505e60ef51eb8d780523593d` |
| Difference between those Logo revisions | ACK workflow build selection and its documentation; compiler sources are unchanged |
| Fresh native `logoc` SHA-256 | `5c4df9633f6d07de66dc5de2b39bc70cbc6626b5b9a886ad1f52d4747d6c52a3` |
| ACK source | `9314c7160650612a94a2ef047fa7de18faf96174`, clean tracked files |
| CrispLLVM package | v0.6.1, adapter 0.8.0, compiler source `3092ee5f34b8a6a2df91f9eff43df1aa3d7ce6c3` |
| CrispLLVM archive SHA-256 | `67b42b0f7b1151ef65936c572721d9c8b9358fe3ef4592053cbe106125a03966` |
| CrispLLVM manifest SHA-256 | `3165971c11cc11074bc7c68db43978ad981bf5d6e400a19de6e99c1dbb53da55` |
| Native tools | GCC 14.2.0; Node 24.24.0; Linux x86-64 |

The changes landed in [MCS-51 PR #88](https://github.com/CrispStrobe/CrispLogo/pull/88)
and [toolchain PR #89](https://github.com/CrispStrobe/CrispLogo/pull/89).
The receipts below are completed local runs. Hosted reruns have their own
[Actions records](https://github.com/CrispStrobe/CrispLogo/actions/workflows/toolchain-compatibility.yml)
and are not implied by these receipts.

## Fresh ACK source build

The build used an untracked copy of ACK's Makefile with the unique
`PLATS = all` line replaced by `PLATS = em22 em44 linux386`, then built
`+common`, the three named platform exports and `+em-interpreter` with two
Ninja jobs. No tracked ACK source changed. Selecting the platforms before
graph generation avoids building metadata for unrelated backends.

The [build receipt](receipts/2026-12-13-toolchains/ack-source-9314c716-build.json)
binds the source revision, compiler hash, original and generated Makefile
hashes, successful build log and both execution reports.

### EM44 and Linux/i386

Both Logo fixtures generated one EM44 module each. That same module was
linked for the full EM interpreter and for Linux/i386. QEMU 7.2.22 executed
the i386 ELF files. Status, stdout and stderr matched the expected result
on both routes.

| Fixture | Expected status | EM44 image bytes | i386 ELF bytes | Minimum passing EM44 stack limit |
| --- | ---: | ---: | ---: | ---: |
| `compact-console` | 0 | 6,540 | 11,010 | 615 B |
| `compact-range-failure` | 1 | 5,700 | 9,466 | 547 B |

The success case prints `5`, `40`, `007`, `9` and `done` on separate lines.
The range failure preserves its preceding output and identifies line 4,
column 7. The startup control returns exactly 23 with the C runtime. Omitting
that runtime produces the expected unresolved `_m_a_i_n` diagnostic and
creates no image.

The measurement step explicitly compiles its own i386 object from the
validated module. Both repaired qualification assumptions are exercised
against the fresh tools: private linker intermediates and the current
missing-startup rejection.

[EM44/i386 receipt, tool hashes and observations](receipts/2026-12-13-toolchains/ack-source-9314c716-em44-i386.json)

### EM22

All six cases passed. The ABI probe measured 8-bit bytes, 16-bit `int`,
pointers and `size_t`, and 32-bit `long`. An actual EM44 module was rejected
when EM22 was requested, with no output image.

| Fixture | Expected status | Minimum passing stack limit | Minimum heap without a trap |
| --- | ---: | ---: | ---: |
| `compact-console` | 0 | 389 B | 1,028 B |
| `compact-range-failure` | 1 | 335 B | 2,056 B |
| `bounds` | 0 | 1,747 B | 1,028 B |
| `depth` | 1 | 1,841 B | 2,056 B |
| `underflow` | 1 | 331 B | 2,056 B |
| `wide-product` | 1 | 263 B | 1,028 B |

Each pair of measured limits also passed simultaneously. The checks verified
the failing side of each boundary. These numbers belong to these fixtures,
fixed guest environment and full EM interpreter; they are not a universal
stack or heap budget for arbitrary Logo programs.

[EM22 receipt, ABI and memory measurements](receipts/2026-12-13-toolchains/ack-source-9314c716-em22.json)

## Released CrispLLVM package

The exact downloaded archive and extracted manifest matched their pinned
digests. The harness verified every inventoried file before importing the
adapter, then used the package's own compiler, linker and WASI runner.
Generated C99 was compiled at `-O2`. Every executable case had to match an
independent expected observation in both native execution and Wasm.

All **15 required checks passed**, with no skipped case:

| Area | Required observations |
| --- | --- |
| Language behavior | Procedure/variable semantics and computed lists |
| Parcel input | Balanced, uneven, invalid-input and EOF transcripts |
| Input and source edits | Original input, changed input and changed Logo source |
| Errors | Positioned division by zero, oversized `READWORD` input and a NUL-containing input |
| Turtle callback host | Four prescribed Square edges, clear event and pen/visibility flags |
| Runtime lifecycle | Cancellation followed by a successful fresh run within the same generated runtime |
| Compiler refusal | Exact positioned dynamic-`RUN` rejection with the previous output preserved |

The execution used Node's `--liftoff-only --wasm-lazy-compilation` options
to fit the local host's memory budget. The receipt records those options,
input/source/generated-C/host-fixture/Wasm identities and every observation.

Three separate admission tests passed: a mismatching manifest, an unsupported
input mode and a modified adapter are rejected before unchecked code runs.
Each failed admission also removes an earlier success receipt.

[Complete CrispLLVM receipt](receipts/2026-12-13-toolchains/crispllvm.json)

## Native regression checks

| Check | Result |
| --- | ---: |
| Native CTest targets, without the optional SDL host | 85/85 |
| Rich C99 compiler cases | 74/74 |
| Compact C89 and MCS-51 compiler cases | 22/22 |
| JavaScript exports | 34/34 |
| ACK qualification regressions | 4/4 |
| CrispLLVM package-admission regressions | 3/3 |

The MCS-51 regression first reproduced strict-C errors for unused parameters
and local bindings. The fixed emitter preserves initializer effects and
compiles with `-std=c99 -pedantic-errors -Wall -Wextra -Werror`.

[Native suite summaries and log hashes](receipts/2026-12-13-toolchains/native-tests.json)

## Qualification boundaries

- ACK covers the compact C89 integer profile on EM22, EM44 and Linux/i386.
  The earlier CP/M and DOS receipts have not been refreshed here.
- CrispLLVM covers generated rich-C99 applications on `wasm32-wasi-console`
  in Node, with buffered input and the supplied C callback hosts. A rendered
  browser UI, live keyboard streaming and other board targets remain separate.
- The MCS-51 profile is available in native `logoc` and uses SDCC's documented
  calling convention. This replay does not repeat its earlier SDCC image,
  circuit-simulator or physical-board qualification, and does not add that
  target to the browser compiler API.
- The compiler profiles remain subsets of the full interpreter language.
  Unsupported dynamic execution still receives a source diagnostic.
