//
//  Pico Logo
//  Copyright 2026 CrispStrobe contributors. See LICENSE for details.
//
//  Batch source uses the existing lexer and procedure-definition helpers,
//  but does not enter the recovering, interactive REPL.
//

#include "host_batch.h"
#include "core/error.h"
#include "core/eval.h"
#include "core/primitives.h"
#include "core/procedures.h"
#include "core/repl.h"

#include <stdlib.h>
#include <string.h>

typedef struct
{
    LogoIO *io;
    FILE *file;
    const char *text;
    size_t remaining;
    const char *name;
    size_t line;
} BatchSource;

static int source_get_char(BatchSource *source)
{
    if (source->file)
        return fgetc(source->file);
    if (source->remaining == 0) return EOF;
    source->remaining--;
    return (unsigned char)*source->text++;
}

static int batch_error_detail(const BatchSource *source, size_t line,
                              const char *message, const char *detail)
{
    LogoIO *io = source->io;
    LogoStream *error = io->console && io->console->error_output.ops
        ? &io->console->error_output : io->writer;
    char location[32];
    snprintf(location, sizeof location, ":%zu: ", line);
    logo_stream_write(error, source->name);
    logo_stream_write(error, location);
    logo_stream_write(error, message);
    if (detail) logo_stream_write(error, detail);
    logo_stream_write(error, "\n");
    logo_stream_flush(error);
    return EXIT_FAILURE;
}

static int batch_error(const BatchSource *source, size_t line, const char *message)
{
    return batch_error_detail(source, line, message, NULL);
}

// Returns 1 for a complete line, 0 at clean EOF, -1 after a diagnostic.
// Do not use fgets/strlen: those can hide an embedded NUL or a split line.
static int source_read_line(BatchSource *source, char *line, size_t capacity)
{
    size_t length = 0;
    source->line++;
    if (logo_io_check_user_interrupt(source->io))
    {
        batch_error(source, source->line, "Stopped!");
        return -1;
    }
    for (;;)
    {
        int ch = source_get_char(source);
        if (ch == EOF)
        {
            if (source->file && ferror(source->file))
            {
                batch_error(source, source->line, "Error reading source");
                return -1;
            }
            if (length == 0)
                return 0;
            break;
        }
        if (ch == '\n')
            break;
        if (ch == 0)
        {
            batch_error(source, source->line, "NUL byte in source");
            return -1;
        }
        if (length == capacity - 1)
        {
            // A CRLF terminator does not count towards the source-line limit.
            if (ch == '\r')
            {
                ch = source_get_char(source);
                if (ch == '\n' || (ch == EOF &&
                    (!source->file || !ferror(source->file))))
                    break;
            }
            batch_error(source, source->line, "Source line too long");
            return -1;
        }
        line[length++] = (char)ch;
    }
    if (length > 0 && line[length - 1] == '\r')
        length--;
    line[length] = '\0';
    return 1;
}

// Parentheses inside lists are data. The lexer already handles comments,
// quoted words and escaped delimiters, so only structural tokens count here.
static const char *scan_nesting(const char *line, int *brackets, int *parens)
{
    Lexer lexer;
    lexer_init(&lexer, line);
    for (Token t = lexer_next_token(&lexer); t.type != TOKEN_EOF;
         t = lexer_next_token(&lexer))
    {
        switch (t.type)
        {
        case TOKEN_LEFT_BRACKET:
            (*brackets)++;
            break;
        case TOKEN_RIGHT_BRACKET:
            if (*brackets == 0)
                return "] without [";
            (*brackets)--;
            break;
        case TOKEN_LEFT_PAREN:
            if (*brackets == 0)
                (*parens)++;
            break;
        case TOKEN_RIGHT_PAREN:
            if (*brackets == 0)
            {
                if (*parens == 0)
                    return ") without (";
                (*parens)--;
            }
            break;
        case TOKEN_ERROR:
            return "Invalid source token";
        default:
            break;
        }
    }
    return NULL;
}

static int evaluate_source(BatchSource *source, const char *text, size_t start_line)
{
    Lexer lexer;
    Evaluator eval;
    lexer_init(&lexer, text);
    eval_init(&eval, &lexer);
    eval_set_frames(&eval, proc_get_frame_stack());

    while (!eval_at_end(&eval))
    {
        Result r = eval_instruction(&eval);
        if (r.status == RESULT_NONE)
            continue;
        if (r.status == RESULT_ERROR)
            return batch_error(source, start_line, error_format(r));
        if (r.status == RESULT_THROW)
        {
            return batch_error_detail(source, start_line,
                                      "Can't find a catch for ", result_get_throw_tag(r));
        }
        if (r.status == RESULT_OK)
        {
            return batch_error_detail(source, start_line,
                                      "I don't know what to do with ", value_to_string(r.value));
        }
        return batch_error(source, start_line,
                           "Unexpected control transfer in batch execution");
    }
    return EXIT_SUCCESS;
}

static int run_batch(LogoIO *io, BatchSource *source)
{
    char line[REPL_MAX_LINE_LENGTH];
    char *buffer = malloc(REPL_MAX_PROC_BUFFER);
    if (!buffer)
        return batch_error(source, 1, "Out of memory");

    size_t length = 0;
    size_t start_line = 1;
    int brackets = 0, parens = 0;
    bool procedure = false;
    int status = EXIT_SUCCESS;
    int read_status;

    while ((read_status = source_read_line(source, line, sizeof line)) > 0)
    {
        if (length == 0)
        {
            start_line = source->line;
            procedure = repl_line_starts_with_to(line);
            if (procedure)
            {
                Result title = proc_validate_title(line);
                if (title.status == RESULT_ERROR)
                {
                    status = batch_error(source, start_line, error_format(title));
                    break;
                }
            }
        }

        const char *syntax_error = scan_nesting(line, &brackets, &parens);
        if (syntax_error)
        {
            status = batch_error(source, source->line, syntax_error);
            break;
        }

        if (procedure && brackets == 0 && parens == 0)
        {
            ProcDefStatus def = repl_proc_def_append(buffer, REPL_MAX_PROC_BUFFER,
                                                     &length, line);
            if (def == PROC_DEF_OVERFLOW)
            {
                status = batch_error(source, source->line, "Procedure too long");
                break;
            }
            if (def == PROC_DEF_COMPLETE)
            {
                Result r = proc_define_from_text(buffer);
                if (r.status == RESULT_ERROR)
                {
                    status = batch_error(source, start_line, error_format(r));
                    break;
                }
                length = 0;
                procedure = false;
            }
            continue;
        }

        size_t line_length = strlen(line);
        // Leave the same closing-END reserve used by repl_proc_def_append.
        size_t reserve = procedure ? 5 : 2;
        if (length + line_length + reserve > REPL_MAX_PROC_BUFFER)
        {
            status = batch_error(source, source->line,
                                 procedure ? "Procedure too long" : "Expression too long");
            break;
        }
        memcpy(buffer + length, line, line_length);
        length += line_length;
        buffer[length++] = '\n';
        buffer[length] = '\0';

        if (!procedure && brackets == 0 && parens == 0)
        {
            status = evaluate_source(source, buffer, start_line);
            if (status != EXIT_SUCCESS)
                break;
            length = 0;
        }
    }

    if (read_status < 0)
        status = EXIT_FAILURE;
    else if (status == EXIT_SUCCESS && length != 0)
        status = batch_error(source, start_line, procedure
                             ? "Unfinished procedure definition (missing END)"
                             : "Unfinished list or parenthesized expression");

    logo_io_flush(io);
    free(buffer);
    return status;
}

int logo_host_batch_file(LogoIO *io, FILE *file, const char *name)
{
    BatchSource source = {.io = io, .file = file, .name = name};
    return run_batch(io, &source);
}

int logo_host_batch_eval(LogoIO *io, const char *text)
{
    return logo_host_batch_eval_n(io, text, strlen(text), "<eval>");
}

int logo_host_batch_eval_n(LogoIO *io, const char *text, size_t length, const char *name)
{
    BatchSource source = {.io = io, .text = text, .remaining = length, .name = name};
    return run_batch(io, &source);
}
