// Copyright 2026 Pico Logo fork contributors. See LICENSE (MIT).
#define _POSIX_C_SOURCE 200809L
#include "compiler.h"

#include <errno.h>
#include <stdlib.h>
#include <string.h>
#ifdef _WIN32
#include <fcntl.h>
#include <io.h>
#include <sys/stat.h>
#include <wchar.h>
#include <windows.h>

typedef wchar_t PathChar;
#define PATH_LITERAL(s) L##s
#define path_compare wcscmp
#else
#include <sys/stat.h>
#include <unistd.h>

typedef char PathChar;
#define PATH_LITERAL(s) s
#define path_compare strcmp
#endif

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

#ifdef _WIN32
// Keep command-line paths in their original UTF-16. Only diagnostic and
// generated C source labels use UTF-8, independent of the active code page.
static char *utf8_label(const wchar_t *path)
{
    int size = WideCharToMultiByte(CP_UTF8, WC_ERR_INVALID_CHARS, path, -1, NULL, 0, NULL, NULL);
    if (!size) return NULL;
    char *label = malloc((size_t)size);
    if (label && !WideCharToMultiByte(CP_UTF8, WC_ERR_INVALID_CHARS, path, -1, label, size, NULL, NULL)) {
        free(label);
        return NULL;
    }
    return label;
}

static bool output_allowed(FILE *input, const wchar_t *output, const char *label)
{
    HANDLE handle = CreateFileW(output, FILE_READ_ATTRIBUTES,
        FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE, NULL, OPEN_EXISTING,
        FILE_FLAG_BACKUP_SEMANTICS, NULL);
    if (handle == INVALID_HANDLE_VALUE) {
        DWORD error = GetLastError();
        if (error == ERROR_FILE_NOT_FOUND) return true;
        fprintf(stderr, "%s: cannot inspect output (Windows error %lu)\n", label, error);
        return false;
    }
    // Follow links and compare the underlying file IDs. CRT stat on Windows
    // cannot identify hard links: its inode member is always zero.
    BY_HANDLE_FILE_INFORMATION src, dst;
    HANDLE source = (HANDLE)_get_osfhandle(_fileno(input));
    bool ok = false;
    if (GetFileType(handle) != FILE_TYPE_DISK) {
        fprintf(stderr, "%s: output must be a regular file\n", label);
    } else if (!GetFileInformationByHandle(handle, &dst) || !GetFileInformationByHandle(source, &src)) {
        fprintf(stderr, "%s: cannot compare files (Windows error %lu)\n", label, GetLastError());
    } else if (dst.dwFileAttributes & FILE_ATTRIBUTE_DIRECTORY) {
        fprintf(stderr, "%s: output must be a regular file\n", label);
    } else if (src.dwVolumeSerialNumber == dst.dwVolumeSerialNumber &&
               src.nFileIndexHigh == dst.nFileIndexHigh && src.nFileIndexLow == dst.nFileIndexLow) {
        fprintf(stderr, "%s: output names the input file\n", label);
    } else {
        ok = true;
    }
    CloseHandle(handle);
    return ok;
}

static FILE *open_temp(const wchar_t *output, wchar_t **temp)
{
    // Create beside the destination so replacement is a same-volume rename.
    // _O_EXCL refuses stale names and races; no existing file is truncated.
    size_t capacity = wcslen(output) + 32;
    *temp = malloc(capacity * sizeof **temp);
    if (!*temp) return NULL;
    for (unsigned attempt = 0; attempt < 256; ++attempt) {
        swprintf(*temp, capacity, L"%ls.tmp.%lu.%u", output, GetCurrentProcessId(), attempt);
        int fd = _wopen(*temp, _O_WRONLY | _O_CREAT | _O_EXCL | _O_BINARY | _O_NOINHERIT,
                       _S_IREAD | _S_IWRITE);
        if (fd >= 0) {
            FILE *stream = _fdopen(fd, "wb");
            if (!stream) {
                int error = errno;
                _close(fd);
                _wremove(*temp);
                errno = error;
            }
            return stream;
        }
        if (errno != EEXIST) break;
    }
    return NULL;
}
#else
static bool output_allowed(FILE *source, const char *output, const char *label)
{
    struct stat input, st;
    if (fstat(fileno(source), &input) != 0) {
        perror("logoc: input file identity");
        return false;
    }
    if (stat(output, &st) != 0) {
        if (errno == ENOENT) return true;
        perror(label);
        return false;
    }
    if (st.st_dev == input.st_dev && st.st_ino == input.st_ino) {
        fprintf(stderr, "%s: output names the input file\n", label);
        return false;
    }
    if (!S_ISREG(st.st_mode)) {
        fprintf(stderr, "%s: output must be a regular file\n", label);
        return false;
    }
    return true;
}

static FILE *open_temp(const char *output, char **temp)
{
    const char suffix[] = ".tmp.XXXXXX";
    *temp = malloc(strlen(output) + sizeof suffix);
    if (!*temp) return NULL;
    strcpy(*temp, output);
    strcat(*temp, suffix);
    int fd = mkstemp(*temp);
    if (fd < 0) return NULL;
    FILE *stream = fdopen(fd, "wb");
    if (!stream) {
        int error = errno;
        close(fd);
        unlink(*temp);
        errno = error;
    }
    return stream;
}
#endif

typedef enum { TARGET_C99, TARGET_C89, TARGET_MCS51, TARGET_JS } Target;

static bool publish(const LcProgram *program, const char *filename,
                    const PathChar *output, const char *output_label, Target target)
{
    if (target != TARGET_C89 && target != TARGET_MCS51) {
        for (int i = 1; i <= program->node_count; ++i) {
            const LcNode *node = &program->nodes[i];
            if (node->op == LC_CIRCUIT) {
                fprintf(stderr, "%s:%u:%u: CLCIRCUIT requires the compact C89 or MCS-51 profile\n",
                        filename, node->line, node->column);
                return false;
            }
        }
    }
    PathChar *temp;
    FILE *stream = open_temp(output, &temp);
    if (!stream) {
        perror(output_label);
        free(temp);
        return false;
    }
    bool ok;
    if (target == TARGET_JS) ok = lc_emit_js(stream, program, filename, stderr);
    else if (target == TARGET_MCS51) ok = lc_emit_mcs51(stream, program, filename, stderr);
    else if (target == TARGET_C89) ok = lc_emit_compact(stream, program, filename, stderr);
    else ok = lc_emit(stream, program, filename);
    bool write_error = ferror(stream) != 0;
    if (fclose(stream) != 0) write_error = true;
    if (write_error) {
        fprintf(stderr, "%s: unable to write generated program\n", output_label);
        ok = false;
    }
#ifdef _WIN32
    if (ok && !MoveFileExW(temp, output, MOVEFILE_REPLACE_EXISTING)) {
        fprintf(stderr, "%s: cannot replace output (Windows error %lu)\n", output_label, GetLastError());
        ok = false;
    }
    if (!ok) _wremove(temp);
#else
    if (ok && rename(temp, output) != 0) {
        perror(output_label);
        ok = false;
    }
    if (!ok) unlink(temp);
#endif
    free(temp);
    return ok;
}

static int compile_file(const PathChar *source_path, const char *source_label,
                        const PathChar *output_path, const char *output_label, Target target)
{
#ifdef _WIN32
    FILE *input = _wfopen(source_path, L"rb");
#else
    FILE *input = fopen(source_path, "rb");
#endif
    if (!input) {
        perror(source_label);
        return 1;
    }
    char *source = malloc(LC_MAX_SOURCE + 1);
    LcProgram *program = calloc(1, sizeof *program);
    bool ok = source && program;
    if (!ok) perror("logoc");
    if (ok) ok = read_program(input, source_label, source) &&
                 output_allowed(input, output_path, output_label);
    fclose(input);
    if (ok) ok = lc_parse(program, source, source_label, stderr) &&
                 publish(program, source_label, output_path, output_label, target);
    free(source);
    free(program);
    return ok ? 0 : 1;
}

#ifdef _WIN32
int wmain(int argc, wchar_t **argv)
#else
int main(int argc, char **argv)
#endif
{
    const char *usage = "usage: logoc [--target c99|c89|mcs51|js] SOURCE.lgo -o OUTPUT\n";
    if (argc == 2 && path_compare(argv[1], PATH_LITERAL("--help")) == 0) {
        fputs(usage, stdout);
        return 0;
    }
    Target target = TARGET_C99;
    if (argc == 6 && path_compare(argv[1], PATH_LITERAL("--target")) == 0) {
        if (path_compare(argv[2], PATH_LITERAL("c89")) == 0) target = TARGET_C89;
        else if (path_compare(argv[2], PATH_LITERAL("mcs51")) == 0) target = TARGET_MCS51;
        else if (path_compare(argv[2], PATH_LITERAL("js")) == 0) target = TARGET_JS;
        else if (path_compare(argv[2], PATH_LITERAL("c99")) != 0) {
            fputs(usage, stderr);
            return 2;
        }
        argv += 2;
        argc -= 2;
    }
    if (argc != 4 || path_compare(argv[2], PATH_LITERAL("-o")) != 0) {
        fputs(usage, stderr);
        return 2;
    }
#ifdef _WIN32
    char *source_label = utf8_label(argv[1]);
    char *output_label = utf8_label(argv[3]);
    int status = 1;
    if (source_label && output_label)
        status = compile_file(argv[1], source_label, argv[3], output_label, target);
    else
        fputs("logoc: unable to convert a file name to UTF-8\n", stderr);
    free(source_label);
    free(output_label);
    return status;
#else
    return compile_file(argv[1], argv[1], argv[3], argv[3], target);
#endif
}
