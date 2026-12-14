// Copyright 2026 Pico Logo fork contributors. See LICENSE (MIT).
#include "compiler.h"

#include <stdarg.h>
#include <string.h>

// The small-board profile has fixed integer variables and separate command
// and reporter procedures. It needs no run-time name lookup or value tags.
typedef struct {
    FILE *out, *errors;
    const LcProgram *program;
    const char *filename;
    const char *names[LC_MAX_NODES + LC_MAX_PARAMS];
    bool reporter[LC_MAX_PROCS];
    int bound, scope, indent;
} Emitter;

static bool error(Emitter *e, const LcNode *node, const char *message)
{
    fprintf(e->errors, "%s:%u:%u: MCS-51 %s\n", e->filename, node->line, node->column, message);
    return false;
}

static void line(Emitter *e, const char *format, ...)
{
    for (int i = 0; i < e->indent; ++i) fputs("    ", e->out);
    va_list ap;
    va_start(ap, format);
    vfprintf(e->out, format, ap);
    va_end(ap);
}

static int variable(const Emitter *e, const char *name)
{
    for (int i = 0; i < e->bound; ++i)
        if (!strcmp(e->names[i], name)) return i;
    return -1;
}

static bool reports(const LcProgram *program, int id)
{
    for (; id; id = program->nodes[id].next) {
        const LcNode *n = &program->nodes[id];
        if (n->op == LC_OUTPUT || reports(program, n->body) || reports(program, n->else_body)) return true;
    }
    return false;
}

static bool cannot_fall_through(const LcProgram *program, int id)
{
    for (; id; id = program->nodes[id].next) {
        const LcNode *n = &program->nodes[id];
        if (n->op == LC_OUTPUT || n->op == LC_FOREVER) return true;
        if (n->op == LC_IFELSE && cannot_fall_through(program, n->body) &&
            cannot_fall_through(program, n->else_body)) return true;
    }
    return false;
}

static bool call(Emitter *e, int id, bool value);

static bool expression(Emitter *e, int id)
{
    const LcNode *n = &e->program->nodes[id];
    switch (n->op) {
    case LC_NUMBER:
        if (n->n_literal || n->number < -32767 || n->number > 32767 || (int)n->number != n->number)
            return error(e, n, "requires an integer literal from -32767 to 32767");
        line(e, "int t%d = %d;\n", id, (int)n->number);
        return true;
    case LC_VAR: {
        int binding = variable(e, n->text);
        if (binding < 0) return error(e, n, "requires a parameter or an earlier LOCALMAKE in this procedure");
        line(e, "int t%d = v%d;\n", id, binding);
        return true;
    }
    case LC_CALL: case LC_CIRCUIT:
        return call(e, id, true);
    case LC_NEG:
        if (!expression(e, n->first)) return false;
        line(e, "int t%d = -t%d;\n", id, n->first);
        return true;
    case LC_ADD: case LC_SUB: case LC_REMAINDER: {
        int left = n->first;
        int right = e->program->nodes[left].next;
        if (!expression(e, left) || !expression(e, right)) return false;
        if (n->op == LC_REMAINDER)
            line(e, "int t%d = logo_remainder(t%d, t%d);\n", id, left, right);
        else
            line(e, "int t%d = logo_integer((long)t%d %c t%d);\n", id, left,
                 n->op == LC_ADD ? '+' : '-', right);
        return true;
    }
    default:
        return error(e, n, "expects an integer expression in this position");
    }
}

static bool call(Emitter *e, int id, bool value)
{
    const LcNode *n = &e->program->nodes[id];
    if (n->op == LC_CALL && e->reporter[n->proc] != value)
        return error(e, n, value ? "command cannot supply a value" : "reporter output must be used");
    if (n->op == LC_CIRCUIT && !value)
        return error(e, n, "Circuit reporter output must be used");

    // Evaluate inputs left to right, regardless of C's argument evaluation order.
    for (int i = n->first; i; i = e->program->nodes[i].next)
        if (!expression(e, i)) return false;
    if (value) line(e, "int t%d = ", id);
    else line(e, "");
    if (n->op == LC_CIRCUIT) fputs("logo_integer(clcircuit(", e->out);
    else fprintf(e->out, "procedure%d(", n->proc);
    const char *separator = "";
    for (int i = n->first; i; i = e->program->nodes[i].next) {
        fprintf(e->out, "%st%d", separator, i);
        separator = ", ";
    }
    fputs(n->op == LC_CIRCUIT ? "));\n" : ");\n", e->out);
    return true;
}

static bool statements(Emitter *e, int id, bool outer)
{
    for (; id; id = e->program->nodes[id].next) {
        const LcNode *n = &e->program->nodes[id];
        int new_binding = -1;
        if (n->op == LC_LOCALMAKE && outer && variable(e, n->text) < 0) {
            new_binding = e->bound;
            line(e, "int v%d;\n", new_binding);
        }
        line(e, "{\n");
        ++e->indent;
        switch (n->op) {
        case LC_LOCALMAKE: case LC_MAKE: {
            bool declare = n->op == LC_LOCALMAKE;
            int binding = variable(e, n->text);
            if (declare && !outer)
                return error(e, n, "LOCALMAKE must be at the outer level of its procedure");
            if (binding < 0 && !declare)
                return error(e, n, "MAKE needs a parameter or an earlier LOCALMAKE");
            if (!expression(e, n->first)) return false;
            if (new_binding >= 0) {
                binding = e->bound++;
                e->names[binding] = n->text;
            }
            line(e, "v%d = t%d;\n", binding, n->first);
            line(e, "(void)v%d;\n", binding);
            break;
        }
        case LC_CALL:
            if (!call(e, id, false)) return false;
            break;
        case LC_PRINT: {
            const LcNode *word = &e->program->nodes[n->first];
            if (word->op != LC_WORD) return error(e, n, "PRINT requires a literal word");
            line(e, "logo_print(");
            string_literal(e->out, word->text);
            fputs(");\n", e->out);
            break;
        }
        case LC_OUTPUT:
            if (e->scope < 0) return error(e, n, "OUTPUT needs a reporter procedure");
            if (!expression(e, n->first)) return false;
            line(e, "return t%d;\n", n->first);
            break;
        case LC_STOP:
            if (e->scope < 0) return error(e, n, "STOP needs a command procedure");
            if (e->reporter[e->scope]) return error(e, n, "reporter must use OUTPUT");
            line(e, "return;\n");
            break;
        case LC_IF: case LC_IFELSE: {
            const LcNode *test = &e->program->nodes[n->first];
            const char *op = test->op == LC_EQ ? "==" : test->op == LC_NE ? "!=" :
                             test->op == LC_LT ? "<" : test->op == LC_GT ? ">" : NULL;
            if (!op) return error(e, test, "IF requires an integer comparison");
            int left = test->first, right = e->program->nodes[left].next;
            if (!expression(e, left) || !expression(e, right)) return false;
            line(e, "if (t%d %s t%d) {\n", left, op, right);
            ++e->indent;
            if (!statements(e, n->body, false)) return false;
            --e->indent;
            if (n->op == LC_IFELSE) {
                line(e, "} else {\n");
                ++e->indent;
                if (!statements(e, n->else_body, false)) return false;
                --e->indent;
            }
            line(e, "}\n");
            break;
        }
        case LC_FOREVER:
            line(e, "for (;;) {\n");
            ++e->indent;
            if (!statements(e, n->body, false)) return false;
            --e->indent;
            line(e, "}\n");
            break;
        default:
            return error(e, n, "does not support this instruction");
        }
        --e->indent;
        line(e, "}\n");
    }
    return true;
}

static void signature(Emitter *e, int index, bool prototype)
{
    const LcProc *proc = &e->program->procs[index];
    fprintf(e->out, "static %s procedure%d(", e->reporter[index] ? "int" : "void", index);
    if (!proc->arity) fputs("void", e->out);
    for (int i = 0; i < proc->arity; ++i)
        fprintf(e->out, "%sint v%d", i ? ", " : "", i);
    fputs(prototype ? ");\n" : ")\n{\n", e->out);
}

bool lc_emit_mcs51(FILE *out, const LcProgram *program, const char *filename, FILE *errors)
{
    Emitter e = {.out = out, .errors = errors, .program = program, .filename = filename, .indent = 1};
    bool checked = false, circuit = false, printing = false, remainder = false;
    for (int i = 1; i <= program->node_count; ++i) {
        const LcNode *node = &program->nodes[i];
        LcOp op = node->op;
        if (node->bar_literal) {
            fprintf(errors, "%s:%u:%u: quoted bar word is outside the MCS-51 profile\n",
                    filename, node->line, node->column);
            return false;
        }
        if (op == LC_OUTPUT_SELF) {
            fprintf(errors, "%s:%u:%u: direct OUTPUT self-call is outside the MCS-51 profile\n",
                    filename, node->line, node->column);
            return false;
        }
        checked |= op == LC_ADD || op == LC_SUB || op == LC_CIRCUIT;
        circuit |= op == LC_CIRCUIT;
        printing |= op == LC_PRINT;
        remainder |= op == LC_REMAINDER;
    }
    for (int i = 0; i < program->proc_count; ++i) {
        const LcProc *proc = &program->procs[i];
        e.reporter[i] = reports(program, proc->body);
        if (e.reporter[i] && !cannot_fall_through(program, proc->body)) {
            fprintf(errors, "%s:%u:%u: MCS-51 reporter %s can finish without OUTPUT\n",
                    filename, proc->line, proc->column, proc->name);
            return false;
        }
    }
    fputs("/* Generated by logoc --target mcs51. */\n", out);
    if (circuit) fputs("extern int clcircuit(int, int, int, int, int);\n", out);
    if (checked || remainder) fputs("static void logo_fault(void) { for (;;) {} }\n", out);
    if (checked) fputs("static int logo_integer(long n) {\n"
                       "    if (n < -32767L || n > 32767L) logo_fault();\n"
                       "    return (int)n;\n}\n", out);
    if (remainder) fputs("static int logo_remainder(int a, int b) {\n"
                         "    if (b == 0) logo_fault();\n"
                         "    return a % b;\n}\n", out);
    if (printing) fputs("extern int putchar(int);\n"
                          "static void logo_print(const char *text) {\n"
                          "    while (*text) putchar((unsigned char)*text++);\n"
                          "    putchar('\\n');\n}\n", out);
    for (int i = 0; i < program->proc_count; ++i) signature(&e, i, true);
    for (int i = 0; i < program->proc_count; ++i) {
        e.scope = i;
        const LcProc *proc = &program->procs[i];
        e.bound = proc->arity;
        for (int j = 0; j < proc->arity; ++j) e.names[j] = proc->params[j];
        signature(&e, i, false);
        for (int j = 0; j < proc->arity; ++j) line(&e, "(void)v%d;\n", j);
        if (!statements(&e, proc->body, true)) return false;
        fputs("}\n", out);
    }
    e.scope = -1;
    e.bound = 0;
    fputs("int main(void)\n{\n", out);
    for (int i = 0; i < program->proc_count; ++i) line(&e, "(void)procedure%d;\n", i);
    if (!statements(&e, program->main_body, true)) return false;
    fputs("    return 0;\n}\n", out);
    return !ferror(out);
}
