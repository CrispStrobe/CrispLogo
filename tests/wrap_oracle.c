// SPDX-License-Identifier: MIT
// File interpreter and PicoCalc turtle/rasteriser running against the host LCD.
#include "devices/host/host_session.h"
#include "picocalc_console.h"
#include "screen.h"
#include "lcd.h"
#include "keyboard.h"
#include "input.h"
#include "editor.h"

#include <errno.h>
#include <math.h>
#include <stdlib.h>
#include <string.h>

// No physical keyboard, editor or palette changes are needed by the fixture.
volatile bool input_active;
void keyboard_set_idle_callback(keyboard_idle_callback_t callback) { (void)callback; }
bool keyboard_key_available(void) { return false; }
char keyboard_get_key(void) { abort(); }
char keyboard_peek_key(void) { abort(); }
int picocalc_read_line(char *buf, int size, int depth)
{
    (void)buf; (void)size; (void)depth;
    abort();
}
const LogoConsoleEditor *picocalc_editor_get_ops(void) { return NULL; }
void lcd_restore_palette(void) { abort(); }
void lcd_get_palette_rgb(uint8_t index, uint8_t *r, uint8_t *g, uint8_t *b)
{
    (void)index; (void)r; (void)g; (void)b;
    abort();
}
void lcd_set_palette_rgb(uint8_t index, uint8_t r, uint8_t g, uint8_t b)
{
    (void)index; (void)r; (void)g; (void)b;
    abort();
}

static const LogoConsoleTurtle *device;

static void record_position(const char *kind)
{
    float x, y;
    device->get_position(&x, &y);
    printf("%s %.9g %.9g %.9g\n", kind, x, y, device->get_heading());
}

static bool record_move(float distance)
{
    bool ok = device->move(distance);
    if (ok) record_position("move");
    return ok;
}

static bool record_set_position(float x, float y)
{
    bool ok = device->set_position(x, y);
    if (ok) record_position("move");
    return ok;
}

static void record_wrap(void)
{
    device->set_wrap();
    record_position("wrap");
}

static void record_canvas(void)
{
    for (int y = 0; y < SCREEN_HEIGHT; ++y) {
        int x = 0;
        while (x < SCREEN_WIDTH) {
            int first = x;
            uint8_t ink = screen_gfx_get_point((float)x++, (float)y);
            while (x < SCREEN_WIDTH && screen_gfx_get_point((float)x, (float)y) == ink)
                ++x;
            if (ink != GFX_DEFAULT_BACKGROUND)
                printf("ink %d %d %d %u\n", y, first, x - 1, (unsigned)ink);
        }
    }
}

// Consume only the drawing commands used by the compiled-stroke comparison.
// Keep integer rasterisation and pixel wrapping inside the device's screen.c.
static bool render_record(char *record)
{
    const char *space = " \t\r";
    char *op = strtok(record, space);
    if (!op) return false;
    if (strcmp(op, "line") == 0) {
        float coords[4];
        for (size_t i = 0; i < 4; ++i) {
            char *token = strtok(NULL, space);
            if (!token) return false;
            char *end;
            errno = 0;
            coords[i] = strtof(token, &end);
            // This fixture driver limits the loop and integer conversions in
            // the board rasteriser even when fed a malformed application trace.
            if (errno || *end || !isfinite(coords[i]) || fabsf(coords[i]) > 8192)
                return false;
        }
        char *token = strtok(NULL, space);
        if (!token) return false;
        char *end;
        errno = 0;
        long ink = strtol(token, &end, 10);
        if (errno || *end || ink < 0 || ink > 255 || strtok(NULL, space))
            return false;
        screen_gfx_line(SCREEN_WIDTH / 2 + coords[0], SCREEN_HEIGHT / 2 - coords[1],
                        SCREEN_WIDTH / 2 + coords[2], SCREEN_HEIGHT / 2 - coords[3],
                        (uint8_t)ink, false, 1, 1);
        return true;
    }
    if (strtok(NULL, space)) return false;
    if (strcmp(op, "window") == 0)
        screen_gfx_set_boundary_mode(SCREEN_BOUNDARY_WINDOW);
    else if (strcmp(op, "wrap") == 0)
        screen_gfx_set_boundary_mode(SCREEN_BOUNDARY_WRAP);
    else if (strcmp(op, "clear") == 0)
        screen_gfx_clear();
    else
        return false;
    return true;
}

static int render_strokes(void)
{
    screen_gfx_clear();
    screen_gfx_set_boundary_mode(SCREEN_BOUNDARY_WINDOW);
    char record[192];
    size_t length = 0, line = 1;
    int ch;
    while ((ch = fgetc(stdin)) != EOF) {
        if (ch == '\n') {
            record[length] = '\0';
            if (!render_record(record)) break;
            ++line;
            length = 0;
        } else {
            if (ch == 0 || length + 1 >= sizeof record) break;
            record[length++] = (char)ch;
        }
    }
    record[length] = '\0';
    if (ch != EOF || ferror(stdin) || (length && !render_record(record))) {
        fprintf(stderr, "Invalid raster record on line %zu\n", line);
        return 1;
    }
    record_canvas();
    return fflush(stdout) == 0 ? 0 : 2;
}

static void no_sleep(int ms) { (void)ms; }
static uint32_t random_unused(void) { return 0; }
static bool console_bytes(void *context, uint64_t id, const char *data, size_t len)
{
    (void)context; (void)id;
    return fwrite(data, 1, len, stderr) == len;
}

int main(int argc, char **argv)
{
    if (argc == 2 && strcmp(argv[1], "--raster") == 0) return render_strokes();
    if (argc != 1) return 2;
    LogoConsole *console = logo_picocalc_console_create();
    if (!console) return 2;
    device = console->turtle;
    LogoConsoleTurtle recording = *device;
    recording.move = record_move;
    recording.set_position = record_set_position;
    recording.set_wrap = record_wrap;
    console->turtle = &recording;

    LogoHardwareOps hardware_ops = {.sleep = no_sleep, .random = random_unused};
    LogoHardware hardware = {.ops = &hardware_ops};
    LogoSessionOptions options = {.console = console, .hardware = &hardware,
                                  .output = console_bytes, .error = console_bytes};
    LogoSession *session = logo_session_create(&options);
    if (!session) return 2;
    LogoSessionResult result = logo_session_file(session, stdin, "wrap-viewport.lgo");
    if (!logo_session_destroy(session)) return 2;
    logo_picocalc_console_destroy(console);
    if (result.status != LOGO_SESSION_OK) return 1;
    record_canvas();
    return fflush(stdout) == 0 ? 0 : 2;
}
