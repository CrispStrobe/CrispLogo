// Copyright 2026 Pico Logo fork contributors. See LICENSE (MIT).
#include "compiler.h"
#include "embedded_js_runtime.h"
#include "core/eval_ops.h"
#include "core/value.h"

#include <math.h>
#include <stdarg.h>

typedef struct {
    FILE *out;
    const LcProgram *program;
    unsigned depth;
} JsEmitter;

static void indent(JsEmitter *e)
{
    for (unsigned i = 0; i < e->depth; ++i) fputs("    ", e->out);
}

static void line(JsEmitter *e, const char *format, ...)
{
    va_list args;
    indent(e);
    va_start(args, format);
    vfprintf(e->out, format, args);
    va_end(args);
    fputc('\n', e->out);
}

// Logo words admitted by the JavaScript profile are ASCII. Keep UTF-8 in source filenames,
// including a relocated browser/desktop project's diagnostic label.
static void js_string(FILE *out, const char *text)
{
    fputc('"', out);
    for (const unsigned char *p = (const unsigned char *)text; *p; ++p) {
        if (*p == '"' || *p == '\\') fputc('\\', out);
        if (*p < 32 || *p == '<' || *p == 127) fprintf(out, "\\x%02x", (unsigned)*p);
        else fputc(*p, out);
    }
    fputc('"', out);
}

static void js_float(FILE *out, float value)
{
    if (isinf(value)) fputs(signbit(value) ? "-Infinity" : "Infinity", out);
    else fprintf(out, "Math.fround(%.9g)", (double)value);
}

// FIRST and ITEM can expose literal list leaves as scalar words. Record the
// interpreter's numeric conversion without altering the stored spelling.
static void numeric_words(JsEmitter *e)
{
    for (int id = 1; id <= e->program->node_count; ++id) {
        const LcNode *n = &e->program->nodes[id];
        float number;
        if (n->op == LC_WORD && logo_word_to_number(n->text, &number)) {
            fputs("    [", e->out);
            js_string(e->out, n->text);
            fputs(", ", e->out);
            js_float(e->out, number);
            fputs("],\n", e->out);
        }
    }
}

static char math_op(LcOp op)
{
    switch (op) {
    case LC_ADD: return '+';
    case LC_SUB: return '-';
    case LC_MUL: return '*';
    case LC_DIV: return '/';
    case LC_NEG: return '~';
    case LC_LT: return '<';
    case LC_GT: return '>';
    case LC_EQ: return '=';
    case LC_NE: return '!';
    default: return 0;
    }
}

static const char *inspection_op(LcOp op)
{
    switch (op) {
    case LC_COUNT: return "count";
    case LC_ITEM: return "item";
    case LC_FIRST: return "first";
    case LC_BUTFIRST: return "butfirst";
    case LC_REVERSE: return "reverse";
    case LC_FPUT: return "fput";
    case LC_LOWERCASE: return "lowercase";
    case LC_MEMBER_P: return "member?";
    case LC_BEFORE_P: return "before?";
    case LC_NOT: return "not";
    case LC_EMPTY_P: return "empty?";
    case LC_WORD_P: return "word?";
    case LC_NUMBER_P: return "number?";
    case LC_LIST_P: return "list?";
    default: return NULL;
    }
}

static const char *turtle_op(LcOp op)
{
    switch (op) {
    case LC_FORWARD: return "forward";
    case LC_BACK: return "back";
    case LC_RIGHT: return "right";
    case LC_LEFT: return "left";
    case LC_PENUP: return "penup";
    case LC_PENDOWN: return "pendown";
    case LC_CLEARSCREEN: return "clearscreen";
    case LC_SETPOS: return "setpos";
    case LC_SETPC: return "setpencolor";
    case LC_SETBG: return "setbackground";
    case LC_FULLSCREEN: return "fullscreen";
    case LC_WINDOW: return "window";
    case LC_WRAP: return "wrap";
    case LC_HIDETURTLE: return "hideturtle";
    case LC_SHOWTURTLE: return "showturtle";
    default: return NULL;
    }
}

static bool builds_list(LcOp op)
{
    return op == LC_MAKE_LIST || op == LC_SENTENCE;
}

static bool supported(LcOp op)
{
    switch (op) {
    case LC_NUMBER: case LC_WORD: case LC_LIST: case LC_VAR: case LC_CALL: case LC_REPCOUNT: case LC_READWORD:
    case LC_PRINT: case LC_MAKE: case LC_LOCAL: case LC_LOCALMAKE: case LC_OUTPUT:
    case LC_STOP: case LC_IF: case LC_IFELSE: case LC_REPEAT: case LC_WHILE: case LC_CEILDIV: case LC_BCD_DECODE: case LC_FOREVER: case LC_INT: case LC_ABS: case LC_SIN: case LC_REMAINDER: case LC_RANDOM: case LC_RERANDOM:
        return true;
    default:
        return builds_list(op) || math_op(op) || turtle_op(op) || inspection_op(op);
    }
}

static void location(JsEmitter *e, const LcNode *n)
{
    line(e, "r.at(frame, %u, %u);", n->line, n->column);
}

static void repeat_counter(FILE *out, int loop)
{
    if (loop) fprintf(out, "iteration%d", loop);
    else fputs("repcount", out);
}

static void arguments(JsEmitter *e, int first)
{
    for (int arg = first; arg; arg = e->program->nodes[arg].next)
        fprintf(e->out, ", v%d", arg);
}

// The parser allocates each literal before its children. Define immutable
// sublists first so each reference resolves during module initialization.
static void literal_lists(JsEmitter *e)
{
    for (int id = e->program->node_count; id > 0; --id) {
        const LcNode *n = &e->program->nodes[id];
        if (n->op != LC_LIST) continue;
        fprintf(e->out, "\nconst list%d = Object.freeze([", id);
        for (int child = n->first; child; child = e->program->nodes[child].next) {
            const LcNode *item = &e->program->nodes[child];
            if (child != n->first) fputs(", ", e->out);
            if (item->op == LC_LIST) fprintf(e->out, "list%d", child);
            else js_string(e->out, item->text);
        }
        fputs("]);\n", e->out);
    }
}

// Finish each input before starting its sibling. An effectful reporter can
// change a looked-up binding or move the current source location.
static void expression(JsEmitter *e, int id, int loop, bool needs_value)
{
    const LcNode *n = &e->program->nodes[id];
    if (n->op == LC_READWORD) {
        location(e, n);
        line(e, "const v%d = r.readWord();", id);
        return;
    }
    if (n->stages_inputs) {
        location(e, n);
        line(e, "r.beginStagedInputs(%d);", MAX_PRIM_ARG_SPILL_CALLS);
    }
    if (n->op != LC_LIST) {
        for (int arg = n->first; arg; arg = e->program->nodes[arg].next)
            expression(e, arg, loop, true);
    }
    if (builds_list(n->op)) {
        location(e, n);
        indent(e);
        fprintf(e->out, "const v%d = r.buildList(%s", id, n->op == LC_SENTENCE ? "true" : "false");
        arguments(e, n->first);
        fputs(");\n", e->out);
        if (n->stages_inputs) line(e, "r.endStagedInputs();");
        return;
    }
    const char *inspection = inspection_op(n->op);
    if (n->op == LC_VAR || n->op == LC_CALL || n->op == LC_CEILDIV || n->op == LC_BCD_DECODE || n->op == LC_REPCOUNT || n->op == LC_INT || n->op == LC_ABS || n->op == LC_SIN || n->op == LC_REMAINDER || n->op == LC_RANDOM || math_op(n->op) || inspection)
        location(e, n);
    if (n->op == LC_CALL) line(e, "r.poll();");

    indent(e);
    fprintf(e->out, "const v%d = ", id);
    switch (n->op) {
    case LC_NUMBER:
        js_float(e->out, n->number);
        break;
    case LC_WORD:
        js_string(e->out, n->text);
        break;
    case LC_LIST:
        fprintf(e->out, "list%d", id);
        break;
    case LC_VAR:
        fputs("r.get(frame, ", e->out);
        js_string(e->out, n->text);
        fputc(')', e->out);
        break;
    case LC_CALL:
        fprintf(e->out, "procedure%d(r, frame, ", n->proc);
        repeat_counter(e->out, loop);
        arguments(e, n->first);
        fputc(')', e->out);
        break;
    case LC_CEILDIV:
        fprintf(e->out, "r.ceildiv(v%d, v%d)", n->first, e->program->nodes[n->first].next);
        break;
    case LC_BCD_DECODE:
        fprintf(e->out, "r.bcdDecode(v%d)", n->first);
        break;
    case LC_RANDOM:
        fputs("r.random(", e->out);
        js_string(e->out, n->text);
        fprintf(e->out, ", v%d)", n->first);
        break;
    case LC_REMAINDER:
        fputs("r.remainder(", e->out);
        js_string(e->out, n->text);
        arguments(e, n->first);
        fputc(')', e->out);
        break;
    case LC_INT: case LC_ABS: case LC_SIN:
        fputs(n->op == LC_INT ? "r.integer(" : n->op == LC_ABS ? "r.absolute(" : "r.sine(", e->out);
        js_string(e->out, n->text);
        fprintf(e->out, ", v%d)", n->first);
        break;
    case LC_REPCOUNT:
        fputs("r.repcount(", e->out);
        repeat_counter(e->out, loop);
        fputc(')', e->out);
        break;
    case LC_ITEM: case LC_FIRST: case LC_BUTFIRST: case LC_REVERSE: case LC_FPUT: case LC_COUNT: case LC_EMPTY_P: case LC_WORD_P: case LC_NUMBER_P: case LC_LIST_P:
    case LC_LOWERCASE: case LC_MEMBER_P: case LC_BEFORE_P: case LC_NOT:
        fprintf(e->out, "r.inspect(\"%s\", ", inspection);
        js_string(e->out, n->text);
        arguments(e, n->first);
        fputc(')', e->out);
        break;
    default:
        fprintf(e->out, "r.math('%c', ", math_op(n->op));
        js_string(e->out, n->op == LC_NEG ? "-" : n->text);
        arguments(e, n->first);
        fputc(')', e->out);
        break;
    }
    fputs(";\n", e->out);
    if (n->stages_inputs) line(e, "r.endStagedInputs();");
    if (n->op == LC_CALL) {
        location(e, n);
        if (needs_value) {
            indent(e);
            fprintf(e->out, "r.value(v%d, ", id);
            js_string(e->out, e->program->procs[n->proc].name);
            fputs(");\n", e->out);
        }
    }
}

static void statements(JsEmitter *e, int first, int loop)
{
    for (int id = first; id; id = e->program->nodes[id].next) {
        const LcNode *n = &e->program->nodes[id];
        if (n->op == LC_CALL) {
            expression(e, id, loop, false);
            line(e, "r.unused(v%d);", id);
            continue;
        }
        if (n->op == LC_WHILE) {
            // Reevaluate inside the loop, retaining the enclosing REPCOUNT.
            line(e, "for (;;) {");
            ++e->depth;
            location(e, n);
            line(e, "r.poll();");
            expression(e, n->first, loop, false);
            location(e, n);
            line(e, "if (!r.truth(\"while\", v%d)) break;", n->first);
            statements(e, n->body, loop);
            --e->depth;
            line(e, "}");
            continue;
        }
        int input = n->first;
        if (n->stages_inputs) {
            location(e, n);
            line(e, "r.beginStagedInputs(%d);", MAX_PRIM_ARG_SPILL_CALLS);
        }
        if (input) expression(e, input, loop, true);
        if (n->stages_inputs) line(e, "r.endStagedInputs();");
        location(e, n);
        switch (n->op) {
        case LC_RERANDOM:
            indent(e);
            fputs("r.rerandom(", e->out);
            js_string(e->out, n->text);
            if (input) fprintf(e->out, ", v%d);\n", input);
            else fputs(", 0);\n", e->out);
            break;
        case LC_PRINT:
            line(e, "r.print(v%d);", input);
            break;
        case LC_MAKE: case LC_LOCALMAKE: case LC_LOCAL:
            indent(e);
            fprintf(e->out, "r.%s(frame, ", n->op == LC_MAKE ? "make" :
                    n->op == LC_LOCAL ? "local" : "localmake");
            js_string(e->out, n->text);
            if (input) fprintf(e->out, ", v%d", input);
            fputs(");\n", e->out);
            break;
        case LC_OUTPUT:
            line(e, "return v%d;", input);
            break;
        case LC_STOP:
            line(e, "return;");
            break;
        case LC_IF: case LC_IFELSE:
            indent(e);
            fputs("if (r.truth(", e->out);
            js_string(e->out, n->text);
            fprintf(e->out, ", v%d)) {\n", input);
            ++e->depth;
            statements(e, n->body, loop);
            --e->depth;
            if (n->op == LC_IFELSE) {
                line(e, "} else {");
                ++e->depth;
                statements(e, n->else_body, loop);
                --e->depth;
            }
            line(e, "}");
            break;
        case LC_REPEAT: case LC_FOREVER:
            if (n->op == LC_REPEAT) {
                line(e, "const count%d = r.count(v%d);", id, input);
                line(e, "for (let iteration%d = 1; iteration%d <= count%d; ++iteration%d) {",
                     id, id, id, id);
            } else {
                // Zero marks exhaustion, exactly as in the rich C99 profile.
                // Keep polling and executing; only reading REPCOUNT fails.
                line(e, "for (let iteration%d = 1; ; iteration%d ="
                        " iteration%d > 0 && iteration%d < 2147483647 ? iteration%d + 1 : 0) {",
                     id, id, id, id, id);
            }
            ++e->depth;
            location(e, n);
            line(e, "r.poll();");
            statements(e, n->body, id);
            --e->depth;
            line(e, "}");
            break;
        default:
            indent(e);
            fprintf(e->out, "r.turtle(\"%s\", ", turtle_op(n->op));
            js_string(e->out, n->text);
            if (input) fprintf(e->out, ", v%d", input);
            fputs(");\n", e->out);
            break;
        }
    }
}

static void procedure(JsEmitter *e, int index)
{
    const LcProc *p = &e->program->procs[index];
    fprintf(e->out, "\nfunction procedure%d(r, caller, repcount", index);
    for (int i = 0; i < p->arity; ++i) fprintf(e->out, ", arg%d", i);
    fputs(") {\n    const frame = r.frame(caller, ", e->out);
    js_string(e->out, p->name);
    fputs(", [", e->out);
    for (int i = 0; i < p->arity; ++i) {
        if (i) fputs(", ", e->out);
        js_string(e->out, p->params[i]);
    }
    fputs("], [", e->out);
    for (int i = 0; i < p->arity; ++i) fprintf(e->out, "%sarg%d", i ? ", " : "", i);
    fputs("]);\n", e->out);
    e->depth = 1;
    statements(e, p->body, 0);
    fputs("}\n", e->out);
}

bool lc_emit_js(FILE *out, const LcProgram *program, const char *filename, FILE *errors)
{
    for (int i = 1; i <= program->node_count; ++i) {
        const LcNode *n = &program->nodes[i];
        if (n->bar_literal) {
            fprintf(errors, "%s:%u:%u: quoted bar word is outside the JavaScript profile\n",
                    filename, n->line, n->column);
            return false;
        }
        if (!supported(n->op) || (n->stages_inputs && !builds_list(n->op) && n->op != LC_FIRST && n->op != LC_BUTFIRST && n->op != LC_REVERSE && n->op != LC_FPUT && n->op != LC_INT && n->op != LC_ABS && n->op != LC_SIN && n->op != LC_REMAINDER && n->op != LC_BEFORE_P && n->op != LC_RANDOM && n->op != LC_RERANDOM)) {
            fprintf(errors, "%s:%u:%u: %s is outside the JavaScript profile\n",
                    filename, n->line, n->column,
                    n->op == LC_OUTPUT_SELF ? "direct OUTPUT self-call" : n->text);
            return false;
        }
    }
    if (fwrite(logo_js_runtime, 1, sizeof logo_js_runtime, out) != sizeof logo_js_runtime)
        return false;
    JsEmitter e = { .out = out, .program = program };
    fputs("\nconst numericWords = new Map([\n", out);
    numeric_words(&e);
    fputs("]);\n", out);
    literal_lists(&e);
    for (int i = 0; i < program->proc_count; ++i) procedure(&e, i);
    fputs("\nexport function runLogo(host = {}) {\n    const r = createRuntime(host, ", out);
    js_string(out, filename);
    fputs(");\n    return r.execute(() => {\n", out);
    e.depth = 2;
    line(&e, "const frame = r.root;");
    line(&e, "const repcount = -1;");
    line(&e, "r.poll();");
    statements(&e, program->main_body, 0);
    // Earlier browser downloads and their workers import the short entry point.
    fputs("    });\n}\nexport { runLogo as run };\n", out);
    return !ferror(out);
}
