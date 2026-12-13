// SPDX-License-Identifier: MIT
// Build with -DLOGO_NO_MAIN -include program.c. Keep Logo output on stderr.
#include <string.h>

static bool write_bytes(void *context, const char *bytes, size_t count)
{
    (void)context;
    return fwrite(bytes, 1, count, stderr) == count;
}

static void diagnostic(void *context, const char *file, unsigned line, unsigned column,
                       const char *message)
{
    (void)context;
    fprintf(stderr, "%s:%u:%u: %s\n", file, line, column, message);
}

static uint32_t device_random(void *context) { (void)context; return 0x89abcdefu; }

// Emit every field, including both poses that CLEARSCREEN reports.
static bool full_trace(void *context, const LogoTurtleEvent *e)
{
    (void)context;
    static const char *const names[] = {
        [LOGO_LINE] = "line", [LOGO_POSE] = "pose", [LOGO_CLEAR] = "clear",
        [LOGO_FULLSCREEN] = "fullscreen", [LOGO_WINDOW] = "window", [LOGO_WRAP] = "wrap",
        [LOGO_PEN_COLOUR] = "pen", [LOGO_BACKGROUND] = "background"
    };
    printf("{\"kind\":\"%s\",\"x1\":%.9g,\"y1\":%.9g,\"x2\":%.9g,\"y2\":%.9g,"
           "\"heading\":%.9g,\"pen_down\":%s,\"visible\":%s,\"pen_colour\":%u,\"bg_colour\":%u}\n",
           names[e->kind], e->x1, e->y1, e->x2, e->y2, e->heading,
           e->pen_down ? "true" : "false", e->visible ? "true" : "false",
           (unsigned)e->pen_colour, (unsigned)e->bg_colour);
    return true;
}

static bool trace(void *context, const LogoTurtleEvent *e)
{
    if (context && e->kind == LOGO_PEN_COLOUR) return false;
    switch (e->kind) {
    case LOGO_LINE:
        printf("line %.9g %.9g %.9g %.9g %u\n", e->x1, e->y1, e->x2, e->y2,
               (unsigned)e->pen_colour);
        break;
    case LOGO_POSE:
        if (!e->pen_down) printf("up %.9g %.9g\n", e->x2, e->y2);
        break;
    case LOGO_CLEAR: puts("clear"); break;
    case LOGO_FULLSCREEN: puts("fullscreen"); break;
    case LOGO_WINDOW: puts("window"); break;
    case LOGO_WRAP:
        printf("wrap %.9g %.9g %.9g %u %u %d %d\n", e->x2, e->y2, e->heading,
               (unsigned)e->pen_colour, (unsigned)e->bg_colour, e->pen_down, e->visible);
        break;
    case LOGO_PEN_COLOUR: printf("pen %u\n", (unsigned)e->pen_colour); break;
    case LOGO_BACKGROUND: printf("background %u\n", (unsigned)e->bg_colour); break;
    default: return false;
    }
    return true;
}

int main(int argc, char **argv)
{
    LogoHost host = {.write = write_bytes, .diagnostic = diagnostic, .turtle = trace,
                     .random_u32 = device_random};
    if (argc == 2 && strcmp(argv[1], "no-random") == 0) host.random_u32 = NULL;
    if (argc == 2 && strcmp(argv[1], "no-turtle") == 0) host.turtle = NULL;
    if ((argc == 2 || argc == 4) && strcmp(argv[1], "full-trace") == 0) {
        host.turtle = full_trace;
        if (argc == 4) {
            host.viewport_width = (uint16_t)atoi(argv[2]);
            host.viewport_height = (uint16_t)atoi(argv[3]);
        }
    }
    if (argc == 2 && strcmp(argv[1], "reject-pen") == 0) {
        host.context = &host;  // Reject just the first run's colour change.
        if (logo_run(&host) != 1) return 3;
        host.context = NULL;
    }
    int status = logo_run(&host);
    if (status == 0 && argc == 2 && strcmp(argv[1], "twice") == 0)
        status = logo_run(&host);
    return status;
}
