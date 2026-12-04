# Compiling Pico Logo programs

Design proposal for CL10 and CL11, with later experiments for CL12. The
existing native CLI and browser worker execute the Pico Logo interpreter.
The first proposed compiler target is Linux x86-64 through C99, followed by
a JavaScript module emitted from the same analysed program. Each target has
to pass its own execution tests.

## What to borrow

| Project | Existing interface | Application to Logo |
| --- | --- | --- |
| [CrispBASIC compiler](https://github.com/CrispStrobe/crispbasic/blob/80d53fa36c5c9874c63b3a5dd7f9f99eb8e5f9cd/COMPILER.md) | The independent compiler emits C with a support runtime for an explicit BBC BASIC subset. Its CLI also offers a separate interpreter bundle. Native debug builds carry source and frame information. | Offer run, bundle and compile as distinct operations. Keep the Logo interpreter as an executable oracle. Emit ordinary C functions and control flow, with a small Logo runtime for observable language behaviour. Attach source locations before lowering. |
| [CrispCloud Office language registry](https://github.com/CrispStrobe/CrispCloud/blob/38593da789c7b81dc99ef94068cac71d7d14a424/packages/quds_office_engine/lib/src/automation/office_macro_language.dart) and [runtime](https://github.com/CrispStrobe/CrispCloud/blob/38593da789c7b81dc99ef94068cac71d7d14a424/packages/quds_office_engine/lib/src/automation/office_macro_runtime.dart) | The Quds adapters compile explicit Excel, Word or PowerPoint VBA-subset source to a bounded OfficeMacro plan. The host validates the plan and supplies tools, budgets and cancellation. | Represent calls such as printing and turtle drawing explicitly. Compilation has no device access. A target advertises its capabilities and the execution host supplies them. Logo loops, branches and procedures remain executable control flow; expanding them into a list of drawing commands at compile time loses input-dependent behaviour and Stop. |
| [ACK external EM](https://github.com/CrispStrobe/ack/blob/6b85d95111b34461ef181f4b2bb1bb0abc4b5b41/doc/EXTERNAL-EM.md) | External producers can emit readable EM, select a word/pointer model and runtime, then link and execute with ACK. EM44 supports an interpreted image and a separate Linux/i386 native route. EM22 has separate narrow-machine routes. | Add EM only after the Logo semantics and ABI have a working implementation. Start with console output and bounded arithmetic on EM44, link Logo helpers explicitly, compare both execution routes. Measure EM22 memory and helper costs before choosing one retro machine. |
| [Cowgol external-EM routes](https://github.com/CrispStrobe/cowgol/blob/8e9d82b0be6fa39b0f815b97913a29cb8225f0b7/README.md) | Cowgol owns language checking and static workspace allocation before targeting multiple machine backends. | Reuse that division of responsibility and the per-target execution tests. General Logo requires dynamic bindings, variable-size words/lists and recursive activations. A static workspace requires an explicitly bounded profile. |

## Language contract for the first pilot

A source-positioned syntax tree resolves procedure names, arities and
parentheses against a fixed set of definitions. Use the existing Pico lexer,
primitive catalogue and evaluator tests as the grammar reference. Normal calls
consume their default inputs; a parenthesised call can have different arity.
Preserve the distinction between grouping an infix expression and calling a
procedure with explicit inputs. Evaluate input expressions in order into
temporaries before a C call. C leaves the evaluation order of call arguments
unspecified.

Initially admit top-level procedure definitions before executable statements,
required inputs, recursion within a declared frame limit, numeric arithmetic,
quoted literal words for output and variable names, variable reads, literal-name
MAKE and LOCAL, PRINT, OUTPUT, procedure STOP, and literal bodies for REPEAT
and IF. Add the basic turtle operations once their host trace passes. A literal
instruction block in REPEAT is executable code; brackets in a data position
denote a Logo list. Refuse other forms at their original file, line and column
before publishing any executable. In particular, computed RUN, workspace
mutation such as DEFINE or ERASE, general list mutation, and dynamic LOAD
require separate implementation. The interpreter remains available for all of
these forms. The first pilot need not introduce an interpreter fallback.

Represent a dynamic frame with its caller link and named cells. Lookup and
assignment use the nearest live binding, then the global workspace, subject
to the interpreter's rules for unbound names and LOCAL. An optimized direct
slot access must give the same result in every admitted caller. OUTPUT
returns a value from the running Logo procedure, and procedure STOP returns
without a value. Host-requested Stop retires a run. Carry those outcomes
separately. Preserve REPCOUNT scope when that reporter is admitted.

Keep Pico's binary32 arithmetic, numeric-word coercion rules, word comparisons,
and command-versus-reporter errors. JavaScript needs explicit float rounding
at Logo operation boundaries and shared tests for output formatting. C needs
the same float and formatting policies. Both targets need deterministic hosts
for input, time and random values before admitting those operations.

The tree can lower to a small representation of procedures, value operations,
branches, calls, returns and host operations. Preserve an authored source span
and enclosing procedure on each executable operation. This is enough for
comparing C and JS, and later for breakpoints, step-into/over/out and variable
inspection. A generated C line or a machine instruction alone cannot distinguish
two actions in the same Logo block. The interpreter's current EvalOp records
hold live evaluation state, including token iterators; a portable compiler
artifact needs stable identifiers and operands independent of those records.

## Executable interpreter baseline

The [original fixture](../tests/fixtures/compiler/semantics.lgo) runs through
the production native file CLI and the real Wasm interpreter in the adapter
test. The native Linux baseline was built from
`a46f520cf8132996bfad501e2871aaccb5e9c620`. The same file ran on the
[published Linux and browser packages](https://github.com/CrispStrobe/pico-logo/blob/f5fa0f97c2a985d1ff8194f12e88bf17c5a650b4/docs/qualification/receipts/2026-12-04-distribution/README.md).
The browser archive had SHA-256
`7cd124859f71039d5f6695a5ad8d97f6550eb97d5330116021f739ea5397e540`.
The extracted module ran under Node. Each run produced the following lines,
empty stderr and status 0.

| Lines | Expected observation |
| --- | --- |
| `5`, `90` | A zero-input procedure changes the caller's parameter from 4 to 5. The same-named global retains 90. |
| `0` | 16,777,216 plus 1 rounds back to 16,777,216 before subtraction. |
| `-1` | The left input to DIFFERENCE increments a counter and returns 1. The right input increments it again and returns 2. |
| `120` | Recursive factorial returns through each pending multiplication. |
| `9` | The quoted word `007` supplies a numeric input to SUM. |
| `3`, `done` | STOP exits the procedure for 0, the next call prints 3, and its caller continues. |

Two additional interpreter observations set boundaries for a first compiler.

* `make "body sentence [print] [7]` followed by `run :body` prints 7 on the
  native interpreter. The proposed compiler diagnoses the computed RUN at its
  source span before producing any executable.
* A parent activation can have a local `x` set to 77 while a same-named
  global holds 8. The published Wasm interpreter returned the global 8 from
  a self-tail call in this situation, but returned 77 when a final STOP in
  the caller put the same call outside tail position. The evaluator reuses
  the frame for a self-tail call. Initially refuse self-tail calls whose
  dynamic binding behaviour the compiler cannot reproduce. Keep ordinary
  non-tail recursion, such as the factorial fixture, in the pilot.

## Delivery and evidence

1. **Interpreter baseline.** Set independent expected outputs and errors for
   original fixtures. Include dynamic read/write through a caller, recursion,
   nested prefix/infix expressions, a float rounding boundary, text that
   resembles a number, and an unsupported computed instruction list. Treat
   confirmed evaluator defects as explicit cases to resolve when establishing
   the oracle.
2. **Native C.** Generate and inspect C99, compile it with a real C toolchain,
   move the executable out of the checkout and run it. Compare stdout, stderr,
   return status and ordered host calls. Prove failure on an incorrect result
   and a positioned refusal on an unsupported form. Add a host cancellation
   poll at loop backedges and recursive calls. Compare constant-time primitives
   and bound any long-running host call separately.
3. **JavaScript and Wasm.** Emit a static ES module from the same program and
   run it in the existing worker ownership model. Compare the same observations
   under Node and a real browser, including stale-run suppression and restart.
   Compiling the generated C to an application Wasm module is a separate route
   with its own imports, memory limit and tests. Today's Wasm interpreter
   executes supplied Logo source.
4. **Target experiments.** Compare C via a contemporary toolchain with direct
   EM44 plus the C startup and Logo helpers. Time the same workloads and record
   executable size, runtime data, maximum frames and available memory. Try one
   constrained board or EM22 machine only after the program and its runtime
   have a measured budget. Research a compact bytecode VM if measurements
   identify a workload where it earns its additional runtime and maintenance.

Use an original parameterized square for turtle acceptance. Call it twice at
different lengths and run a variant that lifts the pen for one edge. Compare
ordered segments, pen state, final position/heading and rendered output using
the same origin and tolerance as the browser harness. Console and turtle
capabilities should remain independently selectable. A useful subsequent
fixture prompts for a length and draws multiple squares from that input.
