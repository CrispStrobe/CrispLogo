// Copyright 2026 Pico Logo fork contributors. See LICENSE (MIT).
// Compile with -DLOGO_NO_MAIN -include PROGRAM.c. The program supplies LogoHost.
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

#ifdef LOGO_TURTLE_HAS_PALETTE
#include "../../devices/palette.h"
#endif

enum { SVG_WIDTH = 640, SVG_HEIGHT = 480, MAX_WRAP_SPANS = 1024 };

typedef struct {
    float x1, y1, x2, y2;
    uint8_t pen_colour;
} Segment;
typedef struct {
    Segment *segments;
    size_t count, capacity;
    bool use_palette, wrap;
    uint8_t bg_colour;
} Drawing;

static bool write_console(void *ctx, const char *bytes, size_t size)
{
    (void)ctx;
    return fwrite(bytes, 1, size, stderr) == size;
}

static void diagnostic(void *ctx, const char *file, unsigned line,
                       unsigned column, const char *message)
{
    (void)ctx;
    fprintf(stderr, "%s:%u:%u: %s\n", file, line, column, message);
}

static bool append_segment(Drawing *drawing, Segment segment)
{
    if (drawing->count == drawing->capacity) {
        if (drawing->capacity > SIZE_MAX / sizeof(Segment) / 2) return false;
        size_t capacity = drawing->capacity ? drawing->capacity * 2 : 16;
        Segment *segments = realloc(drawing->segments, capacity * sizeof *segments);
        if (!segments) return false;
        drawing->segments = segments;
        drawing->capacity = capacity;
    }
    drawing->segments[drawing->count++] = segment;
    return true;
}

#ifdef LOGO_TURTLE_HAS_VIEWPORT
// Split a line in screen space. An outward move starting exactly on a seam
// starts at the opposite edge. A corner advances both axes in the same step.
static double tile_origin(double start, double delta, int extent)
{
    double origin = floor(start / extent) * extent;
    return (delta < 0 && start == origin) ? origin - extent : origin;
}

static double next_crossing(double start, double delta, double origin, int extent)
{
    if (delta == 0) return INFINITY;
    return (origin + (delta > 0 ? extent : 0) - start) / delta;
}

static bool draw_wrapped(Drawing *drawing, Segment line)
{
    double x = SVG_WIDTH / 2 + (double)line.x1;
    double y = SVG_HEIGHT / 2 - (double)line.y1;
    double dx = (double)line.x2 - line.x1;
    double dy = (double)line.y1 - line.y2;
    // Bound work before allocating any segments for this command.
    if (fabs(dx) / SVG_WIDTH + fabs(dy) / SVG_HEIGHT > MAX_WRAP_SPANS) return false;
    double left = tile_origin(x, dx, SVG_WIDTH);
    double top = tile_origin(y, dy, SVG_HEIGHT);
    double begin = 0;
    size_t before = drawing->count;
    for (;;) {
        double tx = next_crossing(x, dx, left, SVG_WIDTH);
        double ty = next_crossing(y, dy, top, SVG_HEIGHT);
        double end = fmin(1.0, fmin(tx, ty));
        Segment piece = {x - left + begin * dx - SVG_WIDTH / 2,
                         SVG_HEIGHT / 2 - (y - top + begin * dy),
                         x - left + end * dx - SVG_WIDTH / 2,
                         SVG_HEIGHT / 2 - (y - top + end * dy), line.pen_colour};
        if (!append_segment(drawing, piece)) {
            drawing->count = before;
            return false;
        }
        if (end == 1) return true;
        if (tx == end) left += dx > 0 ? SVG_WIDTH : -SVG_WIDTH;
        if (ty == end) top += dy > 0 ? SVG_HEIGHT : -SVG_HEIGHT;
        begin = end;
    }
}
#endif

static bool draw(void *ctx, const LogoTurtleEvent *event)
{
    Drawing *drawing = ctx;
#ifdef LOGO_TURTLE_HAS_CLEAR
    if (event->kind == LOGO_CLEAR) drawing->count = 0;
#endif
#ifdef LOGO_TURTLE_HAS_PALETTE
    if (event->kind == LOGO_PEN_COLOUR || event->kind == LOGO_BACKGROUND) {
        drawing->use_palette = true;
        drawing->bg_colour = event->bg_colour;
    }
#endif
#ifdef LOGO_TURTLE_HAS_VIEWPORT
    if (event->kind == LOGO_WRAP) drawing->wrap = true;
    if (event->kind == LOGO_WINDOW) drawing->wrap = false;
#endif
    if (event->kind != LOGO_LINE) return true;
    Segment segment = {event->x1, event->y1, event->x2, event->y2, 0};
#ifdef LOGO_TURTLE_HAS_PALETTE
    segment.pen_colour = event->pen_colour;
#endif
#ifdef LOGO_TURTLE_HAS_VIEWPORT
    if (drawing->wrap) return draw_wrapped(drawing, segment);
#endif
    return append_segment(drawing, segment);
}

static bool write_svg(const Drawing *drawing)
{
    if (printf("<svg xmlns=\"http://www.w3.org/2000/svg\" viewBox=\"0 0 %d %d\">\n",
               SVG_WIDTH, SVG_HEIGHT) < 0)
        return false;
#ifdef LOGO_TURTLE_HAS_PALETTE
    if (drawing->use_palette &&
        printf("<rect width=\"%d\" height=\"%d\" fill=\"#%06lx\"/>\n",
               SVG_WIDTH, SVG_HEIGHT, (unsigned long)palette_24bit[drawing->bg_colour]) < 0)
        return false;
#endif
    if (printf("<g stroke=\"black\" fill=\"none\" transform=\"translate(%d %d) scale(1 -1)\">\n",
               SVG_WIDTH / 2, SVG_HEIGHT / 2) < 0)
        return false;
    for (size_t i = 0; i < drawing->count; i++) {
        const Segment *s = &drawing->segments[i];
        if (printf("<line x1=\"%.9g\" y1=\"%.9g\" x2=\"%.9g\" y2=\"%.9g\"",
                   s->x1, s->y1, s->x2, s->y2) < 0)
            return false;
#ifdef LOGO_TURTLE_HAS_PALETTE
        if (drawing->use_palette) {
            // Framebuffer slot 255 follows the current graphics background.
            uint8_t slot = s->pen_colour == 255 ? drawing->bg_colour : s->pen_colour;
            if (printf(" stroke=\"#%06lx\"", (unsigned long)palette_24bit[slot]) < 0)
                return false;
        }
#endif
        if (fputs("/>\n", stdout) == EOF) return false;
    }
    return fputs("</g>\n</svg>\n", stdout) != EOF && fflush(stdout) == 0;
}

int main(void)
{
    Drawing drawing = {0};
    LogoHost host = { .context = &drawing, .write = write_console,
                      .diagnostic = diagnostic, .turtle = draw,
#ifdef LOGO_TURTLE_HAS_VIEWPORT
                      .viewport_width = SVG_WIDTH, .viewport_height = SVG_HEIGHT,
#endif
    };
    int result = logo_run(&host);
    bool written = write_svg(&drawing);
    free(drawing.segments);
    return written ? result : 1;
}
