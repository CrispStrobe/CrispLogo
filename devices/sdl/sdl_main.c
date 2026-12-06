// Copyright 2026 CrispStrobe contributors. See LICENSE for details.
#include "sdl_app.h"

#include <stdlib.h>
#include <string.h>

static void usage(FILE *out)
{
    fputs("Usage: logo-sdl FILE\n"
          "Type program input in the graphics window. Enter submits a line,\n"
          "Ctrl+D ends input, F5 reloads the file, and Escape closes the window.\n",
          out);
}

int main(int argc, char **argv)
{
    if (argc == 2 && strcmp(argv[1], "--help") == 0)
    {
        usage(stdout);
        return EXIT_SUCCESS;
    }
    if (argc != 2)
    {
        usage(stderr);
        return 2;
    }

    if (SDL_Init(SDL_INIT_VIDEO) != 0)
    {
        fprintf(stderr, "logo-sdl: %s\n", SDL_GetError());
        return EXIT_FAILURE;
    }
    SDL_Window *window = SDL_CreateWindow("CrispLogo", SDL_WINDOWPOS_CENTERED,
        SDL_WINDOWPOS_CENTERED, 640, 480, SDL_WINDOW_RESIZABLE);
    int status = EXIT_FAILURE;
    if (window)
    {
        status = logo_sdl_run_file(window, argv[1], stdout, stderr);
        SDL_DestroyWindow(window);
    }
    else
        fprintf(stderr, "logo-sdl: %s\n", SDL_GetError());
    SDL_Quit();
    return status;
}
