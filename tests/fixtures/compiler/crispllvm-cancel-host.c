// Copyright 2026 CrispStrobe contributors. MIT; see LICENSE.
#define LOGO_NO_MAIN
#include "program.c"

typedef struct { unsigned polls; bool stop; char output[32]; size_t used; } Probe;

static bool write_text(void *context, const char *text, size_t length)
{
    Probe *probe = context;
    if (length >= sizeof(probe->output) - probe->used) return false;
    memcpy(probe->output + probe->used, text, length);
    probe->used += length;
    probe->output[probe->used] = '\0';
    return true;
}

static bool cancel(void *context)
{
    Probe *probe = context;
    return ++probe->polls >= 8 && probe->stop;
}

int main(void)
{
    Probe probe = {.stop = true};
    LogoHost host = {.context = &probe, .write = write_text, .cancelled = cancel};
    if (logo_run(&host) != 2 || strcmp(probe.output, "start\n")) return 1;
    puts("cancelled");
    memset(&probe, 0, sizeof(probe));
    if (logo_run(&host) != 0 || strcmp(probe.output, "start\ndone\n")) return 1;
    puts("restarted");
    return 0;
}
