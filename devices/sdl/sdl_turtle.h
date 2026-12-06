// Pico Logo — Copyright 2026 CrispStrobe contributors. See LICENSE.
#pragma once

#include "devices/console.h"
#include <SDL.h>

// The serial interpreter owns one drawing device. The caller owns the window
// and console and detaches the device before destroying either of them.
bool logo_sdl_turtle_attach(LogoConsole *console, SDL_Window *window);
void logo_sdl_turtle_detach(void);
void logo_sdl_turtle_reset(void);
void logo_sdl_turtle_invalidate(void); // Window was exposed or resized.
bool logo_sdl_turtle_present(void);    // Present any pending canvas or pose.
