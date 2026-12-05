// Pico Logo — Copyright 2026 CrispStrobe contributors. See LICENSE.
#include "devices/sdl/sdl_turtle.h"
#include "devices/palette.h"
#include <math.h>
#include <stdlib.h>

// Keep the indexed drawing separate from the RGB frame. Moving or hiding
// the cursor can never erase a stroke, and palette changes recolour old ink.
static SDL_Surface *canvas, *frame;
static SDL_Renderer *cursor_renderer;
static SDL_Window *window;
static LogoConsole *console;
static float x, y, heading;
static uint8_t pen_colour, background, pen_size;
static LogoPen pen;
static bool visible, dirty;

void logo_sdl_turtle_invalidate(void) { dirty = true; }

static SDL_Point pixel_at(float px, float py)
{
    return (SDL_Point){canvas->w / 2 + (int)lroundf(px),
                       canvas->h / 2 - (int)lroundf(py)};
}

// Clip one axis and interpolate the other. Older SDL2 releases use 32-bit
// products in SDL_IntersectRectAndLine. For WINDOW endpoints at +/-1e9
// those products require 64 bits even for a small desktop canvas.
static bool clip_axis(int *from, int *to, int *other_from, int *other_to, int low, int high)
{
    if ((*from < low && *to < low) || (*from > high && *to > high))
        return false;
    int start = *from, end = *to;
    int64_t delta = (int64_t)*other_to - *other_from;
    if (start < low || start > high)
    {
        *from = start < low ? low : high;
        *other_from += (int)(delta * (*from - start) / (end - start));
    }
    if (end < low || end > high)
    {
        *to = end < low ? low : high;
        *other_to += (int)(delta * (*to - end) / (end - start));
    }
    return true;
}

static void stroke(SDL_Point from, SDL_Point to)
{
    // Bound work to the portion of the stroke that could touch the canvas.
    // The reverse pen has a single-pixel tip, as on the board.
    int width = pen == LOGO_PEN_REVERSE ? 1 : pen_size;
    int radius = width / 2;
    if (!clip_axis(&from.x, &to.x, &from.y, &to.y, -radius, canvas->w - 1 + radius) ||
        !clip_axis(&from.y, &to.y, &from.x, &to.x, -radius, canvas->h - 1 + radius))
        return;

    int dx = abs(to.x - from.x), dy = -abs(to.y - from.y);
    int sx = from.x < to.x ? 1 : -1, sy = from.y < to.y ? 1 : -1;
    int error = dx + dy;
    uint8_t colour = pen == LOGO_PEN_ERASE ? 255 : pen_colour;
    for (;;)
    {
        for (int oy = -radius; oy <= radius; ++oy)
        {
            int row = from.y + oy;
            if (row < 0 || row >= canvas->h)
                continue;
            uint8_t *pixels = (uint8_t *)canvas->pixels + (size_t)row * canvas->pitch;
            for (int ox = -radius; ox <= radius; ++ox)
            {
                int column = from.x + ox;
                if (column < 0 || column >= canvas->w || 4 * (ox * ox + oy * oy) > width * width)
                    continue;
                pixels[column] = pen == LOGO_PEN_REVERSE && pixels[column] != 255 ? 255 : colour;
            }
        }
        if (from.x == to.x && from.y == to.y)
            break;
        int twice_error = 2 * error;
        if (twice_error >= dy) { error += dy; from.x += sx; }
        if (twice_error <= dx) { error += dx; from.y += sy; }
    }
}

static bool set_position(float next_x, float next_y)
{
    // As in the browser WINDOW profile, bound coordinates before converting
    // to integer endpoints, including both ends of a clipped stroke.
    if (!isfinite(next_x) || !isfinite(next_y) ||
        fabsf(next_x) > 1e9f || fabsf(next_y) > 1e9f)
        return false;
    if (pen != LOGO_PEN_UP)
        stroke(pixel_at(x, y), pixel_at(next_x, next_y));
    x = next_x;
    y = next_y;
    dirty = true;
    return true;
}

static float radians(void) { return heading * (3.14159265358979323846f / 180.0f); }
static bool move(float distance)
{
    float angle = radians();
    return set_position(x + sinf(angle) * distance, y + cosf(angle) * distance);
}
static void home(void) { set_position(0, 0); heading = 0; }
static void position(float *out_x, float *out_y) { *out_x = x; *out_y = y; }
static void set_heading(float angle) { heading = angle; dirty = true; }
static float get_heading(void) { return heading; }
static void set_pen_colour(uint8_t slot) { pen_colour = slot; dirty = true; }
static uint8_t get_pen_colour(void) { return pen_colour; }
static void set_pen_state(LogoPen state) { pen = state; }
static LogoPen get_pen_state(void) { return pen; }
static void set_pen_size(uint8_t size) { pen_size = size; }
static uint8_t get_pen_size(void) { return pen_size; }
static void set_visible(bool shown) { visible = shown; dirty = true; }
static bool get_visible(void) { return visible; }

static void set_palette(uint8_t slot, uint8_t r, uint8_t g, uint8_t b)
{
    SDL_Color colour = {r, g, b, SDL_ALPHA_OPAQUE};
    SDL_SetPaletteColors(canvas->format->palette, &colour, slot, 1);
    dirty = true;
}
static void get_palette(uint8_t slot, uint8_t *r, uint8_t *g, uint8_t *b)
{
    SDL_Color colour = canvas->format->palette->colors[slot];
    *r = colour.r;
    *g = colour.g;
    *b = colour.b;
}
static void set_background(uint8_t slot)
{
    SDL_Color colour = canvas->format->palette->colors[slot];
    set_palette(255, colour.r, colour.g, colour.b);
    background = slot;
}
static void restore_palette(void)
{
    // Pico's display copies the selected slot to the background again after
    // restoring slots 0..254. This also discards direct edits to slot 255.
    for (int slot = 0; slot < 255; ++slot)
    {
        uint32_t rgb = palette_24bit[slot];
        set_palette((uint8_t)slot, rgb >> 16, rgb >> 8, rgb);
    }
    set_background(background);
}
static uint8_t get_background(void) { return background; }
static void clear(void) { SDL_FillRect(canvas, NULL, 255); dirty = true; }

static const LogoConsoleTurtle turtle_ops = {
    .draw = logo_sdl_turtle_invalidate, .clear = clear, .move = move, .home = home,
    .set_position = set_position, .get_position = position,
    .set_heading = set_heading, .get_heading = get_heading,
    .set_pen_colour = set_pen_colour, .get_pen_colour = get_pen_colour,
    .set_pen_state = set_pen_state, .get_pen_state = get_pen_state,
    .set_pen_size = set_pen_size, .get_pen_size = get_pen_size,
    .set_visible = set_visible, .get_visible = get_visible,
    .set_bg_colour = set_background, .get_bg_colour = get_background,
    .set_palette = set_palette, .get_palette = get_palette, .restore_palette = restore_palette,
};

void logo_sdl_turtle_reset(void)
{
    x = y = heading = 0;
    visible = true;
    pen = LOGO_PEN_DOWN;
    pen_size = 1;
    pen_colour = 254;
    background = 0;
    restore_palette();
    clear();
}

static bool draw_cursor(void)
{
    SDL_Point centre = pixel_at(x, y);
    if (!visible || centre.x < -10 || centre.y < -10 ||
        centre.x >= frame->w + 10 || centre.y >= frame->h + 10 || !isfinite(heading))
        return true;
    // A north-facing outline triangle rotates clockwise in screen coordinates.
    static const SDL_Point outline[] = {{0, -9}, {6, 6}, {-6, 6}, {0, -9}};
    SDL_Point points[4];
    float angle = radians(), sine = sinf(angle), cosine = cosf(angle);
    for (int i = 0; i < 4; ++i)
    {
        points[i].x = centre.x + (int)lroundf(outline[i].x * cosine - outline[i].y * sine);
        points[i].y = centre.y + (int)lroundf(outline[i].x * sine + outline[i].y * cosine);
    }
    SDL_Color colour = canvas->format->palette->colors[pen_colour];
    if (SDL_SetRenderDrawColor(cursor_renderer, colour.r, colour.g, colour.b, SDL_ALPHA_OPAQUE) < 0 ||
        SDL_RenderDrawLines(cursor_renderer, points, 4) < 0)
        return false;
    SDL_RenderPresent(cursor_renderer);
    return true;
}

static bool blit_frame(SDL_Surface *output)
{
    SDL_Rect view = {0, 0, output->w, output->h};
    int64_t scaled_height = (int64_t)output->w * frame->h;
    int64_t scaled_width = (int64_t)output->h * frame->w;
    if (scaled_height > scaled_width)
        view.w = (int)SDL_max(1, (scaled_width + frame->h / 2) / frame->h);
    else if (scaled_height < scaled_width)
        view.h = (int)SDL_max(1, (scaled_height + frame->w / 2) / frame->w);

    if (view.w != output->w || view.h != output->h)
    {
        view.x = (output->w - view.w) / 2;
        view.y = (output->h - view.h) / 2;
        SDL_Color bg = canvas->format->palette->colors[255];
        if (SDL_FillRect(output, NULL, SDL_MapRGB(output->format, bg.r, bg.g, bg.b)) < 0)
            return false;
    }
    return SDL_BlitScaled(frame, NULL, output, &view) == 0;
}

bool logo_sdl_turtle_present(void)
{
    if (!dirty)
        return true;
    SDL_Surface *output = SDL_GetWindowSurface(window);
    if (!output || SDL_BlitSurface(canvas, NULL, frame, NULL) < 0 || !draw_cursor() ||
        !blit_frame(output) || SDL_UpdateWindowSurface(window) < 0)
        return false;
    dirty = false;
    return true;
}

bool logo_sdl_turtle_attach(LogoConsole *host, SDL_Window *target)
{
    if (!host || !target || canvas || host->turtle)
    {
        SDL_SetError("Turtle device requires a free window and console");
        return false;
    }
    SDL_Surface *output = SDL_GetWindowSurface(target);
    if (!output)
        return false;
    canvas = SDL_CreateRGBSurfaceWithFormat(0, output->w, output->h, 8, SDL_PIXELFORMAT_INDEX8);
    if (canvas)
        frame = SDL_CreateRGBSurfaceWithFormat(0, output->w, output->h, 32, SDL_PIXELFORMAT_RGB888);
    if (frame)
        cursor_renderer = SDL_CreateSoftwareRenderer(frame);
    if (!cursor_renderer)
    {
        logo_sdl_turtle_detach();
        return false;
    }
    window = target;
    console = host;
    console->turtle = &turtle_ops;
    logo_sdl_turtle_reset();
    return true;
}

void logo_sdl_turtle_detach(void)
{
    if (console)
        console->turtle = NULL;
    if (cursor_renderer)
        SDL_DestroyRenderer(cursor_renderer);
    SDL_FreeSurface(frame);
    SDL_FreeSurface(canvas);
    cursor_renderer = NULL;
    frame = canvas = NULL;
    console = NULL;
    window = NULL;
    dirty = false;
}
