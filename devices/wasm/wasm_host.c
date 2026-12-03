// Pico Logo — Copyright 2026 CrispStrobe contributors. See LICENSE.
// A synchronous, serial WASM host. The owning browser must terminate its
// worker to deliver Stop while native evaluation occupies the event loop.

#include "devices/host/host_session.h"
#include "devices/palette.h"
#include "core/primitives.h"
#include <emscripten.h>
#include <math.h>
#include <string.h>

static LogoSession *session;
static LogoConsole console;
static LogoHardware hardware;
static const char *input;
static size_t input_length, input_offset;
static uint64_t active_id;
static uint32_t turtle_count, turtle_max;
static bool turtle_limit, sink_failed, input_limit;
static float x, y, heading;
static uint8_t pen_colour, bg_colour, pen_size;
static LogoPen pen;
static bool visible;
static uint32_t palette[256];

EM_JS(void, js_begin, (uint32_t lo, uint32_t hi), {
    Module['logoBegin']((hi >>> 0) + ':' + (lo >>> 0));
});

EM_JS(int, js_write,
      (uint32_t lo, uint32_t hi, int error, const char *text, size_t length), {
    return Module['logoWrite']((hi >>> 0) + ':' + (lo >>> 0),
        error ? 'stderr' : 'stdout', HEAPU8.subarray(text, text + length)) !== false;
});

EM_JS(int, js_turtle,
      (uint32_t lo, uint32_t hi, int kind, float a, float b, float c, float d,
       uint32_t colour, int width, int pen_state, int shown), {
    let event;
    if (kind === 0) event = {type: 'clear', colour: colour >>> 0};
    else if (kind === 1) event = {type: 'line', x1: a, y1: b, x2: c, y2: d,
        colour: colour >>> 0, width, pen: pen_state};
    else if (kind === 2) event = {type: 'turtle', x: a, y: b, heading: c,
        visible: !!shown};
    else event = {type: 'background', colour: colour >>> 0};
    return Module['logoTurtle']((hi >>> 0) + ':' + (lo >>> 0), event) !== false;
});

EM_JS(void, js_end,
      (uint32_t lo, uint32_t hi, int status, uint32_t polls_lo,
       uint32_t polls_hi, size_t bytes, uint32_t events, int limited, int input_overflow), {
    Module['logoEnd']({nativeRunId: (hi >>> 0) + ':' + (lo >>> 0), status,
        polls: (polls_hi >>> 0) + ':' + (polls_lo >>> 0), outputBytes: bytes >>> 0,
        turtleEvents: events >>> 0, turtleLimit: !!limited, inputLimit: !!input_overflow});
});

static bool emit(int kind, float a, float b, float c, float d, uint32_t colour)
{
    if (turtle_limit || sink_failed) return false;
    if (turtle_count >= turtle_max)
    {
        turtle_limit = true;
        logo_session_request_stop(session, active_id);
        return false;
    }
    if (!js_turtle((uint32_t)active_id, (uint32_t)(active_id >> 32), kind,
                   a, b, c, d, colour, pen_size, pen, visible))
    {
        sink_failed = true;
        logo_session_request_stop(session, active_id);
        return false;
    }
    turtle_count++;
    return true;
}

static void draw(void) { emit(2, x, y, heading, 0, 0); }
static void clear(void) { emit(0, 0, 0, 0, 0, palette[bg_colour]); }

static bool set_position(float next_x, float next_y)
{
    if (!isfinite(next_x) || !isfinite(next_y) ||
        fabsf(next_x) > 1e9f || fabsf(next_y) > 1e9f) return false;
    if (pen == LOGO_PEN_DOWN &&
        !emit(1, x, y, next_x, next_y, palette[pen_colour])) return false;
    x = next_x;
    y = next_y;
    draw();
    return !turtle_limit && !sink_failed;
}

static bool move(float distance)
{
    const float radians = heading * (3.14159265358979323846f / 180.0f);
    return set_position(x + sinf(radians) * distance,
                        y + cosf(radians) * distance);
}

static void home(void)
{
    if (set_position(0, 0))
    {
        heading = 0;
        draw();
    }
}

static void get_position(float *out_x, float *out_y) { *out_x = x; *out_y = y; }
static void set_heading(float angle) { heading = angle; draw(); }
static float get_heading(void) { return heading; }
static void set_pen_colour(uint8_t colour) { pen_colour = colour; }
static uint8_t get_pen_colour(void) { return pen_colour; }
static void set_bg_colour(uint8_t colour)
{
    bg_colour = colour;
    emit(3, 0, 0, 0, 0, palette[bg_colour]);
}
static uint8_t get_bg_colour(void) { return bg_colour; }
static void set_pen_state(LogoPen state) { pen = state; }
static LogoPen get_pen_state(void) { return pen; }
static void set_pen_size(uint8_t size) { pen_size = size; }
static uint8_t get_pen_size(void) { return pen_size; }
static void set_visible(bool shown) { visible = shown; draw(); }
static bool get_visible(void) { return visible; }
static void window_mode(void) { /* CL03's only boundary mode. */ }
static void set_palette(uint8_t slot, uint8_t r, uint8_t g, uint8_t b)
{
    palette[slot] = ((uint32_t)r << 16) | ((uint32_t)g << 8) | b;
    if (slot == bg_colour) emit(3, 0, 0, 0, 0, palette[bg_colour]);
}
static void restore_palette(void)
{
    memcpy(palette, palette_24bit, 255 * sizeof *palette);
    emit(3, 0, 0, 0, 0, palette[bg_colour]);
}

static const LogoConsoleTurtle turtle_ops = {
    .clear = clear, .draw = draw, .move = move, .home = home,
    .set_position = set_position, .get_position = get_position,
    .set_heading = set_heading, .get_heading = get_heading,
    .set_pen_colour = set_pen_colour, .get_pen_colour = get_pen_colour,
    .set_bg_colour = set_bg_colour, .get_bg_colour = get_bg_colour,
    .set_pen_state = set_pen_state, .get_pen_state = get_pen_state,
    .set_pen_size = set_pen_size, .get_pen_size = get_pen_size,
    .set_visible = set_visible, .get_visible = get_visible,
    .set_window = window_mode, .set_palette = set_palette,
    .restore_palette = restore_palette,
};

static int read_char(LogoStream *stream)
{
    (void)stream;
    return input_offset < input_length ? (unsigned char)input[input_offset++] : LOGO_STREAM_EOF;
}

static int read_chars(LogoStream *stream, char *buffer, int count)
{
    (void)stream;
    if (count < 0) return LOGO_STREAM_EOF;
    size_t n = input_length - input_offset;
    if (n > (size_t)count) n = (size_t)count;
    memcpy(buffer, input + input_offset, n);
    input_offset += n;
    return (int)n;
}

static int read_line(LogoStream *stream, char *buffer, size_t size)
{
    (void)stream;
    if (size == 0 || input_offset == input_length) return LOGO_STREAM_EOF;
    size_t n = 0;
    while (input_offset < input_length)
    {
        unsigned char ch = input[input_offset++];
        if (ch == '\n') break;
        if (ch == '\r')
        {
            if (input_offset < input_length && input[input_offset] == '\n') input_offset++;
            break;
        }
        if (n + 1 == size)
        {
            // Refuse rather than deliver a truncated input line.
            input_limit = true;
            logo_session_request_stop(session, active_id);
            return LOGO_STREAM_INTERRUPTED;
        }
        buffer[n++] = (char)ch;
    }
    buffer[n] = '\0';
    return (int)n;
}

static bool can_read(LogoStream *stream) { (void)stream; return input_offset < input_length; }
static const LogoStreamOps input_ops = {
    .read_char = read_char, .read_chars = read_chars,
    .read_line = read_line, .can_read = can_read,
};

static uint32_t ticks_ms(void) { return (uint32_t)emscripten_get_now(); }
EM_JS(uint32_t, random_u32, (void), {
    const value = new Uint32Array(1);
    if (globalThis.crypto?.getRandomValues) crypto.getRandomValues(value);
    else value[0] = (Math.random() * 4294967296) >>> 0;
    return value[0];
});

static void sleep_ms(int milliseconds)
{
    // Busy only inside the owned worker. Poll the session while waiting so
    // elapsed budgets and latched limits still work; parent termination does
    // not depend on these cooperative checks or on a worker Stop message.
    if (milliseconds <= 0) return;
    const uint32_t started = ticks_ms();
    LogoIO *io = primitives_get_io();
    while ((uint32_t)(ticks_ms() - started) < (uint32_t)milliseconds)
        if (io && logo_io_check_user_interrupt(io)) break;
}

static const LogoHardwareOps hardware_ops = {
    .sleep = sleep_ms, .ticks_ms = ticks_ms, .random = random_u32,
};

static bool output(void *user, uint64_t id, const char *text, size_t length)
{
    (void)user;
    return js_write((uint32_t)id, (uint32_t)(id >> 32), 0, text, length) != 0;
}
static bool error_output(void *user, uint64_t id, const char *text, size_t length)
{
    (void)user;
    return js_write((uint32_t)id, (uint32_t)(id >> 32), 1, text, length) != 0;
}

static void begin(void *user, uint64_t id)
{
    (void)user;
    active_id = id;
    turtle_count = 0;
    turtle_limit = sink_failed = input_limit = false;
    x = y = heading = 0;
    pen_colour = 254;
    bg_colour = 255;
    pen_size = 1;
    pen = LOGO_PEN_DOWN;
    visible = true;
    memcpy(palette, palette_24bit, sizeof palette);
    js_begin((uint32_t)id, (uint32_t)(id >> 32));
    clear();
    draw();
}

static void end(void *user, const LogoSessionResult *result)
{
    (void)user;
    js_end((uint32_t)result->run_id, (uint32_t)(result->run_id >> 32),
           result->status, (uint32_t)result->polls, (uint32_t)(result->polls >> 32),
           result->output_bytes, turtle_count, turtle_limit, input_limit);
    input = NULL;
    input_length = input_offset = 0;
    active_id = 0;
}

EMSCRIPTEN_KEEPALIVE int logo_wasm_create(uint32_t max_output_bytes,
                                         uint32_t max_polls,
                                         uint32_t max_elapsed_ms,
                                         uint32_t max_turtle_events)
{
    if (session || !max_turtle_events) return 0;
    logo_console_init(&console, &input_ops, NULL, NULL);
    console.turtle = &turtle_ops;
    logo_hardware_init(&hardware, &hardware_ops);
    turtle_max = max_turtle_events;
    LogoSessionOptions options = {
        .console = &console, .hardware = &hardware, .storage = NULL,
        .output = output, .error = error_output, .begin = begin, .end = end,
        .max_output_bytes = max_output_bytes, .max_polls = max_polls,
        .max_elapsed_ms = max_elapsed_ms,
    };
    session = logo_session_create(&options);
    return session != NULL;
}

EMSCRIPTEN_KEEPALIVE int logo_wasm_eval(const char *source, size_t source_length,
                                       const char *program_input, size_t length)
{
    if (!session || active_id || !source || (!program_input && length))
        return LOGO_SESSION_INVALID;
    input = program_input ? program_input : "";
    input_length = length;
    input_offset = 0;
    return logo_session_eval(session, source, source_length, "<browser>").status;
}

EMSCRIPTEN_KEEPALIVE int logo_wasm_destroy(void)
{
    if (!logo_session_destroy(session)) return 0;
    session = NULL;
    input = NULL;
    input_length = input_offset = 0;
    return 1;
}
