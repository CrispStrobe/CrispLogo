//
//  Pico Logo
//  Copyright 2026 CrispStrobe contributors. See LICENSE for details.
//
//  Explicit, fail-fast host source execution. Runtime input stays in LogoIO;
//  the source reader never replaces it with a file or expression.
//

#pragma once

#include <stdio.h>
#include "devices/io.h"

int logo_host_batch_file(LogoIO *io, FILE *file, const char *name);
int logo_host_batch_eval(LogoIO *io, const char *text);

// Length-counted input detects embedded NUL bytes instead of truncating source.
int logo_host_batch_eval_n(LogoIO *io, const char *text, size_t length, const char *name);
