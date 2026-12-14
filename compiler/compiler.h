// Copyright 2026 Pico Logo fork contributors. See LICENSE (MIT).
#ifndef PICO_LOGO_COMPILER_H
#define PICO_LOGO_COMPILER_H

#include <stdbool.h>
#include <stddef.h>
#include <stdio.h>
#include "core/limits.h"

// Hosted compiler capacities. Index 0 is the empty node, procedure -1 is main.
enum {
    LC_MAX_NODES = 8192, LC_MAX_PROCS = 128, LC_MAX_PARAMS = 8,
    LC_MAX_TEXT = 128, LC_MAX_DEPTH = 64, LC_MAX_SOURCE = 1024 * 1024
};

typedef enum {
    LC_NUMBER, LC_WORD, LC_VAR, LC_CALL, LC_ADD, LC_SUB, LC_MUL, LC_DIV,
    LC_NEG, LC_LT, LC_GT, LC_EQ, LC_PRINT, LC_MAKE, LC_LOCAL, LC_OUTPUT,
    LC_STOP, LC_IF, LC_REPEAT, LC_FOREVER, LC_REPCOUNT,
    LC_FORWARD, LC_BACK, LC_RIGHT, LC_LEFT, LC_PENUP, LC_PENDOWN, LC_LIST,
    LC_ISQRT,
    LC_CEILDIV,
    LC_BCD_DECODE,
    LC_CLEARSCREEN, LC_HIDETURTLE, LC_SHOWTURTLE, LC_LOCALMAKE,
    LC_WHILE, LC_INT, LC_ABS, LC_SIN, LC_REMAINDER,
    LC_FIRST, LC_BUTFIRST, LC_REVERSE, LC_FPUT, LC_BEFORE_P,
    LC_NE, LC_EMPTY_P, LC_LIST_P, LC_WORD_P, LC_NUMBER_P, LC_COUNT, LC_ITEM,
    LC_MAKE_LIST, LC_SENTENCE, LC_MAKE_WORD, LC_READWORD, LC_LOWERCASE, LC_NOT, LC_MEMBER_P, LC_IFELSE,
    LC_RANDOM, LC_RERANDOM, LC_SETPOS, LC_SETPC, LC_SETBG, LC_FULLSCREEN, LC_WINDOW, LC_WRAP,
    LC_POPCOUNT16, LC_GCD, LC_CRC16_HI, LC_CRC16_LO, LC_SEARCH_MID, LC_SEARCH_STEP, LC_SORT_INDEX, LC_SORT_AFTER, LC_PRNG_NEXT, LC_HEX_PAIR, LC_HEX_COUNT, LC_JSON_PUT, LC_JSON_TOKENS, LC_JSON_FIELD, LC_INI_PUT, LC_INI_FIELD, LC_BASE64_PUT, LC_BASE64_READ, LC_BASE64_ENCODE_PUT, LC_BASE64_ENCODE_READ, LC_Q8_MUL, LC_CRC8_UPDATE,
    LC_HEX_ENCODE_PUT, LC_HEX_ENCODE_READ,
    LC_DATE_VALID, LC_CALENDAR_DAYS, LC_CIRCUIT, LC_LAST, LC_BUTLAST, LC_MEMBER,
    LC_OUTPUT_SELF, LC_LPUT, LC_HTTP_ELEMENT
} LcOp;

typedef struct {
    LcOp op;
    unsigned line, column;             // 1-based authored byte positions
    int first, next;                   // first operand/list item and next sibling (0 = none)
    int body, else_body;               // first statements in literal control-flow blocks
    union {
        int proc;                      // callee index for LC_CALL
        unsigned literal_offset;       // arena offset for a long LC_WORD
    };
    bool stages_inputs;           // explicit-arity primitive call inside a stored procedure
    bool n_literal;               // compact C89 admits only decimal and E literal spellings
    bool bar_literal;             // whole quoted ASCII bar word; rich C99 only
    bool long_literal;            // word bytes live in the program's bounded arena
    float number;
    char text[LC_MAX_TEXT];            // word or name; normalized for bindings
} LcNode;

typedef struct {
    char name[LC_MAX_TEXT];
    char params[LC_MAX_PARAMS][LC_MAX_TEXT];
    int arity, body;
    unsigned line, column;
} LcProc;

typedef struct {
    LcNode nodes[LC_MAX_NODES + 1];
    LcProc procs[LC_MAX_PROCS];
    int node_count, proc_count, main_body;
    unsigned literal_bytes;
    char literal_text[LOGO_COMPILER_LITERAL_POOL_BYTES];
} LcProgram;

// Caller supplies a zero-initialized program and a NUL-terminated source.
// Errors go to the supplied stream. Both stages return false on failure.
bool lc_parse(LcProgram *program, const char *source, const char *filename, FILE *errors);
bool lc_emit(FILE *out, const LcProgram *program, const char *filename);
bool lc_emit_compact(FILE *out, const LcProgram *program, const char *filename, FILE *errors);
bool lc_emit_mcs51(FILE *out, const LcProgram *program, const char *filename, FILE *errors);
bool lc_emit_js(FILE *out, const LcProgram *program, const char *filename, FILE *errors);
void string_literal(FILE *out, const char *text);

#endif
