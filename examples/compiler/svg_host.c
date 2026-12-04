// Copyright 2026 Pico Logo fork contributors. See LICENSE (MIT).
// Compile with -DLOGO_NO_MAIN -include PROGRAM.c. The program supplies LogoHost.
#include <stdio.h>

static bool write_console(void *ctx, const char *bytes, size_t size)
{
    (void)ctx;
    return fwrite(bytes, 1, size, stderr) == size;
}

static void diagnostic(void *ctx, const char *file, unsigned line,
                       unsigned column, const char *message)
{
    (void)ctx;
    fprintf(stderr, "%s:%u:%u: %s\n", file, line, column, message);
}

static bool draw(void *ctx, const LogoTurtleEvent *event)
{
    FILE *svg = ctx;
    if (event->kind == LOGO_LINE)
        return fprintf(svg, "<line x1=\"%.9g\" y1=\"%.9g\" x2=\"%.9g\" y2=\"%.9g\"/>\n",
                       event->x1, event->y1, event->x2, event->y2) >= 0;
    return true;
}

int main(void)
{
    LogoHost host = { .context = stdout, .write = write_console,
                      .diagnostic = diagnostic, .turtle = draw };
    if (fputs("<svg xmlns=\"http://www.w3.org/2000/svg\" viewBox=\"0 0 640 480\">\n"
              "<g stroke=\"black\" fill=\"none\" transform=\"translate(320 240) scale(1 -1)\">\n",
              stdout) == EOF)
        return 1;
    int result = logo_run(&host);
    if (fputs("</g>\n</svg>\n", stdout) == EOF || fflush(stdout) != 0)
        return 1;
    return result;
}
