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
    Node expression = member;
    if (mem_is_word(member))
    {
        if (value_to_number(value_word(member), out))
            return result_none();

        // Evaluate a single word with the same token rules as a list member.
        expression = mem_cons(member, NODE_NIL);
        if (mem_is_nil(expression))
            return result_error(ERR_OUT_OF_SPACE);
    }

    // The loop still needs the value. A reporter here is never a tail call.
    bool saved_tail = eval->in_tail_position;
    eval->in_tail_position = false;
    Result r = eval_run_list_expr(eval, expression);
    eval->in_tail_position = saved_tail;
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

// for forcontrol instructionlist
// forcontrol is [varname start limit] or [varname start limit step]
// Runs instructionlist repeatedly with varname set to start, start+step, ...
// Loop ends when (current - limit) has same sign as step
static Result prim_for(Evaluator *eval, int argc, Value *args)
{
    UNUSED(argc);
    REQUIRE_LIST(args[0]);
    REQUIRE_LIST(args[1]);

    Node forcontrol = mem_first_cell(args[0].as.node);
    Node body = args[1].as.node;

    // Parse forcontrol: [varname start limit] or [varname start limit step]
    // Count elements
    int count = 0;
    Node temp = forcontrol;
    while (!mem_is_nil(temp))
    {
        count++;
        temp = mem_next_cell(temp);
    }
    
    if (count < 3 || count > 4)
    {
        return result_error_arg(ERR_TOO_FEW_ITEMS_LIST, NULL, value_to_string(args[0]));
    }
    
    // Extract elements
    Node elem1 = mem_car(forcontrol);
    Node rest1 = mem_next_cell(forcontrol);
    Node elem2 = mem_car(rest1);
    Node rest2 = mem_next_cell(rest1);
    Node elem3 = mem_car(rest2);
    Node rest3 = mem_next_cell(rest2);
    
    // First element must be a word (variable name)
    if (!mem_is_word(elem1))
    {
        return result_error_arg(ERR_DOESNT_LIKE_INPUT, NULL, value_to_string(args[0]));
    }
    const char *varname = mem_word_ptr(elem1);
    
    // Evaluate start value
    float start;
    Result r = eval_for_bound(eval, elem2, &start);
    if (r.status != RESULT_NONE)
    {
        return r;
    }
    
    // Evaluate limit value
    float limit;
    r = eval_for_bound(eval, elem3, &limit);
    if (r.status != RESULT_NONE)
    {
        return r;
    }
    
    // Evaluate step (optional)
    float step;
    bool has_explicit_step = !mem_is_nil(rest3);
    if (has_explicit_step)
    {
        Node elem4 = mem_car(rest3);
        r = eval_for_bound(eval, elem4, &step);
        if (r.status != RESULT_NONE)
        {
            return r;
        }
        if (step == 0.0f)
        {
            return result_error_arg(ERR_DOESNT_LIKE_INPUT, NULL, value_to_string(args[0]));
        }
    }
    else
    {
        // Default step: 1 or -1 depending on direction
        step = (limit >= start) ? 1.0f : -1.0f;
    }
    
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
