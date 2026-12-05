//
//  Pico Logo
//  Copyright 2026 CrispStrobe contributors. See LICENSE for details.
//

#include "host_session.h"
#include "host_batch.h"
#include "core/demons.h"
#include "core/error.h"
#include "core/eval_internal.h"
#include "core/httpd.h"
#include "core/memory.h"
#include "core/primitives.h"
#include "core/procedures.h"
#include "core/properties.h"
#include "core/variables.h"

#include <stdlib.h>
#include <string.h>

struct LogoSession
{
    LogoSessionOptions options;
    char prefix[LOGO_PREFIX_MAX];
    LogoConsole console;
    LogoHardware hardware;
    LogoHardwareOps hardware_ops;
    LogoIO io;
    LogoSessionResult result;
    uint64_t next_run_id;
    uint32_t started_ms;
    bool running;
    bool retired;
};

// Existing hardware/turtle callbacks have no context argument, and the core
// has a global workspace. One owner is therefore a contract, not just a lock.
static LogoSession *active_session;

static void stop_with(LogoSession *session, LogoSessionStatus status)
{
    if (session->result.status == LOGO_SESSION_OK)
        session->result.status = status;
}

bool logo_session_request_stop(LogoSession *session, uint64_t run_id)
{
    if (!session || active_session != session || !session->running ||
        session->retired || session->result.run_id != run_id)
        return false;
    stop_with(session, LOGO_SESSION_CANCELLED);
    return true;
}

static bool session_poll(void)
{
    LogoSession *session = active_session;
    if (!session || session->retired || session->result.status != LOGO_SESSION_OK)
        return true;

    if (session->result.polls < UINT64_MAX)
        session->result.polls++;
    if (session->options.max_polls &&
        session->result.polls >= session->options.max_polls)
        stop_with(session, LOGO_SESSION_LIMIT);

    if (session->result.status == LOGO_SESSION_OK && session->options.should_stop &&
        session->options.should_stop(session->options.user, session->result.run_id))
        stop_with(session, LOGO_SESSION_CANCELLED);

    const LogoHardwareOps *ops = session->options.hardware->ops;
    if (session->result.status == LOGO_SESSION_OK && ops->check_user_interrupt &&
        ops->check_user_interrupt())
    {
        if (ops->clear_user_interrupt)
            ops->clear_user_interrupt();
        stop_with(session, LOGO_SESSION_CANCELLED);
    }
    if (session->result.status == LOGO_SESSION_OK && session->options.max_elapsed_ms &&
        (uint32_t)(ops->ticks_ms() - session->started_ms) >= session->options.max_elapsed_ms)
        stop_with(session, LOGO_SESSION_LIMIT);
    return session->result.status != LOGO_SESSION_OK;
}

static void keep_interrupt_latched(void)
{
    // CATCH "error and the device wrapper must not consume a host Stop.
}

static int input_result(LogoSession *session, int result)
{
    if (result == LOGO_STREAM_INTERRUPTED)
        stop_with(session, LOGO_SESSION_CANCELLED);
    return session_poll() ? LOGO_STREAM_INTERRUPTED : result;
}

static int session_read_char(LogoStream *stream)
{
    LogoSession *session = stream->context;
    if (session_poll()) return LOGO_STREAM_INTERRUPTED;
    return input_result(session, logo_stream_read_char(&session->options.console->input));
}

static int session_read_chars(LogoStream *stream, char *buffer, int count)
{
    LogoSession *session = stream->context;
    if (session_poll()) return LOGO_STREAM_INTERRUPTED;
    int result = input_result(session,
        logo_stream_read_chars(&session->options.console->input, buffer, count));
    // The primitive expects zero at EOF, unlike read_char/read_line.
    if (result == LOGO_STREAM_EOF) return 0;
    if (result < LOGO_STREAM_INTERRUPTED || result > count)
    {
        stop_with(session, LOGO_SESSION_IO_ERROR);
        return LOGO_STREAM_INTERRUPTED;
    }
    return result;
}

static int session_read_line(LogoStream *stream, char *buffer, size_t size)
{
    LogoSession *session = stream->context;
    if (session_poll()) return LOGO_STREAM_INTERRUPTED;
    int result = input_result(session,
        logo_stream_read_line(&session->options.console->input, buffer, size));
    if (result >= 0)
    {
        if ((size_t)result >= size)
        {
            stop_with(session, LOGO_SESSION_IO_ERROR);
            return LOGO_STREAM_INTERRUPTED;
        }
        buffer[result] = '\0';
        stream->line_continues = session->options.console->input.line_continues;
    }
    return result;
}

static bool session_can_read(LogoStream *stream)
{
    LogoSession *session = stream->context;
    if (session_poll()) return false;
    bool ready = logo_stream_can_read(&session->options.console->input);
    return !session_poll() && ready;
}

static LogoStream *output_sink(LogoSession *session, bool error)
{
    LogoConsole *console = session->options.console;
    return error && console->error_output.ops ? &console->error_output : &console->output;
}

static void session_write(LogoStream *stream, const char *text)
{
    LogoSession *session = stream->context;
    if (session_poll()) return;
    bool error = stream == &session->console.error_output;
    LogoSessionWrite write = error ? session->options.error : session->options.output;
    size_t length = strlen(text);
    size_t available = length;
    if (session->options.max_output_bytes &&
        available > session->options.max_output_bytes - session->result.output_bytes)
        available = session->options.max_output_bytes - session->result.output_bytes;

    if (available && write)
    {
        if (write(session->options.user, session->result.run_id, text, available))
            session->result.output_bytes += available;
        else
            stop_with(session, LOGO_SESSION_IO_ERROR);
    }
    else if (available)
    {
        // A bounded prefix need not end in NUL. Keep the existing device's
        // string-write contract, using a small stack buffer only when needed.
        LogoStream *sink = output_sink(session, error);
        size_t offset = 0;
        while (offset < available && session->result.status == LOGO_SESSION_OK)
        {
            char chunk[256];
            size_t n = available - offset;
            if (n >= sizeof chunk) n = sizeof chunk - 1;
            memcpy(chunk, text + offset, n);
            chunk[n] = '\0';
            logo_stream_write(sink, chunk);
            session->result.output_bytes += n;
            offset += n;
            if (logo_stream_has_write_error(sink))
                stop_with(session, LOGO_SESSION_IO_ERROR);
        }
    }
    if (available < length)
        stop_with(session, LOGO_SESSION_LIMIT);
}

static void session_flush(LogoStream *stream)
{
    LogoSession *session = stream->context;
    if (session->retired || session->result.status != LOGO_SESSION_OK) return;
    bool error = stream == &session->console.error_output;
    if (error ? session->options.error != NULL : session->options.output != NULL) return;
    LogoStream *sink = output_sink(session, error);
    logo_stream_flush(sink);
    if (logo_stream_has_write_error(sink))
        stop_with(session, LOGO_SESSION_IO_ERROR);
}

static const LogoStreamOps input_ops = {
    .read_char = session_read_char,
    .read_chars = session_read_chars,
    .read_line = session_read_line,
    .can_read = session_can_read,
};

static const LogoStreamOps output_ops = {
    .write = session_write,
    .flush = session_flush,
};

LogoSession *logo_session_create(const LogoSessionOptions *options)
{
    if (!options || !options->console || !options->hardware ||
        !options->hardware->ops || !options->hardware->ops->sleep ||
        !options->hardware->ops->random ||
        (options->max_elapsed_ms && !options->hardware->ops->ticks_ms) ||
        (options->prefix && strlen(options->prefix) >= LOGO_PREFIX_MAX))
        return NULL;
    LogoSession *session = calloc(1, sizeof *session);
    if (!session) return NULL;
    session->options = *options;
    if (options->prefix) strcpy(session->prefix, options->prefix);
    session->options.prefix = session->prefix;
    return session;
}

static bool start_run(LogoSession *session)
{
    session->result = (LogoSessionResult){.run_id = ++session->next_run_id};
    session->running = true;
    session->retired = false;
    active_session = session;

    session->console = *session->options.console;
    session->console.interactive = false;
    session->console.input_syntax_depth = 0;
    // Source editing and the recovering debugger belong to the REPL, not a
    // fail-fast execution session.
    session->console.editor = NULL;
    logo_stream_init(&session->console.input, LOGO_STREAM_CONSOLE_INPUT,
                     &input_ops, session, "keyboard");
    logo_stream_init(&session->console.output, LOGO_STREAM_CONSOLE_OUTPUT,
                     &output_ops, session, "screen");
    logo_stream_init(&session->console.error_output, LOGO_STREAM_CONSOLE_OUTPUT,
                     &output_ops, session, "diagnostics");
    session->hardware_ops = *session->options.hardware->ops;
    session->hardware_ops.check_user_interrupt = session_poll;
    session->hardware_ops.clear_user_interrupt = keep_interrupt_latched;
    // A session never enters a blocking interactive pause/freeze REPL.
    session->hardware_ops.check_pause_request = NULL;
    session->hardware_ops.check_freeze_request = NULL;
    logo_hardware_init(&session->hardware, &session->hardware_ops);
    logo_io_init(&session->io, &session->console, session->options.storage, &session->hardware);
    strcpy(session->io.prefix, session->prefix);
    logo_stream_clear_write_error(&session->options.console->output);
    if (session->options.console->error_output.ops)
        logo_stream_clear_write_error(&session->options.console->error_output);

    if (session->options.begin)
        session->options.begin(session->options.user, session->result.run_id);
    // begin binds or resets context-free device callbacks before the first
    // clock read. Measure execution after that host initialization.
    session->started_ms = session->hardware_ops.ticks_ms ? session->hardware_ops.ticks_ms() : 0;

    // Never initialize against a previous run's borrowed device pointers.
    logo_mem_init();
    properties_init();
    error_clear_caught();
    pause_reset_state();
    op_stack_init(&global_op_stack);
    primitives_init();
    procedures_init();
    variables_init();
    primitives_debug_set_interactive(false);
    primitives_set_io(&session->io);
    return !session_poll();
}

static LogoSessionResult finish_run(LogoSession *session, int source_status)
{
    if (source_status != EXIT_SUCCESS)
        stop_with(session, LOGO_SESSION_ERROR);
    session->retired = true;
    // Retire producers and close streams before releasing their borrowed host.
    demons_reset(); // Also stops autonomous turtle motion and animation.
    if (session->hardware_ops.sound_stop)
        session->hardware_ops.sound_stop(UINT32_MAX);
    if (session->hardware_ops.speech_stop)
        session->hardware_ops.speech_stop();
    httpd_reset();
    logo_io_cleanup(&session->io);
    primitives_set_io(NULL);
    primitives_debug_set_interactive(true);
    error_clear_caught();
    pause_reset_state();
    op_stack_init(&global_op_stack);

    if (session->options.end)
        session->options.end(session->options.user, &session->result);
    session->running = false;
    active_session = NULL;
    return session->result;
}

static LogoSessionStatus validate_run(LogoSession *session, const void *source)
{
    if (!session || !source || session->next_run_id == UINT64_MAX)
        return LOGO_SESSION_INVALID;
    if (active_session || session->running || primitives_get_io())
        return LOGO_SESSION_BUSY;
    return LOGO_SESSION_OK;
}

LogoSessionResult logo_session_eval(LogoSession *session, const char *source,
                                    size_t length, const char *name)
{
    LogoSessionStatus status = validate_run(session, source);
    if (status != LOGO_SESSION_OK) return (LogoSessionResult){.status = status};
    int source_status = EXIT_SUCCESS;
    if (start_run(session))
        source_status = logo_host_batch_eval_n(&session->io, source, length,
                                               name ? name : "<eval>");
    return finish_run(session, source_status);
}

LogoSessionResult logo_session_file(LogoSession *session, FILE *source, const char *name)
{
    LogoSessionStatus status = validate_run(session, source);
    if (status != LOGO_SESSION_OK) return (LogoSessionResult){.status = status};
    int source_status = EXIT_SUCCESS;
    if (start_run(session))
        source_status = logo_host_batch_file(&session->io, source, name ? name : "<source>");
    return finish_run(session, source_status);
}

bool logo_session_destroy(LogoSession *session)
{
    if (!session) return true;
    if (session->running) return false;
    free(session);
    return true;
}
