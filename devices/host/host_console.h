//
//  Pico Logo
//  Copyright 2026 Blair Leduc. See LICENSE for details.
//
//  Defines the host device interface for standard input and output for the Logo interpreter.
//

#pragma once

#include "devices/console.h"

#ifdef __cplusplus
extern "C"
{
#endif

    //
    // Functions to create and destroy a host LogoConsole instance.
    //

    LogoConsole *logo_host_console_create(void);
    void logo_host_console_destroy(LogoConsole *console);

    // Suppress prompts and send diagnostic output to stderr. When stdin is
    // the source stream, reserve it for source and make program input EOF.
    void logo_host_console_set_batch(LogoConsole *console, bool source_stdin);

#ifdef __cplusplus
}
#endif
