//
//  Pico Logo
//  Copyright 2026 Blair Leduc. See LICENSE for details.
//
//  Main entry point for the host Logo interpreter.
//

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <errno.h>

#include "devices/console.h"
#include "devices/io.h"
#include "devices/storage.h"
#include "devices/host/host_console.h"
#include "devices/host/host_storage.h"
#include "devices/host/host_hardware.h"
#include "devices/host/host_session.h"
#include "core/memory.h"
#include "core/lexer.h"
#include "core/eval.h"
#include "core/error.h"
#include "core/primitives.h"
#include "core/procedures.h"
#include "core/repl.h"
#include "core/variables.h"

static void usage(FILE *stream)
{
    fputs("Usage: logo [--eval SOURCE | --batch | FILE | -- FILE]\n"
          "       logo --help\n"
          "With no arguments, start the interactive/recovering REPL.\n"
          "Batch modes stop at the first error and do not load startup.\n"
          "--batch reserves stdin for source; program input is EOF.\n"
          "File and --eval programs read program input from stdin.\n"
          "Exit status: 0 success, 1 execution/source error, 2 usage error.\n",
          stream);
}

static int run_explicit(LogoConsole *console, LogoStorage *storage,
                        LogoHardware *hardware, const char *eval_source,
                        const char *filename, bool source_stdin)
{
    logo_host_console_set_batch(console, source_stdin);
    LogoSessionOptions options = {
        .console = console, .storage = storage, .hardware = hardware,
        .prefix = "./",
    };
    LogoSession *session = logo_session_create(&options);
    if (!session)
    {
        fputs("Failed to create execution session\n", stderr);
        return EXIT_FAILURE;
    }

    int status = EXIT_SUCCESS;
    LogoSessionResult result;
    if (eval_source)
    {
        result = logo_session_eval(session, eval_source, strlen(eval_source), "<eval>");
        status = result.status == LOGO_SESSION_OK ? EXIT_SUCCESS : EXIT_FAILURE;
    }
    else
    {
        FILE *source = source_stdin ? stdin : fopen(filename, "rb");
        if (!source)
        {
            fprintf(stderr, "%s: %s\n", filename, strerror(errno));
            status = EXIT_FAILURE;
        }
        else
        {
            result = logo_session_file(session, source, source_stdin ? "<stdin>" : filename);
            status = result.status == LOGO_SESSION_OK ? EXIT_SUCCESS : EXIT_FAILURE;
            if (!source_stdin && fclose(source) != 0)
            {
                fprintf(stderr, "%s: Error closing source\n", filename);
                status = EXIT_FAILURE;
            }
        }
    }
    logo_session_destroy(session);
    return status;
}

int main(int argc, char **argv)
{
    const char *eval_source = NULL;
    const char *filename = NULL;
    bool source_stdin = false;
    bool batch = argc > 1;

    if (argc == 2 && strcmp(argv[1], "--help") == 0)
    {
        usage(stdout);
        return EXIT_SUCCESS;
    }
    if (argc == 3 && strcmp(argv[1], "--eval") == 0)
        eval_source = argv[2];
    else if (argc == 2 && strcmp(argv[1], "--batch") == 0)
        source_stdin = true;
    else if (argc == 3 && strcmp(argv[1], "--") == 0)
        filename = argv[2];
    else if (argc == 2 && argv[1][0] != '-')
        filename = argv[1];
    else if (argc != 1)
    {
        usage(stderr);
        return 2;
    }

    // Initialise the console for I/O
    LogoConsole *console = logo_host_console_create();
    if (!console)
    {
        fprintf(stderr, "Failed to create console\n");
        return EXIT_FAILURE;
    }

    // Initialise the storage for file I/O
    LogoStorage *storage = logo_host_storage_create();
    if (!storage)
    {
        fprintf(stderr, "Failed to create storage\n");
        logo_host_console_destroy(console);
        return EXIT_FAILURE;
    }

    // Initialise the hardware (abstraction layer)
    LogoHardware *hardware = logo_host_hardware_create();
    if (!hardware)
    {
        fprintf(stderr, "Failed to create hardware\n");
        logo_host_storage_destroy(storage);
        logo_host_console_destroy(console);
        return EXIT_FAILURE;
    }

    int status = EXIT_SUCCESS;
    if (batch)
    {
        status = run_explicit(console, storage, hardware, eval_source, filename, source_stdin);
    }
    else
    {
        // Initialise the I/O manager
        LogoIO io;
        logo_io_init(&io, console, storage, hardware);
        snprintf(io.prefix, sizeof io.prefix, "%s", "/Logo/");

        // Initialise Logo subsystems
        logo_mem_init();
        primitives_init();
        procedures_init();
        variables_init();
        primitives_set_io(&io);

        // Load startup file if it exists (uses default prefix)
        if (logo_io_file_exists(&io, "startup"))
        {
            Lexer startup_lexer;
            Evaluator startup_eval;
            lexer_init(&startup_lexer, "load \"startup");
            eval_init(&startup_eval, &startup_lexer);
            Result r = eval_instruction(&startup_eval);
            if (r.status == RESULT_ERROR)
            {
                logo_io_write_line(&io, error_format(r));
            }
        }

        // Print welcome banner (suppressed when scripted via a pipe/file)
        if (console->interactive)
        {
            logo_io_write_line(&io, "Copyright 2025-2026 Blair Leduc");
            logo_io_write_line(&io, "Welcome to Pico Logo.");
        }

        // Run the main REPL in a loop (empty prefix for top level)
        // throw "toplevel exits the current REPL, but we restart it
        // Only exit on EOF (Ctrl+D on host)
        while (true)
        {
            ReplState repl;
            if (!repl_init(&repl, &io, REPL_FLAGS_FULL, ""))
            {
                logo_io_write_line(&io, "Out of memory");
                break;
            }
            Result r = repl_run(&repl);
            repl_cleanup(&repl);

            // Exit on EOF, restart on throw "toplevel or other
            if (r.status == RESULT_EOF)
            {
                break;
            }
            // Otherwise (throw "toplevel), just restart the REPL
            // Workspace is preserved
        }

        logo_io_cleanup(&io);
        primitives_set_io(NULL);
    }

    // Cleanup
    logo_host_hardware_destroy(hardware);
    logo_host_storage_destroy(storage);
    logo_host_console_destroy(console);

    if (batch && (fflush(stdout) != 0 || ferror(stdout)))
    {
        fputs("logo: Error writing program output\n", stderr);
        status = EXIT_FAILURE;
    }
    return status;
}
