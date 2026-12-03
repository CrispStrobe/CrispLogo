# Standalone browser harness (CL03)

## Candidate contract

CL03 builds the existing C interpreter and serial session API with the pinned
Emscripten 4.0.23 toolchain. The standalone harness is the supplier acceptance
surface before CL04 imports a reviewed package into Brickwright. Qualification
results and exact package identities are separate; this design checkpoint does
not claim completed browser acceptance.

The parent owns a dedicated worker and terminates it on Stop, disposal, startup
failure or a parent deadline. A synchronous C evaluation does not need to
process a Stop message. The next run creates a replacement worker immediately.
Ordinary completed runs may reuse their worker, with fresh language state and
the native session's increasing run IDs.

Every execution message carries the worker generation, request ID, native run
ID and sequence. A begin message binds the next native run ID. The parent
checks the actual worker owner as well as the identifiers; retired workers,
retired requests and wrong native run IDs cannot affect a later run. A stopped
run may have no native ID if it was retired before native initialization.

Source and input have separate byte limits. The C session bounds console
bytes, cooperative polls and elapsed time. The turtle adapter independently
bounds emitted events. The worker batches events and caps both message count
and serialized message bytes, reserving room for begin/result controls. The
parent admits one active request and checks the same message/event budgets.
These are delivery bounds, not a claim that arbitrary browser memory use is
fully bounded. The WASM build has its own finite linear-memory ceiling.

The initial turtle profile uses one turtle, a centered origin, x to the right,
y upward, and heading zero to the north. It supports explicit basic movement,
heading and pen operations in window mode. Unsupported device operations must
report their lack of support. No filesystem, network, live input suspension,
audio, multiple turtles or firmware capability is implied.

## Required acceptance

- Real browser worker/WASM execution, arithmetic and recursive Logo programs.
- Parse/runtime failures and successful recovery on the next run.
- An original square drawing with independently checked edges and rendered
  pixels; pen-up gaps and reset behavior.
- Infinite empty-loop Stop, Stop while loading, immediate restart, disposal
  and navigation retirement.
- Retired-worker and wrong-run message refusal, including captured callbacks
  which fire after listeners are removed.
- Independent console, turtle-event, message-count and message-byte limits.
- Local/offline package loading, missing-package diagnostics, deterministic
  package inventory and rejection of altered or unapproved files.
- Existing full native, CLI, package and golden tests.

The package excludes inherited games, historical assets and generated help
content. Runtime notices and build-tool provenance are reviewed independently.
The archive hash must be authenticated from a separately trusted receipt;
self-contained manifests only detect changes relative to their own contents.

## Intake and interruption — 2026-12-03

Supplier main is 7d003e4c94a6b28f3afb0c526c623d51e3ba6b91, with CL02 in
merged PR #4 and prerequisite #3 preserved. All six pre-existing remote branches
were reviewed; there is no competing WASM/browser PR. Brickwright documentation
PR #2198 remains at fad548f0587472094aa0cf99f26dc7d124e70773: Controls passed,
and the required automatic Build scope gate is queued. Preserve that gate.
CL03 preparation is isolated on a supplier branch while it runs; no CL04
runtime import is part of this candidate.

The execution host ran out of workspace storage, then disconnected after a
fresh checkout was created in temporary storage. The prepared sources are
being saved directly to GitHub. No CL03 C compilation, Node test pass or
browser qualification may be inferred from those saved checkpoints.
