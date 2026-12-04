// Copyright 2026 Pico Logo fork contributors. See LICENSE (MIT).
// This C99 runtime is embedded in each generated translation unit.
#ifndef PICO_LOGO_COMPILED_RUNTIME_H
#define PICO_LOGO_COMPILED_RUNTIME_H

#include <float.h>
#include <limits.h>
#include <math.h>
#include <setjmp.h>
#include <stdarg.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#if FLT_RADIX != 2 || FLT_MANT_DIG != 24 || FLT_MAX_EXP != 128 || FLT_MIN_EXP != -125
#error "The Logo numeric profile requires binary32 float"
#endif

typedef struct {
    void *context;
    bool (*write)(void *, const char *, size_t);
    bool (*cancelled)(void *);
    void (*diagnostic)(void *, const char *, unsigned, unsigned, const char *);
} LogoHost;

int logo_run(const LogoHost *host);

typedef enum { LG_NO_OUTPUT, LG_EMPTY, LG_NUMBER, LG_WORD } LgKind;
typedef struct {
    LgKind kind;
    float number;
    const char *word;
} LgValue;

typedef struct { const char *name; LgValue value; } LgBinding;
typedef struct LgFrame {
    struct LgFrame *caller;
    LgBinding *cells;
    unsigned count, capacity, depth;
    const char *procedure;
} LgFrame;

typedef struct {
    const LogoHost *host;
    const char *file;
    const char *procedure;
    unsigned line, column;
    jmp_buf escape;
} LgRun;

enum { LG_MAX_GLOBALS = 254, LG_MAX_LOCALS = 128, LG_MAX_FRAMES = 32 };

static inline LgValue lg_num(float n) { return (LgValue){ LG_NUMBER, n, NULL }; }
static inline LgValue lg_word(const char *s) { return (LgValue){ LG_WORD, 0, s }; }
static inline LgValue lg_none(void) { return (LgValue){ LG_NO_OUTPUT, 0, NULL }; }
static inline LgValue lg_empty(void) { return (LgValue){ LG_EMPTY, 0, NULL }; }

static inline void lg_at(LgRun *run, const LgFrame *frame, unsigned line, unsigned column)
{
    run->procedure = frame->procedure;
    run->line = line;
    run->column = column;
}

static inline void lg_fail(LgRun *run, const char *format, ...)
{
    char message[512];
    va_list ap;
    va_start(ap, format);
    vsnprintf(message, sizeof message, format, ap);
    va_end(ap);
    size_t used = strlen(message);
    if (run->procedure)
        snprintf(message + used, sizeof message - used, " in %s", run->procedure);
    if (run->host->diagnostic)
        run->host->diagnostic(run->host->context, run->file, run->line, run->column, message);
    longjmp(run->escape, 1);
}

static inline void lg_poll(LgRun *run)
{
    if (run->host->cancelled && run->host->cancelled(run->host->context)) {
        if (run->host->diagnostic)
            run->host->diagnostic(run->host->context, run->file, run->line, run->column, "Stopped!");
        longjmp(run->escape, 2);
    }
}

static inline const char *lg_text(LgValue v, char digits[32])
{
    if (v.kind == LG_WORD) return v.word;
    if (v.kind == LG_NUMBER) {
        logo_format_number(digits, 32, v.number);
        return digits;
    }
    return "";
}

static inline void lg_print(LgRun *run, LgValue v)
{
    char digits[32];
    const char *s = lg_text(v, digits);
    if (!run->host->write || !run->host->write(run->host->context, s, strlen(s)) ||
        !run->host->write(run->host->context, "\n", 1))
        lg_fail(run, "Output failed");
}

static inline unsigned char lg_fold(unsigned char c)
{
    return c >= 'A' && c <= 'Z' ? (unsigned char)(c + ('a' - 'A')) : c;
}

static inline bool lg_same_word(const char *a, const char *b)
{
    while (*a && lg_fold((unsigned char)*a) == lg_fold((unsigned char)*b)) {
        a++;
        b++;
    }
    return lg_fold((unsigned char)*a) == lg_fold((unsigned char)*b);
}

static inline LgBinding *lg_find(LgFrame *frame, const char *name)
{
    for (unsigned i = 0; i < frame->count; i++)
        if (strcmp(frame->cells[i].name, name) == 0) return &frame->cells[i];
    return NULL;
}

static inline LgBinding *lg_local(LgRun *run, LgFrame *frame, const char *name)
{
    LgBinding *cell = lg_find(frame, name);
    if (cell) return cell;
    if (frame->count == frame->capacity) lg_fail(run, "Out of space");
    cell = &frame->cells[frame->count++];
    cell->name = name;
    cell->value = lg_empty();
    return cell;
}

static inline LgValue lg_get(LgRun *run, LgFrame *frame, const char *name)
{
    for (; frame; frame = frame->caller) {
        LgBinding *cell = lg_find(frame, name);
        if (cell) {
            if (cell->value.kind == LG_EMPTY && !frame->caller) break;
            return cell->value;
        }
    }
    lg_fail(run, "%s has no value", name);
    return lg_empty();
}

static inline void lg_make(LgRun *run, LgFrame *frame, const char *name, LgValue v)
{
    for (;;) {
        LgBinding *cell = lg_find(frame, name);
        if (cell) { cell->value = v; return; }
        if (!frame->caller) break;
        frame = frame->caller;
    }
    lg_local(run, frame, name)->value = v;
}

static inline bool lg_digit(char c) { return c >= '0' && c <= '9'; }

// Gate strtof on the interpreter's decimal grammar. Negative-exponent N words
// use a sequence of binary32 divisions, as in core/value.c.
static inline bool lg_as_number(LgValue v, float *out)
{
    if (v.kind == LG_NUMBER) { *out = v.number; return true; }
    if (v.kind != LG_WORD) return false;
    const char *s = v.word, *p = s;
    if (*p == '+' || *p == '-') p++;
    bool digits = lg_digit(*p);
    while (lg_digit(*p)) p++;
    if (*p == '.') {
        p++;
        digits = digits || lg_digit(*p);
        while (lg_digit(*p)) p++;
    }
    if (!digits) return false;
    bool negative_exp = *p == 'n' || *p == 'N';
    if (negative_exp || *p == 'e' || *p == 'E') {
        p++;
        if (!negative_exp && (*p == '+' || *p == '-')) p++;
        if (!lg_digit(*p)) return false;
        unsigned exp = 0;
        while (lg_digit(*p)) {
            if (exp < 45) exp = exp * 10 + (unsigned)(*p - '0');
            p++;
        }
        if (*p) return false;
        if (negative_exp) {
            float result = strtof(s, NULL);
            for (unsigned i = 0; i < exp && i < 45; i++) result /= 10.0f;
            *out = result;
            return true;
        }
    }
    if (*p) return false;
    *out = strtof(s, NULL);
    return true;
}

static inline float lg_numeric(LgRun *run, const char *op, LgValue v)
{
    char digits[32];
    float n;
    if (!lg_as_number(v, &n)) lg_fail(run, "%s doesn't like %s as input", op, lg_text(v, digits));
    return n;
}

static inline bool lg_truth(LgRun *run, LgValue v)
{
    if (v.kind == LG_WORD) {
        if (lg_same_word(v.word, "true")) return true;
        if (lg_same_word(v.word, "false")) return false;
    }
    char digits[32];
    lg_fail(run, "%s is not true or false", lg_text(v, digits));
    return false;
}

static inline LgValue lg_bool(bool value) { return lg_word(value ? "true" : "false"); }

static inline LgValue lg_equal(LgValue a, LgValue b)
{
    if (a.kind == LG_WORD && b.kind == LG_WORD) return lg_bool(lg_same_word(a.word, b.word));
    float left, right;
    return lg_bool(lg_as_number(a, &left) && lg_as_number(b, &right) && left == right);
}

static inline LgValue lg_divide(LgRun *run, float a, float b)
{
    if (b == 0.0f) lg_fail(run, "Can't divide by zero");
    return lg_num(a / b);
}

static inline int lg_count(LgRun *run, LgValue v)
{
    float n = lg_numeric(run, "repeat", v);
    if (!isfinite(n) || (double)n > (double)INT_MAX || (double)n < (double)INT_MIN)
        lg_fail(run, "REPEAT count outside compiled integer range");
    return (int)n;
}

static inline void lg_unused(LgRun *run, LgValue v)
{
    if (v.kind != LG_NO_OUTPUT) {
        char digits[32];
        lg_fail(run, "I don't know what to do with %s", lg_text(v, digits));
    }
}

#ifndef LOGO_NO_MAIN
static bool lg_console_write(void *ctx, const char *data, size_t size)
{
    (void)ctx;
    return fwrite(data, 1, size, stdout) == size;
}

static void lg_console_error(void *ctx, const char *file, unsigned line, unsigned column, const char *message)
{
    (void)ctx;
    fprintf(stderr, "%s:%u:%u: %s\n", file, line, column, message);
}

int main(void)
{
    LogoHost host = { NULL, lg_console_write, NULL, lg_console_error };
    int status = logo_run(&host);
    return fflush(stdout) == 0 ? status : EXIT_FAILURE;
}
#endif
#endif
