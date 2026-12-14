#define LOGO_LITERAL_LISTS 1
#define LOGO_COMPUTED_LISTS 1
#define LOGO_STAGED_CALLS 1
/*
MIT License

Copyright (c) 2025-2026 Blair Leduc

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
*/
// Pico Logo. Copyright 2026 Blair Leduc. See LICENSE (MIT).
// Shared by the interpreter and the standalone generated C99 applications.
#ifndef PICO_LOGO_FORMAT_NUMBER_IMPL_H
#define PICO_LOGO_FORMAT_NUMBER_IMPL_H

#include <stdbool.h>
#include <stddef.h>

// Format a number to a buffer using Logo conventions:
// - Remove trailing zeros after decimal point
// - Use 'e' for positive exponents (1e7), 'n' for negative exponents (1n6)
// Uses up to 6 significant digits for single-precision floats.
// Returns the number of characters written (excluding null terminator).
//
// This custom implementation avoids snprintf for efficiency on embedded systems.
static inline int logo_format_number(char *buf, size_t size, float n)
{
    if (size == 0)
        return 0;

    char *p = buf;
    char *end = buf + size - 1;  // Leave room for null terminator

    // Handle special cases
    if (n != n)  // NaN check
    {
        if (end - p >= 3)
        {
            *p++ = 'n';
            *p++ = 'a';
            *p++ = 'n';
        }
        *p = '\0';
        return (int)(p - buf);
    }

    // Handle sign
    if (n < 0)
    {
        if (p < end)
            *p++ = '-';
        n = -n;
    }

    // Handle infinity
    if (n > 3.4e38f)
    {
        if (end - p >= 3)
        {
            *p++ = 'i';
            *p++ = 'n';
            *p++ = 'f';
        }
        *p = '\0';
        return (int)(p - buf);
    }

    // Handle zero
    if (n == 0.0f)
    {
        if (p < end)
            *p++ = '0';
        *p = '\0';
        return (int)(p - buf);
    }

    // Determine the decimal exponent
    // We want to find exp10 such that 1 <= n * 10^(-exp10) < 10
    int exp10 = 0;
    float scaled = n;

    // Scale down large numbers
    if (scaled >= 10.0f)
    {
        // Use larger steps for efficiency
        while (scaled >= 1e32f) { scaled *= 1e-32f; exp10 += 32; }
        while (scaled >= 1e16f) { scaled *= 1e-16f; exp10 += 16; }
        while (scaled >= 1e8f)  { scaled *= 1e-8f;  exp10 += 8; }
        while (scaled >= 1e4f)  { scaled *= 1e-4f;  exp10 += 4; }
        while (scaled >= 10.0f) { scaled *= 0.1f;   exp10 += 1; }
    }
    // Scale up small numbers
    else if (scaled < 1.0f)
    {
        while (scaled < 1e-31f) { scaled *= 1e32f; exp10 -= 32; }
        while (scaled < 1e-15f) { scaled *= 1e16f; exp10 -= 16; }
        while (scaled < 1e-7f)  { scaled *= 1e8f;  exp10 -= 8; }
        while (scaled < 1e-3f)  { scaled *= 1e4f;  exp10 -= 4; }
        while (scaled < 1.0f)   { scaled *= 10.0f; exp10 -= 1; }
    }

    // Now scaled is in [1.0, 10.0) and exp10 is the exponent
    // Decide between fixed-point and scientific notation
    // Use fixed-point for exponents -4 to 5 (like %g behavior)
    bool use_scientific = (exp10 < -4 || exp10 > 5);

    // Extract up to 6 significant digits
    // Add small rounding factor
    scaled += 0.0000005f;
    if (scaled >= 10.0f)
    {
        scaled *= 0.1f;
        exp10++;
    }

    // Extract digits
    char digits[8];
    int num_digits = 0;
    float temp = scaled;
    for (int i = 0; i < 6 && temp > 0.000001f; i++)
    {
        int d = (int)temp;
        if (d > 9) d = 9;  // Clamp for safety
        digits[num_digits++] = '0' + d;
        temp = (temp - d) * 10.0f;
    }

    // Remove trailing zeros from significant digits
    while (num_digits > 1 && digits[num_digits - 1] == '0')
    {
        num_digits--;
    }

    if (use_scientific)
    {
        // Scientific notation: d.dddde±exp or d.ddddn±exp
        if (p < end)
            *p++ = digits[0];

        if (num_digits > 1)
        {
            if (p < end)
                *p++ = '.';
            for (int i = 1; i < num_digits && p < end; i++)
            {
                *p++ = digits[i];
            }
        }

        // Write exponent: 'e' for positive, 'n' for negative
        if (p < end)
            *p++ = (exp10 >= 0) ? 'e' : 'n';

        // Write absolute exponent value
        int abs_exp = (exp10 >= 0) ? exp10 : -exp10;
        if (abs_exp >= 100)
        {
            if (p < end) *p++ = '0' + (abs_exp / 100);
            abs_exp %= 100;
            if (p < end) *p++ = '0' + (abs_exp / 10);
            if (p < end) *p++ = '0' + (abs_exp % 10);
        }
        else if (abs_exp >= 10)
        {
            if (p < end) *p++ = '0' + (abs_exp / 10);
            if (p < end) *p++ = '0' + (abs_exp % 10);
        }
        else
        {
            if (p < end) *p++ = '0' + abs_exp;
        }
    }
    else
    {
        // Fixed-point notation
        // Position of decimal point: after digit at index exp10
        // e.g., exp10=2 means ###.### (3 digits before decimal)
        //       exp10=-1 means 0.0### (decimal before first digit)

        if (exp10 >= 0)
        {
            // Digits before decimal point
            int before_decimal = exp10 + 1;

            for (int i = 0; i < before_decimal && p < end; i++)
            {
                if (i < num_digits)
                    *p++ = digits[i];
                else
                    *p++ = '0';
            }

            // Digits after decimal point (if any significant ones remain)
            if (num_digits > before_decimal)
            {
                if (p < end)
                    *p++ = '.';
                for (int i = before_decimal; i < num_digits && p < end; i++)
                {
                    *p++ = digits[i];
                }
            }
        }
        else
        {
            // exp10 is negative: need leading "0." and possibly zeros
            if (p < end)
                *p++ = '0';
            if (p < end)
                *p++ = '.';

            // Leading zeros after decimal point
            int leading_zeros = -exp10 - 1;
            for (int i = 0; i < leading_zeros && p < end; i++)
            {
                *p++ = '0';
            }

            // Significant digits
            for (int i = 0; i < num_digits && p < end; i++)
            {
                *p++ = digits[i];
            }
        }
    }

    *p = '\0';
    return (int)(p - buf);
}

#endif

// Copyright 2026 Pico Logo fork contributors. See LICENSE (MIT).
#ifndef PICO_LOGO_N_NUMBER_IMPL_H
#define PICO_LOGO_N_NUMBER_IMPL_H

#include <stdlib.h>

// The caller has checked Logo's numeral grammar. strtof stops at the N
// after the decimal mantissa. The exponent may be a slice of a source line.
static inline float logo_n_number(const char *text, const char *exponent, const char *end)
{
    // Even FLT_MAX rounds to zero after 84 binary32 divisions by ten.
    // Saturating while reading the digits also bounds work for huge exponents.
    const unsigned limit = 84;
    unsigned places = 0;
    while (exponent != end && places < limit)
    {
        places = places * 10 + (unsigned)(*exponent++ - '0');
    }
    if (places > limit)
        places = limit;

    float value = strtof(text, NULL);
    for (unsigned i = 0; i < places && value != 0.0f; ++i)
        value /= 10.0f;
    return value;
}

#endif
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
#include <stdint.h>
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
#define LOGO_TURTLE_HAS_PALETTE 1
#define LOGO_TURTLE_HAS_VIEWPORT 1

typedef enum {
    LOGO_LINE, LOGO_POSE, LOGO_CLEAR, LOGO_FULLSCREEN, LOGO_WINDOW,
    LOGO_WRAP, LOGO_PEN_COLOUR, LOGO_BACKGROUND
} LogoTurtleKind;
typedef struct {
    LogoTurtleKind kind;
    float x1, y1, x2, y2, heading;
    bool pen_down, visible;
    uint8_t pen_colour, bg_colour;
} LogoTurtleEvent;

enum { LOGO_INPUT_EOF = -1, LOGO_INPUT_ERROR = -2, LOGO_INPUT_STOP = -3 };

typedef struct {
    void *context;
    bool (*write)(void *, const char *, size_t);
    bool (*cancelled)(void *);
    void (*diagnostic)(void *, const char *, unsigned, unsigned, const char *);
    bool (*turtle)(void *, const LogoTurtleEvent *);
    int (*read_byte)(void *);  // 0..255 or LOGO_INPUT_*; NULL denotes EOF
    uint32_t (*random_u32)(void *);  // unseeded device draws, until RERANDOM
    uint16_t viewport_width, viewport_height;  // zero in either dimension means unknown
} LogoHost;

int logo_run(const LogoHost *host);

typedef enum { LG_NO_OUTPUT, LG_EMPTY, LG_NUMBER, LG_WORD, LG_UNBOUND_GLOBAL, LG_LIST } LgKind;
typedef struct LgHeapBlock LgHeapBlock;
typedef struct LgValue LgValue;
struct LgValue {
    LgKind kind;
    union {
        float number;
        const char *word;
        const LgValue *list;
    } as;
#ifdef LOGO_COMPUTED_LISTS
    LgHeapBlock *owner;  // NULL for literals and immediate values
#endif
};

#ifdef LOGO_COMPUTED_LISTS
// Each run owns its heap. Word blocks hold formatted numeric atoms; list
// blocks hold a terminated value array. Neither kind moves during collection.
#ifndef LOGO_LIST_HEAP_BYTES
#define LOGO_LIST_HEAP_BYTES (1024u * 1024u)
#endif
enum { LG_MAX_LIST_DEPTH = 64 };
struct LgHeapBlock {
    LgHeapBlock *next;
    size_t bytes;
    unsigned depth;  // zero for a word
    bool marked;
    LgValue items[];
};
#endif

#ifdef LOGO_LITERAL_LISTS
// Lists are terminated arrays of words and sublists. Literal arrays have static storage.
enum { LG_TEXT_CAPACITY = 128 };
LG_INLINE LgValue lg_list(const LgValue *items) { return (LgValue){ .kind = LG_LIST, .as.list = items }; }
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
    bool pen_down, visible, wrap;
    uint8_t pen_colour, bg_colour;
#ifdef LOGO_COMPUTED_LISTS
    LgHeapBlock *heap;
    size_t heap_bytes;
    unsigned traversal_steps;
#endif
#ifdef LOGO_STAGED_CALLS
    unsigned staged_call_depth;
#endif
#ifdef PICO_LOGO_PCG32_IMPL_H
    struct pcg_state_64 pcg;
    bool seeded;
#endif
    jmp_buf escape;
} LgRun;

enum { LG_MAX_GLOBALS = 254, LG_MAX_LOCALS = 128, LG_MAX_FRAMES = 32 };

LG_INLINE LgValue lg_num(float n) { return (LgValue){ .kind = LG_NUMBER, .as.number = n }; }
LG_INLINE LgValue lg_word(const char *s) { return (LgValue){ .kind = LG_WORD, .as.word = s }; }
LG_INLINE LgValue lg_none(void) { return (LgValue){ .kind = LG_NO_OUTPUT }; }
LG_INLINE LgValue lg_empty(void) { return (LgValue){ .kind = LG_EMPTY }; }

LG_INLINE void lg_at(LgRun *run, const LgFrame *frame, unsigned line, unsigned column)
{
    run->procedure = frame->procedure;
    run->line = line;
    run->column = column;
}

#ifdef LOGO_COMPUTED_LISTS
LG_INLINE void lg_heap_clear(LgRun *run)
{
    while (run->heap) {
        LgHeapBlock *block = run->heap;
        run->heap = block->next;
        free(block);
    }
    run->heap_bytes = 0;
}
#endif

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
#ifdef LOGO_COMPUTED_LISTS
    lg_heap_clear(run);
#endif
    longjmp(run->escape, 1);
}

LG_INLINE void lg_stopped(LgRun *run)
{
    if (run->host->diagnostic)
        run->host->diagnostic(run->host->context, run->file, run->line, run->column, "Stopped!");
#ifdef LOGO_COMPUTED_LISTS
    lg_heap_clear(run);
#endif
    longjmp(run->escape, 2);
}

LG_INLINE void lg_poll(LgRun *run)
{
    if (run->host->cancelled && run->host->cancelled(run->host->context)) lg_stopped(run);
}

#ifdef LOGO_COMPUTED_LISTS
// Shared sublists can expand to many more visits than the size of their heap.
LG_INLINE void lg_visit_item(LgRun *run)
{
    if (++run->traversal_steps % 256 == 0) lg_poll(run);
}

LG_INLINE void lg_mark_value(LgValue value)
{
    LgHeapBlock *block = value.owner;
    if (!block || block->marked) return;
    block->marked = true;
    if (block->depth)
        for (const LgValue *p = block->items; p->kind != LG_NO_OUTPUT; ++p)
            lg_mark_value(*p);
}

// Statement boundaries have no live expression temporaries in this frame.
// A called procedure must also preserve its caller's unfinished expression:
// every object that existed on entry is at or below floor in this heap.
LG_INLINE void lg_list_checkpoint(LgRun *run, const LgFrame *frame, LgHeapBlock *floor)
{
    if (run->heap == floor) return;
    for (LgHeapBlock *block = run->heap; block; block = block->next) block->marked = false;
    for (; frame; frame = frame->caller)
        for (unsigned i = 0; i < frame->count; ++i)
            lg_mark_value(frame->cells[i].value);
    LgHeapBlock **link = &run->heap;
    while (*link != floor) {
        LgHeapBlock *block = *link;
        if (block->marked) {
            link = &block->next;
        } else {
            *link = block->next;
            run->heap_bytes -= block->bytes;
            free(block);
        }
    }
}

LG_INLINE LgHeapBlock *lg_heap_block(LgRun *run, size_t payload, unsigned depth)
{
    size_t remaining = LOGO_LIST_HEAP_BYTES - run->heap_bytes;
    if (remaining < sizeof(LgHeapBlock) || payload > remaining - sizeof(LgHeapBlock))
        lg_fail(run, "Out of space");
    size_t bytes = sizeof(LgHeapBlock) + payload;
    LgHeapBlock *block = malloc(bytes);
    if (!block) lg_fail(run, "Out of space");
    block->next = run->heap;
    block->bytes = bytes;
    block->depth = depth;
    block->marked = false;
    run->heap = block;
    run->heap_bytes += bytes;
    return block;
}

LG_INLINE unsigned lg_list_depth(LgValue list)
{
    if (list.owner) return list.owner->depth;
    unsigned depth = 1;
    for (const LgValue *p = list.as.list; p->kind != LG_NO_OUTPUT; ++p) {
        if (p->kind == LG_LIST) {
            unsigned nested = 1 + lg_list_depth(*p);
            if (nested > depth) depth = nested;
        }
    }
    return depth;
}

LG_INLINE LgValue lg_owned_word(LgRun *run, const char *data, size_t length)
{
    if (!length) return lg_word("");
    LgHeapBlock *block = lg_heap_block(run, length + 1, 0);
    char *word = (char *)(block + 1);
    memcpy(word, data, length);
    word[length] = '\0';
    return (LgValue){ .kind = LG_WORD, .as.word = word, .owner = block };
}

LG_INLINE LgValue lg_number_word(LgRun *run, float number)
{
    char buf[32];
    size_t length = (size_t)logo_format_number(buf, sizeof buf, number);
    return lg_owned_word(run, buf, length);
}

LG_INLINE LgValue lg_build_list(LgRun *run, bool sentence, unsigned argc, const LgValue *args)
{
    size_t count = 0;
    unsigned depth = 1;
    const size_t max_cells = LOGO_LIST_HEAP_BYTES / sizeof(LgValue);
    for (unsigned i = 0; i < argc; ++i) {
        LgValue value = args[i];
        size_t add = 1;
        if (value.kind == LG_LIST) {
            unsigned nested = lg_list_depth(value) + (sentence ? 0u : 1u);
            if (nested > depth) depth = nested;
            if (sentence) {
                add = 0;
                while (value.as.list[add].kind != LG_NO_OUTPUT) ++add;
            }
        } else if (value.kind != LG_NUMBER && value.kind != LG_WORD) {
            continue; // LIST and SENTENCE skip an unassigned procedure local.
        }
        if (add > max_cells - count) lg_fail(run, "Out of space");
        count += add;
    }
    if (depth > LG_MAX_LIST_DEPTH) lg_fail(run, "Compiled list nesting limit exceeded");
    if (!count) {
        static const LgValue empty[] = {{ .kind = LG_NO_OUTPUT }};
        return lg_list(empty);
    }
    if (count == max_cells) lg_fail(run, "Out of space"); // reserve the terminator
    LgHeapBlock *result = lg_heap_block(run, (count + 1) * sizeof(LgValue), depth);
    LgValue *out = result->items;
    for (unsigned i = 0; i < argc; ++i) {
        LgValue value = args[i];
        if (value.kind == LG_LIST && sentence) {
            for (const LgValue *p = value.as.list; p->kind != LG_NO_OUTPUT; ++p) *out++ = *p;
        } else if (value.kind == LG_NUMBER) {
            *out++ = lg_number_word(run, value.as.number);
        } else if (value.kind == LG_LIST || value.kind == LG_WORD) {
            *out++ = value;
        }
    }
    *out = lg_none();
    return (LgValue){ .kind = LG_LIST, .as.list = result->items, .owner = result };
}
#endif

#ifdef LOGO_READWORD
enum { LG_INPUT_WORD_BYTES = 255 };  // interpreter atom payload

LG_INLINE LgValue lg_readword(LgRun *run)
{
    char data[LG_INPUT_WORD_BYTES + 1]; // one extra byte for the CR in CRLF
    size_t length = 0;
    lg_poll(run);
    for (;;) {
        int ch = run->host->read_byte ? run->host->read_byte(run->host->context) : LOGO_INPUT_EOF;
        lg_poll(run); // a blocking callback can return after cancellation
        if (ch == LOGO_INPUT_STOP) lg_stopped(run);
        if (ch == LOGO_INPUT_EOF && !length) {
            static const LgValue empty[] = {{ .kind = LG_NO_OUTPUT }};
            return lg_list(empty);
        }
        if (ch == LOGO_INPUT_EOF || ch == '\n') break;
        if (ch < 0 || ch > 255) lg_fail(run, "Input failed");
        if (ch == 0) lg_fail(run, "READWORD input contains a NUL byte");
        if (length == sizeof data || (length == LG_INPUT_WORD_BYTES && ch != '\r'))
            lg_fail(run, "READWORD input exceeds %u bytes", (unsigned)LG_INPUT_WORD_BYTES);
        data[length++] = (char)ch;
    }
    if (length && data[length - 1] == '\r') --length;
    return lg_owned_word(run, data, length);
}
#endif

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
#ifdef LOGO_COMPUTED_LISTS
        lg_visit_item(run);
#endif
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
    (void)run;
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
            *out = logo_n_number(s, exponent, p);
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

#ifdef PICO_LOGO_PCG32_IMPL_H
LG_INLINE void lg_rerandom(LgRun *run, const char *op, LgValue seed)
{
    float n = lg_numeric(run, op, seed);
    if (!isfinite(n)) {
        char buf[LG_TEXT_CAPACITY];
        lg_fail(run, "%s doesn't like %s as input", op, lg_text(seed, buf));
    }
    uint32_t bits = (uint32_t)(int64_t)fmodf(n, 4294967296.0f);
    pcg_oneseq_64_srandom_r(&run->pcg, bits);
    run->seeded = true;
}
#endif

LG_INLINE LgValue lg_random(LgRun *run, const char *op, LgValue bound)
{
    float n = lg_numeric(run, op, bound);
    if (!isfinite(n) || n < 1.0f || (double)n > (double)INT_MAX) {
        char buf[LG_TEXT_CAPACITY];
        lg_fail(run, "%s doesn't like %s as input", op, lg_text(bound, buf));
    }
    uint32_t draw;
#ifdef PICO_LOGO_PCG32_IMPL_H
    if (run->seeded) draw = pcg_oneseq_64_xsh_rr_32_random_r(&run->pcg);
    else
#endif
    {
        if (!run->host->random_u32) lg_fail(run, "Random host unavailable");
        draw = run->host->random_u32(run->host->context);
    }
    return lg_num((float)(draw % (uint32_t)n));
}

LG_INLINE bool lg_truth(LgRun *run, const char *op, LgValue v)
{
    if (v.kind == LG_WORD) {
        if (lg_same_word(v.as.word, "true")) return true;
        if (lg_same_word(v.as.word, "false")) return false;
    }
    lg_fail(run, "%s is not true or false", op);
    return false;
}

LG_INLINE LgValue lg_bool(bool value) { return lg_word(value ? "true" : "false"); }

#ifdef LOGO_LITERAL_LISTS
LG_INLINE bool lg_same_list(LgRun *run, const LgValue *a, const LgValue *b)
{
    if (a == b) return true;
    for (; a->kind == b->kind; ++a, ++b) {
#ifdef LOGO_COMPUTED_LISTS
        lg_visit_item(run);
#endif
        if (a->kind == LG_NO_OUTPUT) return true;
        if (a->kind == LG_WORD) {
            if (!lg_same_word(a->as.word, b->as.word)) return false;
        } else if (!lg_same_list(run, a->as.list, b->as.list)) {
            return false;
        }
    }
    return false;
}
#endif

LG_INLINE bool lg_equal(LgRun *run, LgValue a, LgValue b)
{
#ifdef LOGO_LITERAL_LISTS
    if (a.kind == LG_LIST && b.kind == LG_LIST) return lg_same_list(run, a.as.list, b.as.list);
#endif
    if (a.kind == LG_WORD && b.kind == LG_WORD) return lg_same_word(a.as.word, b.as.word);
    if (a.kind != LG_NUMBER && b.kind != LG_NUMBER) return false;
    float left, right;
    return lg_as_number(run, a, &left) && lg_as_number(run, b, &right) && left == right;
}

#ifdef LOGO_COMPUTED_LISTS
LG_INLINE LgValue lg_lowercase(LgRun *run, const char *op, LgValue value)
{
    if (value.kind == LG_NUMBER) return lg_number_word(run, value.as.number);
    char buf[LG_TEXT_CAPACITY];
    if (value.kind != LG_WORD) lg_fail(run, "%s doesn't like %s as input", op, lg_text(value, buf));
    const char *word = value.as.word;
    size_t first = 0;
    while (word[first] && lg_fold((unsigned char)word[first]) == (unsigned char)word[first]) ++first;
    if (!word[first]) return value;
    size_t length = strlen(word);
    LgValue result = lg_owned_word(run, word, length);
    char *folded = (char *)(result.owner + 1);
    for (size_t i = first; i < length; ++i) folded[i] = (char)lg_fold((unsigned char)word[i]);
    return result;
}
#endif

LG_INLINE bool lg_member_p(LgRun *run, const char *op, LgValue needle, LgValue group)
{
    if (group.kind == LG_LIST) {
        for (const LgValue *p = group.as.list; p->kind != LG_NO_OUTPUT; ++p)
            if (lg_equal(run, needle, *p)) return true;
        return false;
    }
    char outer_buf[LG_TEXT_CAPACITY], inner_buf[LG_TEXT_CAPACITY];
    if (group.kind != LG_WORD && group.kind != LG_NUMBER)
        lg_fail(run, "%s doesn't like %s as input", op, lg_text(group, outer_buf));
    if (needle.kind != LG_WORD && needle.kind != LG_NUMBER) return false;
    const char *word = lg_text(group, outer_buf), *part = lg_text(needle, inner_buf);
    size_t length = strlen(word), n = strlen(part);
    if (!n || n > length) return false;
    for (size_t i = 0; i <= length - n; ++i) {
        size_t j = 0;
        while (j < n && lg_fold((unsigned char)word[i + j]) == lg_fold((unsigned char)part[j])) ++j;
        if (j == n) return true;
    }
    return false;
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
    if (!(n >= 1.0f && n < (float)((unsigned)INT_MAX + 1u)))
        lg_fail(run, "%s doesn't like %s as input", op, lg_text(position, buf));
    int index = (int)n;
    if (object.kind == LG_LIST) {
        const LgValue *item = object.as.list;
        while (index > 1 && item->kind != LG_NO_OUTPUT) { --index; ++item; }
        if (item->kind == LG_NO_OUTPUT) lg_fail(run, "Too few items in []");
        return *item;
    }
    if (object.kind != LG_WORD && object.kind != LG_NUMBER)
        lg_fail(run, "%s doesn't like %s as input", op, lg_text(object, buf));
    const char *word = lg_text(object, buf);
    size_t offset = (size_t)index - 1u;
    if (offset >= strlen(word)) lg_fail(run, "Too few items in %s", word);
    // READWORD and UTF-8 literals can supply bytes outside printable ASCII.
    // A selected byte must outlive this call, including after its source is freed.
#ifdef LOGO_COMPUTED_LISTS
    unsigned char ch = (unsigned char)word[offset];
    if (ch < ' ' || ch > '~') return lg_owned_word(run, word + offset, 1);
#endif
    static const char letters[][2] = {
        " ", "!", "\"", "#", "$", "%", "&", "'", "(", ")", "*", "+", ",", "-", ".", "/",
        "0", "1", "2", "3", "4", "5", "6", "7", "8", "9", ":", ";", "<", "=", ">", "?",
        "@", "A", "B", "C", "D", "E", "F", "G", "H", "I", "J", "K", "L", "M", "N", "O",
        "P", "Q", "R", "S", "T", "U", "V", "W", "X", "Y", "Z", "[", "\\", "]", "^", "_",
        "`", "a", "b", "c", "d", "e", "f", "g", "h", "i", "j", "k", "l", "m", "n", "o",
        "p", "q", "r", "s", "t", "u", "v", "w", "x", "y", "z", "{", "|", "}", "~",
    };
    return lg_word(letters[(unsigned char)word[offset] - ' ']);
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
    LogoTurtleEvent event = { kind, run->x, run->y, x2, y2, run->heading,
                              run->pen_down, run->visible, run->pen_colour, run->bg_colour };
    if (!run->host->turtle(run->host->context, &event)) lg_fail(run, "Turtle host rejected event");
}

// Screen coordinates grow right and down. PicoCalc places the Logo origin at
// integer pixel (width/2, height/2), including for odd dimensions.
LG_INLINE float lg_fold_axis(float coordinate, uint16_t span)
{
    // Reduce before applying the origin. Adding half a viewport to a large
    // binary32 coordinate can discard the origin entirely.
    float folded = fmodf(coordinate, (float)span);
    float minimum = -(float)(span / 2);
    float limit = minimum + (float)span;
    if (folded < minimum) folded += (float)span;
    if (folded >= limit) folded -= (float)span;
    return folded == 0.0f ? 0.0f : folded;
}

LG_INLINE void lg_position(LgRun *run, float x, float y)
{
    lg_require_turtle(run);
    uint16_t width = run->host->viewport_width, height = run->host->viewport_height;
    if (run->wrap && (!width || !height))
        lg_fail(run, "WRAP movement requires a turtle viewport");
    if (!isfinite(x) || !isfinite(y) || fabsf(x) > 1e9f || fabsf(y) > 1e9f)
        lg_fail(run, "Turtle out of bounds");
    if (run->pen_down) lg_turtle_event(run, LOGO_LINE, x, y);
    // The renderer needs the original endpoint to carry the stroke across
    // each seam. Only the pose and the origin of the next move are folded.
    run->x = run->wrap ? lg_fold_axis(x, width) : x;
    run->y = run->wrap ? -lg_fold_axis(-y, height) : y;
    lg_turtle_event(run, LOGO_POSE, run->x, run->y);
}

LG_INLINE void lg_move(LgRun *run, float distance)
{
    // Keep the unwrapped heading in pose callbacks. Reducing the bearing
    // before its radians conversion avoids drift on many successive turns.
    float radians = fmodf(run->heading, 360.0f) * (3.14159265358979323846f / 180.0f);
    lg_position(run, run->x + sinf(radians) * distance, run->y + cosf(radians) * distance);
}

LG_INLINE void lg_setpos(LgRun *run, const char *op, LgValue value)
{
    char buf[LG_TEXT_CAPACITY];
    if (value.kind != LG_LIST)
        lg_fail(run, "%s doesn't like %s as input", op, lg_text(value, buf));
    // The interpreter consumes the first two coordinates and ignores a tail.
    float coord[2];
    for (int i = 0; i < 2; ++i) {
        LgValue item = value.as.list[i];
        if (item.kind == LG_NO_OUTPUT) lg_fail(run, "Too few items in %s", lg_text(value, buf));
        if (!lg_as_number(run, item, &coord[i]))
            lg_fail(run, "%s doesn't like %s as input", op, lg_text(value, buf));
    }
    lg_position(run, coord[0], coord[1]);
}

LG_INLINE void lg_colour(LgRun *run, const char *op, LgValue value, bool background)
{
    float n = lg_numeric(run, op, value);
    // SETBG checks before casting. SETPC narrows via uint16_t then uint8_t.
    if (!isfinite(n) || (background ? n < 0.0f || n > 254.0f : n <= -1.0f || n >= 65536.0f)) {
        char buf[LG_TEXT_CAPACITY];
        lg_fail(run, "%s doesn't like %s as input", op, lg_text(value, buf));
    }
    lg_require_turtle(run);
    uint8_t index = (uint8_t)(uint16_t)n;
    if (background) run->bg_colour = index;
    else run->pen_colour = index;
    lg_turtle_event(run, background ? LOGO_BACKGROUND : LOGO_PEN_COLOUR, run->x, run->y);
}

LG_INLINE void lg_mode(LgRun *run, LogoTurtleKind mode)
{
    lg_require_turtle(run);
    bool homed = false;
    if (mode == LOGO_WINDOW) run->wrap = false;
    if (mode == LOGO_WRAP) {
        uint16_t width = run->host->viewport_width, height = run->host->viewport_height;
        if (!run->wrap && width && height) {
            float left = -(float)(width / 2), top = (float)(height / 2);
            if (run->x < left || run->x >= left + width ||
                run->y > top || run->y <= top - height) {
                run->x = run->y = run->heading = 0.0f;
                homed = true;
            }
        }
        run->wrap = true;
    }
    lg_turtle_event(run, mode, run->x, run->y);
    if (homed) lg_turtle_event(run, LOGO_POSE, run->x, run->y);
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
#ifdef _WIN32
#include <fcntl.h>
#include <io.h>
#endif
#ifdef LOGO_READWORD
static int lg_console_read(void *ctx)
{
    (void)ctx;
    int ch = fgetc(stdin);
    if (ch == EOF) return ferror(stdin) ? LOGO_INPUT_ERROR : LOGO_INPUT_EOF;
    return ch;
}
#endif

static bool lg_console_write(void *ctx, const char *data, size_t size)
{
    (void)ctx;
    if (fwrite(data, 1, size, stdout) != size) return false;
#ifdef LOGO_READWORD
    // Flush complete PRINT lines even when stdout is a Windows byte pipe.
    if (memchr(data, '\n', size)) return fflush(stdout) == 0;
#endif
    return true;
}

static void lg_console_error(void *ctx, const char *file, unsigned line, unsigned column, const char *message)
{
    (void)ctx;
    fprintf(stderr, "%s:%u:%u: %s\n", file, line, column, message);
}

int main(void)
{
    LogoHost host = { .write = lg_console_write, .diagnostic = lg_console_error };
#ifdef _WIN32
    // Keep pipe output byte-exact and let READWORD handle CRLF and literal ^Z.
    if (_setmode(_fileno(stdout), _O_BINARY) < 0 ||
        _setmode(_fileno(stderr), _O_BINARY) < 0) return EXIT_FAILURE;
#endif
#ifdef LOGO_READWORD
#ifdef _WIN32
    if (_setmode(_fileno(stdin), _O_BINARY) < 0) return EXIT_FAILURE;
#endif
    host.read_byte = lg_console_read;
#endif
    int status = logo_run(&host);
    return fflush(stdout) == 0 ? status : EXIT_FAILURE;
}
#endif
#endif

// Copyright 2026 CrispLogo contributors. See LICENSE (MIT).
// Rich C99 WORD uses the desktop interpreter's 255-byte word limit.

LG_INLINE LgValue lg_build_word(LgRun *run, const char *op, unsigned argc, const LgValue *args)
{
    char text[LG_TEXT_CAPACITY];
    for (unsigned i = 0; i < argc; ++i) {
        if (args[i].kind != LG_WORD && args[i].kind != LG_NUMBER)
            lg_fail(run, "%s doesn't like %s as input", op, lg_text(args[i], text));
    }

    char joined[UINT8_MAX];
    size_t used = 0;
    for (unsigned i = 0; i < argc; ++i) {
        const char *part = lg_text(args[i], text);
        size_t length = strlen(part);
        if (length > sizeof joined - used) lg_fail(run, "Out of space");
        memcpy(joined + used, part, length);
        used += length;
    }
    return lg_owned_word(run, joined, used);
}

// Copyright 2026 Pico Logo fork contributors. See LICENSE (MIT).
// Included in generated C99 applications that use these sequence reporters.

LG_INLINE LgValue lg_before(LgRun *run, const char *op, LgValue left, LgValue right)
{
    char left_buf[LG_TEXT_CAPACITY], right_buf[LG_TEXT_CAPACITY];
    if (left.kind != LG_WORD && left.kind != LG_NUMBER)
        lg_fail(run, "%s doesn't like %s as input", op, lg_text(left, left_buf));
    if (right.kind != LG_WORD && right.kind != LG_NUMBER)
        lg_fail(run, "%s doesn't like %s as input", op, lg_text(right, right_buf));
    return lg_bool(strcmp(lg_text(left, left_buf), lg_text(right, right_buf)) < 0);
}

#ifdef LOGO_COMPUTED_LISTS
// Word MEMBER returns the first matching suffix, retaining its spelling and
// owning its bytes even when the container was a formatted numeric temporary.
LG_INLINE LgValue lg_member_word(LgRun *run, const char *op, LgValue needle, LgValue group)
{
    char outer_buf[LG_TEXT_CAPACITY], inner_buf[LG_TEXT_CAPACITY];
    if (group.kind == LG_LIST)
        lg_fail(run, "%s on lists is outside the compiled word profile", op);
    if (group.kind != LG_WORD && group.kind != LG_NUMBER)
        lg_fail(run, "%s doesn't like %s as input", op, lg_text(group, outer_buf));
    // A list or an uninitialized local cannot be found inside a word.
    if (needle.kind != LG_WORD && needle.kind != LG_NUMBER) return lg_word("");
    const char *word = lg_text(group, outer_buf), *part = lg_text(needle, inner_buf);
    size_t length = strlen(word), n = strlen(part);
    if (!n || n > length) return lg_word("");
    for (size_t i = 0; i <= length - n; ++i) {
        size_t j = 0;
        while (j < n && lg_fold((unsigned char)word[i + j]) == lg_fold((unsigned char)part[j])) ++j;
        if (j == n) return lg_owned_word(run, word + i, length - i);
    }
    return lg_word("");
}

// This slice admits words, including numeric word spellings. Lists retain a
// distinct, located profile refusal rather than being formatted as words.
LG_INLINE LgValue lg_word_end(LgRun *run, const char *op, LgValue object, bool butlast)
{
    char buf[LG_TEXT_CAPACITY];
    if (object.kind == LG_LIST)
        lg_fail(run, "%s on lists is outside the compiled word profile", op);
    if (object.kind != LG_WORD && object.kind != LG_NUMBER)
        lg_fail(run, "%s doesn't like %s as input", op, lg_text(object, buf));
    const char *word = lg_text(object, buf);
    size_t length = strlen(word);
    if (!length) {
        if (!butlast) lg_fail(run, "Too few items in %s", word);
        lg_fail(run, "%s doesn't like %s as input", op, word);
    }
    return butlast ? lg_owned_word(run, word, length - 1) :
                     lg_owned_word(run, word + length - 1, 1);
}

LG_INLINE LgValue lg_butfirst(LgRun *run, const char *op, LgValue object)
{
    char buf[LG_TEXT_CAPACITY];
    if (lg_empty_p(run, op, object))
        lg_fail(run, "%s doesn't like %s as input", op, lg_text(object, buf));
    if (object.kind == LG_LIST) {
        LgValue tail = lg_list(object.as.list + 1);
        // A view into a literal has static lifetime. Copy a heap tail so the
        // collector can release the old head and measure the new list's depth.
        return object.owner ? lg_build_list(run, true, 1, &tail) : tail;
    }
    const char *rest = lg_text(object, buf) + 1;
    return lg_owned_word(run, rest, strlen(rest));
}

LG_INLINE LgValue lg_fput(LgRun *run, const char *op, LgValue first, LgValue list)
{
    char buf[LG_TEXT_CAPACITY];
    if (list.kind != LG_LIST)
        lg_fail(run, "%s doesn't like %s as input", op, lg_text(list, buf));
    if (first.kind == LG_NUMBER) first = lg_number_word(run, first.as.number);
    if (first.kind != LG_LIST && first.kind != LG_WORD)
        lg_fail(run, "%s doesn't like %s as input", op, lg_text(first, buf));
    // Splice a singleton prefix. A nested list in its first slot stays intact.
    LgValue prefix[] = { first, lg_none() };
    LgValue parts[] = { lg_list(prefix), list };
    return lg_build_list(run, true, 2, parts);
}

LG_INLINE LgValue lg_lput(LgRun *run, const char *op, LgValue last, LgValue list)
{
    char buf[LG_TEXT_CAPACITY];
    if (list.kind != LG_LIST)
        lg_fail(run, "%s doesn't like %s as input", op, lg_text(list, buf));
    if (last.kind == LG_NUMBER) last = lg_number_word(run, last.as.number);
    if (last.kind != LG_LIST && last.kind != LG_WORD)
        lg_fail(run, "%s doesn't like %s as input", op, lg_text(last, buf));
    // Splice a singleton suffix. Its element stays nested and both inputs
    // retain their storage; the result owns a fresh outer list.
    LgValue suffix[] = { last, lg_none() };
    LgValue parts[] = { list, lg_list(suffix) };
    return lg_build_list(run, true, 2, parts);
}

LG_INLINE LgValue lg_reverse(LgRun *run, const char *op, LgValue object)
{
    size_t length = lg_length(run, op, object);
    if (object.kind == LG_LIST) {
        if (length < 2) return object;
        LgHeapBlock *result = lg_heap_block(run, (length + 1) * sizeof(LgValue), lg_list_depth(object));
        for (size_t i = 0; i < length; ++i)
            result->items[i] = object.as.list[length - 1 - i];
        result->items[length] = lg_none();
        return (LgValue){ .kind = LG_LIST, .as.list = result->items, .owner = result };
    }
    char buf[LG_TEXT_CAPACITY];
    const char *word = lg_text(object, buf);
    LgValue result = lg_owned_word(run, word, length);
    if (length > 1) {
        char *reversed = (char *)(result.owner + 1);
        for (size_t i = 0; i < length; ++i) reversed[i] = word[length - 1 - i];
    }
    return result;
}
#endif


/* Logo program */
LG_INLINE LgValue procedure0(LgRun *run, LgFrame *caller, int repcount);
LG_INLINE LgValue procedure1(LgRun *run, LgFrame *caller, int repcount);

LG_INLINE LgValue procedure0(LgRun *run, LgFrame *caller, int repcount)
{
    if (caller->depth >= LG_MAX_FRAMES) lg_fail(run, "Too many nested operations");
    LgBinding slots[1 < LG_MAX_LOCALS ? 1 : LG_MAX_LOCALS];
    LgFrame activation = { caller, slots, 0, sizeof slots / sizeof slots[0], caller->depth + 1, "pfs.uploadui", 0 };
    LgFrame *frame = &activation;
    (void)frame;
    (void)repcount;
    LgHeapBlock *const list_floor = run->heap;
    {
        lg_list_checkpoint(run, frame, list_floor);
        lg_at(run, frame, 2, 18);
        if (run->staged_call_depth >= 8) lg_fail(run, "Too many nested operations");
        run->staged_call_depth++;
        LgValue value3 = lg_word("<section class=upload><div class=upload-row><input type=file id=f><button class=primary type=button onclick=\"up()\">Upload file</button></div>");
        lg_at(run, frame, 2, 18);
        LgValue value2 = lg_build_list(run, false, 1, (const LgValue[]){ value3 });
        run->staged_call_depth--;
        lg_at(run, frame, 2, 3);
        lg_declare(run, frame, "ui")->value = value2;
    }
    {
        lg_list_checkpoint(run, frame, list_floor);
        LgValue value6 = lg_word("<p class=hint>One transfer at a time. Keep this page open until it finishes.</p><p id=status aria-live=polite></p></section>");
        lg_at(run, frame, 3, 145);
        LgValue value7 = lg_get(run, frame, "ui");
        lg_at(run, frame, 3, 12);
        LgValue value5 = lg_lput(run, "lput", value6, value7);
        lg_at(run, frame, 3, 3);
        lg_make(run, frame, "ui", value5);
    }
    {
        lg_list_checkpoint(run, frame, list_floor);
        lg_at(run, frame, 4, 15);
        LgValue value10 = lg_get(run, frame, "ui");
        lg_at(run, frame, 4, 19);
        lg_poll(run);
        LgValue value11 = procedure1(run, frame, repcount);
        lg_at(run, frame, 4, 19);
        if (value11.kind == LG_NO_OUTPUT) lg_fail(run, "%s didn't output", "pfs.script");
        lg_at(run, frame, 4, 6);
        LgValue value9 = lg_build_list(run, true, 2, (const LgValue[]){ value10, value11 });
        lg_at(run, frame, 4, 3);
        return value9;
    }
    return lg_none();
}

LG_INLINE LgValue procedure1(LgRun *run, LgFrame *caller, int repcount)
{
    if (caller->depth >= LG_MAX_FRAMES) lg_fail(run, "Too many nested operations");
    LgBinding slots[1 < LG_MAX_LOCALS ? 1 : LG_MAX_LOCALS];
    LgFrame activation = { caller, slots, 0, sizeof slots / sizeof slots[0], caller->depth + 1, "pfs.script", 0 };
    LgFrame *frame = &activation;
    (void)frame;
    (void)repcount;
    LgHeapBlock *const list_floor = run->heap;
    {
        lg_list_checkpoint(run, frame, list_floor);
        lg_at(run, frame, 8, 17);
        if (run->staged_call_depth >= 8) lg_fail(run, "Too many nested operations");
        run->staged_call_depth++;
        LgValue value14 = lg_word("<script>var busy=false;function base(){var b=location.pathname;if(b.charAt(b.length-1)!='/')b+='/';return b}</script>");
        lg_at(run, frame, 8, 17);
        LgValue value13 = lg_build_list(run, false, 1, (const LgValue[]){ value14 });
        run->staged_call_depth--;
        lg_at(run, frame, 8, 3);
        lg_declare(run, frame, "s")->value = value13;
    }
    {
        lg_list_checkpoint(run, frame, list_floor);
        LgValue value17 = lg_word("<script>function status(t,wait){document.getElementById('status').textContent=t;var x=document.querySelectorAll('button,input');for(var i=0;i<x.length;i++)x[i].disabled=wait}</script>");
        lg_at(run, frame, 9, 203);
        LgValue value18 = lg_get(run, frame, "s");
        lg_at(run, frame, 9, 11);
        LgValue value16 = lg_lput(run, "lput", value17, value18);
        lg_at(run, frame, 9, 3);
        lg_make(run, frame, "s", value16);
    }
    {
        lg_list_checkpoint(run, frame, list_floor);
        LgValue value21 = lg_word("<script>function fail(){busy=false;status('That did not finish. Please try again.',false)}function done(t){status(t+' Refreshing\342\200\246',true);location.reload()}</script>");
        lg_at(run, frame, 10, 186);
        LgValue value22 = lg_get(run, frame, "s");
        lg_at(run, frame, 10, 11);
        LgValue value20 = lg_lput(run, "lput", value21, value22);
        lg_at(run, frame, 10, 3);
        lg_make(run, frame, "s", value20);
    }
    {
        lg_list_checkpoint(run, frame, list_floor);
        LgValue value25 = lg_word("<script>function uploaded(r){if(!r.ok)throw 0;done('Upload complete.')}</script>");
        lg_at(run, frame, 11, 100);
        LgValue value26 = lg_get(run, frame, "s");
        lg_at(run, frame, 11, 11);
        LgValue value24 = lg_lput(run, "lput", value25, value26);
        lg_at(run, frame, 11, 3);
        lg_make(run, frame, "s", value24);
    }
    {
        lg_list_checkpoint(run, frame, list_floor);
        LgValue value29 = lg_word("<script>function up(){if(busy)return;var f=document.querySelector('#f').files[0];if(!f)return;busy=true;status('Uploading\342\200\246',true);fetch(base()+encodeURIComponent(f.name),{method:'PUT',body:f}).then(uploaded).catch(fail)}</script>");
        lg_at(run, frame, 12, 251);
        LgValue value30 = lg_get(run, frame, "s");
        lg_at(run, frame, 12, 11);
        LgValue value28 = lg_lput(run, "lput", value29, value30);
        lg_at(run, frame, 12, 3);
        lg_make(run, frame, "s", value28);
    }
    {
        lg_list_checkpoint(run, frame, list_floor);
        LgValue value33 = lg_word("<script>function remove(n){busy=true;status('Deleting '+n+'\342\200\246',true);fetch(base()+encodeURIComponent(n),{method:'DELETE'}).then(function(r){if(!r.ok)throw 0;done('Deleted.')}).catch(fail)}</script>");
        lg_at(run, frame, 13, 218);
        LgValue value34 = lg_get(run, frame, "s");
        lg_at(run, frame, 13, 11);
        LgValue value32 = lg_lput(run, "lput", value33, value34);
        lg_at(run, frame, 13, 3);
        lg_make(run, frame, "s", value32);
    }
    {
        lg_list_checkpoint(run, frame, list_floor);
        LgValue value37 = lg_word("<script>document.addEventListener('click',function(e){var n=e.target.getAttribute('data-f');if(!n)return;if(busy)return;if(confirm('Delete '+n+'\?'))remove(n)});</script>");
        lg_at(run, frame, 14, 189);
        LgValue value38 = lg_get(run, frame, "s");
        lg_at(run, frame, 14, 11);
        LgValue value36 = lg_lput(run, "lput", value37, value38);
        lg_at(run, frame, 14, 3);
        lg_make(run, frame, "s", value36);
    }
    {
        lg_list_checkpoint(run, frame, list_floor);
        lg_at(run, frame, 15, 6);
        LgValue value40 = lg_get(run, frame, "s");
        lg_at(run, frame, 15, 3);
        return value40;
    }
    return lg_none();
}

int logo_run(const LogoHost *host)
{
    if (!host) return 1;
    LgRun state = { .host = host, .file = "/tmp/crisplogo-03e-evidence/next-pfs-probe/uploadui.lgo", .line = 1, .column = 1, .pen_down = true, .visible = true, .pen_colour = 254, .bg_colour = 255 };
    LgRun *run = &state;
    LgBinding globals[11 < LG_MAX_GLOBALS ? 11 : LG_MAX_GLOBALS];
    LgFrame root = { NULL, globals, 0, sizeof globals / sizeof globals[0], 0, NULL, 0 };
    LgFrame *frame = &root;
    const int repcount = -1;
    (void)frame;
    (void)repcount;
    LgHeapBlock *const list_floor = NULL;
    switch (setjmp(run->escape)) { case 1: return 1; case 2: return 2; }
    lg_poll(run);
    {
        lg_list_checkpoint(run, frame, list_floor);
        lg_at(run, frame, 18, 13);
        lg_poll(run);
        LgValue value42 = procedure0(run, frame, repcount);
        lg_at(run, frame, 18, 13);
        if (value42.kind == LG_NO_OUTPUT) lg_fail(run, "%s didn't output", "pfs.uploadui");
        lg_at(run, frame, 18, 1);
        lg_make(run, frame, "saved", value42);
    }
    {
        lg_list_checkpoint(run, frame, list_floor);
        lg_at(run, frame, 19, 13);
        LgValue value45 = lg_get(run, frame, "saved");
        lg_at(run, frame, 19, 7);
        LgValue value44 = lg_num((float)lg_length(run, "count", value45));
        lg_at(run, frame, 19, 1);
        lg_print(run, value44);
    }
    {
        lg_list_checkpoint(run, frame, list_floor);
        lg_at(run, frame, 20, 14);
        LgValue value48 = lg_get(run, frame, "saved");
        lg_at(run, frame, 20, 8);
        LgValue value47 = lg_num((float)lg_length(run, "count", value48));
        lg_at(run, frame, 20, 1);
        int count46 = lg_count(run, value47);
        for (int iteration46 = 0; iteration46 < count46; iteration46++) {
            lg_at(run, frame, 20, 1);
            lg_poll(run);
            {
                lg_list_checkpoint(run, frame, list_floor);
                LgValue value51 = lg_num((float)(iteration46 + 1));
                lg_at(run, frame, 20, 42);
                LgValue value52 = lg_get(run, frame, "saved");
                lg_at(run, frame, 20, 28);
                LgValue value50 = lg_item(run, "item", value51, value52);
                lg_at(run, frame, 20, 22);
                lg_print(run, value50);
            }
        }
    }
    {
        lg_list_checkpoint(run, frame, list_floor);
        LgValue value54 = lg_num(0x1.9p+6f);
        lg_at(run, frame, 21, 1);
        int count53 = lg_count(run, value54);
        for (int iteration53 = 0; iteration53 < count53; iteration53++) {
            lg_at(run, frame, 21, 1);
            lg_poll(run);
            {
                lg_list_checkpoint(run, frame, list_floor);
                LgValue value58 = lg_word("unused");
                LgValue value59 = lg_num((float)(iteration53 + 1));
                lg_at(run, frame, 21, 32);
                LgValue value57 = lg_build_word(run, "word", 2, (const LgValue[]){ value58, value59 });
                LgValue value61 = lg_num((float)(iteration53 + 1));
                LgValue value62 = lg_word("006");
                lg_at(run, frame, 21, 56);
                LgValue value60 = lg_build_list(run, false, 2, (const LgValue[]){ value61, value62 });
                lg_at(run, frame, 21, 26);
                LgValue value56 = lg_build_list(run, false, 2, (const LgValue[]){ value57, value60 });
                lg_at(run, frame, 21, 13);
                lg_make(run, frame, "trash", value56);
            }
        }
    }
    {
        lg_list_checkpoint(run, frame, list_floor);
        lg_at(run, frame, 22, 14);
        LgValue value65 = lg_get(run, frame, "saved");
        lg_at(run, frame, 22, 21);
        lg_poll(run);
        LgValue value66 = procedure0(run, frame, repcount);
        lg_at(run, frame, 22, 21);
        if (value66.kind == LG_NO_OUTPUT) lg_fail(run, "%s didn't output", "pfs.uploadui");
        lg_at(run, frame, 22, 7);
        LgValue value64 = lg_bool(lg_equal(run, value65, value66));
        lg_at(run, frame, 22, 1);
        lg_print(run, value64);
    }
    {
        lg_list_checkpoint(run, frame, list_floor);
        lg_at(run, frame, 23, 13);
        LgValue value69 = lg_get(run, frame, "saved");
        lg_at(run, frame, 23, 7);
        LgValue value68 = lg_num((float)lg_length(run, "count", value69));
        lg_at(run, frame, 23, 1);
        lg_print(run, value68);
    }
    lg_heap_clear(run);
    return 0;
}
