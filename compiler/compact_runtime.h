/* Copyright 2026 Pico Logo fork contributors. See LICENSE (MIT).
 * Standalone compact console support, copied into each generated C89 file.
 * All names and words point into program-lifetime string literals.
 */
#include <limits.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

/* A Q8 caller opts into exact signed 16-bit values, including -32768.
 * The ordinary language profile also runs on C89 hosts whose int stops at -32767. */
#ifdef C_Q8_PROFILE
#if INT_MIN > (-32767 - 1)
#error The Q8.8 compact profile needs int to represent -32768
#endif
#define C_MINIMUM (-32768L)
#define C_RANGE "-32768..32767"
#else
#define C_MINIMUM (-32767L)
#define C_RANGE "-32767..32767"
#endif

enum {
    C_LIMIT = 32767, C_FRAMES = 16, C_GLOBALS = 32, C_LOCALS = 64,
    C_DECLARATIONS = 16
};
enum { C_NONE, C_EMPTY, C_NUMBER, C_WORD };

typedef struct {
    unsigned char kind;
    /* Every admitted integer fits C89 int, including on a 16-bit target. */
    union { int number; const char *word; } as;
} CValue;

typedef struct { const char *name; CValue value; } CBinding;
typedef struct { int base, declarations; } CFrame;

/* Globals grow independently of nested calls. The locals of all live
 * activations share a stack, released in constant time on each return. */
static CBinding c_globals[C_GLOBALS], c_locals[C_LOCALS];
static CFrame c_frames[C_FRAMES];
static int c_global_count, c_local_count, c_depth;
static const char *c_file;
static unsigned long c_line, c_column;

void c_init(const char *file)
{
    c_file = file;
    c_line = c_column = 1;
    c_global_count = c_local_count = c_depth = 0;
}

void c_at(unsigned long line, unsigned long column)
{
    c_line = line;
    c_column = column;
}

/* Only integers are printable in this profile. Using stdio's general
 * formatter would also link floating conversion into small applications. */
static int c_write_unsigned(FILE *stream, unsigned long value)
{
    char digits[sizeof(value) * CHAR_BIT / 3 + 2];
    char *next = digits + sizeof digits;
    *--next = '\0';
    do {
        *--next = (char)('0' + value % 10UL);
        value /= 10UL;
    } while (value);
    return fputs(next, stream);
}

static void c_fail(const char *detail, const char *message)
{
    fputs(c_file, stderr);
    fputc(':', stderr);
    c_write_unsigned(stderr, c_line);
    fputc(':', stderr);
    c_write_unsigned(stderr, c_column);
    fputs(": ", stderr);
    fputs(detail, stderr);
    fputs(message, stderr);
    fputc('\n', stderr);
    exit(1);
}

CValue c_none(void)
{
    CValue value;
    value.kind = C_NONE;
    value.as.number = 0;
    return value;
}

CValue c_num(long n)
{
    CValue value;
    if (n < C_MINIMUM || n > C_LIMIT)
        c_fail("", "integer outside compact range " C_RANGE);
    value.kind = C_NUMBER;
    value.as.number = (int)n;
    return value;
}

CValue c_word(const char *s)
{
    CValue value;
    value.kind = C_WORD;
    value.as.word = s;
    return value;
}

void c_enter(void)
{
    if (c_depth == C_FRAMES) c_fail("", "compact procedure depth limit exceeded");
    c_frames[c_depth].base = c_local_count;
    c_frames[c_depth].declarations = 0;
    ++c_depth;
}

void c_leave(void)
{
    --c_depth;
    c_local_count = c_frames[c_depth].base;
}

static CBinding *c_find(CBinding *pool, int first, int end, const char *name)
{
    while (end > first) {
        --end;
        if (strcmp(pool[end].name, name) == 0) return &pool[end];
    }
    return NULL;
}

static CBinding *c_global(const char *name)
{
    CBinding *binding;
    if (c_global_count == C_GLOBALS) c_fail("", "compact global binding limit exceeded");
    binding = &c_globals[c_global_count++];
    binding->name = name;
    binding->value = c_none();
    return binding;
}

/* An unassigned global signals missing input on read. An unassigned local
 * has the interpreter's empty value and PRINT emits just a newline. */
static CBinding *c_declaration(const char *name)
{
    CFrame *frame;
    CBinding *binding;
    if (!c_depth) {
        binding = c_find(c_globals, 0, c_global_count, name);
        return binding ? binding : c_global(name);
    }
    frame = &c_frames[c_depth - 1];
    if (frame->declarations == C_DECLARATIONS)
        c_fail("", "compact local declaration limit exceeded");
    ++frame->declarations;
    binding = c_find(c_locals, frame->base, c_local_count, name);
    if (binding) return binding;
    if (c_local_count == C_LOCALS) c_fail("", "compact live local binding limit exceeded");
    binding = &c_locals[c_local_count++];
    binding->name = name;
    binding->value = c_none();
    binding->value.kind = C_EMPTY;
    return binding;
}

void c_declare(const char *name)
{
    (void)c_declaration(name);
}

void c_localmake(const char *name, CValue value)
{
    c_declaration(name)->value = value;
}

void c_arg(const char *name, CValue value)
{
    c_localmake(name, value);
}

static CBinding *c_lookup(const char *name)
{
    CBinding *binding = c_find(c_locals, 0, c_local_count, name);
    return binding ? binding : c_find(c_globals, 0, c_global_count, name);
}

CValue c_get(const char *name)
{
    CBinding *binding = c_lookup(name);
    if (!binding || binding->value.kind == C_NONE) c_fail(name, " has no value");
    return binding->value;
}

void c_make(const char *name, CValue value)
{
    CBinding *binding = c_lookup(name);
    if (!binding) binding = c_global(name);
    binding->value = value;
}

static int c_fold(char c)
{
    return c >= 'A' && c <= 'Z' ? c + ('a' - 'A') : (unsigned char)c;
}

static int c_same(const char *a, const char *b)
{
    while (*a && c_fold(*a) == c_fold(*b)) {
        ++a;
        ++b;
    }
    return c_fold(*a) == c_fold(*b);
}

static int c_digit(char c)
{
    return c >= '0' && c <= '9';
}

/* Distinguish an ordinary nonnumeric word (mixed equality is false) from a
 * valid Pico decimal outside this profile (mixed equality must refuse it).
 * Validate the spelling before converting so "999999x" stays a normal word. */
static int c_as_number(CValue value, long *number)
{
    const char *start, *p;
    int negative, digits, extended = 0;
    long magnitude = 0;
    if (value.kind == C_NUMBER) {
        *number = value.as.number;
        return 1;
    }
    if (value.kind != C_WORD) return 0;
    p = value.as.word;
    negative = *p == '-';
    if (negative || *p == '+') ++p;
    start = p;
    while (c_digit(*p)) ++p;
    digits = start != p;
    if (*p == '.') {
        extended = 1;
        ++p;
        if (c_digit(*p)) digits = 1;
        while (c_digit(*p)) ++p;
    }
    if (!digits) return 0;
    if (*p == 'e' || *p == 'E' || *p == 'n' || *p == 'N') {
        int signed_exponent = (*p == 'e' || *p == 'E');
        extended = 1;
        ++p;
        if (signed_exponent && (*p == '-' || *p == '+')) ++p;
        if (!c_digit(*p)) return 0;
        while (c_digit(*p)) ++p;
    }
    if (*p) return 0;
    if (extended) c_fail("", "compact numeric word requires decimal integer spelling");
    while (c_digit(*start)) {
        magnitude = 10L * magnitude + (*start++ - '0');
        if (magnitude > (negative ? -C_MINIMUM : C_LIMIT)) c_fail("", "numeric word outside compact range " C_RANGE);
    }
    *number = negative ? -magnitude : magnitude;
    return 1;
}

static long c_integer(CValue value)
{
    long n = 0;
    if (!c_as_number(value, &n)) c_fail("", "expected a compact integer");
    return n;
}

int c_truth(CValue value)
{
    if (value.kind == C_WORD) {
        if (c_same(value.as.word, "true")) return 1;
        if (c_same(value.as.word, "false")) return 0;
    }
    c_fail("", "if is not true or false");
    return 0;
}

static int c_equal(CValue a, CValue b)
{
    long left, right;
    if (a.kind == C_WORD && b.kind == C_WORD) return c_same(a.as.word, b.as.word);
    if (a.kind != C_NUMBER && b.kind != C_NUMBER) return 0;
    return c_as_number(a, &left) && c_as_number(b, &right) && left == right;
}

CValue c_binary(char op, CValue a, CValue b)
{
    long left, right;
    int truth;
    if (op == '=' || op == '!') {
        truth = c_equal(a, b);
        if (op == '!') truth = !truth;
    } else {
        left = c_integer(a);
        right = c_integer(b);
        /* Both inputs are at most 32768 in magnitude. Even the full
         * product fits in the minimum 32-bit long guaranteed by C89. */
        switch (op) {
        case '+': return c_num(left + right);
        case '-': return c_num(left - right);
        case '*': return c_num(left * right);
        case '/':
            if (right == 0) c_fail("", "Can't divide by zero");
            if (left % right) c_fail("", "compact division requires an exact integer result");
            return c_num(left / right);
        case '<': truth = left < right; break;
        case '>': truth = left > right; break;
        default: c_fail("", "unknown compact arithmetic operation"); return c_none();
        }
    }
    return c_word(truth ? "true" : "false");
}

CValue c_neg(CValue value)
{
    return c_num(-c_integer(value));
}

long c_count(CValue value)
{
    return c_integer(value);
}

CValue c_require(CValue value, const char *procedure)
{
    if (value.kind == C_NONE) c_fail(procedure, " didn't output");
    return value;
}

void c_unused(CValue value)
{
    if (value.kind != C_NONE) c_fail("", "unused procedure output");
}

void c_print(CValue value)
{
    int written;
    if (value.kind == C_NUMBER) {
        long n = value.as.number;
        if (n < 0) {
            if (fputc('-', stdout) == EOF) c_fail("", "output failed");
            n = -n;
        }
        written = c_write_unsigned(stdout, (unsigned long)n);
    } else {
        written = fputs(value.kind == C_WORD ? value.as.word : "", stdout);
    }
    if (written < 0 || fputc('\n', stdout) == EOF) c_fail("", "output failed");
}

void c_finish(void)
{
    if (fflush(stdout) == EOF) c_fail("", "output failed");
}
