#include "devices/host/host_session.h"

int run_logo_examples(LogoConsole *console, LogoHardware *hardware,
                      LogoStorage *storage)
{
    LogoSessionOptions options = {
        .console = console,
        .hardware = hardware,
        .storage = storage,             /* NULL supplies no filesystem. */
        .max_polls = 1000000,
        .max_output_bytes = 65536,
    };
    LogoSession *session = logo_session_create(&options);
    if (!session)
        return 1;

    const char first[] = "make \"answer 42\nprint :answer\n";
    const char second[] = "print name? \"answer\n";
    LogoSessionResult result = logo_session_eval(
        session, first, sizeof first - 1, "first.logo");
    if (result.status == LOGO_SESSION_OK)
        result = logo_session_eval(
            session, second, sizeof second - 1, "second.logo");

    bool destroyed = logo_session_destroy(session);
    return result.status == LOGO_SESSION_OK && destroyed ? 0 : 1;
}
