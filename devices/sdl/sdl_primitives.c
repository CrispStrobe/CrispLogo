// Pico Logo — Copyright 2026 CrispStrobe contributors. See LICENSE.
// Select the SDL graphics profile while registering the interpreter's normal
// turtle primitives, as the browser host does in devices/wasm/wasm_turtle.c.
#include "core/primitives.h"
#include <string.h>

static Result unsupported_turtle(Evaluator *eval, int argc, Value *args)
{
    UNUSED(eval); UNUSED(argc); UNUSED(args);
    return result_error(ERR_UNSUPPORTED_ON_DEVICE);
}

static void register_sdl_turtle(const char *name, int argc, PrimitiveFunc primitive)
{
    static const char *const supported[] = {
        "back", "bk", "forward", "fd", "home", "setpos", "setx", "sety",
        "left", "lt", "right", "rt", "setheading", "seth", "heading",
        "pos", "xcor", "ycor", "towards", "arc", "window",
        "pendown", "pd", "penerase", "pe", "penreverse", "px", "penup", "pu", "pen",
        "setpc", "setpencolor", "pencolor", "pc", "setpensize", "pensize",
        "setbg", "setbackground", "background", "bg", "setpalette", "palette", "restorepalette",
        "hideturtle", "ht", "showturtle", "st", "shown?", "shownp",
        "clearscreen", "cs", "clean",
    };
    for (size_t i = 0; i < sizeof supported / sizeof *supported; ++i)
    {
        if (strcmp(supported[i], name) == 0)
        {
            primitive_register(name, argc, primitive);
            return;
        }
    }
    primitive_register(name, argc, unsupported_turtle);
}

#define primitive_register register_sdl_turtle
#include "core/primitives_turtle.c"
#undef primitive_register
