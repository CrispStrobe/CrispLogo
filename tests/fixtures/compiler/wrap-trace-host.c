// SPDX-License-Identifier: MIT
// Compile with -DLOGO_NO_MAIN -include PROGRAM.c.
static bool console(void *context, const char *bytes, size_t count)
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

static bool trace(void *context, const LogoTurtleEvent *event)
{
    (void)context;
    switch (event->kind) {
    case LOGO_LINE:
        printf("line %.9g %.9g %.9g %.9g %u\n", event->x1, event->y1, event->x2, event->y2,
               (unsigned)event->pen_colour);
        break;
    case LOGO_POSE:
        printf("pose %.9g %.9g %.9g\n", event->x2, event->y2, event->heading);
        break;
    case LOGO_WINDOW: puts("window"); break;
    case LOGO_WRAP:
        printf("wrap %.9g %.9g %.9g\n", event->x2, event->y2, event->heading);
        break;
    default: break;
    }
    return true;
}

int main(int argc, char **argv)
{
    if (argc != 3) return 2;
    LogoHost host = {.write = console, .diagnostic = diagnostic, .turtle = trace};
#ifdef LOGO_TURTLE_HAS_VIEWPORT
    host.viewport_width = (uint16_t)atoi(argv[1]);
    host.viewport_height = (uint16_t)atoi(argv[2]);
#else
    (void)argv;
#endif
    return logo_run(&host);
}
