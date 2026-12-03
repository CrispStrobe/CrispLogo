# Hosted execution sessions

`devices/host/host_session.h` provides reusable, synchronous execution of Logo
source through the existing device interfaces. Each run gets a fresh interpreter
workspace and an explicit result. The native CLI's file, `--eval`, and `--batch`
modes use this boundary; the no-argument REPL keeps its interactive behavior.

This is the initial native CL02 slice. Its executed checks and exact source
identity belong in the [qualification record](qualification/2026-12-03-host-sessions.md).
The focused same-process tests cover lifecycle, cancellation, limits, and device
routing. Browser/WASM workers, graphical interfaces, and firmware execution have
their own acceptance gates; this API does not qualify those targets.

## Build and embed

Configure the native build with `cmake --preset=host`. The CMake target
`logo_session` supplies the session/source runner and links the core, device
abstractions, and math library. A consumer target in that build can use:

```cmake
target_link_libraries(my_host PRIVATE logo_session)
```

The consumer supplies a `LogoConsole` and `LogoHardware`; hardware `sleep` and
`random` operations are required. The native adapter implementations
`host_console.c`, `host_hardware.c`, and optional `host_storage.c` are sources of
the CLI executable, not part of `logo_session`. Compile those adapters into a
consumer that wants them, or provide devices appropriate to the application.

This complete C function accepts borrowed devices and runs two programs in one
session. Output uses the supplied console's streams. The expected program output
is `42` followed by `false`: the second run does not inherit the first run's
variable.

```c
#include "devices/host/host_session.h"

int run_logo_examples(LogoConsole *console, LogoHardware *hardware,
                      LogoStorage *storage)
{
    LogoSessionOptions options = {
        .console = console,
        .hardware = hardware,
        .storage = storage,             /* NULL supplies no filesystem. */
        .max_polls = 1000000,
        .max_output_bytes = 65536,
    };
    LogoSession *session = logo_session_create(&options);
    if (!session)
        return 1;

    const char first[] = "make \"answer 42\nprint :answer\n";
    const char second[] = "print name? \"answer\n";
    LogoSessionResult result = logo_session_eval(
        session, first, sizeof first - 1, "first.logo");
    if (result.status == LOGO_SESSION_OK)
        result = logo_session_eval(
            session, second, sizeof second - 1, "second.logo");

    bool destroyed = logo_session_destroy(session);
    return result.status == LOGO_SESSION_OK && destroyed ? 0 : 1;
}
```

Do not initialize the core or install a separate `primitives_get_io()` owner
around these calls. The session initializes its own execution state; a core
already owned by another caller causes `LOGO_SESSION_BUSY`.

## Lifecycle and ownership

`logo_session_create` copies the options and prefix. Device objects, their
operations, and the callback `user` context remain borrowed and must outlive the
session. Destroy the session before destroying those devices.

For each accepted run, `begin(user, run_id)` binds and resets host-owned state.
This is where an adapter selects the current device context and resets input
queues, turtle state, or its own random generator when the application requires
that behavior. The elapsed-time baseline is sampled **after** `begin`, so a
virtual clock reset there is valid. The core separately resets variables,
procedures, properties, seeded Logo randomness, caught errors, and debug state.
Resetting the core does not reset external devices automatically.

On completion, the session retires its console delivery, clears event producers,
stops supported motion/audio/speech operations, and closes Logo-opened streams.
It then calls `end(user, result)` before releasing the active-run guard. The
result pointer is borrowed for that callback only; copy it to retain it. `end`
is the host's place to retire its own pending work and queued deliveries.

The core still has process-global state and process-lifetime arenas/caches.
Destroying a session frees its wrapper, not every allocation the interpreter
has ever made. Fresh per-run language state is not a claim of full heap teardown.
Multiple session objects may exist, but only one run can own the core at a time.
Concurrent and reentrant execution are unsupported. Starting another run from a
callback returns `BUSY`; destroying the active session returns `false`, including
during `begin`, output, and `end` callbacks.

## Source, input, and output

`logo_session_eval` uses an explicit byte length. Source need not end in NUL;
embedded NUL bytes within that length are rejected. Keep the source alive until
the call returns. The name is diagnostic context, not a file to open. Use the
actual byte length rather than including a C string's terminating NUL.

`logo_session_file` reads a caller-owned `FILE *` and leaves it open. The caller
checks opening/closing errors and closes it after execution. Both entry points
keep source separate from program input: `READWORD`, `READLIST`, and related
operations read the supplied console/input device. No ambient startup file is
loaded. The [CLI guide](HOST-CLI.md) documents the shared source-buffer limits.

`output` and `error` callbacks receive borrowed, length-counted text that is not
necessarily NUL-terminated. Consume or copy exactly `length` bytes; return `true`
only when the sink accepts them. A `false` return stops the run with `IO_ERROR`.
The accepted-byte count excludes a rejected callback; a sink that writes a
partial prefix before failing must account for that partial delivery itself.

Without an output callback, delivery uses the supplied console output stream.
Without an error callback, diagnostics use its error stream when present,
otherwise its output stream. A run's `output_bytes` includes accepted program
output and diagnostics. Inspect the result status even when a diagnostic sink
is absent, has failed, or has exhausted its budget.

## Stop and run identity

Calls are synchronous and belong to the owning thread. While running, the host
can expose a Stop flag through `should_stop(user, run_id)`, or a callback can call
`logo_session_request_stop(session, run_id)`. A cross-thread producer should
update a host-managed flag with appropriate synchronization; it must not call
the session API concurrently.

Stop stays latched even if Logo catches the interpreter's stopped error with
`CATCH "error`. Empty `FOREVER` bodies and long evaluator operation sequences
reach cooperative interrupt checks. A retired or stale run ID cannot stop a
later run. `run_id` is unique within one session, so an asynchronous consumer
must also identify the session and refuse messages from retired runs. Stop
requests made from `end` are already too late: that run has been retired.

This contract does not make a blocking external callback interruptible. The
host must arrange interruptible/nonblocking input or another execution boundary
if Stop must work while waiting inside such a callback. Browser worker ownership
and Stop/restart delivery are still CL03 work.

## Limits and result statuses

| Option | Meaning |
| --- | --- |
| `max_polls` | Maximum cooperative checks, not Logo instructions. Poll counts are not a stable instruction-count ABI. |
| `max_output_bytes` | Maximum accepted console output plus diagnostic bytes for the run. A final chunk may be shortened to fit. |
| `max_elapsed_ms` | Elapsed monotonic milliseconds after `begin`; requires `hardware->ops->ticks_ms`. |

Zero disables a limit. Limits reset for every run. They do not cap total heap
use, file output, or time spent inside arbitrary blocking device/source callbacks.
The clock interface uses unsigned 32-bit millisecond ticks and handles ordinary
wraparound; it is not an unlimited-duration wall-clock timer.

| Status | Meaning |
| --- | --- |
| `OK` | Source completed successfully. |
| `ERROR` | Source reading, parsing, or execution failed. |
| `CANCELLED` | A host/device Stop request ended execution. |
| `LIMIT` | A configured cooperative, output, or elapsed-time budget was reached. |
| `IO_ERROR` | A monitored host stream or sink operation failed. |
| `BUSY` | The global core or requested session already has an execution owner. |
| `INVALID` | Arguments or run identity capacity do not permit starting execution. |

Results for runs that never started have `run_id == 0`. Resource limits and Stop
can end delivery before an explanatory diagnostic is emitted; the status is the
authoritative outcome.

## Filesystem and qualification boundary

Storage is opt-in. With `storage == NULL`, the session installs no filesystem
provider; `OPEN`/`LOAD` cannot gain host file access and `FILE?` reports absence.
An explicitly supplied source `FILE *` remains readable through the source API.
Supplying storage or hardware operations grants their capabilities. This is a
host integration boundary, not a security sandbox for hostile programs.

The implementation preserves C11 and the existing 32-bit float language
semantics. The native result establishes the session contract; it does not
establish browser execution, rendered graphics, firmware memory fit, physical
devices, or another OS/architecture. See the [portable plan](CRISPLOGO-PLAN.md)
and [qualification evidence](qualification/2026-12-03-host-sessions.md) for the
measured scope and remaining gates.
