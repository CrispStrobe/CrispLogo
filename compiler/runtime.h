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

// A generated program may use any subset of these internal helpers or of
// its Logo definitions. Retain warnings in their bodies and at call sites.
#if defined(__GNUC__) || defined(__clang__)
#define LG_INLINE static inline __attribute__((__unused__))
#else
#define LG_INLINE static inline
#endif

#define LOGO_TURTLE_HAS_CLEAR 1

typedef enum { LOGO_LINE, LOGO_POSE, LOGO_CLEAR } LogoTurtleKind;
typedef struct {
    LogoTurtleKind kind;
    float x1, y1, x2, y2, heading;
    bool pen_down, visible;
} LogoTurtleEvent;

typedef struct {
    void *context;
    bool (*write)(void *, const char *, size_t);
    bool (*cancelled)(void *);
    void (*diagnostic)(void *, const char *, unsigned, unsigned, const char *);
    bool (*turtle)(void *, const LogoTurtleEvent *);
} LogoHost;

int logo_run(const LogoHost *host);

typedef enum { LG_NO_OUTPUT, LG_EMPTY, LG_NUMBER, LG_WORD, LG_UNBOUND_GLOBAL, LG_LIST } LgKind;
typedef struct LgValue LgValue;
struct LgValue {
    LgKind kind;
    union {
        float number;
        const char *word;
        const LgValue *list;
    } as;
};

#ifdef LOGO_LITERAL_LISTS
// A terminated array of words and sublists. All arrays have static storage.
enum { LG_TEXT_CAPACITY = 128 };
LG_INLINE LgValue lg_list(const LgValue *items) { return (LgValue){ LG_LIST, { .list = items } }; }
#else
enum { LG_TEXT_CAPACITY = 32 };
#endif

typedef struct { const char *name; LgValue value; } LgBinding;
typedef struct LgFrame {
    struct LgFrame *caller;
    LgBinding *cells;
    unsigned count, capacity, depth;
    const char *procedure;
    unsigned declarations;
} LgFrame;

typedef struct {
    const LogoHost *host;
    const char *file;
    const char *procedure;
    unsigned line, column;
    float x, y, heading;
    bool pen_down, visible;
    jmp_buf escape;
} LgRun;

enum { LG_MAX_GLOBALS = 254, LG_MAX_LOCALS = 128, LG_MAX_FRAMES = 32 };

LG_INLINE LgValue lg_num(float n) { return (LgValue){ LG_NUMBER, { .number = n } }; }
LG_INLINE LgValue lg_word(const char *s) { return (LgValue){ LG_WORD, { .word = s } }; }
LG_INLINE LgValue lg_none(void) { return (LgValue){ .kind = LG_NO_OUTPUT }; }
LG_INLINE LgValue lg_empty(void) { return (LgValue){ .kind = LG_EMPTY }; }

LG_INLINE void lg_at(LgRun *run, const LgFrame *frame, unsigned line, unsigned column)
{
    run->procedure = frame->procedure;
    run->line = line;
    run->column = column;
}

LG_INLINE void lg_fail(LgRun *run, const char *format, ...)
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

LG_INLINE void lg_poll(LgRun *run)
{
    if (run->host->cancelled && run->host->cancelled(run->host->context)) {
        if (run->host->diagnostic)
            run->host->diagnostic(run->host->context, run->file, run->line, run->column, "Stopped!");
        longjmp(run->escape, 2);
    }
}

LG_INLINE void lg_write(LgRun *run, const char *s)
{
    if (!run->host->write || !run->host->write(run->host->context, s, strlen(s)))
        lg_fail(run, "Output failed");
}

#ifdef LOGO_LITERAL_LISTS
// PRINT streams all elements, with brackets only around sublists.
LG_INLINE void lg_print_list(LgRun *run, const LgValue *items)
{
    for (const LgValue *item = items; item->kind != LG_NO_OUTPUT; ++item) {
        if (item != items) lg_write(run, " ");
        if (item->kind == LG_WORD) lg_write(run, item->as.word);
        else {
            lg_write(run, "[");
            lg_print_list(run, item->as.list);
            lg_write(run, "]");
        }
    }
}

// Diagnostics include the outer brackets. The interpreter reserves the last
// two bytes of its 128-byte value buffer for a closing bracket and terminator.
LG_INLINE size_t lg_describe_list(const LgValue *items, char buf[LG_TEXT_CAPACITY], size_t pos)
{
    if (pos == LG_TEXT_CAPACITY - 1) return pos;
    buf[pos++] = '[';
    for (const LgValue *item = items; pos < LG_TEXT_CAPACITY - 2 && item->kind != LG_NO_OUTPUT; ++item) {
        if (item != items) buf[pos++] = ' ';
        if (item->kind == LG_WORD) {
            const char *word = item->as.word;
            while (*word && pos < LG_TEXT_CAPACITY - 2) buf[pos++] = *word++;
        } else {
            pos = lg_describe_list(item->as.list, buf, pos);
        }
    }
    if (pos < LG_TEXT_CAPACITY - 1) buf[pos++] = ']';
    buf[pos] = '\0';
    return pos;
}
#endif

LG_INLINE const char *lg_text(LgValue v, char buf[LG_TEXT_CAPACITY])
{
    if (v.kind == LG_WORD) return v.as.word;
    if (v.kind == LG_NUMBER) {
        logo_format_number(buf, 32, v.as.number);
        return buf;
    }
#ifdef LOGO_LITERAL_LISTS
    if (v.kind == LG_LIST) {
        lg_describe_list(v.as.list, buf, 0);
        return buf;
    }
#endif
    return "";
}

LG_INLINE void lg_print(LgRun *run, LgValue v)
{
#ifdef LOGO_LITERAL_LISTS
    if (v.kind == LG_LIST) lg_print_list(run, v.as.list);
    else
#endif
    {
        char buf[LG_TEXT_CAPACITY];
        lg_write(run, lg_text(v, buf));
    }
    lg_write(run, "\n");
}

LG_INLINE unsigned char lg_fold(unsigned char c)
{
    return c >= 'A' && c <= 'Z' ? (unsigned char)(c + ('a' - 'A')) : c;
}

LG_INLINE bool lg_same_word(const char *a, const char *b)
{
    while (*a && lg_fold((unsigned char)*a) == lg_fold((unsigned char)*b)) {
        a++;
        b++;
    }
    return lg_fold((unsigned char)*a) == lg_fold((unsigned char)*b);
}

LG_INLINE LgBinding *lg_find(LgFrame *frame, const char *name)
{
    for (unsigned i = 0; i < frame->count; i++)
        if (strcmp(frame->cells[i].name, name) == 0) return &frame->cells[i];
    return NULL;
}

LG_INLINE LgBinding *lg_local(LgRun *run, LgFrame *frame, const char *name)
{
    LgBinding *cell = lg_find(frame, name);
    if (cell) return cell;
    if (frame->count == frame->capacity) lg_fail(run, "Out of space");
    cell = &frame->cells[frame->count++];
    cell->name = name;
    cell->value = frame->caller ? lg_empty() : (LgValue){ .kind = LG_UNBOUND_GLOBAL };
    return cell;
}

// A procedure declaration consumes one interpreter frame entry even when
// lookup of the same name still returns its earliest binding. Count executed
// declarations separately from the storage needed for distinct names.
LG_INLINE LgBinding *lg_declare(LgRun *run, LgFrame *frame, const char *name)
{
    if (frame->caller) {
        if (frame->declarations >= LG_MAX_LOCALS) lg_fail(run, "Local declaration limit exceeded");
        frame->declarations++;
    }
    return lg_local(run, frame, name);
}

LG_INLINE LgValue lg_get(LgRun *run, LgFrame *frame, const char *name)
{
    for (; frame; frame = frame->caller) {
        LgBinding *cell = lg_find(frame, name);
        if (cell) {
            if (cell->value.kind == LG_UNBOUND_GLOBAL) break;
            return cell->value;
        }
    }
    lg_fail(run, "%s has no value", name);
    return lg_empty();
}

LG_INLINE void lg_make(LgRun *run, LgFrame *frame, const char *name, LgValue v)
{
    for (;;) {
        LgBinding *cell = lg_find(frame, name);
        if (cell) { cell->value = v; return; }
        if (!frame->caller) break;
        frame = frame->caller;
    }
    lg_local(run, frame, name)->value = v;
}

LG_INLINE bool lg_digit(char c) { return c >= '0' && c <= '9'; }

// Gate strtof on the interpreter's decimal grammar. Negative-exponent N words
// use a sequence of binary32 divisions, as in core/value.c.
LG_INLINE bool lg_as_number(LgRun *run, LgValue v, float *out)
{
    if (v.kind == LG_NUMBER) { *out = v.as.number; return true; }
    if (v.kind != LG_WORD) return false;
    const char *s = v.as.word, *p = s;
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
        const char *exponent = p;
        while (lg_digit(*p)) p++;
        if (*p) return false;
        if (negative_exp) {
            // A literal list can contain arbitrary words. After ITEM extracts
            // one, the interpreter would accumulate its N exponent in an int.
            int exp = 0;
            for (; exponent != p; ++exponent) {
                int digit = *exponent - '0';
                if (exp > (INT_MAX - digit) / 10)
                    lg_fail(run, "N exponent outside native integer range");
                exp = exp * 10 + digit;
            }
            float result = strtof(s, NULL);
            for (int i = 0; i < exp && i < 45; i++) result /= 10.0f;
            *out = result;
            return true;
        }
    }
    if (*p) return false;
    *out = strtof(s, NULL);
    return true;
}

LG_INLINE float lg_numeric(LgRun *run, const char *op, LgValue v)
{
    char buf[LG_TEXT_CAPACITY];
    float n;
    if (!lg_as_number(run, v, &n)) {
        const char *text = lg_text(v, buf);
        if (!op) lg_fail(run, "I don't know what to do with %s", text);
        lg_fail(run, "%s doesn't like %s as input", op, text);
    }
    return n;
}

LG_INLINE bool lg_truth(LgRun *run, LgValue v)
{
    if (v.kind == LG_WORD) {
        if (lg_same_word(v.as.word, "true")) return true;
        if (lg_same_word(v.as.word, "false")) return false;
    }
    lg_fail(run, "if is not true or false");
    return false;
}

LG_INLINE LgValue lg_bool(bool value) { return lg_word(value ? "true" : "false"); }

#ifdef LOGO_LITERAL_LISTS
LG_INLINE bool lg_same_list(const LgValue *a, const LgValue *b)
{
    if (a == b) return true;
    for (; a->kind == b->kind; ++a, ++b) {
        if (a->kind == LG_NO_OUTPUT) return true;
        if (a->kind == LG_WORD) {
            if (!lg_same_word(a->as.word, b->as.word)) return false;
        } else if (!lg_same_list(a->as.list, b->as.list)) {
            return false;
        }
    }
    return false;
}
#endif

LG_INLINE bool lg_equal(LgRun *run, LgValue a, LgValue b)
{
#ifdef LOGO_LITERAL_LISTS
    if (a.kind == LG_LIST && b.kind == LG_LIST) return lg_same_list(a.as.list, b.as.list);
#endif
    if (a.kind == LG_WORD && b.kind == LG_WORD) return lg_same_word(a.as.word, b.as.word);
    if (a.kind != LG_NUMBER && b.kind != LG_NUMBER) return false;
    float left, right;
    return lg_as_number(run, a, &left) && lg_as_number(run, b, &right) && left == right;
}

LG_INLINE bool lg_number_p(LgRun *run, LgValue value)
{
    float number;
    return lg_as_number(run, value, &number);
}

LG_INLINE bool lg_empty_p(LgRun *run, const char *op, LgValue value)
{
    if (value.kind == LG_WORD) return value.as.word[0] == '\0';
    if (value.kind == LG_NUMBER) return false;
    if (value.kind == LG_LIST) return value.as.list[0].kind == LG_NO_OUTPUT;
    lg_fail(run, "%s doesn't like  as input", op);
    return false;
}

LG_INLINE size_t lg_length(LgRun *run, const char *op, LgValue value)
{
    if (value.kind == LG_LIST) {
        size_t count = 0;
        while (value.as.list[count].kind != LG_NO_OUTPUT) count++;
        return count;
    }
    if (value.kind == LG_WORD || value.kind == LG_NUMBER) {
        char buf[LG_TEXT_CAPACITY];
        return strlen(lg_text(value, buf));
    }
    lg_fail(run, "%s doesn't like  as input", op);
    return 0;
}

LG_INLINE LgValue lg_item(LgRun *run, const char *op, LgValue position, LgValue object)
{
    char buf[LG_TEXT_CAPACITY];
    float n = lg_numeric(run, op, position);
    // Match the file interpreter's truncation wherever its cast is defined.
    if (!isfinite(n) || (double)n > (double)INT_MAX || (double)n < (double)INT_MIN)
        lg_fail(run, "ITEM index outside compiled integer range");
    int index = (int)n;
    if (index < 1) lg_fail(run, "%s doesn't like %s as input", op, lg_text(position, buf));
    if (object.kind == LG_LIST) {
        const LgValue *item = object.as.list;
        while (index > 1 && item->kind != LG_NO_OUTPUT) { --index; ++item; }
        if (item->kind == LG_NO_OUTPUT) lg_fail(run, "Too few items in []");
        return *item;
    }
    if (object.kind != LG_WORD && object.kind != LG_NUMBER)
        lg_fail(run, "%s doesn't like %s as input", op, lg_text(object, buf));
    const char *word = lg_text(object, buf);
    if ((size_t)index > strlen(word)) lg_fail(run, "Too few items in %s", word);
    // All source words and formatted numbers in this profile are printable
    // ASCII. Each selected character must outlive this call and its frame.
    static const char letters[][2] = {
        " ", "!", "\"", "#", "$", "%", "&", "'", "(", ")", "*", "+", ",", "-", ".", "/",
        "0", "1", "2", "3", "4", "5", "6", "7", "8", "9", ":", ";", "<", "=", ">", "?",
        "@", "A", "B", "C", "D", "E", "F", "G", "H", "I", "J", "K", "L", "M", "N", "O",
        "P", "Q", "R", "S", "T", "U", "V", "W", "X", "Y", "Z", "[", "\\", "]", "^", "_",
        "`", "a", "b", "c", "d", "e", "f", "g", "h", "i", "j", "k", "l", "m", "n", "o",
        "p", "q", "r", "s", "t", "u", "v", "w", "x", "y", "z", "{", "|", "}", "~",
    };
    return lg_word(letters[(unsigned char)word[index - 1] - ' ']);
}

LG_INLINE LgValue lg_divide(LgRun *run, float a, float b)
{
    if (b == 0.0f) lg_fail(run, "Can't divide by zero");
    return lg_num(a / b);
}

LG_INLINE int lg_count(LgRun *run, LgValue v)
{
    float n = lg_numeric(run, "repeat", v);
    if (!isfinite(n) || (double)n > (double)INT_MAX || (double)n < (double)INT_MIN)
        lg_fail(run, "REPEAT count outside compiled integer range");
    return (int)n;
}

LG_INLINE void lg_unused(LgRun *run, LgValue v)
{
    if (v.kind != LG_NO_OUTPUT) {
        char buf[LG_TEXT_CAPACITY];
        lg_fail(run, "I don't know what to do with %s", lg_text(v, buf));
    }
}

LG_INLINE void lg_require_turtle(LgRun *run)
{
    if (!run->host->turtle) lg_fail(run, "Turtle host unavailable");
}

LG_INLINE void lg_turtle_event(LgRun *run, LogoTurtleKind kind, float x2, float y2)
{
    LogoTurtleEvent event = { kind, run->x, run->y, x2, y2, run->heading, run->pen_down, run->visible };
    if (!run->host->turtle(run->host->context, &event)) lg_fail(run, "Turtle host rejected event");
}

LG_INLINE void lg_move(LgRun *run, float distance)
{
    lg_require_turtle(run);
    float radians = run->heading * (3.14159265358979323846f / 180.0f);
    float x = run->x + sinf(radians) * distance;
    float y = run->y + cosf(radians) * distance;
    if (!isfinite(x) || !isfinite(y) || fabsf(x) > 1e9f || fabsf(y) > 1e9f)
        lg_fail(run, "Turtle out of bounds");
    if (run->pen_down) lg_turtle_event(run, LOGO_LINE, x, y);
    run->x = x;
    run->y = y;
    lg_turtle_event(run, LOGO_POSE, x, y);
}

LG_INLINE void lg_turn(LgRun *run, float angle)
{
    lg_require_turtle(run);
    run->heading += angle;
    lg_turtle_event(run, LOGO_POSE, run->x, run->y);
}

LG_INLINE void lg_visible(LgRun *run, bool visible)
{
    lg_require_turtle(run);
    run->visible = visible;
    lg_turtle_event(run, LOGO_POSE, run->x, run->y);
}

LG_INLINE void lg_clearscreen(LgRun *run)
{
    lg_require_turtle(run);
    lg_turtle_event(run, LOGO_CLEAR, run->x, run->y);
    // The single-turtle interpreter homes in two observable steps. Moving
    // home leaves no stroke and preserves the pen and visibility settings.
    run->x = run->y = 0.0f;
    lg_turtle_event(run, LOGO_POSE, run->x, run->y);
    run->heading = 0.0f;
    lg_turtle_event(run, LOGO_POSE, run->x, run->y);
}

LG_INLINE void lg_pen(LgRun *run, bool down)
{
    lg_require_turtle(run);
    run->pen_down = down;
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
    LogoHost host = { .write = lg_console_write, .diagnostic = lg_console_error };
    int status = logo_run(&host);
    return fflush(stdout) == 0 ? status : EXIT_FAILURE;
}
#endif
#endif
