//
//  Counted line input shared by the native file and console adapters.
//

#pragma once

#include "../stream.h"
#include <limits.h>
#include <stdio.h>

// Include LF in the count so a seekable reader can advance by the bytes consumed.
// A NUL in the input counts as data. Only the extra terminator is outside the count.
static inline int host_stdio_read_line(FILE *input, LogoStream *stream, char *buffer, size_t size)
{
    if (size < 2 || size > INT_MAX)
    {
        return LOGO_STREAM_EOF;
    }

    size_t len = 0;
    while (len < size - 1)
    {
        int ch = fgetc(input);
        if (ch == EOF)
        {
            if (ferror(input)) return LOGO_STREAM_EOF;
            break;
        }
        buffer[len++] = (char)ch;
        if (ch == '\n') break;
    }
    buffer[len] = '\0';
    stream->line_continues = len == size - 1 && buffer[len - 1] != '\n';
    return len == 0 ? LOGO_STREAM_EOF : (int)len;
}
