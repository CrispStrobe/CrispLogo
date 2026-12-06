// Drive the ordinary SDL application loop on a dummy video device. The test
// process sends SDL events on stdin independently of the Logo program's input.
#include "devices/sdl/sdl_app.h"

#include <SDL.h>
#include <stdio.h>
#include <string.h>

static int SDLCALL send_events(void *data)
{
    Uint32 window_id = *(Uint32 *)data;
    char line[64];
    while (fgets(line, sizeof(line), stdin)) {
        line[strcspn(line, "\r\n")] = '\0';
        SDL_Event event = {0};
        if (strncmp(line, "text ", 5) == 0) {
            event.type = SDL_TEXTINPUT;
            event.text.windowID = window_id;
            SDL_strlcpy(event.text.text, line + 5, sizeof(event.text.text));
        } else if (strcmp(line, "quit") == 0) {
            event.type = SDL_QUIT;
        } else {
            event.type = SDL_KEYDOWN;
            event.key.windowID = window_id;
            event.key.state = SDL_PRESSED;
            if (strcmp(line, "eof") == 0) {
                event.key.keysym.sym = SDLK_d;
                event.key.keysym.mod = KMOD_CTRL;
            } else {
                event.key.keysym.sym = SDL_GetKeyFromName(line);
                if (event.key.keysym.sym == SDLK_UNKNOWN) {
                    fprintf(stderr, "Unknown test key: %s\n", line);
                    return 1;
                }
            }
        }
        if (SDL_PushEvent(&event) != 1) {
            fprintf(stderr, "Cannot send SDL event: %s\n", SDL_GetError());
            return 1;
        }
    }
    return 0;
}

int main(int argc, char **argv)
{
    if (argc != 2 && argc != 3) return 2;
    if (SDL_Init(SDL_INIT_VIDEO) < 0) {
        fprintf(stderr, "SDL_Init: %s\n", SDL_GetError());
        return 2;
    }
    SDL_Window *window = SDL_CreateWindow("CrispLogo test", 0, 0, 320, 240, 0);
    if (!window) {
        fprintf(stderr, "SDL_CreateWindow: %s\n", SDL_GetError());
        SDL_Quit();
        return 2;
    }
    Uint32 id = SDL_GetWindowID(window);
    SDL_Thread *sender = SDL_CreateThread(send_events, "test-input", &id);
    if (!sender) {
        fprintf(stderr, "SDL_CreateThread: %s\n", SDL_GetError());
        SDL_DestroyWindow(window);
        SDL_Quit();
        return 2;
    }
    int status = logo_sdl_run_file(window, argv[1], stdout, stderr);
    if (argc == 3) {
        SDL_Surface *frame = SDL_GetWindowSurface(window);
        SDL_Surface *rgb = frame ? SDL_ConvertSurfaceFormat(frame, SDL_PIXELFORMAT_RGB24, 0) : NULL;
        if (!rgb || SDL_SaveBMP(rgb, argv[2]) < 0) {
            fprintf(stderr, "Cannot save SDL window: %s\n", SDL_GetError());
            status = 2;
        }
        SDL_FreeSurface(rgb);
    }
    int send_status = 0;
    SDL_WaitThread(sender, &send_status);
    SDL_DestroyWindow(window);
    SDL_Quit();
    return send_status ? 2 : status;
}
