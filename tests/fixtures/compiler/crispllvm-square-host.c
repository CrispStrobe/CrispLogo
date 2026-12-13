// Copyright 2026 CrispStrobe contributors. MIT; see LICENSE.
#define LOGO_NO_MAIN
#include "program.c"

typedef struct { unsigned lines, clears; } Trace;

static bool write_text(void *context, const char *text, size_t length)
{
    (void)context;
    return fwrite(text, 1, length, stdout) == length;
}

static bool turtle(void *context, const LogoTurtleEvent *event)
{
    Trace *trace = context;
    static const int square[4][4] = {
        {0, 0, 0, 80}, {0, 80, 80, 80}, {80, 80, 80, 0}, {80, 0, 0, 0}
    };
    if (event->kind == LOGO_CLEAR) {
        ++trace->clears;
        puts("clear");
    }
    if (event->kind == LOGO_LINE) {
        if (trace->lines >= 4 || !event->pen_down || event->visible) return false;
        const int *edge = square[trace->lines++];
        const float actual[] = {event->x1, event->y1, event->x2, event->y2};
        for (unsigned i = 0; i < 4; ++i)
            if (!isfinite(actual[i]) || fabsf(actual[i] - edge[i]) > 0.001f) return false;
        printf("line %ld %ld %ld %ld\n", lroundf(event->x1), lroundf(event->y1),
               lroundf(event->x2), lroundf(event->y2));
    }
    return true;
}

int main(void)
{
    Trace trace = {0, 0};
    LogoHost host = {.context = &trace, .write = write_text, .turtle = turtle};
    int status = logo_run(&host);
    return status || trace.lines != 4 || trace.clears != 1;
}
