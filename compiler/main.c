// Copyright 2026 Pico Logo fork contributors. See LICENSE (MIT).
#define _POSIX_C_SOURCE 200809L
#include "compiler.h"

#include <errno.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>

static bool read_program(FILE *input, const char *name, char *source)
{
    size_t size = fread(source, 1, LC_MAX_SOURCE + 1, input);
    if (ferror(input)) {
        perror(name);
        return false;
    }
    if (size > LC_MAX_SOURCE) {
        fprintf(stderr, "%s: source exceeds %d bytes\n", name, LC_MAX_SOURCE);
        return false;
    }
    const char *nul = memchr(source, '\0', size);
    if (nul) {
        unsigned line = 1, column = 1;
        for (const char *p = source; p < nul; ++p) {
            if (*p == '\n') {
                ++line;
                column = 1;
            } else {
                ++column;
            }
        }
        fprintf(stderr, "%s:%u:%u: NUL byte in Logo source\n", name, line, column);
        return false;
    }
    source[size] = '\0';
    return true;
}

static bool output_allowed(const struct stat *input, const char *output)
{
    struct stat st;
    if (stat(output, &st) != 0) {
        if (errno == ENOENT) return true;
        perror(output);
        return false;
    }
    if (st.st_dev == input->st_dev && st.st_ino == input->st_ino) {
        fprintf(stderr, "%s: output names the input file\n", output);
        return false;
    }
    if (!S_ISREG(st.st_mode)) {
        fprintf(stderr, "%s: output must be a regular file\n", output);
        return false;
    }
    return true;
}

static bool publish(const LcProgram *program, const char *filename,
                    const char *output, bool compact)
{
    const char suffix[] = ".tmp.XXXXXX";
    char *temp = malloc(strlen(output) + sizeof suffix);
    if (!temp) {
        perror("logoc");
        return false;
    }
    strcpy(temp, output);
    strcat(temp, suffix);
    int fd = mkstemp(temp);
    if (fd < 0) {
        perror(output);
        free(temp);
        return false;
    }
    FILE *stream = fdopen(fd, "wb");
    bool ok = false;
    if (stream) {
        ok = compact ? lc_emit_compact(stream, program, filename, stderr)
                     : lc_emit(stream, program, filename);
        bool write_error = ferror(stream) != 0;
        if (fclose(stream) != 0) write_error = true;
        if (write_error) {
            fprintf(stderr, "%s: unable to write generated C\n", output);
            ok = false;
        }
    } else {
        perror(temp);
        close(fd);
    }
    if (ok && rename(temp, output) != 0) {
        perror(output);
        ok = false;
    }
    if (!ok) unlink(temp);
    free(temp);
    return ok;
}

int main(int argc, char **argv)
{
    const char *usage = "usage: logoc [--target c99|c89] SOURCE.lgo -o PROGRAM.c\n";
    if (argc == 2 && strcmp(argv[1], "--help") == 0) {
        fputs(usage, stdout);
        return 0;
    }
    bool compact = false;
    if (argc >= 3 && strcmp(argv[1], "--target") == 0) {
        compact = strcmp(argv[2], "c89") == 0;
        if (!compact && strcmp(argv[2], "c99") != 0) {
            fputs(usage, stderr);
            return 2;
        }
        argv += 2;
        argc -= 2;
    }
    if (argc != 4 || strcmp(argv[2], "-o") != 0) {
        fputs(usage, stderr);
        return 2;
    }
    FILE *input = fopen(argv[1], "rb");
    if (!input) {
        perror(argv[1]);
        return 1;
    }
    struct stat st;
    if (fstat(fileno(input), &st) != 0) {
        perror(argv[1]);
        fclose(input);
        return 1;
    }
    char *source = malloc(LC_MAX_SOURCE + 1);
    LcProgram *program = calloc(1, sizeof *program);
    bool ok = source && program;
    if (!ok) perror("logoc");
    if (ok) ok = read_program(input, argv[1], source);
    fclose(input);
    if (ok) ok = output_allowed(&st, argv[3]) &&
                 lc_parse(program, source, argv[1], stderr) &&
                 publish(program, argv[1], argv[3], compact);
    free(source);
    free(program);
    return ok ? 0 : 1;
}
