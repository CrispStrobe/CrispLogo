// Copyright 2026 CrispStrobe contributors. See LICENSE for details.
#pragma once

#include <SDL.h>
#include <stdio.h>

// The caller owns SDL, the window and both streams. All window operations and
// Logo sessions run on this thread. F5 reopens the source file from disk.
int logo_sdl_run_file(SDL_Window *window, const char *filename,
                      FILE *output, FILE *errors);
