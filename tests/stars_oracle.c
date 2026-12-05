// SPDX-License-Identifier: MIT
// Record the file interpreter's relevant device calls on the existing mock turtle.
#include "devices/host/host_session.h"
#include "mock_device.h"

static const LogoConsoleTurtle *original;
static const LogoConsoleScreen *screen;

static void emit_new_line(int before)
{
    if (mock_device_line_count() > before) {
        const MockLine *line = mock_device_get_line(before);
        printf("line %.9g %.9g %.9g %.9g %u\n", line->x1, line->y1, line->x2,
               line->y2, (unsigned)line->colour);
    }
}

static bool move(float distance)
{
    int before = mock_device_line_count();
    bool ok = original->move(distance);
    emit_new_line(before);
    return ok;
}

static bool position(float x, float y)
{
    if (original->get_pen_state() == LOGO_PEN_UP)
        printf("up %.9g %.9g\n", x, y);
    int before = mock_device_line_count();
    bool ok = original->set_position(x, y);
    emit_new_line(before);
    return ok;
}

static void pen_colour(uint8_t colour)
{
    original->set_pen_colour(colour);
    printf("pen %u\n", (unsigned)original->get_pen_colour());
}

static void background(uint8_t colour)
{
    original->set_bg_colour(colour);
    printf("background %u\n", (unsigned)original->get_bg_colour());
}

static void clear(void) { original->clear(); puts("clear"); }
static void fullscreen(void) { screen->fullscreen(); puts("fullscreen"); }
static void window(void) { original->set_window(); puts("window"); }

static void wrap(void)
{
    original->set_wrap();
    const MockDeviceState *s = mock_device_get_state();
    printf("wrap %.9g %.9g %.9g %u %u %d %d\n", s->turtle.x, s->turtle.y,
           s->turtle.heading, (unsigned)s->turtle.pen_colour, (unsigned)s->turtle.bg_colour,
           s->turtle.pen_state == LOGO_PEN_DOWN, s->turtle.visible);
}

static void no_sleep(int ms) { (void)ms; }
static uint32_t device_random(void) { return 0x89abcdefu; }
static bool console_bytes(void *context, uint64_t id, const char *data, size_t len)
{
    (void)context;
    (void)id;
    return fwrite(data, 1, len, stderr) == len;
}

int main(void)
{
    mock_device_init();
    LogoConsole *console = mock_device_get_console();
    original = console->turtle;
    screen = console->screen;
    LogoConsoleTurtle turtle_ops = *original;
    turtle_ops.move = move;
    turtle_ops.set_position = position;
    turtle_ops.clear = clear;
    turtle_ops.set_pen_colour = pen_colour;
    turtle_ops.set_bg_colour = background;
    turtle_ops.set_window = window;
    turtle_ops.set_wrap = wrap;
    LogoConsoleScreen screen_ops = *screen;
    screen_ops.fullscreen = fullscreen;
    console->turtle = &turtle_ops;
    console->screen = &screen_ops;
    LogoHardwareOps hardware_ops = {.sleep = no_sleep, .random = device_random};
    LogoHardware hardware = {.ops = &hardware_ops};
    LogoSessionOptions options = {.console = console, .hardware = &hardware,
                                  .output = console_bytes, .error = console_bytes};
    LogoSession *session = logo_session_create(&options);
    if (!session) return 2;
    LogoSessionResult result = logo_session_file(session, stdin, "stars.lgo");
    if (!logo_session_destroy(session)) return 2;
    return result.status == LOGO_SESSION_OK ? 0 : 1;
}
