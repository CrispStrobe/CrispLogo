//
//  Pico Logo
//  Copyright 2026 Blair Leduc. See LICENSE for details.
//
//  Control flow primitives: run, repeat, repcount, stop, output, while, do.while, for
//

#include "primitives.h"
#include "eval.h"
#include "value.h"
#include "variables.h"
#include <strings.h>  // for strcasecmp

// run list - runs the provided list as Logo code
static Result prim_run(Evaluator *eval, int argc, Value *args)
{
    UNUSED(argc);
    REQUIRE_LIST(args[0]);

    return eval_push_if(eval, args[0].as.node, true);
}

// runresult list - runs list as an instruction list; outputs a one-member
// list [value] if it produced a value, or the empty list [] if it did not.
static Result prim_runresult(Evaluator *eval, int argc, Value *args)
{
    UNUSED(argc);
    REQUIRE_LIST(args[0]);

    return eval_push_runresult(eval, args[0].as.node);
}

// forever - repeats the provided list indefinitely
static Result prim_forever(Evaluator *eval, int argc, Value *args)
{
    UNUSED(argc);
    REQUIRE_LIST(args[0]);

    return eval_push_forever(eval, args[0].as.node);
}

// repeat count list - repeats the provided list count times
static Result prim_repeat(Evaluator *eval, int argc, Value *args)
{
    UNUSED(argc);
    REQUIRE_NUMBER(args[0], count_f);
    REQUIRE_LIST(args[1]);

    int count = (int)count_f;
    return eval_push_repeat(eval, count, args[1].as.node);
}

bool primitive_is_repeat(const Primitive *prim)
{
    return prim->func == prim_repeat;
}

static Result prim_repcount(Evaluator *eval, int argc, Value *args)
{
    UNUSED(argc); UNUSED(args);
    
    // Return the innermost repeat count (1-based)
    return result_ok(value_number(eval->repcount));
}

static Result prim_stop(Evaluator *eval, int argc, Value *args)
{
    UNUSED(argc); UNUSED(args);
    if (eval->proc_depth == 0)
        return result_error(ERR_ONLY_IN_PROCEDURE);
    return result_stop();
}

static Result prim_output(Evaluator *eval, int argc, Value *args)
{
    UNUSED(argc);
    if (eval->proc_depth == 0)
        return result_error(ERR_ONLY_IN_PROCEDURE);
    return result_output(args[0]);
}

// ignore - does nothing
static Result prim_ignore(Evaluator *eval, int argc, Value *args)
{
    UNUSED(eval); UNUSED(argc); UNUSED(args);

    return result_none();
}

// Comments (`; ... <newline>`) are now stripped by the lexer to match the
// reference language: "the rest of the line is a comment." No primitive
// is registered for `;` because the lexer never emits it as a token.

// do.while list predicate_list - runs list repeatedly as long as predicate_list evaluates to true
// list is always run at least once
static Result prim_do_while(Evaluator *eval, int argc, Value *args)
{
    UNUSED(argc);
    REQUIRE_LIST(args[0]);
    REQUIRE_LIST(args[1]);

    return eval_push_do_while(eval, args[0].as.node, args[1].as.node);
}

// while predicate_list list - tests predicate_list and runs list if true, repeats until false
// list may not be run at all if predicate_list is initially false
static Result prim_while(Evaluator *eval, int argc, Value *args)
{
    UNUSED(argc);
    REQUIRE_LIST(args[0]);
    REQUIRE_LIST(args[1]);

    return eval_push_while(eval, args[0].as.node, args[1].as.node);
}

// do.until list predicate_list - runs list repeatedly until predicate_list evaluates to true
// list is always run at least once
static Result prim_do_until(Evaluator *eval, int argc, Value *args)
{
    UNUSED(argc);
    REQUIRE_LIST(args[0]);
    REQUIRE_LIST(args[1]);

    return eval_push_do_until(eval, args[0].as.node, args[1].as.node);
}

// until predicate_list list - tests predicate_list and runs list if false, repeats until true
// list may not be run at all if predicate_list is initially true
static Result prim_until(Evaluator *eval, int argc, Value *args)
{
    UNUSED(argc);
    REQUIRE_LIST(args[0]);
    REQUIRE_LIST(args[1]);

    return eval_push_until(eval, args[0].as.node, args[1].as.node);
}

// Evaluate one start, limit or step in the caller's scope.
static Result eval_for_bound(Evaluator *eval, Node member, float *out)
{
    if (mem_is_word(member) && value_to_number(value_word(member), out))
        return result_none();

    // The loop still needs the value. A reporter here is never a tail call.
    Result r = eval_run_value_expr(eval, member, false);
    if (r.status == RESULT_NONE)
    {
        Value input = mem_is_word(member) ? value_word(member) : value_list(member);
        return result_error_arg(ERR_DOESNT_LIKE_INPUT, NULL, value_to_string(input));
    }
    if (r.status != RESULT_OK)
        return r;
    if (!value_to_number(r.value, out))
        return result_error_arg(ERR_DOESNT_LIKE_INPUT, NULL, value_to_string(r.value));
    return result_none();
}

static Result start_for_loop(Evaluator *eval, const Node *members, size_t count,
                             Value control, Node body)
{
    float bounds[3];
    for (size_t i = 1; i < count; i++)
    {
        Result r = eval_for_bound(eval, members[i], &bounds[i - 1]);
        if (r.status != RESULT_NONE)
            return r;
    }

    float start = bounds[0];
    float limit = bounds[1];
    float step = count == 4 ? bounds[2] : (limit >= start ? 1.0f : -1.0f);
    if (step == 0.0f)
        return result_error_arg(ERR_DOESNT_LIKE_INPUT, NULL, value_to_string(control));

    const char *varname = mem_word_ptr(members[0]);
    // Save original variable state for restoration after the loop
    // This implements the "local to the for loop" semantics
    Value saved_value;
    bool had_value = var_get(varname, &saved_value);
    
    // Declare the variable as local if we're in a procedure scope
    // This allows var_set to update the local binding
    bool in_procedure = eval_in_procedure(eval);
    if (in_procedure)
    {
        if (!var_declare_local(varname))
        {
            return result_error(ERR_OUT_OF_SPACE);
        }
    }
    
    return eval_push_for(eval, varname, start, limit, step, body,
                         saved_value, had_value, in_procedure);
}


// for [varname start limit (step)] instructionlist
static Result prim_for(Evaluator *eval, int argc, Value *args)
{
    UNUSED(argc);
    REQUIRE_LIST(args[0]);
    REQUIRE_LIST(args[1]);

    // A bound can call user code and change the original control list.
    // Capture the operands before evaluating any of them.
    Node members[4];
    size_t count = 0;
    Node cell = mem_first_cell(args[0].as.node);
    while (!mem_is_nil(cell) && count < 4)
    {
        members[count++] = mem_car(cell);
        cell = mem_next_cell(cell);
    }
    if (count < 3 || !mem_is_nil(cell))
        return result_error_arg(ERR_TOO_FEW_ITEMS_LIST, NULL, value_to_string(args[0]));
    if (!mem_is_word(members[0]))
        return result_error_arg(ERR_DOESNT_LIKE_INPUT, NULL, value_to_string(args[0]));

    MemGcRootScope scope;
    mem_gc_roots_push(&scope, members, count);
    Result r = start_for_loop(eval, members, count, args[0], args[1].as.node);
    mem_gc_roots_pop(&scope);
    return r;
}


void primitives_control_flow_init(void)
{
    primitive_register("run", 1, prim_run);
    primitive_register("runresult", 1, prim_runresult);
    primitive_register("forever", 1, prim_forever);
    primitive_register("repeat", 2, prim_repeat);
    primitive_register("repcount", 0, prim_repcount);
    primitive_register("stop", 0, prim_stop);
    primitive_register("output", 1, prim_output);
    primitive_register("op", 1, prim_output); // Abbreviation
    primitive_register("ignore", 1, prim_ignore);
    primitive_register("do.while", 2, prim_do_while);
    primitive_register("while", 2, prim_while);
    primitive_register("do.until", 2, prim_do_until);
    primitive_register("until", 2, prim_until);
    primitive_register("for", 2, prim_for);
}
