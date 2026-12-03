//
//  Pico Logo
//  Copyright 2026 CrispStrobe contributors. See LICENSE for details.
//
//  Serial, synchronous hosted execution. The interpreter still has one global
//  workspace. Every run starts fresh; this API is not concurrent or reentrant.
//

#pragma once

#include <stdio.h>
#include "devices/io.h"

#ifdef __cplusplus
extern "C" {
#endif

typedef struct LogoSession LogoSession;

typedef enum LogoSessionStatus
{
    LOGO_SESSION_OK,
    LOGO_SESSION_ERROR,
    LOGO_SESSION_CANCELLED,
    LOGO_SESSION_LIMIT,
    LOGO_SESSION_IO_ERROR,
    LOGO_SESSION_BUSY,
    LOGO_SESSION_INVALID
} LogoSessionStatus;

typedef struct LogoSessionResult
{
    LogoSessionStatus status;
    uint64_t run_id;          // Zero when execution was not started.
    uint64_t polls;           // Cooperative checks, NOT Logo instructions.
    size_t output_bytes;      // Console bytes accepted by the sinks.
} LogoSessionResult;

// Text is borrowed for this callback only, and is length-counted (not always
// NUL-terminated). Return false on a sink failure. run_id identifies this run
// within this session; an asynchronous consumer must also identify the session.
typedef bool (*LogoSessionWrite)(void *user, uint64_t run_id,
                                 const char *text, size_t length);

typedef struct LogoSessionOptions
{
    // Borrowed devices must outlive the session. Input and optional turtle,
    // text, screen and hardware operations use the existing device interfaces.
    // console and hardware (including sleep/random) are required. No storage
    // is supplied implicitly: NULL storage means no host filesystem access.
    LogoConsole *console;
    LogoStorage *storage;
    LogoHardware *hardware;
    const char *prefix;       // Copied on create; NULL means an empty prefix.

    void *user;
    LogoSessionWrite output;  // NULL delegates to console->output.
    LogoSessionWrite error;   // NULL delegates to console->error_output/output.
    bool (*should_stop)(void *user, uint64_t run_id);
    void (*begin)(void *user, uint64_t run_id); // Reset host-owned device state.
    // Retire host work; result is borrowed for this callback only.
    void (*end)(void *user, const LogoSessionResult *result);

    // Zero disables each limit. These bound console delivery/cooperative work,
    // not total heap use or time inside a blocking external device callback.
    size_t max_output_bytes;
    uint64_t max_polls;
    uint32_t max_elapsed_ms;  // Requires hardware->ops->ticks_ms.
} LogoSessionOptions;

LogoSession *logo_session_create(const LogoSessionOptions *options);

// All calls, including stop, belong to the owning thread. A callback may
// request Stop, but may not run/reset/destroy a running session. Cross-thread
// hosts should expose their own atomic flag through should_stop. A stale ID
// or an already retired run is refused. Stop stays latched, even through CATCH.
bool logo_session_request_stop(LogoSession *session, uint64_t run_id);

LogoSessionResult logo_session_eval(LogoSession *session, const char *source,
                                    size_t length, const char *name);
// FILE remains owned by the caller and is not closed. Source is separate from
// the program's input stream. A blocking FILE/device callback must itself be
// interruptible if the host requires Stop while waiting for input.
LogoSessionResult logo_session_file(LogoSession *session, FILE *source,
                                    const char *name);

// Returns false while running (including begin/end/output callbacks).
bool logo_session_destroy(LogoSession *session);

#ifdef __cplusplus
}
#endif
