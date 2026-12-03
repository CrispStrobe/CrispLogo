// Pico Logo — Copyright 2026 CrispStrobe contributors. See LICENSE.
// Keep the core semantics and parser, but refuse operations outside CL03's
// deliberately small graphics profile. Many inherited optional device ops
// otherwise succeed silently when their callback is absent.
#include "core/primitives.h"
#include <string.h>

static Result unsupported_turtle(Evaluator *eval, int argc, Value *args)
{
    (void)eval; (void)argc; (void)args;
    return result_error(ERR_UNSUPPORTED_ON_DEVICE);
}

static void browser_turtle_register(const char *name, int argc, PrimitiveFunc func)
{
    static const char *const supported[] = {
        "back", "bk", "forward", "fd", "home", "setpos", "setx", "sety",
        "left", "lt", "right", "rt", "setheading", "seth", "heading", "pos",
        "xcor", "ycor", "towards", "pendown", "pd", "penup", "pu", "pen",
        "pencolor", "pc", "setpencolor", "setpc",
        "pensize", "setpensize", "background", "bg", "setbackground", "setbg",
        "hideturtle", "ht", "showturtle", "st", "shownp", "shown?", "clearscreen", "cs",
        "clean", "window", "palette", "setpalette", "restorepalette",
    };
    for (size_t i = 0; i < sizeof supported / sizeof *supported; i++)
        if (!strcmp(name, supported[i]))
        {
            primitive_register(name, argc, func);
            return;
        }
    primitive_register(name, argc, unsupported_turtle);
}

#define primitive_register browser_turtle_register
#include "core/primitives_turtle.c"
#undef primitive_register
