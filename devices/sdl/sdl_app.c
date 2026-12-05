// Copyright 2026 CrispStrobe contributors. See LICENSE for details.
#include "sdl_app.h"
#include "sdl_turtle.h"
#include "devices/host/host_hardware.h"
#include "devices/host/host_session.h"
#include "devices/host/host_storage.h"

#include <errno.h>
#include <stdlib.h>
#include <string.h>

typedef enum { RUN, RELOAD, QUIT, FAILED } Action;

typedef struct
{
    SDL_Window *window;
    FILE *output, *errors;
    Action action;
    Uint32 last_poll;
    // Typeahead from the SDL event queue, shared by character and line reads.
    char *input;
    size_t start, end, capacity;
    bool eof;
} App;

static const char title[] = "CrispLogo | F5 reload | Esc quit";

static void sdl_error(App *app)
{
    fprintf(app->errors, "logo-sdl: %s\n", SDL_GetError());
    app->action = FAILED;
}

static void present(App *app)
{
    if (!logo_sdl_turtle_present())
        sdl_error(app);
}

static void append_input(App *app, const char *text)
{
    size_t n = strlen(text);
    if (app->start == app->end)
        app->start = app->end = 0;
    if (app->capacity - app->end <= n)
    {
        size_t unread = app->end - app->start;
        if (unread) memmove(app->input, app->input + app->start, unread);
        app->start = 0;
        app->end = unread;
        if (app->capacity - unread <= n)
        {
            // Each SDL_TEXTINPUT event is smaller than SDL_TEXTINPUTEVENT_TEXT_SIZE.
            size_t capacity = app->capacity ? app->capacity * 2 : SDL_TEXTINPUTEVENT_TEXT_SIZE;
            char *input = capacity > app->capacity ? realloc(app->input, capacity) : NULL;
            if (!input)
            {
                fputs("logo-sdl: out of memory buffering keyboard input\n", app->errors);
                app->action = FAILED;
                return;
            }
            app->input = input;
            app->capacity = capacity;
        }
    }
    memcpy(app->input + app->end, text, n + 1);
    app->end += n;
}

static void event(App *app, const SDL_Event *e, bool accepting)
{
    if (e->type == SDL_QUIT ||
        (e->type == SDL_WINDOWEVENT && e->window.event == SDL_WINDOWEVENT_CLOSE))
        app->action = QUIT;
    else if (e->type == SDL_WINDOWEVENT && (e->window.event == SDL_WINDOWEVENT_EXPOSED ||
             e->window.event == SDL_WINDOWEVENT_SIZE_CHANGED))
    {
        logo_sdl_turtle_invalidate();
        present(app);
    }
    else if (e->type == SDL_KEYDOWN)
    {
        SDL_Keycode key = e->key.keysym.sym;
        if (key == SDLK_ESCAPE) app->action = QUIT;
        else if (key == SDLK_F5 && !e->key.repeat) app->action = RELOAD;
        else if (accepting && !app->eof)
        {
            if (key == SDLK_d && (e->key.keysym.mod & KMOD_CTRL)) app->eof = true;
            else if (key == SDLK_RETURN || key == SDLK_KP_ENTER) append_input(app, "\n");
            else if (key == SDLK_BACKSPACE && app->end > app->start &&
                     app->input[app->end - 1] != '\n')
            {
                // Remove the complete last UTF-8 character in this unfinished line.
                do { app->end--; } while (app->end > app->start &&
                    ((unsigned char)app->input[app->end] & 0xc0) == 0x80);
                app->input[app->end] = '\0';
            }
        }
    }
    else if (e->type == SDL_TEXTINPUT && accepting && !app->eof)
        append_input(app, e->text.text);
    else if (e->type == SDL_DROPFILE || e->type == SDL_DROPTEXT)
        SDL_free(e->drop.file);
}

static void wait_event(App *app, bool accepting)
{
    SDL_Event e;
    if (SDL_WaitEvent(&e)) event(app, &e, accepting);
    else sdl_error(app);
}

static bool should_stop(void *user, uint64_t run_id)
{
    (void)run_id;
    App *app = user;
    Uint32 now = SDL_GetTicks();
    if (app->action == RUN && now - app->last_poll >= 16)
    {
        app->last_poll = now;
        SDL_Event e;
        while (app->action == RUN && SDL_PollEvent(&e)) event(app, &e, true);
        if (app->action == RUN) present(app);
    }
    return app->action != RUN;
}

static bool keyboard_ready(LogoStream *stream)
{
    App *app = stream->context;
    SDL_Event e;
    while (app->action == RUN && SDL_PollEvent(&e)) event(app, &e, true);
    return app->start < app->end && app->action == RUN;
}

static int read_char(LogoStream *stream)
{
    App *app = stream->context;
    if (app->start == app->end && !app->eof) present(app);
    while (app->action == RUN && app->start == app->end && !app->eof)
        wait_event(app, true);
    if (app->action != RUN) return LOGO_STREAM_INTERRUPTED;
    if (app->start == app->end) return LOGO_STREAM_EOF;
    return (unsigned char)app->input[app->start++];
}

static int read_chars(LogoStream *stream, char *buffer, int count)
{
    for (int i = 0; i < count; i++)
    {
        int ch = read_char(stream);
        if (ch == LOGO_STREAM_EOF) return i;
        if (ch < 0) return ch;
        buffer[i] = (char)ch;
    }
    return count;
}

static int read_line(LogoStream *stream, char *buffer, size_t size)
{
    App *app = stream->context;
    if (size < 2) return LOGO_STREAM_EOF;
    present(app);
    while (app->action == RUN)
    {
        size_t n = app->end - app->start;
        char *text = n ? app->input + app->start : NULL;
        char *newline = n ? memchr(text, '\n', n) : NULL;
        if (newline || app->eof)
        {
            SDL_SetWindowTitle(app->window, title);
            if (!n) return LOGO_STREAM_EOF;
            if (newline) n = (size_t)(newline - text) + 1;
            if (n >= size)
            {
                n = size - 1;
                stream->line_continues = true;
            }
            memcpy(buffer, text, n);
            app->start += n;
            buffer[n] = '\0';
            return (int)n;
        }
        SDL_SetWindowTitle(app->window, n ? text : "CrispLogo | Type a reply and press Enter");
        wait_event(app, true);
    }
    return LOGO_STREAM_INTERRUPTED;
}

static const LogoStreamOps keyboard = {
    .read_char = read_char, .read_chars = read_chars,
    .read_line = read_line, .can_read = keyboard_ready,
};

static bool write_output(void *user, uint64_t run_id, const char *text, size_t n)
{
    (void)run_id;
    App *app = user;
    present(app);
    return app->action != FAILED && fwrite(text, 1, n, app->output) == n &&
           fflush(app->output) == 0;
}

static bool write_error(void *user, uint64_t run_id, const char *text, size_t n)
{
    (void)run_id;
    App *app = user;
    return fwrite(text, 1, n, app->errors) == n && fflush(app->errors) == 0;
}

int logo_sdl_run_file(SDL_Window *window, const char *filename, FILE *output, FILE *errors)
{
    App app = { .window = window, .output = output, .errors = errors };
    LogoConsole console = {0};
    logo_console_init(&console, &keyboard, NULL, &app);
    if (!logo_sdl_turtle_attach(&console, window))
    {
        sdl_error(&app);
        return EXIT_FAILURE;
    }
    LogoHardware *hardware = logo_host_hardware_create();
    LogoStorage *storage = logo_host_storage_create();
    LogoSessionOptions options = {
        .console = &console, .hardware = hardware, .storage = storage, .prefix = "./",
        .user = &app, .should_stop = should_stop, .output = write_output, .error = write_error,
    };
    LogoSession *session = storage ? logo_session_create(&options) : NULL;
    int status = EXIT_FAILURE;
    if (!session) fputs("logo-sdl: failed to create host session\n", errors);
    SDL_StartTextInput();
    while (session)
    {
        FILE *source = fopen(filename, "rb");
        if (!source)
        {
            fprintf(errors, "%s: %s\n", filename, strerror(errno));
            status = EXIT_FAILURE;
            break;
        }
        app.action = RUN;
        app.start = app.end = 0;
        app.eof = false;
        logo_sdl_turtle_reset();
        SDL_SetWindowTitle(window, title);
        LogoSessionResult result = logo_session_file(session, source, filename);
        status = result.status == LOGO_SESSION_OK || result.status == LOGO_SESSION_CANCELLED
            ? EXIT_SUCCESS : EXIT_FAILURE;
        if (fclose(source) != 0)
        {
            fprintf(errors, "%s: %s\n", filename, strerror(errno));
            status = EXIT_FAILURE;
            break;
        }
        if (app.action != FAILED) present(&app);
        SDL_SetWindowTitle(window, title);
        while (app.action == RUN) wait_event(&app, false);
        if (app.action != RELOAD) break;
    }
    SDL_StopTextInput();
    logo_session_destroy(session);
    logo_host_storage_destroy(storage);
    logo_host_hardware_destroy(hardware);
    logo_sdl_turtle_detach();
    free(app.input);
    return app.action == FAILED ? EXIT_FAILURE : status;
}
