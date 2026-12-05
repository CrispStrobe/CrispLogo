// Copyright 2026 Pico Logo fork contributors. See LICENSE (MIT).
#include "compiler.h"
#include "core/value.h"
#include "lc_js_runtime.inc"

#include <math.h>
#include <stdarg.h>

typedef struct {
    FILE *out;
    const LcProgram *program;
    unsigned indent;
} JsEmitter;

static char binary_operator(LcOp op)
{
    switch (op) {
    case LC_ADD: return '+';
    case LC_SUB: return '-';
    case LC_MUL: return '*';
    case LC_DIV: return '/';
    case LC_LT: return '<';
    case LC_GT: return '>';
    case LC_EQ: return '=';
    case LC_NE: return '!';
    default: return '\0';
    }
}

static const char *turtle_command(LcOp op)
{
    switch (op) {
    case LC_FORWARD: return "forward";
    case LC_BACK: return "back";
    case LC_LEFT: return "left";
    case LC_RIGHT: return "right";
    case LC_PENUP: return "penup";
    case LC_PENDOWN: return "pendown";
    case LC_CLEARSCREEN: return "clearscreen";
    case LC_HIDETURTLE: return "hideturtle";
    case LC_SHOWTURTLE: return "showturtle";
    default: return NULL;
    }
}

static bool validate(const LcProgram *program, const char *filename, FILE *errors)
{
    // Uncalled procedures must satisfy the same profile as the entry point.
    for (int i = 1; i <= program->node_count; ++i) {
        const LcNode *n = &program->nodes[i];
        switch (n->op) {
        case LC_NUMBER: case LC_WORD: case LC_VAR: case LC_CALL: case LC_NEG:
        case LC_REPCOUNT: case LC_PRINT: case LC_MAKE: case LC_LOCAL:
        case LC_LOCALMAKE: case LC_OUTPUT: case LC_STOP: case LC_IF:
        case LC_IFELSE: case LC_REPEAT:
            break;
        default:
            if (binary_operator(n->op) || turtle_command(n->op)) break;
            fprintf(errors, "%s:%u:%u: %s is outside the JavaScript profile\n",
                    filename, n->line, n->column,
                    n->op == LC_LIST ? "a literal list" : n->text);
            return false;
        }
    }
    return true;
}

static void indent(JsEmitter *e)
{
    for (unsigned i = 0; i < e->indent; ++i) fputs("    ", e->out);
}

static void line(JsEmitter *e, const char *format, ...)
{
    indent(e);
    va_list ap;
    va_start(ap, format);
    vfprintf(e->out, format, ap);
    va_end(ap);
    fputc('\n', e->out);
}

// Module source is UTF-8. Preserve a Unicode source path in diagnostics and
// encode control bytes with a fixed width (octal escapes are illegal in ESM).
static void js_string(FILE *out, const char *s)
{
    fputc('"', out);
    for (const unsigned char *p = (const unsigned char *)s; *p; ++p) {
        if (*p < 32 || *p == 127) {
            fprintf(out, "\\x%02x", (unsigned)*p);
        } else {
            if (*p == '"' || *p == '\\') fputc('\\', out);
            fputc(*p, out);
        }
    }
    fputc('"', out);
}

static void js_number(FILE *out, float value)
{
    if (isinf(value)) {
        fputs(signbit(value) ? "-Infinity" : "Infinity", out);
    } else {
        // Nine significant digits round-trip the frontend's binary32 value.
        fprintf(out, "Math.fround(%.9g)", (double)value);
    }
}

static void location(JsEmitter *e, const LcNode *n)
{
    line(e, "r.at(frame, %u, %u);", n->line, n->column);
}

static void repeat_value(FILE *out, int loop)
{
    if (loop) fprintf(out, "iteration%d", loop);
    else fputs("repcount", out);
}

static void expression(JsEmitter *e, int id, int loop, bool needs_value)
{
    const LcNode *n = &e->program->nodes[id];
    int a = n->first;
    // Keep the first result live while the next input runs. Set the parent's
    // diagnostic position only after its operands (and their calls) finish.
    for (int arg = a; arg; arg = e->program->nodes[arg].next)
        expression(e, arg, loop, true);
    if (n->op != LC_NUMBER && n->op != LC_WORD && n->op != LC_REPCOUNT)
        location(e, n);
    if (n->op == LC_CALL) line(e, "r.poll();");

    indent(e);
    fprintf(e->out, "const value%d = ", id);
    switch (n->op) {
    case LC_NUMBER:
        js_number(e->out, n->number);
        break;
    case LC_WORD: {
        // A word keeps its authored spelling. Precompute its optional numeric
        // value with the same conversion used by the production interpreter.
        float number;
        if (word_to_number(n->text, &number)) {
            fputs("r.numericWord(", e->out);
            js_string(e->out, n->text);
            fputs(", ", e->out);
            js_number(e->out, number);
            fputc(')', e->out);
        } else {
            js_string(e->out, n->text);
        }
        break;
    }
    case LC_VAR:
        fputs("r.get(frame, ", e->out);
        js_string(e->out, n->text);
        fputc(')', e->out);
        break;
    case LC_REPCOUNT:
        fputs("Math.fround(", e->out);
        repeat_value(e->out, loop);
        fputc(')', e->out);
        break;
    case LC_CALL:
        fprintf(e->out, "procedure%d(frame, ", n->proc);
        repeat_value(e->out, loop);
        for (int arg = a; arg; arg = e->program->nodes[arg].next)
            fprintf(e->out, ", value%d", arg);
        fputc(')', e->out);
        break;
    case LC_NEG:
        fprintf(e->out, "r.neg(value%d)", a);
        break;
    default:
        fprintf(e->out, "r.binary('%c', ", binary_operator(n->op));
        js_string(e->out, n->text);
        fprintf(e->out, ", value%d, value%d)", a, e->program->nodes[a].next);
        break;
    }
    fputs(";\n", e->out);
    if (n->op == LC_CALL) {
        location(e, n);
        if (needs_value) {
            indent(e);
            fprintf(e->out, "r.require(value%d, ", id);
            js_string(e->out, e->program->procs[n->proc].name);
            fputs(");\n", e->out);
        } else {
            line(e, "r.unused(value%d);", id);
        }
    }
}

static void statements(JsEmitter *e, int first, int loop)
{
    for (int id = first; id; id = e->program->nodes[id].next) {
        const LcNode *n = &e->program->nodes[id];
        int a = n->first;
        if (n->op == LC_CALL) {
            expression(e, id, loop, false);
            continue;
        }
        if (a) expression(e, a, loop, true);
        location(e, n);
        switch (n->op) {
        case LC_PRINT:
            line(e, "r.print(value%d);", a);
            break;
        case LC_MAKE: case LC_LOCAL: case LC_LOCALMAKE:
            indent(e);
            fputs(n->op == LC_MAKE ? "r.make(frame, " : "r.local(frame, ", e->out);
            js_string(e->out, n->text);
            if (a) fprintf(e->out, ", value%d", a);
            fputs(");\n", e->out);
            break;
        case LC_OUTPUT:
            line(e, "return value%d;", a);
            break;
        case LC_STOP:
            line(e, "return;");
            break;
        case LC_IF: case LC_IFELSE:
            indent(e);
            fputs("if (r.truth(", e->out);
            js_string(e->out, n->text);
            fprintf(e->out, ", value%d)) {\n", a);
            ++e->indent;
            statements(e, n->body, loop);
            --e->indent;
            if (n->op == LC_IFELSE) {
                line(e, "} else {");
                ++e->indent;
                statements(e, n->else_body, loop);
                --e->indent;
            }
            line(e, "}");
            break;
        case LC_REPEAT:
            line(e, "const count%d = r.count(value%d);", id, a);
            line(e, "for (let iteration%d = 1; iteration%d <= count%d; ++iteration%d) {",
                 id, id, id, id);
            ++e->indent;
            location(e, n);
            line(e, "r.poll();");
            statements(e, n->body, id);
            --e->indent;
            line(e, "}");
            break;
        default:
            indent(e);
            fprintf(e->out, "r.turtle(\"%s\", ", turtle_command(n->op));
            js_string(e->out, n->text);
            if (a) fprintf(e->out, ", value%d", a);
            fputs(");\n", e->out);
            break;
        }
    }
}

static void procedure(JsEmitter *e, int index)
{
    const LcProc *p = &e->program->procs[index];
    indent(e);
    fprintf(e->out, "function procedure%d(caller, repcount", index);
    for (int i = 0; i < p->arity; ++i) fprintf(e->out, ", arg%d", i);
    fputs(") {\n", e->out);
    ++e->indent;
    indent(e);
    fputs("const frame = r.enter(caller, ", e->out);
    js_string(e->out, p->name);
    fputs(", [", e->out);
    for (int i = 0; i < p->arity; ++i) {
        if (i) fputs(", ", e->out);
        js_string(e->out, p->params[i]);
    }
    fputs("], [", e->out);
    for (int i = 0; i < p->arity; ++i)
        fprintf(e->out, "%sarg%d", i ? ", " : "", i);
    fputs("]);\n", e->out);
    statements(e, p->body, 0);
    --e->indent;
    line(e, "}");
    fputc('\n', e->out);
}

bool lc_emit_javascript(FILE *out, const LcProgram *program, const char *filename, FILE *errors)
{
    if (!validate(program, filename, errors)) return false;
    if (fwrite(lc_js_runtime, 1, sizeof lc_js_runtime, out) != sizeof lc_js_runtime)
        return false;

    JsEmitter e = { out, program, 1 };
    fputs("\nexport function run(host) {\n", out);
    line(&e, "if (!host) return 1;");
    fputs("    const r = createRuntime(host, ", out);
    js_string(out, filename);
    fputs(");\n\n", out);
    for (int i = 0; i < program->proc_count; ++i) procedure(&e, i);
    line(&e, "return r.execute(() => {");
    ++e.indent;
    line(&e, "const frame = r.root;");
    line(&e, "const repcount = -1;");
    line(&e, "r.poll();");
    statements(&e, program->main_body, 0);
    --e.indent;
    line(&e, "});");
    fputs("}\n", out);
    return !ferror(out);
}
