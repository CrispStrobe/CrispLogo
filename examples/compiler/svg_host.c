// Copyright 2026 Pico Logo fork contributors. See LICENSE (MIT).
// Compile with -DLOGO_NO_MAIN -include PROGRAM.c. The program supplies LogoHost.
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

#ifdef LOGO_TURTLE_HAS_PALETTE
#include "../../devices/palette.h"
#endif

typedef struct {
    float x1, y1, x2, y2;
    uint8_t pen_colour;
} Segment;
typedef struct {
    Segment *segments;
    size_t count, capacity;
    bool use_palette;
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
    if (event->kind != LOGO_LINE) return true;
    if (drawing->count == drawing->capacity) {
        if (drawing->capacity > SIZE_MAX / sizeof(Segment) / 2) return false;
        size_t capacity = drawing->capacity ? drawing->capacity * 2 : 16;
        Segment *segments = realloc(drawing->segments, capacity * sizeof *segments);
        if (!segments) return false;
        drawing->segments = segments;
        drawing->capacity = capacity;
    }
    Segment segment = {event->x1, event->y1, event->x2, event->y2, 0};
#ifdef LOGO_TURTLE_HAS_PALETTE
    segment.pen_colour = event->pen_colour;
#endif
    drawing->segments[drawing->count++] = segment;
    return true;
}

static bool write_svg(const Drawing *drawing)
{
    if (fputs("<svg xmlns=\"http://www.w3.org/2000/svg\" viewBox=\"0 0 640 480\">\n", stdout) == EOF)
        return false;
#ifdef LOGO_TURTLE_HAS_PALETTE
    if (drawing->use_palette &&
        printf("<rect width=\"640\" height=\"480\" fill=\"#%06lx\"/>\n",
               (unsigned long)palette_24bit[drawing->bg_colour]) < 0)
        return false;
#endif
    if (fputs("<g stroke=\"black\" fill=\"none\" transform=\"translate(320 240) scale(1 -1)\">\n",
              stdout) == EOF)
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
                      .diagnostic = diagnostic, .turtle = draw };
    int result = logo_run(&host);
    bool written = write_svg(&drawing);
    free(drawing.segments);
    return written ? result : 1;
}
