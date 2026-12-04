# Pico Logo fork: portable Logo implementation plan

## Purpose and current state — 2026-12-03

This existing `CrispStrobe/pico-logo` fork is the implementation home for the
portable Logo work discussed as **CrispLogo**. Keep the upstream Pico Logo
identity, MIT notices, language reference, RP2350 presets and history. No new
repository is needed. The coordinated scope and acceptance criteria are in
[the portable Logo plan](docs/CRISPLOGO-PLAN.md); the upstream feature history
remains in [the roadmap](docs/roadmap.md).

The initial intake found one branch, `main`, at upstream
`9fc26ed547e9d5153a3cc8b415e81e6460536287`, and no open or historical fork PRs.
The existing host interpreter builds as C11 and executes arithmetic,
recursive procedures, dynamic scope and list processing. That baseline is a
text interpreter, not a desktop graphics runtime or a Logo compiler.

## Delivery order

| ID | Scoped item | Status / next acceptance |
| --- | --- | --- |
| CL00 | Source, dependency and distribution admission | Initial Linux package implemented in PR #2. Fixed six-file inventory, MIT/BSD notices, original example and hashes; excluded inherited assets. Full SDK/other-target admission remains open. |
| CL01 | Native command-line execution | Initial Linux implementation in PR #2. File/eval/batch inputs, separate program input, nonzero failures and deterministic startup; 39 actual-process tests pass. See [host guide](docs/HOST-CLI.md). |
| CL02 | Portable host/session boundary | Initial Linux hosted session implementation in PR #4. Fresh serial runs, tagged callbacks, latched Stop, resource limits and cleanup; see [session contract](docs/HOST-SESSIONS.md) and [qualification](docs/qualification/2026-12-03-host-sessions.md). |
| CL03 | Browser/WASM interpreter | Candidate in draft PR #5: pinned WASM, owned-worker harness and admitted package; native/Node/package checks executed. Real-browser qualification remains open; see [guide](docs/BROWSER-HARNESS.md). |
| CL04 | Brickwright Code and turtle integration | Planned in Brickwright after the supplier is qualified. Authored source, import/export, examples, Controller output, turtle host and Stop behavior. |
| CL05 | Source stepper/debugger | Planned. Procedure/source locations, step/continue/breakpoints and variable inspection, with cancellation and Code-tab acceptance. |
| CL06 | Native graphics and application bundles | Planned. SDL-based turtle/input/audio adapter and relocatable packages; qualify each OS/architecture separately. |
| CL07 | GPIO, sensors and robots | Planned. Capability-based host operations, simulator tests, then separately measured firmware/device paths. |
| CL08 | Dialect compatibility and corpus curation | Planned. Original permissive tests first; pinned independent references, per-file rights and dialect checks; no inflated coverage denominator. |
| CL09 | Standalone executable bundling | Planned. Package source plus interpreter with reproducible identity; distinguish bundling from Logo compilation. |
| CL10 | Logo-to-JavaScript compiler experiment | Planned design gate. Explicit subset and semantics, diagnostics for unsupported constructs, differential execution. |
| CL11 | Logo-to-C compiler experiment | Planned design gate. C99 output, defined runtime/ABI and subset; no claim that ACK/BASIC backends already compile Logo. |
| CL12 | Compact bytecode and smaller/retro targets | Research only. Measured memory budgets and a separate compatibility profile before any target support claim. |
| CL13 | Academy lessons and examples | Planned in Brickwright. Original or reviewed permissive material, executable examples and a progression from turtle geometry to recursion and robotics. |

## Working sequence

1. Merge this scope and the corresponding Brickwright plan links before code.
2. Save each coherent implementation and evidence checkpoint to a remote
   feature branch; use ordinary guarded PR merges, preserving incoming work.
3. Implement CL01 and the minimum CL00 packaging boundary needed to make it
   useful; run the full native unit suite and focused process tests.
4. Update this plan with measured results and specific remaining work. Advance
   only the stages for which the next acceptance criterion can be demonstrated.

The original host silently succeeds after Logo errors and incomplete input,
and implicitly loads `/Logo/startup`. CL01's explicit modes make automation
failures observable while retaining the existing no-argument REPL behavior. Existing
[interpreter defects](docs/bugs.md) stay visible and are not represented as
solved by a new command-line wrapper.

## First implementation checkpoint — 2026-12-03

[PR #2](https://github.com/CrispStrobe/pico-logo/pull/2) contains the native
batch interface and minimal package. The first remote checkpoint is
`6e55fd87b403dde60ef3b6c4402ad16bbd4cfe7b`; follow-up commits add final
verification, documentation and CI. The original source passed all 88 native
CTest targets and four REPL golden cases before changes. The independent CLI
suite fails on that original executable and passes on the new host. Eleven
package tests pass, including actual extraction, relocation and execution,
and refusals for altered or unapproved files. The full combined suite passes
88/88 native targets, 39/39 CLI tests, 11/11 package tests and all four golden
cases. Exact source/package identities, normalized logs and the absence of a
hosted CI result are recorded in the
[qualification evidence](docs/qualification/2026-12-03-portable-host.md).

The host package contains a Linux x86-64 ELF executable and requires the
host's loader, libc and libm; these are not bundled. No static-runtime,
minimum-glibc, Windows/macOS, graphics, firmware-execution or browser claim
follows from these Linux results. The initial CL02 hosted session implementation is recorded below. Next: CL03
browser/WASM adapter qualification, followed by Brickwright consumer qualification.

## Cross-repository boundaries

- [Brickwright's Logo plan](https://github.com/CrispStrobe/brickwright/blob/main/docs/LOGO-LANGUAGE-PLAN.md)
  owns consumer/UI work and keeps the existing optional Berkeley Logo guest
  separate from this permissive runtime.
- CrispBASIC, Cowgol and ACK retain their existing plans and owners. Future
  build/package contracts may be reused after qualification; this work does not
  add a Logo front end to any of them by implication.
- The existing private Logo research corpus is an input inventory, not a
  distributable asset collection or an executed conformance result.

## Hosted sessions checkpoint — 2026-12-03

[PR #4](https://github.com/CrispStrobe/pico-logo/pull/4) adds the reusable
`logo_session` C11 target and routes the existing explicit CLI modes through
it. Each run initializes a fresh interpreter workspace; callbacks carry a
session-local run ID, and a latched Stop survives `catch "error`. The host
supplies input, time/randomness, optional storage and turtle operations
through the existing device interfaces. Output-byte, cooperative-poll and
elapsed-time limits are explicit. Active or nested execution is refused.

The 18 same-process tests exercise repeated runs without the old test
scaffold's automatic resets. They check state isolation, errors, empty
infinite loops, caught Stop, stale IDs, reentry refusal, clocks, input,
turtle callbacks, bounded output and file cleanup. The implementation also
fixes missing cancellation polls for empty loops (B111), missing storage
capability checks (B112), and negative `readchars` results (B113).

The [qualification receipt](docs/qualification/2026-12-03-host-sessions.md)
binds execution to remote source `85c19ea8342c0f9b31285ab151e50d611fc4b50a`
and records the full native/CLI/package checks, focused sanitizers and
meaningful negative controls. Initial work was interrupted by an execution
host outage; the code was recovered from GitHub checkpoints and execution
was replayed after recovery. Draft status during that interruption is not a
completed acceptance claim.

This is a synchronous, serial hosted contract. Device callbacks must return
for cooperative Stop to progress. A future owned worker must still prove
Stop/restart, disposal and stale-message refusal in a real browser. Core
caches remain process-lived; no complete heap reclamation, reentrancy,
rendered desktop graphics, new firmware target or compiler is claimed.
