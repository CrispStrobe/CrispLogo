//
//  Pico Logo
//  Copyright 2026 Blair Leduc. See LICENSE for details.
//
//  Tests for control flow primitives: run, repeat, repcount, stop, output, while, do.while
//

#include "test_scaffold.h"

void setUp(void)
{
    test_scaffold_setUp();
    primitives_control_reset_test_state();
}

void tearDown(void)
{
    test_scaffold_tearDown();
}

//==========================================================================
// Control Flow Primitive Tests
//==========================================================================

void test_repeat(void)
{
    run_string("repeat 3 [print 1]");
    TEST_ASSERT_EQUAL_STRING("1\n1\n1\n", output_buffer);
}

// B93: each top-level command reparses its literal body. Once its words
// are interned, repeating the same command must not consume an arena cell.
void test_top_level_repeat_reuses_body_cells(void)
{
    // Fill with a live list until the shared frontier first limits ATOMS.
    // In an empty workspace the atom cap would hide any lost cells.
    size_t initial_atoms = mem_free_atoms();
    Node held = NODE_NIL;
    while (mem_free_atoms() == initial_atoms)
    {
        held = mem_cons(NODE_NIL, held);
        TEST_ASSERT_FALSE(mem_is_nil(held));
    }
    TEST_ASSERT_TRUE(var_set("held", value_list(held)));

    const char *line = "repeat 3 [ignore 42]";
    TEST_ASSERT_EQUAL(RESULT_NONE, run_string(line).status);
    size_t before_nodes = mem_free_nodes();
    size_t before_atoms = mem_free_atoms();
    for (int i = 0; i < 64; i++)
    {
        TEST_ASSERT_EQUAL(RESULT_NONE, run_string(line).status);
    }
    TEST_ASSERT_EQUAL(before_nodes, mem_free_nodes());
    TEST_ASSERT_EQUAL(before_atoms, mem_free_atoms());
}

static void check_repeat_cleanup(const char *line, ResultStatus expected)
{
    TEST_ASSERT_EQUAL(expected, run_string(line).status);
    size_t before = mem_free_nodes();
    TEST_ASSERT_EQUAL(expected, run_string(line).status);
    TEST_ASSERT_EQUAL(before, mem_free_nodes());
}

void test_top_level_repeat_releases_parenthesized_and_skipped_bodies(void)
{
    check_repeat_cleanup("(repeat 2 [print repcount])", RESULT_NONE);
    check_repeat_cleanup("repeat 0 [unknown.command]", RESULT_NONE);
    TEST_ASSERT_EQUAL_STRING("1\n2\n1\n2\n", output_buffer);
}

void test_top_level_repeat_releases_body_on_error_and_throw(void)
{
    check_repeat_cleanup("repeat 2 [unknown.command]", RESULT_ERROR);
    check_repeat_cleanup("repeat 2 [throw \"done]", RESULT_THROW);
    TEST_ASSERT_EQUAL(RESULT_NONE, run_string("repeat 1 [print 9]").status);
    TEST_ASSERT_EQUAL_STRING("9\n", output_buffer);
}

void test_top_level_repeat_preserves_shared_lists(void)
{
    TEST_ASSERT_EQUAL(RESULT_NONE,
        run_string("repeat 1 [make \"saved [alpha [beta gamma]]]").status);
    TEST_ASSERT_EQUAL(RESULT_NONE,
        run_string("make \"body [print first :saved]").status);
    TEST_ASSERT_EQUAL(RESULT_NONE, run_string("repeat 1 last list [other] :body").status);
    // Reuse temporary cells, then read both the escaped nested list and
    // the caller-owned instruction list again from the same workspace.
    TEST_ASSERT_EQUAL(RESULT_NONE, run_string("repeat 3 [ignore 42]").status);
    TEST_ASSERT_EQUAL(RESULT_NONE, run_string("repeat 1 :body").status);
    TEST_ASSERT_EQUAL(RESULT_NONE, run_string("show :saved").status);
    TEST_ASSERT_EQUAL_STRING("alpha\nalpha\n[alpha [beta gamma]]\n", output_buffer);
}

void test_repeat_preserves_procedure_body_across_recycle(void)
{
    define_proc("twice", NULL, 0, "repeat 2 [recycle print repcount]");
    TEST_ASSERT_EQUAL(RESULT_NONE, run_string("twice").status);
    TEST_ASSERT_EQUAL(RESULT_NONE, run_string("repeat 2 [recycle print 9]").status);
    TEST_ASSERT_EQUAL(RESULT_NONE, run_string("twice").status);
    TEST_ASSERT_EQUAL_STRING("1\n2\n9\n9\n1\n2\n", output_buffer);
}

void test_repcount_basic(void)
{
    // repcount should output current repeat iteration (1-based)
    run_string("repeat 3 [print repcount]");
    TEST_ASSERT_EQUAL_STRING("1\n2\n3\n", output_buffer);
}

void test_repcount_no_repeat(void)
{
    // repcount outside repeat should output -1
    Result r = eval_string("repcount");
    TEST_ASSERT_EQUAL(RESULT_OK, r.status);
    TEST_ASSERT_EQUAL_FLOAT(-1.0f, r.value.as.number);
}

void test_repcount_nested(void)
{
    // repcount should output innermost repeat count
    run_string("repeat 2 [repeat 3 [print repcount]]");
    TEST_ASSERT_EQUAL_STRING("1\n2\n3\n1\n2\n3\n", output_buffer);
}

void test_repcount_used_in_expression(void)
{
    // repcount can be used in arithmetic expressions
    run_string("repeat 3 [print repcount * 10]");
    TEST_ASSERT_EQUAL_STRING("10\n20\n30\n", output_buffer);
}

void test_repeat_arg_collection_does_not_leak_past_bracket(void)
{
    // P3-012 regression: argument collection inside [ ... ] must not
    // over-consume past the closing ']'. `sum` defaults to 2 inputs;
    // here it appears as the last expression inside the repeat body.
    // If the bracket bound were leaked, `sum` would steal `]` (or the
    // tokens after) and either error out or print something other than
    // "5\n5\n5\n".
    reset_output();
    run_string("repeat 3 [print sum 2 3]");
    TEST_ASSERT_EQUAL_STRING("5\n5\n5\n", output_buffer);
}

void test_repeat_inner_arg_collection_stops_at_closing_bracket(void)
{
    // P3-012 regression: nested case. The inner `print sum 2 3` ends
    // exactly at the inner `]`; the outer `repeat` must still see the
    // tokens after the outer `]` consumed correctly (here: nothing,
    // followed by EOF). A leaky bound would see `print` swallow the
    // outer `]` and produce wrong output or an error.
    reset_output();
    run_string("repeat 2 [repeat 1 [print sum 1 2]]");
    TEST_ASSERT_EQUAL_STRING("3\n3\n", output_buffer);
}

void test_forever_with_stop(void)
{
    // forever should repeat until stop is called
    run_string("make \"x 1");
    reset_output();
    run_string("forever [print :x if :x = 3 [stop] make \"x :x + 1]");
    TEST_ASSERT_EQUAL_STRING("1\n2\n3\n", output_buffer);
}

void test_forever_repcount(void)
{
    // repcount should work in forever loops (1-based)
    run_string("forever [print repcount if repcount = 3 [stop]]");
    TEST_ASSERT_EQUAL_STRING("1\n2\n3\n", output_buffer);
}

void test_forever_repcount_nested_in_repeat(void)
{
    // repcount should report innermost loop count
    // Use throw/catch to exit just the forever loop, not the outer repeat
    run_string("repeat 2 [catch \"done [forever [print repcount if repcount = 2 [throw \"done]]]]");
    TEST_ASSERT_EQUAL_STRING("1\n2\n1\n2\n", output_buffer);
}

void test_stop(void)
{
    // stop at toplevel should error
    Result r = run_string("stop");
    TEST_ASSERT_EQUAL(RESULT_ERROR, r.status);
    TEST_ASSERT_EQUAL(ERR_ONLY_IN_PROCEDURE, result_get_error_code(r));
}

void test_output(void)
{
    // output at toplevel should error
    Result r = run_string("output 99");
    TEST_ASSERT_EQUAL(RESULT_ERROR, r.status);
    TEST_ASSERT_EQUAL(ERR_ONLY_IN_PROCEDURE, result_get_error_code(r));
}

void test_output_in_if_expression_at_toplevel(void)
{
    // op inside an if expression at toplevel should error (error 33)
    run_string("make \"x 5");
    Result r = run_string("pr (if :x > 5 [op \"big] [op \"small])");
    TEST_ASSERT_EQUAL(RESULT_ERROR, r.status);
    TEST_ASSERT_EQUAL(ERR_ONLY_IN_PROCEDURE, result_get_error_code(r));
}

void test_run_list(void)
{
    run_string("make \"x [print 42]");
    run_string("run :x");
    TEST_ASSERT_EQUAL_STRING("42\n", output_buffer);
}

void test_runresult_with_value(void)
{
    // An expression that outputs a value becomes a one-member list.
    reset_output();
    run_string("show runresult [sum 2 3]");
    TEST_ASSERT_EQUAL_STRING("[5]\n", output_buffer);
}

void test_runresult_without_value(void)
{
    // A command that outputs nothing becomes the empty list. (print runs
    // first, so its output precedes show's.)
    reset_output();
    run_string("show runresult [print \"done]");
    TEST_ASSERT_EQUAL_STRING("done\n[]\n", output_buffer);
}

void test_runresult_list_value(void)
{
    // A list-valued output is wrapped, not flattened.
    reset_output();
    run_string("show runresult [se \"a \"b]");
    TEST_ASSERT_EQUAL_STRING("[[a b]]\n", output_buffer);
}

void test_runresult_empty_list_is_empty(void)
{
    // Running the empty list produces no value.
    Result r = eval_string("runresult []");
    TEST_ASSERT_EQUAL(RESULT_OK, r.status);
    TEST_ASSERT_EQUAL(VALUE_LIST, r.value.type);
    TEST_ASSERT_TRUE(mem_is_nil(r.value.as.node));
}

void test_runresult_stored_and_reused(void)
{
    // The idiomatic use: capture and inspect what a list did.
    run_string("make \"r runresult [sum 40 2]");
    reset_output();
    run_string("show :r");
    TEST_ASSERT_EQUAL_STRING("[42]\n", output_buffer);

    reset_output();
    run_string("show empty? runresult [make \"z 1]");
    TEST_ASSERT_EQUAL_STRING("true\n", output_buffer);
}

void test_runresult_propagates_error(void)
{
    Result r = eval_string("runresult [sum 1 \"notanumber]");
    TEST_ASSERT_EQUAL(RESULT_ERROR, r.status);
    TEST_ASSERT_EQUAL(ERR_DOESNT_LIKE_INPUT, result_get_error_code(r));
}

// Test infix subtraction inside lists - Logo evaluates infix operators when list is run
void test_infix_minus_in_list(void)
{
    // First test: basic infix minus after variable reference
    // :x - 1 should be evaluated as infix subtraction (space after -)
    run_string("make \"x 3");
    reset_output();
    run_string("print :x - 1");
    // Should print 2 (3 - 1)
    TEST_ASSERT_EQUAL_STRING("2\n", output_buffer);
    
    // Second test: inside a repeat list
    reset_output();
    run_string("repeat 2 [print sum 1 :x - 1]");
    // sum 1 (:x - 1) = sum 1 2 = 3, printed twice
    TEST_ASSERT_EQUAL_STRING("3\n3\n", output_buffer);
}

//==========================================================================
// while Tests
//==========================================================================

void test_while_basic(void)
{
    // while tests predicate first, runs list if true
    run_string("make \"x 1");
    reset_output();
    run_string("while [:x < 4] [print :x make \"x :x + 1]");
    TEST_ASSERT_EQUAL_STRING("1\n2\n3\n", output_buffer);
}

void test_while_never_runs(void)
{
    // while should not run list if predicate is initially false
    run_string("make \"x 10");
    reset_output();
    run_string("while [:x < 5] [print :x]");
    TEST_ASSERT_EQUAL_STRING("", output_buffer);
}

void test_while_with_stop(void)
{
    // stop should exit the while loop
    run_string("make \"x 1");
    reset_output();
    run_string("while [:x < 10] [print :x if :x = 3 [stop] make \"x :x + 1]");
    TEST_ASSERT_EQUAL_STRING("1\n2\n3\n", output_buffer);
}

void test_while_invalid_predicate(void)
{
    // while should error if predicate list doesn't output true/false
    Result r = eval_string("while [\"notbool] [print 1]");
    TEST_ASSERT_EQUAL(RESULT_ERROR, r.status);
}

//==========================================================================
// do.while Tests
//==========================================================================

void test_do_while_basic(void)
{
    // do.while runs list at least once, then checks predicate
    run_string("make \"x 1");
    reset_output();
    run_string("do.while [print :x make \"x :x + 1] [:x < 4]");
    TEST_ASSERT_EQUAL_STRING("1\n2\n3\n", output_buffer);
}

void test_do_while_runs_once(void)
{
    // do.while should run list at least once even if predicate is false
    run_string("make \"x 10");
    reset_output();
    run_string("do.while [print :x] [:x < 5]");
    TEST_ASSERT_EQUAL_STRING("10\n", output_buffer);
}

void test_do_while_with_stop(void)
{
    // stop should exit the do.while loop
    run_string("make \"x 1");
    reset_output();
    run_string("do.while [print :x if :x = 3 [stop] make \"x :x + 1] [:x < 10]");
    TEST_ASSERT_EQUAL_STRING("1\n2\n3\n", output_buffer);
}

void test_do_while_invalid_predicate(void)
{
    // do.while should error if predicate list doesn't output true/false (after first iteration)
    reset_output();
    Result r = eval_string("do.while [print 1] [\"notbool]");
    TEST_ASSERT_EQUAL(RESULT_ERROR, r.status);
    // Should have printed once before error
    TEST_ASSERT_EQUAL_STRING("1\n", output_buffer);
}

//==========================================================================
// until Tests
//==========================================================================

void test_until_basic(void)
{
    // until tests predicate first, runs list if false, until predicate becomes true
    run_string("make \"x 1");
    reset_output();
    run_string("until [:x > 3] [print :x make \"x :x + 1]");
    TEST_ASSERT_EQUAL_STRING("1\n2\n3\n", output_buffer);
}

void test_until_never_runs(void)
{
    // until should not run list if predicate is initially true
    run_string("make \"x 10");
    reset_output();
    run_string("until [:x > 5] [print :x]");
    TEST_ASSERT_EQUAL_STRING("", output_buffer);
}

void test_until_with_stop(void)
{
    // stop should exit the until loop
    run_string("make \"x 1");
    reset_output();
    run_string("until [:x > 10] [print :x if :x = 3 [stop] make \"x :x + 1]");
    TEST_ASSERT_EQUAL_STRING("1\n2\n3\n", output_buffer);
}

void test_until_invalid_predicate(void)
{
    // until should error if predicate list doesn't output true/false
    Result r = eval_string("until [\"notbool] [print 1]");
    TEST_ASSERT_EQUAL(RESULT_ERROR, r.status);
}

//==========================================================================
// do.until Tests
//==========================================================================

void test_do_until_basic(void)
{
    // do.until runs list at least once, then checks predicate, stops when true
    run_string("make \"x 1");
    reset_output();
    run_string("do.until [print :x make \"x :x + 1] [:x > 3]");
    TEST_ASSERT_EQUAL_STRING("1\n2\n3\n", output_buffer);
}

void test_do_until_runs_once(void)
{
    // do.until should run list at least once even if predicate is true
    run_string("make \"x 10");
    reset_output();
    run_string("do.until [print :x] [:x > 5]");
    TEST_ASSERT_EQUAL_STRING("10\n", output_buffer);
}

void test_do_until_with_stop(void)
{
    // stop should exit the do.until loop
    run_string("make \"x 1");
    reset_output();
    run_string("do.until [print :x if :x = 3 [stop] make \"x :x + 1] [:x > 10]");
    TEST_ASSERT_EQUAL_STRING("1\n2\n3\n", output_buffer);
}

void test_do_until_invalid_predicate(void)
{
    // do.until should error if predicate list doesn't output true/false (after first iteration)
    reset_output();
    Result r = eval_string("do.until [print 1] [\"notbool]");
    TEST_ASSERT_EQUAL(RESULT_ERROR, r.status);
    // Should have printed once before error
    TEST_ASSERT_EQUAL_STRING("1\n", output_buffer);
}

//==========================================================================
// Comment (;) Tests
//==========================================================================
//
// Per the language reference, `;` introduces a comment that runs to the
// end of the line. The lexer strips it before tokens reach the evaluator,
// so a line that contains only a comment produces no instructions.

void test_comment_with_list(void)
{
    // ; followed by a list should be ignored — entire line is comment.
    Result r = run_string("; [This is a comment]");
    TEST_ASSERT_EQUAL(RESULT_NONE, r.status);
}

void test_comment_with_word(void)
{
    // ; followed by a word should be ignored.
    Result r = run_string("; \"comment");
    TEST_ASSERT_EQUAL(RESULT_NONE, r.status);
}

void test_comment_in_procedure(void)
{
    // ; should work inside procedures. The comment runs to end of line, so
    // the closing brackets have to be on the next line to be seen at all.
    run_string("define \"test.comment [[] [print 42 ; trailing comment\n]]");
    reset_output();
    run_string("test.comment");
    TEST_ASSERT_EQUAL_STRING("42\n", output_buffer);
}

void test_comment_inline(void)
{
    // ; can be used inline with other commands.
    reset_output();
    run_string("print 1 ; trailing comment");
    TEST_ASSERT_EQUAL_STRING("1\n", output_buffer);
}

//==========================================================================
// for Tests
//==========================================================================

void test_for_basic(void)
{
    // Basic for loop with default step (ascending)
    run_string("for [i 1 3] [print :i]");
    TEST_ASSERT_EQUAL_STRING("1\n2\n3\n", output_buffer);
}

void test_for_descending(void)
{
    // for loop with descending range (default step -1)
    run_string("for [i 3 1] [print :i]");
    TEST_ASSERT_EQUAL_STRING("3\n2\n1\n", output_buffer);
}

void test_for_explicit_step(void)
{
    // for loop with explicit step
    run_string("for [i 2 7 1.5] [print :i]");
    TEST_ASSERT_EQUAL_STRING("2\n3.5\n5\n6.5\n", output_buffer);
}

void test_for_negative_step(void)
{
    // for loop with explicit negative step
    run_string("for [i 10 1 -3] [print :i]");
    TEST_ASSERT_EQUAL_STRING("10\n7\n4\n1\n", output_buffer);
}

void test_for_zero_trip(void)
{
    // Zero-trip for (explicit step leads to immediate termination)
    // for [i 1 0 1] should not run because 1-0=1 has same sign as step=1
    run_string("for [i 1 0 1] [print :i]");
    TEST_ASSERT_EQUAL_STRING("", output_buffer);
}

void test_for_no_explicit_step_runs_once(void)
{
    // Without explicit step, the loop should run at least once
    // for [i 1 1] should run once with i=1
    run_string("for [i 1 1] [print :i]");
    TEST_ASSERT_EQUAL_STRING("1\n", output_buffer);
}

void test_for_with_stop(void)
{
    // stop should exit the for loop
    run_string("for [i 1 10] [print :i if :i = 3 [stop]]");
    TEST_ASSERT_EQUAL_STRING("1\n2\n3\n", output_buffer);
}

void test_for_with_output(void)
{
    // output should exit the for loop and return a value
    // This test uses a procedure context - procedure calls return RESULT_OK
    run_string("define \"testfor [[] [for [i 1 10] [if :i = 5 [output :i * 2]]]]");
    Result r = eval_string("testfor");
    TEST_ASSERT_EQUAL(RESULT_OK, r.status);
    TEST_ASSERT_EQUAL_FLOAT(10.0f, r.value.as.number);
}

void test_for_local_variable(void)
{
    // The loop variable should be local (not pollute global scope)
    run_string("make \"i 999");
    reset_output();
    run_string("for [i 1 3] [print :i]");
    TEST_ASSERT_EQUAL_STRING("1\n2\n3\n", output_buffer);
    reset_output();
    // Check that :i is still 999 after the loop
    run_string("print :i");
    TEST_ASSERT_EQUAL_STRING("999\n", output_buffer);
}

void test_for_evaluated_start(void)
{
    // Start value can be an expression (list to be run)
    run_string("for [i [1 + 1] 4] [print :i]");
    TEST_ASSERT_EQUAL_STRING("2\n3\n4\n", output_buffer);
}

void test_for_evaluated_limit(void)
{
    // Limit value can be an expression (list to be run)
    run_string("for [i 1 [2 + 3]] [print :i]");
    TEST_ASSERT_EQUAL_STRING("1\n2\n3\n4\n5\n", output_buffer);
}

void test_for_evaluated_step(void)
{
    // Step value can be an expression (list to be run)
    run_string("for [i 0 10 [1 + 2]] [print :i]");
    TEST_ASSERT_EQUAL_STRING("0\n3\n6\n9\n", output_buffer);
}

void test_for_evaluates_word_bounds_in_the_callers_scope(void)
{
    TEST_ASSERT_EQUAL(RESULT_OK, proc_define_from_text(
        "to backwards :start :limit :step\n"
        "for [i :start :limit :step] [print :i]\nend").status);
    TEST_ASSERT_EQUAL(RESULT_NONE, run_string("backwards 5 1 -2").status);
    TEST_ASSERT_EQUAL_STRING("5\n3\n1\n", output_buffer);
}

void test_for_calls_a_word_reporter_once_before_the_loop(void)
{
    TEST_ASSERT_EQUAL(RESULT_OK, proc_define_from_text(
        "to upper\nmake \"calls :calls + 1\noutput 2\nend").status);
    run_string("make \"calls 0");
    TEST_ASSERT_EQUAL(RESULT_NONE, run_string("for [i 1 upper] [print :i]").status);
    run_string("print :calls");
    TEST_ASSERT_EQUAL_STRING("1\n2\n1\n", output_buffer);
}

void test_for_word_bound_propagates_errors_before_running_body(void)
{
    Result r = run_string("for [i 1 :missing] [print 99]");
    TEST_ASSERT_EQUAL(RESULT_ERROR, r.status);
    TEST_ASSERT_EQUAL(ERR_NO_VALUE, result_get_error_code(r));
    run_string("make \"limit \"abc");
    r = run_string("for [i 1 :limit] [print 99]");
    TEST_ASSERT_EQUAL(RESULT_ERROR, r.status);
    TEST_ASSERT_EQUAL(ERR_DOESNT_LIKE_INPUT, result_get_error_code(r));
    TEST_ASSERT_EQUAL_STRING("", output_buffer);
}

void test_for_no_output_bound_names_the_original_word_after_recycle(void)
{
    TEST_ASSERT_EQUAL(RESULT_OK, proc_define_from_text(
        "to upper\nrecycle\nmake \"colors (list \"red \"green \"blue \"orange)\nend").status);
    Result r = run_string("for [i 1 upper] [print 99]");
    TEST_ASSERT_EQUAL(RESULT_ERROR, r.status);
    TEST_ASSERT_EQUAL(ERR_DOESNT_LIKE_INPUT, result_get_error_code(r));
    TEST_ASSERT_EQUAL_STRING("upper", result_get_error_arg(r));
    TEST_ASSERT_EQUAL_STRING("", output_buffer);
}

void test_for_self_call_in_final_instruction_returns_to_loop(void)
{
    TEST_ASSERT_EQUAL(RESULT_OK, proc_define_from_text(
        "to bound\nif :entered [output 2]\nmake \"entered \"true\n"
        "for [i 1 bound] [print :i]\nend").status);
    run_string("make \"entered \"false");
    TEST_ASSERT_EQUAL(RESULT_NONE, run_string("bound").status);
    TEST_ASSERT_EQUAL_STRING("1\n2\n", output_buffer);
}

void test_for_word_bound_propagates_throw_to_the_callers_catch(void)
{
    TEST_ASSERT_EQUAL(RESULT_OK, proc_define_from_text(
        "to upper\nthrow \"done\nend").status);
    Result r = run_string("catch \"done [for [i 1 upper] [print 99] print 88]");
    TEST_ASSERT_EQUAL(RESULT_NONE, r.status);
    run_string("print 23");
    TEST_ASSERT_EQUAL_STRING("23\n", output_buffer);
}

void test_for_reuses_word_bounds_without_consuming_a_cell_per_loop(void)
{
    run_string("make \"n 1");
    TEST_ASSERT_EQUAL(RESULT_NONE,
        run_string("repeat 200000 [for [i 1 :n] []]").status);
}

void test_for_takes_its_operands_before_a_bound_edits_the_control_list(void)
{
    run_string("make \"control [i lower 3 1]");
    TEST_ASSERT_EQUAL(RESULT_OK, proc_define_from_text(
        "to lower\n.setfirst bf bf bf :control 2\noutput 1\nend").status);
    TEST_ASSERT_EQUAL(RESULT_NONE, run_string("for :control [print :i]").status);
    run_string("show :control");
    TEST_ASSERT_EQUAL_STRING("1\n2\n3\n[i lower 3 2]\n", output_buffer);
}

void test_for_too_few_items(void)
{
    // for with less than 3 items should error
    Result r = eval_string("for [i 1] [print :i]");
    TEST_ASSERT_EQUAL(RESULT_ERROR, r.status);
}

void test_for_too_many_items(void)
{
    // for with more than 4 items should error
    Result r = eval_string("for [i 1 10 1 extra] [print :i]");
    TEST_ASSERT_EQUAL(RESULT_ERROR, r.status);
}

void test_for_non_word_varname(void)
{
    // Variable name must be a word, not a list
    Result r = eval_string("for [[i] 1 10] [print 1]");
    TEST_ASSERT_EQUAL(RESULT_ERROR, r.status);
}

void test_for_step_zero(void)
{
    // step=0 should be an error (infinite loop)
    Result r = eval_string("for [i 1 10 0] [print :i]");
    TEST_ASSERT_EQUAL(RESULT_ERROR, r.status);
    // Body should not execute
    TEST_ASSERT_EQUAL_STRING("", output_buffer);
}

// Deep nesting: user procedures called inside repeat via run
// This exercises the C stack depth that caused stack overflow on Pico
void test_deep_nested_proc_in_repeat(void)
{
    // Define dashed.forward: repeat with simple commands inside
    Result r = proc_define_from_text(
        "to dashed.forward :side\n"
        "repeat :side / 10 [print 1]\n"
        "end");
    TEST_ASSERT_EQUAL(RESULT_OK, r.status);

    // Define square: repeat calling dashed.forward
    r = proc_define_from_text(
        "to square :side\n"
        "repeat 4 [dashed.forward :side / 2]\n"
        "end");
    TEST_ASSERT_EQUAL(RESULT_OK, r.status);

    // Define spin: repeat calling run which calls square
    r = proc_define_from_text(
        "to spin :times :commands\n"
        "repeat :times [run :commands]\n"
        "end");
    TEST_ASSERT_EQUAL(RESULT_OK, r.status);

    // Run: spin -> repeat -> run -> square -> repeat -> dashed.forward -> repeat
    // 3 levels of proc call, each inside repeat
    output_buffer[0] = '\0';
    run_string("spin 2 [square 100]");

    // Each square call: 4 sides × dashed.forward(50) → 50/10=5 repeats × print 1
    // = 4 × 5 = 20 lines of "1\n" per square call
    // 2 spins × 20 = 40 lines
    int count = 0;
    for (const char *p = output_buffer; *p; p++)
    {
        if (*p == '\n') count++;
    }
    TEST_ASSERT_EQUAL(40, count);
}

// Procedure calls inside repeat within a procedure
// When proc_depth > 0 and primitive_arg_depth == 0, OP_PROC_CALL is pushed.
void test_proc_call_in_repeat_within_procedure(void)
{
    // inc increments a global counter
    Result r = proc_define_from_text(
        "to inc\n"
        "make \"count :count + 1\n"
        "end");
    TEST_ASSERT_EQUAL(RESULT_OK, r.status);

    // outer calls repeat with inc — proc_depth > 0 inside outer's body
    r = proc_define_from_text(
        "to outer :n\n"
        "repeat :n [inc]\n"
        "end");
    TEST_ASSERT_EQUAL(RESULT_OK, r.status);

    run_string("make \"count 0");
    reset_output();
    run_string("outer 200");
    reset_output();

    run_string("print :count");
    TEST_ASSERT_EQUAL_STRING("200\n", output_buffer);
}

// Procedure as expression inside run within a procedure
void test_proc_expr_in_run_within_procedure(void)
{
    // double returns a value
    Result r = proc_define_from_text(
        "to double :x\n"
        "output :x * 2\n"
        "end");
    TEST_ASSERT_EQUAL(RESULT_OK, r.status);

    // wrapper uses run to evaluate double as expression
    r = proc_define_from_text(
        "to wrapper :x\n"
        "output run [double :x]\n"
        "end");
    TEST_ASSERT_EQUAL(RESULT_OK, r.status);

    run_string("print wrapper 21");
    TEST_ASSERT_EQUAL_STRING("42\n", output_buffer);
}

// CPS-in-primitives: if body calls procedure inside a procedure
void test_proc_call_in_if_within_procedure(void)
{
    Result r = proc_define_from_text(
        "to greet\n"
        "print [hello]\n"
        "end");
    TEST_ASSERT_EQUAL(RESULT_OK, r.status);

    r = proc_define_from_text(
        "to maybe.greet :flag\n"
        "if :flag [greet]\n"
        "end");
    TEST_ASSERT_EQUAL(RESULT_OK, r.status);

    run_string("maybe.greet \"true");
    TEST_ASSERT_EQUAL_STRING("hello\n", output_buffer);
}

// CPS-in-primitives: nested repeat+proc inside a procedure with many iterations
void test_many_iterations_proc_in_repeat_within_procedure(void)
{
    Result r = proc_define_from_text(
        "to bump\n"
        "make \"total :total + 1\n"
        "end");
    TEST_ASSERT_EQUAL(RESULT_OK, r.status);

    r = proc_define_from_text(
        "to stress :n\n"
        "repeat :n [bump]\n"
        "end");
    TEST_ASSERT_EQUAL(RESULT_OK, r.status);

    // Many iterations — with the old primitive_arg_depth approach this would
    // recurse deeply on the C stack; now each iteration is flat.
    run_string("make \"total 0");
    reset_output();
    run_string("stress 500");
    reset_output();

    run_string("print :total");
    TEST_ASSERT_EQUAL_STRING("500\n", output_buffer);
}

// CPS-in-primitives: procedure call + more commands in same list body
void test_proc_call_followed_by_commands_in_repeat(void)
{
    Result r = proc_define_from_text(
        "to noop\n"
        "end");
    TEST_ASSERT_EQUAL(RESULT_OK, r.status);

    r = proc_define_from_text(
        "to runner\n"
        "repeat 3 [noop print repcount]\n"
        "end");
    TEST_ASSERT_EQUAL(RESULT_OK, r.status);

    run_string("runner");
    TEST_ASSERT_EQUAL_STRING("1\n2\n3\n", output_buffer);
}

int main(void)
{
    UNITY_BEGIN();

    RUN_TEST(test_repeat);
    RUN_TEST(test_top_level_repeat_reuses_body_cells);
    RUN_TEST(test_top_level_repeat_releases_parenthesized_and_skipped_bodies);
    RUN_TEST(test_top_level_repeat_releases_body_on_error_and_throw);
    RUN_TEST(test_top_level_repeat_preserves_shared_lists);
    RUN_TEST(test_repeat_preserves_procedure_body_across_recycle);
    RUN_TEST(test_repcount_basic);
    RUN_TEST(test_repcount_no_repeat);
    RUN_TEST(test_repcount_nested);
    RUN_TEST(test_repcount_used_in_expression);
    RUN_TEST(test_repeat_arg_collection_does_not_leak_past_bracket);
    RUN_TEST(test_repeat_inner_arg_collection_stops_at_closing_bracket);
    RUN_TEST(test_forever_with_stop);
    RUN_TEST(test_forever_repcount);
    RUN_TEST(test_forever_repcount_nested_in_repeat);
    RUN_TEST(test_stop);
    RUN_TEST(test_output);
    RUN_TEST(test_output_in_if_expression_at_toplevel);
    RUN_TEST(test_run_list);
    RUN_TEST(test_runresult_with_value);
    RUN_TEST(test_runresult_without_value);
    RUN_TEST(test_runresult_list_value);
    RUN_TEST(test_runresult_empty_list_is_empty);
    RUN_TEST(test_runresult_stored_and_reused);
    RUN_TEST(test_runresult_propagates_error);
    RUN_TEST(test_infix_minus_in_list);
    RUN_TEST(test_while_basic);
    RUN_TEST(test_while_never_runs);
    RUN_TEST(test_while_with_stop);
    RUN_TEST(test_while_invalid_predicate);
    RUN_TEST(test_do_while_basic);
    RUN_TEST(test_do_while_runs_once);
    RUN_TEST(test_do_while_with_stop);
    RUN_TEST(test_do_while_invalid_predicate);
    RUN_TEST(test_until_basic);
    RUN_TEST(test_until_never_runs);
    RUN_TEST(test_until_with_stop);
    RUN_TEST(test_until_invalid_predicate);
    RUN_TEST(test_do_until_basic);
    RUN_TEST(test_do_until_runs_once);
    RUN_TEST(test_do_until_with_stop);
    RUN_TEST(test_do_until_invalid_predicate);
    RUN_TEST(test_comment_with_list);
    RUN_TEST(test_comment_with_word);
    RUN_TEST(test_comment_in_procedure);
    RUN_TEST(test_comment_inline);
    RUN_TEST(test_for_basic);
    RUN_TEST(test_for_descending);
    RUN_TEST(test_for_explicit_step);
    RUN_TEST(test_for_negative_step);
    RUN_TEST(test_for_zero_trip);
    RUN_TEST(test_for_no_explicit_step_runs_once);
    RUN_TEST(test_for_with_stop);
    RUN_TEST(test_for_with_output);
    RUN_TEST(test_for_local_variable);
    RUN_TEST(test_for_evaluated_start);
    RUN_TEST(test_for_evaluated_limit);
    RUN_TEST(test_for_evaluated_step);
    RUN_TEST(test_for_evaluates_word_bounds_in_the_callers_scope);
    RUN_TEST(test_for_calls_a_word_reporter_once_before_the_loop);
    RUN_TEST(test_for_word_bound_propagates_errors_before_running_body);
    RUN_TEST(test_for_no_output_bound_names_the_original_word_after_recycle);
    RUN_TEST(test_for_self_call_in_final_instruction_returns_to_loop);
    RUN_TEST(test_for_word_bound_propagates_throw_to_the_callers_catch);
    RUN_TEST(test_for_reuses_word_bounds_without_consuming_a_cell_per_loop);
    RUN_TEST(test_for_takes_its_operands_before_a_bound_edits_the_control_list);
    RUN_TEST(test_for_too_few_items);
    RUN_TEST(test_for_too_many_items);
    RUN_TEST(test_for_non_word_varname);
    RUN_TEST(test_for_step_zero);
    RUN_TEST(test_deep_nested_proc_in_repeat);
    RUN_TEST(test_proc_call_in_repeat_within_procedure);
    RUN_TEST(test_proc_expr_in_run_within_procedure);
    RUN_TEST(test_proc_call_in_if_within_procedure);
    RUN_TEST(test_many_iterations_proc_in_repeat_within_procedure);
    RUN_TEST(test_proc_call_followed_by_commands_in_repeat);

    return UNITY_END();
}
