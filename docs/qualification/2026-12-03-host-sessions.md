# CL02 hosted sessions: execution and package receipt

## Qualified source and scope

The initial **Linux x86-64 serial session implementation** is qualified at
[`85c19ea8342c0f9b31285ab151e50d611fc4b50a`](https://github.com/CrispStrobe/pico-logo/commit/85c19ea8342c0f9b31285ab151e50d611fc4b50a),
source tree `e6bd5fdb71d090b4009d1fcabcaf14e1471d6350`.
[PR #4](https://github.com/CrispStrobe/pico-logo/pull/4) contains the supplier
implementation, including the empty-loop prerequisite preserved in
[PR #3](https://github.com/CrispStrobe/pico-logo/pull/3).
The [API guide](../HOST-SESSIONS.md) specifies the supported contract.

The new C11 `logo_session` target initializes a fresh interpreter workspace
per run, routes tagged output/error callbacks through the device abstraction,
keeps Stop latched through `catch "error`, applies optional console-byte,
cooperative-poll and elapsed-time limits, and retires streams and supported
device producers. The CLI's existing explicit modes now use this lifecycle.
Only one session may own the global core; nested runs and destruction of an
active session are refused. Input, time/randomness, optional storage and
turtle operations remain host-provided capabilities.

### Source identity after interrupted execution

The first execution environment became unavailable during implementation.
Branches and exact files were preserved through GitHub APIs. After execution
access returned, the checkout was restored and the negative controls replayed.
The initial interrupted native suite is **not** counted as a pass.

The final local implementation commit
`684d1423b7759061dfbf07a8bf54f97d86219d76` and remote `85c19ea8` have the
**identical full Git tree** named above. Local Git push lacked credentials;
the connected GitHub API saved the same files, and its resulting tree was
compared to the local tree before advancing the remote ref. Fourteen relevant
source/build/test blob identities were also checked against the final working
files. The final documentation/evidence changes do not change that implementation.
The [machine-readable receipt](2026-12-03-host-sessions.json) records these
identities and hashes of every preserved evidence file.

## Execution results

Environment: Linux x86-64, GCC 14.2.0, glibc 2.41, CMake 4.5.1 and Ninja 1.13.2.
Native tests use the existing Debug test preset and 512-entry operation stack;
the host executable uses the existing Release host preset. The restored
checkout was configured and rebuilt after the final implementation changes.

| Check | Observed result | Evidence |
| --- | --- | --- |
| Complete native CTest suite | **89/89 targets passed**, 173.52 s with four-way CTest parallelism | [CTest log](2026-12-03-host-sessions/ctest.txt) |
| Real same-process session tests | **18/18 cases passed**, included in CTest | [Session log](2026-12-03-host-sessions/session-focused.txt) |
| Actual-process CLI tests | **39/39 passed** | [CLI log](2026-12-03-host-sessions/host-cli.txt) |
| Minimal-package tests | **11/11 passed** | [Package test log](2026-12-03-host-sessions/host-package.txt) |
| Existing REPL golden cases | **4/4 passed** | [Golden log](2026-12-03-host-sessions/repl-golden.txt) |
| Reference links | All resolve across **455 headings** | [Anchor log](2026-12-03-host-sessions/reference-anchors.txt) |
| Focused ASan + UBSan | **4/4 targets, 158 cases passed** | [Sanitizer cases](2026-12-03-host-sessions/sanitizers/cases.txt), [CTest](2026-12-03-host-sessions/sanitizers/ctest.txt) |
| API guide's C example | C11 syntax check with `-Wall -Wextra -Werror` passed | [Checked example](2026-12-03-host-sessions/session-guide-example.c) |

The same-process suite deliberately avoids `test_scaffold`'s automatic core
reset. It executes successive runs and sessions while checking variables,
procedures, properties, caught errors, seeded random mode and trace-state
isolation; source errors and recovery; empty infinite loops and caught Stop;
stale run IDs; callback reentry; output limits/failures; clock ownership and
wraparound; input/turtle callbacks; file closure on error, limit and Stop;
no-storage `open`/`load`/`file?`; explicit lengths/NUL refusal; caller-owned
source streams; and refusal of interactive debugging in an execution session.
These are real interpreter calls with small supplied devices, not browser or
rendered-graphics tests.

### Negative controls and defects repaired

- **B111 — Empty loop bodies missed cancellation.** The exact test-only
  commit `96628b7b8852ddb336e8722c60beaa7db4a5df24` fails two of 31 debug-control
  cases against the original evaluator: empty `FOREVER` and a long empty
  `REPEAT`. The patched evaluator passes all 31. The FOREVER regression uses
  bounded real evaluator operations, so its original-code failure cannot hang
  the test process. [Negative log](2026-12-03-host-sessions/cancellation/negative.txt),
  [positive log](2026-12-03-host-sessions/cancellation/positive.txt),
  [source/binary identities](2026-12-03-host-sessions/cancellation/replay.json).
- **B112 — Missing storage caused a null dereference.** `logo_io_file_exists`
  now checks the storage object, operations and existence capability. The
  native I/O test covers missing capability levels; the session suite executes
  no-storage `file?` and `load` as well as `open`.
- **B113 — Negative `readchars` results underflowed a heap buffer.** With the
  new regression and the original primitive, ASan reports a one-byte write
  immediately before a six-byte allocation at `buffer[read_count]`. The
  corrected primitive handles nonpositive reads after the explicit interrupted
  case, and the same regression passes under ASan/UBSan.
  [Original-code ASan failure](2026-12-03-host-sessions/sanitizers/negative-readchars.txt),
  [exact regression patch](2026-12-03-host-sessions/sanitizers/negative-regression.patch).
- **Two session-review regressions failed before their fixes.** A run sampled
  another session's clock before `begin` bound its device, causing a false
  elapsed limit; sampling now follows `begin`. A sink that rejected output
  before accepting it was counted as having accepted five bytes; rejected
  callbacks now contribute zero. Both new assertions failed first and pass in
  the final 18-case suite.
  [Pre-fix log](2026-12-03-host-sessions/session-review-regressions.txt).

ASan/UBSan flags are `-fsanitize=address,undefined -fno-omit-frame-pointer`, with
halt-on-error enabled. LeakSanitizer was tried first but refused execution
under this environment's ptrace instrumentation. The failed attempt is
[preserved](2026-12-03-host-sessions/sanitizers/ctest-leak-check-unavailable.txt);
the successful runs use `detect_leaks=0`. **No leak-freedom result is claimed.**
Core arenas and reusable editor/HTTP buffers also retain process lifetime by
design. [Sanitizer source/binary manifest](2026-12-03-host-sessions/sanitizers/summary.json).

## Rebuilt minimal package

The unchanged packaging allowlist still contains exactly the executable,
Pico Logo MIT notice, littlefs BSD-3-Clause notice, original example, package
README and manifest. A clean detached checkout of remote `85c19ea8` packaged
the tested binary; the manifest records that source revision and a clean
worktree. The generic packager does not itself attest how a supplied binary
was compiled; the source-tree, build and execution evidence above provides
this session's source binding.

| Artifact | Bytes | SHA-256 |
| --- | ---: | --- |
| Linux x86-64 executable | 662,392 | `bc885d41b77144390e0521474d930ceace06e709c02bed4d863a779b29cef75b` |
| Six-file tar.gz | 267,745 | `f74a86a4774932e8ddab811b9ed03e28d96c60b7a5db5ae92ceb2f49c6d5f0e1` |

The actual archive was verified, extracted and executed from a relocated path
containing spaces and `ü`: `print sum 20 22` returned `42` with exit zero and
empty stderr. [Manifest](2026-12-03-host-sessions/package/manifest.json),
[archive/relocation receipt](2026-12-03-host-sessions/package/receipt.json).
The ELF still requires `/lib64/ld-linux-x86-64.so.2`, `libm.so.6` and
`libc.so.6`; those system libraries are not bundled. No static-runtime or
broader transitive-library admission follows from this package.

## Hosted CI and remaining gates

GitHub reported the CI workflow as active but **zero Actions runs** when this
receipt was prepared. All results above are local execution evidence. No
hosted, firmware or additional OS/architecture pass is claimed. The existing
CI test preset now includes the new session target; the existing CLI/package
steps exercise the session-backed executable.

CL03 must still build an admitted WASM payload and prove owned-worker browser
execution, bounded delivery, asynchronous input ownership, Stop/restart,
disposal and rejection of retired messages. Cooperative C checks cannot
interrupt an arbitrary blocking device callback. CL04 must then qualify the
Brickwright Code/turtle consumer with a reviewed immutable supplier package.
Graphical rendering, SDL, physical hardware, new target memory fit, reentrant
interpreters and compiler tracks retain their independent gates.

`graphify update .` was attempted as requested by `AGENTS.md`, but the command
is unavailable in the restored environment. No generated graph was present
or committed; build and execution checks were completed independently.
