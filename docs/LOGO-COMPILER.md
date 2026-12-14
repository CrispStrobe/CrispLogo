# Compiling Pico Logo programs

The host build produces `logoc`, a compiler for a console and single-turtle
subset of Pico Logo. Its default target generates a self-contained C99 translation unit.
Each Logo procedure becomes a C function. Arithmetic operands are evaluated
left to right into temporaries, and `IF`, `IFELSE` and `REPEAT` become C branches
and loops. A small runtime implements Logo values, dynamic bindings, console
output, drawing and cancellation. The generated program carries the MIT
notice and the same number formatter as the interpreter.

Linux x86-64 users can [download the standalone compiler](qualification/receipts/2026-12-14-logoc-linux/README.md)
and use the extracted `./logoc` in the commands below. It includes the
default C99, compact C89, JavaScript and MCS-51 emitters without optional
CrispLib providers. The [browser compiler](qualification/receipts/2026-12-14-browser-compiler/README.md)
exposes C99, compact C89 and JavaScript.
Each archive identifies its source snapshot. JavaScript `FPUT` and extended
C99 page literals are available in the current source build and the tested
compiler package retained with the
[FPUT/page-literal qualification](qualification/2026-12-14-fput-page.md).
JavaScript `BUTFIRST`/`BF` and rich-C99 `LPUT` are available in the current
source and the exact tested browser compiler archive retained with the
[BUTFIRST/LPUT qualification](qualification/2026-12-14-butfirst-lput.md).
The unchanged startup insertion/sorting helpers and complete ten-piece
`pfs.head` helper are covered there. Distribution snapshots retain the source
versions in their manifests.
The current source also admits the pure rich-C99 `HTTP.ELEMENT` reporter
and the unchanged `pfs.parentlink` helper. Its bounded raw-markup contract is
described below. The complete unchanged startup drawing helpers have native
and packaged-JavaScript regression coverage, including independent circle
geometry, per-canvas raster comparison and cancellation/restart.
The preceding [REVERSE/MIME qualification](qualification/2026-12-14-reverse-mime.md)
retains its own tested compiler snapshot.
The [FIRST/extension qualification](qualification/2026-12-14-first-extension.md)
retains its own tested compiler and preceding word-reporter features;
the earlier distribution archives retain their recorded feature sets.

## Export a standalone JavaScript module

From the repository root, compile Hello and give its output to Node.

```sh
cmake --preset host
cmake --build --preset host --target logoc
build-host/logoc --target js examples/portable/hello.lgo -o hello.mjs
node --input-type=module -e 'import {runLogo} from "./hello.mjs"; process.exitCode = runLogo({write: text => process.stdout.write(text)})'
```

This prints `Hello from Pico Logo` and a newline. Move `hello.mjs` to run it elsewhere. The module includes the compiled procedures, runtime and project/PCG MIT notices. It requires ES modules and BigInt (ES2020). Each call to `runLogo(host)` starts a fresh workspace, turtle and random state. Earlier download hosts may import the same function as `run`.

| Optional host member | Behavior |
| --- | --- |
| `write(text)` | Receives each printed line including its newline. Returning `false` rejects it. |
| `readByte()` | Returns the next byte (0–255), −1 for EOF, −2 for an input error, or −3 for Stop. Omitting the callback supplies EOF. |
| `randomU32()` | Returns one integer JavaScript Number from 0 through 4,294,967,295 for an unseeded `RANDOM` call. Missing callbacks, invalid results and thrown exceptions produce a positioned Logo error. Seeded calls do not use it. |
| `turtle(event)` | Receives ordered `line`, `pose`, `clear`, `fullscreen`, `window`, `wrap`, `pen` and `background` events. Coordinates are in Logo units. Returning `false` rejects the event. |
| `viewport` | Pass `{width, height}` for wrapped movement. Both dimensions must be integers from 1 to 65,535. Each run reads the dimensions once. |
| `diagnostic({file, line, column, message})` | Receives the authored filename, one-based line and byte column, and Logo error text. |
| `cancelled()` | Returning a truthy value at a poll stops execution. |

The result is `0` for success, `1` for a Logo error and `2` for cooperative cancellation. Supply the callbacks the program needs. A drawing requires `turtle`, and a `PRINT` requires `write`. Exceptions from `randomU32` become `Random host rejected draw`; JavaScript exceptions from the other synchronous host callbacks propagate to their caller.

`FULLSCREEN` (or `FS`) asks the host to give its display to graphics. `WINDOW` lets the turtle move beyond the display edges. Each command sends one event carrying the current position, heading, visibility, pen and palette. For example, `cs fs window` sends `clear`, two `pose` events from `cs`, then `fullscreen` and `window`. A subsequent stroke can start or end offscreen.

Each run begins in `WINDOW`. After `WRAP`, a pen-down move sends a `line`
to the original endpoint, followed by a `pose` inside the viewport. The next
move starts at this pose. For example, `wrap setpos [162 -162]` on a
320 × 320 canvas draws towards (162, −162) and resumes at (−158, 158).
The host uses the original endpoint to [draw across every edge](#drawing-across-viewport-edges).
With the pen up, only the pose changes. Switching from `WINDOW` to `WRAP`
while offscreen resets position and heading to zero and sends `wrap` followed
by `pose`. With unknown or invalid dimensions, `WRAP` still sends its event.
The first wrapped move then reports `WRAP movement requires a turtle viewport`
at that move's source position before sending any stroke.

`SETPENCOLOR`/`SETPC` and `SETBACKGROUND`/`SETBG` update the palette indices
carried by every subsequent event, including strokes and `CLEARSCREEN`.
Each run starts with pen 254 and background 255. A background input must
be finite and between 0 and 254 before truncation. Pen inputs must be finite
and greater than −1 but less than 65,536; truncation and the low byte match
the C99 host (`setpc 256` selects 0). The host renders its palette and the
mutable background slot. Color changes emit `pen` or `background` after
updating the state; host rejection reports the command's authored location.

`INT` truncates a numeric input toward zero after Logo's binary32 conversion.
For example, `int -3.75` reports −3, and the numeric word `"1.99999999`
rounds to binary32 2 before truncation. Results retain the floating-point
range; INT does not narrow them to a signed 32-bit integer. Parenthesized
calls such as `(int :value)` are supported, including in procedures.

`ABS` reports magnitude after the same binary32 conversion, including numeric
words. It clears the sign of negative zero, preserves positive infinity and
propagates NaN produced by arithmetic. Parenthesized `(abs :value)` calls
share the existing staged-input limit with `INT` and list reporters.

`SIN` takes degrees. Numeric conversion, the degree-to-radian constant and
the multiplication are rounded to binary32 before the sine calculation;
its result is rounded to binary32 too. It preserves negative zero and
returns NaN for arithmetic-produced infinities or NaN. Numeric words use
Logo's grammar, so the words `"inf` and `"nan` remain invalid inputs.
The [native and browser comparison](qualification/2026-12-13-js-random-sin.md)
checks 226 angles against C99 with an absolute tolerance of 2⁻²⁴; this is a
measured finite test set, not a promise of bit-identical platform math.

`REMAINDER a b` converts both inputs to finite binary32 numbers and truncates
each toward zero without narrowing through a host integer. A nonzero result
has the dividend's sign; every zero result is positive zero. For example,
`remainder -17.9 -5.1` reports -2. If the truncated divisor is zero, the call
reports `Can't divide by zero`. Both input expressions run once, left to
right, before their values are validated in that order. Invalid numeric
words and arithmetic-produced infinity or NaN retain the authored reporter
spelling and source position. Parenthesized `(remainder a b)` is supported.
[Native, packaged-compiler and browser evidence](qualification/2026-12-13-js-remainder.md).

`BEFORE? a b` (also `BEFOREP`) compares two words in case-sensitive lexical
order. Numeric values use Logo's printed spelling; quoted numeric words keep
their spelling. For example, `before? 10 2` and `before? "007 "02` both
report true. Equal words report false, and an empty word precedes a nonempty
word. Both input expressions run once, left to right, before their values
are checked in that order. Lists and unassigned locals report the authored
reporter's spelling and location. Parenthesized `(beforep a b)` is supported.
As with other compiled reporters, a procedure used as an input must return a
value before word validation runs; a missing output is diagnosed at that
procedure call. This retains the C99 rule even where the interpreter's error
precedence differs. [Comparison and execution evidence](qualification/2026-12-14-word-reporters.md).

`FIRST value` selects the first character of a word or the first element of
a list. Numeric values use Logo's printed spelling: `first 007` reports `7`,
`first "007` reports `0`, and `first [007 blue]` preserves the word `007`.
Nested and computed list elements retain their shape and ownership after
the input procedure returns. The input is evaluated once. An empty word or
list reports `Too few items` at the authored `FIRST` call; a failing input
reporter retains its own diagnostic. Parenthesized `(first value)` shares
the existing staged-input bound. As with `BEFORE?`, a procedure used as an
input must return a value under the compiled required-output rule.

`BUTFIRST value` (alias `BF`) removes the first byte of a word or the first
element of a list. For example, `bf "007` reports `07`, `bf 007` reports
the empty word, and `bf [head [blue gold] 007]` reports `[[blue gold] 007]`.
Single-element lists produce an empty list. The original value stays intact;
computed tails and their nested elements remain valid after the input
procedure returns. `READWORD` values use byte semantics, including bytes above
127. Empty words, empty lists and unassigned locals report the authored
reporter's spelling and location. Inputs run once, and parenthesized calls
share the existing staged-input bound and compiled required-output rule.
Tail construction retains the same list depth and occurrence-cell limits.

`REVERSE value` reverses a word's bytes or a list's outer order. Numeric
values first use Logo's printed spelling: `reverse 007` gives `7`, while
`reverse "007` gives `700`. Empty words and lists retain their respective
types. Nested lists keep their contents, and the original list remains
unchanged. Returned computed lists retain their values after their producing
procedure exits. The input evaluates once; unassigned locals and failing
input reporters retain authored diagnostics. Parenthesized `(reverse value)`
uses the same staged-input bound and compiled required-output rule as `FIRST`.
Runtime words from `READWORD` reverse bytes, including values above 127.

`FPUT element list` returns a new list with one element prepended. For
example, `fput [red blue] [green]` gives `[[red blue] green]`, and
`fput "007 []` preserves `007` while `fput 007 []` stores the word `7`.
Empty words and empty lists remain distinct elements. The container and
nested values remain unchanged, including after a producing procedure exits.
Both inputs evaluate once, from left to right. Validation checks the list
container first, then the element; an unassigned local is not a valid
element. Errors retain the authored spelling and location. Parenthesized
`(fput element list)` shares the existing staged-input budget and required-output
rule. Result construction enforces the same list depth and occurrence-cell
limits as `LIST` and `SENTENCE`.

`RANDOM n` converts its bound to binary32, requires a finite value between
1 and 2,147,483,647, then truncates it. It consumes one uint32 draw and
reduces it modulo that integer, even when the bound is 1. The result is
converted to binary32; very large integer results can round back up to
the bound. For example, the literal bound `2147483647` itself rounds to
2147483648 and is rejected; 2147483520 is the largest admitted bound.
Validation happens before requesting host entropy.

`RERANDOM` selects seed zero, and `(rerandom seed)` selects a finite numeric
seed after binary32 conversion, reduction modulo 2³² and truncation.
Negative seeds wrap to uint32. Subsequent draws use the same fixed-stream
PCG32 sequence as the interpreter and C99, without calling the host.
The default seed's first four `random 1000` results are 422, 73, 854 and 488;
seed 42 gives 926, 209, 435 and 755. A new `runLogo` invocation starts in
unseeded mode, including after a failed run. The supplied browser worker
gets unseeded uint32 values from `crypto.getRandomValues`.

`SETPOS` takes a list and uses its first two numeric items as the absolute
x/y coordinates; extra items are ignored. Numeric words use the same
binary32 conversion as arithmetic. With the pen down, it emits a line from
the previous position followed by the new pose. With the pen up, it emits
only the pose. Empty/short lists, nonnumeric coordinates and coordinates
outside the finite range −1e9 to +1e9 report the authored command's location.
Its list expression is evaluated once, and each new run starts at the origin.
Use the ordinary `setpos [10 20]` form; the frontend's existing restriction
on parenthesized turtle commands remains.

For a browser UI, use [the worker runner](../compiler/js-application.mjs). Serve the runner, its neighboring `js-application-worker.mjs`, and the generated application as local static modules. `runner.stop()` terminates an occupied worker and rejects the pending run with `AbortError`. A subsequent run gets a fresh worker. The event envelope provides `type` and `value`.

```js
import {LogoApplicationRunner} from "./js-application.mjs";

const runner = new LogoApplicationRunner();
const status = await runner.run("./hello.mjs", event => {
    if (event.type === "write") console.log(event.value.trimEnd());
});
```

The target accepts procedures, dynamic bindings, `OUTPUT`, procedure `STOP`, `IF`, `IFELSE`, `REPEAT`, `FOREVER`, binary32 arithmetic and comparisons, literal words and lists, and basic single-turtle movement. `COUNT` measures immediate list items or the characters in a word's Logo spelling. For example, `count "007` gives 3. `EMPTY?`, `WORD?`, `NUMBER?` and `LIST?` also accept their names ending in `P`. Both `word? "007` and `number? "007` report true. The interpreter supplies numeric word conversion during compilation.

`ITEM` uses a one-based index. For example, `print item 2 [red 003]` prints `003`,
while `print sum item 2 [red 003] 4` prints `7`. Selecting a nested list preserves
its structure. On a word or the printed spelling of a number, `ITEM` returns one
character. A fractional index such as `2.9` selects the second item.

`LIST` keeps each input as one item. `SENTENCE` (also `SE`) joins the inputs,
splicing each list by one level. Both take two inputs by default. Parentheses
allow zero to sixteen. For example, these two instructions print different results.

```logo
print list [red [blue]] [green]
; [red [blue]] [green]
print sentence [red [blue]] [green]
; red [blue] green
```

Inputs run once, from left to right. An unassigned procedure local contributes
no item. A numeric result becomes a word in Logo’s printed spelling, so
`ITEM` can select it for later printing or arithmetic. A procedure used as
an input must supply an `OUTPUT` value. The [shared fixture](../tests/fixtures/compiler/computed-lists.lgo)
combines these reporters with dynamic variables, nesting and structural equality.

The JavaScript profile allows 64 list levels and 65,535 elements per result,
counting a nested list’s contents each time it appears. A stored procedure
can have eight parenthesized `INT`, `ABS`, `SIN`, `REMAINDER`, `RANDOM`,
`RERANDOM`, `BEFORE?`/`BEFOREP`, `FIRST`, `BUTFIRST`/`BF`, `REVERSE`, `FPUT` or list calls waiting for inputs across its call chain.
Crossing a limit reports the position of the call in the Logo source.

`WHILE [predicate] [instructions]` is supported with a literal single-expression
predicate and a literal instruction block. It reevaluates and validates the
predicate before each iteration, including the final false result, and
retains the enclosing `REPCOUNT`. Procedure `STOP` and `OUTPUT` leave the
procedure; an empty body still polls for cancellation. A direct predicate
procedure that returns no value reports `while is not true or false` at the
`WHILE` command. Inputs nested inside the predicate still require an output
value. Every new `runLogo` invocation starts fresh after success, error or Stop.

Programs using palette redefinition currently receive
a compile-time error at the source position. Optional CrispLib support is
reporter-specific: enabled `clceildiv` and `clbcddecode` emit self-contained
JavaScript; other reporters retain their documented profile restrictions.
See the [ceildiv contract](CRISPLIB-CEILDIV.md),
[BCD contract](#decoding-packed-bcd-bytes) and the remaining
[provider matrix task](COMPILER-TARGETS.md#cl081-optional-crisplib-provider-matrix).
A failed export preserves the previous output file. The
[qualification record](qualification/2026-12-05-static-javascript.md) covers
execution of the exported module, and the
[browser export receipt](qualification/2026-12-05-browser-js-export.md)
records the completed editor/download journey.

### Run Stars with a viewport

Build `logoc` from this checkout. The shipped sample defines `stars` and
sets the startup list. A compiled module needs an explicit call. Keep the
definition intact and add a fixed seed to reproduce the drawing.

```sh
{ cat logo/samples/stars; printf '\n(rerandom 42)\nstars\n'; } > stars.lgo
build-host/logoc --target js stars.lgo -o stars.mjs
```

The following host collects the 250 coloured strokes in drawing order.
The 50 pen-up moves produce poses and leave gaps between stars.

```js
import {runLogo} from "./stars.mjs";

const viewport = {width: 320, height: 320};
const strokes = [];
const status = runLogo({
    viewport,
    turtle(event) {
        if (event.kind === "line") strokes.push(event);
    },
    diagnostic: console.error
});
console.log(status, strokes.length); // 0 250
```

With a browser worker, pass the same dimensions in the third argument
to `runner.run("./stars.mjs", onEvent, {viewport})`. The sample draws
in `WINDOW` and ends with `WRAP`. The separate
[viewport example](../tests/fixtures/compiler/wrap-viewport.lgo) draws
across boundaries and exercises the renderer's handling of repeated crossings.

### Run Parcel with byte input

Compile the shipped game with `build-host/logoc --target js logo/games/parcel -o parcel.mjs`.
In a browser, pass the replies as the third argument to the worker runner.

```js
import {LogoApplicationRunner} from "./js-application.mjs";

const runner = new LogoApplicationRunner();
const stdin = new TextEncoder().encode("bLuE\ngold\ngold\nBLUE\n");
const status = await runner.run("./parcel.mjs", event => {
    if (event.type === "write") console.log(event.value.trimEnd());
}, {stdin});
```

The final two lines are `Blue 7 Gold 7` and `Balanced delivery!`. Each run copies the supplied byte range and reaches EOF at its end. A direct call to `runLogo(host)` can obtain each byte synchronously through `readByte()`.

`READWORD` (also `RW`) reads up to 255 bytes. LF terminates a line, and a trailing CR is stripped on LF or EOF. A blank line yields an empty word. EOF before the next word yields an empty list. NUL and oversized input produce a diagnostic at the reporter. Logo preserves each input byte as one JavaScript string code unit. In Node, `Buffer.from(text, "latin1")` recovers the bytes from the output callback. Arithmetic on input words uses Logo's decimal grammar and binary32 rounding.

Parcel uses `LOWERCASE` for ASCII case folding, `MEMBER?` (also `MEMBERP`) to look up the shelf, and `NOT` to negate the result. List membership compares elements. Word membership looks for a nonempty, ASCII-case-insensitive substring. The [Parcel qualification](qualification/2026-12-05-javascript-parcel.md) records the four transcripts, compiler comparisons and offline download.

## Build and run a native program

For a bounded integer console application, see the [compact C89 build and example](COMPACT-C89.md#compile-the-example).
Use the [MCS-51 integer profile](COMPACT-C89.md#mcs-51-firmware) for STC89 firmware.

The [desktop qualification](qualification/2026-12-04-desktop-arm64.md) covers native
macOS ARM64, Linux ARM64 and Linux x86-64, including the compiler and generated applications.
Build the console fixture from the repository root with CMake, Ninja and Clang.
On macOS, first run `export SDKROOT="$(xcrun --sdk macosx --show-sdk-path)"`.

```sh
cmake --preset=host -DCMAKE_C_COMPILER=clang
cmake --build --preset=host --target logoc
build-host/logoc tests/fixtures/compiler/semantics.lgo -o program.c
clang -std=c99 -O2 program.c -lm -o program
./program
```

The fixture prints `5`, `90`, `0`, `-1`, `120`, `9`, `3` and `done`
on separate lines. The executable may be moved and run on its compatible host
without the original Logo source, generated C, compiler or interpreter.
The compiler uses the production lexer and primitive catalogue. The generated
application links to the target C library and uses binary32 floats. Build
with ordinary floating-point semantics and the C numeric locale.

```sh
build-host/logoc examples/compiler/squares.lgo -o squares.c
clang -std=c99 -O2 -DLOGO_NO_MAIN -include squares.c examples/compiler/svg_host.c -lm -o squares
./squares > squares.svg
```

The example calls the same Logo procedure with sides of 40 and 20.5 units.
It lifts the pen for the second edge of the smaller square and while moving
between drawings. The [SVG host](../examples/compiler/svg_host.c) writes
the seven drawn segments to stdout and Logo console output to stderr. Open
`squares.svg` in any SVG viewer. The default executable host supports console
programs. A turtle command requires a drawing callback.

### Windows x64 source build

Use Git Bash with CMake, Ninja, and the x86-64 UCRT LLVM-MinGW archive on
`PATH`. The desktop workflow pins release `20251104` and verifies the
archive's SHA-256 before building. Run these commands from the checkout.

```sh
cmake --preset host -DCMAKE_C_COMPILER=x86_64-w64-mingw32-clang
cmake --build --preset host --target logoc
./build-host/logoc.exe tests/fixtures/compiler/semantics.lgo -o program.c
x86_64-w64-mingw32-clang -std=c99 -O2 program.c -lm -o program.exe
./program.exe
```

`logoc.exe` accepts Unicode paths, including names outside the active Windows
code page. A direct path, case variant, hard link or symbolic link to the
input is rejected. The compiler stages generated C beside the destination.
A syntax error or a locked destination preserves the previous output.
The default C99 console host accepts LF and CRLF through byte pipes and
emits LF. Each Parcel weight prompt can be read before sending its reply.

The [desktop workflow](../.github/workflows/compiler-desktop.yml) checks the
Windows file driver, runs the applications from paths containing spaces, and
compares the Windows-generated C with the Linux reference. Its reports
include the PE architecture, imported DLLs and output from each replay.

### Windows ARM64 source build

Use the AArch64 UCRT archive from LLVM-MinGW release `20251104`. Extract it and add its `bin` directory to `PATH` in Git Bash. From a clean checkout on Windows ARM64, build the compiler and run the same console fixture with the AArch64 driver.

```sh
cmake --preset host -DCMAKE_C_COMPILER=aarch64-w64-mingw32-clang
cmake --build --preset host --target logoc
./build-host/logoc.exe tests/fixtures/compiler/semantics.lgo -o program.c
aarch64-w64-mingw32-clang -std=c99 -O2 program.c -lm -o program.exe
./program.exe
```

The [desktop qualification](qualification/2026-12-05-intel-macos-windows-arm64.md) records the cross-build and links the native execution jobs. The workflow pins the Windows-hosted archive by SHA-256.

## Compile from a WebAssembly worker

[Download the verified compiler package](qualification/receipts/2026-12-14-browser-compiler/README.md) to use the worker
without building it. After extraction, import `./compiler/compile-logo.mjs`.

For a local build, compile native `logoc` first for comparison, then use the
Emscripten toolchain. This compiler runs separately from the interpreter and
its generated applications.

```sh
cmake --preset host
cmake --build --preset host --target logoc
emcmake cmake -S . -B build-logoc-wasm -G Ninja \
  -DBUILD_FOR_HOST=ON -DLOGO_BUILD_WASM_COMPILER=ON -DCMAKE_BUILD_TYPE=Release
cmake --build build-logoc-wasm --target logoc
node --test tests/test_wasm_compiler.mjs
```

The standalone browser qualification builds this compiler with the repository’s
pinned Emscripten 4.0.23. To check a browser locally with Playwright installed,
run `node tests/test_browser_compiler.mjs --engine firefox` from the same
directory as the build commands. The check serves the four compiler files from
loopback, compares C89, C99 and JavaScript exports against native
`logoc`, and verifies the
source position of a bad edit. It also repeats compilation with WebAssembly
explicitly denied by the response policy.

Keep `compile-logo.mjs`, `compiler-worker.mjs`, `logoc.mjs` and `logoc.wasm`
together. Serve them from the application origin for web use. A caller in
Node can import the same module directly from the build directory.

```js
import {compileLogo} from './build-logoc-wasm/compile-logo.mjs';

const generatedC = await compileLogo('print sum 40 2\n', {
    profile: 'c89',
    filename: 'lesson.lgo'
});
```

`compileLogo` returns generated source as a string. It accepts `js`, `c89` or
`c99` (the default), a Logo filename for diagnostics, a deadline and an optional
`AbortSignal`. It creates a fresh worker and private in-memory filesystem per
call. Cancellation or timeout terminates that worker. The compiler accepts
up to 1 MiB of UTF-8 source and has 32 MiB of fixed linear memory. Build and
run the returned C with the chosen target toolchain. A JavaScript export runs as an ES module.

For an offline end-to-end check with a Brickwright checkout and its locked
dependencies, run the console fixture through Brickwright's pinned ACK
WebAssembly compiler and guest runtimes:

```sh
BRICKWRIGHT_TREE=/path/to/brickwright node --test tests/test_retro_wasm_pipeline.mjs
```

This qualification checks exact output under 8080 and Z80 CP/M, the 8086
DOS bench, a BIOS-booted 8086 floppy, and EM22 and EM44. The DOS negative
case checks the preceding output, authored source location and status.
Set `LOGOC_LINUX386_KERNEL` to the verified Debian kernel listed in the
[qualification record](qualification/2026-12-04-wasm-compiler.md) to also
boot and check the Linux/i386 ELF in `qemu-system-i386`.
The retro checks exercise Node workers and Brickwright’s execution modules.
The browser test above checks the compiler worker’s content security policy.
Brickwright Code and Controller integration and a redistributable compiler
package with pinned build inputs and notices still require qualification.

## Edit Logo and download JavaScript

With the Emscripten build configured as above, stage the editor and start
a local server from the repository root. The build copies the editor and
its four compiler files into one directory.

```sh
cmake --build build-logoc-wasm --target logo-browser-export
python3 -m http.server 8000 --bind 127.0.0.1 --directory build-logoc-wasm/browser-export
```

Open `http://127.0.0.1:8000/`, choose **Compile**, then **Download lesson.mjs**.
The example defines `double` and calls it with `21`. Change the call to
`print double 24` for `48`. Change the procedure body to `output sum 2 :n`
for `26`. Compile after each edit to update the download. A rejected edit shows
its position in `lesson.lgo`. The link labeled **Download last successful
export** still supplies the preceding module.

In the download directory, run the exported example with Node.

```sh
node --input-type=module -e 'import {runLogo} from "./lesson.mjs"; process.exitCode = runLogo({write: s => process.stdout.write(s), diagnostic: d => console.error(d)});'
```

The ES module contains the program and its Logo runtime. A browser host can
import the same `runLogo` function and supply console or turtle callbacks.
The [qualification record](qualification/2026-12-05-browser-js-export.md)
includes independent compiler and interpreter comparisons and an offline
page reload. To embed the compiler in an existing page, pass
`{profile: 'js', filename: 'lesson.lgo'}` to `compileLogo` and save the
returned text as a UTF-8 `.mjs` file.

## Language accepted by the native pilot

| Area | Admitted behavior |
| --- | --- |
| Procedures | Definitions precede top-level executable statements. Required parameters, forward calls between those definitions, and bounded recursion. Names and variable bindings are ASCII case-insensitive. |
| Variables | `:name`, literal-name `MAKE`, `LOCAL` and `LOCALMAKE`. The initializer of `LOCALMAKE` evaluates in the existing environment before declaring the local. A procedure can read or update the nearest binding in a caller. Globals and locals preserve their different initial binding behavior. |
| Values | Finite decimal, E-notation and N-notation literals, printable quoted ASCII words, numeric words as arithmetic inputs, `TRUE` and `FALSE`. Rich C99 also admits a complete quoted UTF-8 bar word under the bounded literal contract below. Word spelling survives printing. Operations round to binary32 and printing uses Pico's formatting. |
| Literal lists | Empty and nested lists are immutable values. In a procedure, a literal list may span physical lines. They can be passed, returned, stored in variables, printed and compared structurally. Within a list, `007`, `:name` and `"word` retain their exact spelling. |
| Computed lists | `LIST` retains each input as one element. `SENTENCE` (alias `SE`) splices each list input one level. Both take two inputs by default and zero through sixteen in parentheses. Inputs evaluate in order. Numeric inputs become words in their printed Logo spelling. |
| Expressions | Two-input `SUM`, `DIFFERENCE`, `PRODUCT`, `QUOTIENT`, infix `+ - * / < > =`, unary minus on literals, variables and reporter expressions, grouped expressions and `REPCOUNT`. |
| Numeric reporters | `INT` truncates toward zero, `ABS` reports magnitude and `SIN` takes degrees. `REMAINDER` truncates two finite inputs, preserves the dividend’s sign for a nonzero result and reports division by zero if the truncated divisor is zero. |
| Word and list operations | `FIRST`, `BUTFIRST/BF` and `REVERSE` work on words or lists. `LAST` and `BUTLAST/BL` accept words, including numeric word spellings; empty words preserve the interpreter's errors, and a one-character `BUTLAST` returns the empty word. Lists receive a positioned profile refusal for these two reporters. `FPUT` prepends and `LPUT` appends one value to a list, preserving nested lists. `BEFORE?/BEFOREP` compares two words’ printed spellings in case-sensitive lexical order. |
| Raw markup | `HTTP.ELEMENT tag content` builds a word; parentheses admit up to seven name/value attribute pairs. Tags and attributes must be words; content is a word or list formatted like `PRINT`. The retained result is limited to 255 bytes. This is a pure formatter; network and filesystem primitives are outside this operation. |
| Random values | One-input `RANDOM n` draws from the host until `RERANDOM` selects seed zero or `(rerandom seed)` selects an explicit seed. Each run owns its PCG32 state. The finite bound must be at least 1 and fit a signed integer before truncation. |
| Predicates and counts | `EQUAL?`, `NOTEQUAL?`, `EMPTY?`, `LIST?`, `WORD?` and `NUMBER?` also accept the corresponding names ending in `P`. `COUNT` counts immediate list elements or the characters of a word. A number is counted using its printed Logo spelling. |
| Indexing | `ITEM index object` selects a one-based list element or one character of a word. Nested lists and the spelling of words such as `003` survive selection. A numeric object supplies its printed spelling. The interpreter truncates a representable fractional index toward zero. |
| Word construction | `WORD a b` concatenates the spelling of two words or numbers. `(WORD ...)` accepts zero to sixteen inputs. Quoted words keep leading zeros, while numbers use Logo’s printed spelling. The rich C99 host accepts results up to 255 bytes and reports `Out of space` above that limit. |
| Input and words | `READWORD/RW` reads one line. A blank line returns an empty word, while EOF before any input returns an empty list. `LOWERCASE` folds ASCII capitals. `MEMBER?/MEMBERP` tests list elements or a case-insensitive substring of a word. `NOT` negates a Logo boolean. |
| Word suffixes | `MEMBER needle word` returns the suffix beginning at the first nonempty, ASCII-case-insensitive match, preserving the container's spelling. For example, `member "bl "aBlue` returns `Blue`. Numeric inputs use their Logo spelling; quoted numeric words keep leading zeros. No match or an empty needle returns an empty word. A list or unassigned local used as the needle cannot match a word. A list container receives a positioned profile refusal; other invalid containers retain the authored input error. `(MEMBER needle word)` is supported. The result owns its storage and survives later inputs, procedure returns and heap collection. This C99 word operation is separate from the Boolean `MEMBER?` reporter and general list `MEMBER`. |
| Control | `PRINT/PR`, `OUTPUT/OP`, procedure `STOP`, and literal instruction blocks for `IF`, `IFELSE`, `REPEAT` and `FOREVER`. Only the selected arm of `IFELSE` executes. |
| Turtle | `FORWARD/FD`, `BACK/BK`, `RIGHT/RT`, `LEFT/LT`, `PENUP/PU`, `PENDOWN/PD`, `CLEARSCREEN/CS`, `HIDETURTLE/HT` and `SHOWTURTLE/ST`. The turtle starts visible at the origin, heading north, pen down. Clearing removes strokes, homes the turtle and preserves pen and visibility. |

In the rich C99 and standalone JavaScript profiles, `FOREVER [instructions]` repeats its body until a
procedure return, run failure or cancellation. `REPCOUNT` starts at 1 and
reports the innermost active `REPEAT` or `FOREVER` counter, including in called procedures.
Leaving that loop restores the enclosing counter, or −1 outside any loop.
After the target's `INT_MAX` iterations (2,147,483,647 for JavaScript),
`FOREVER` continues to execute.
Reading its exhausted counter raises a runtime error at the authored
`REPCOUNT` position. New inner loops still start at 1.
`STOP` and `OUTPUT` leave the current procedure. Each iteration polls the
host's cancellation callback even for `FOREVER []`. The JavaScript worker
runner can also terminate an occupied worker and start a fresh run.
The compact C89 profile
rejects `FOREVER` at compile time.

In rich C99 and standalone JavaScript, `WHILE [predicate] [instructions]`
evaluates one reporter expression before each iteration. An initially false predicate skips the body. A procedure can
`STOP` or `OUTPUT` inside it, and `REPCOUNT` retains its enclosing value.
The host can interrupt a loop with an empty body.

`FULLSCREEN/FS`, `WINDOW` and `WRAP` report mode changes to the host.
`SETPOS` consumes the first two numbers in a list and draws from the previous
position if the pen is down. `SETBACKGROUND/SETBG` and `SETPENCOLOR/SETPC`
select palette indices. Window motion uses unbounded screen coordinates
within the runtime's numeric limits. In `WRAP`, movement continues from the
opposite edge of the host's viewport. A pen-down move sends the original line
endpoint so the renderer can carry the stroke across every edge it traverses.
The following pose gives the wrapped position. A pen-up move sends only the
pose. Switching from `WINDOW` to `WRAP` while offscreen homes the turtle
facing north. The mode event carries that home position and a pose follows.

A procedure has a `TO` title, a body and a separate `END` line. An open
square bracket in the body continues the instruction across physical lines.
Inside an executable block a newline separates tokens, so a reporter can
take inputs from successive lines. Once the outer bracket closes, the next
physical line begins a new instruction. Multiple commands can share a body
line. In a stored data list, a semicolon comment counts as one word and
retains its spaces. In an executable block it comments out the rest of the
line. Use single-line instructions at file scope and keep a grouped expression
on one line unless it is already inside an open bracket. The frontend rejects
computed instruction lists, destructive list operations, `RUN`, workspace mutation,
file loading, optional inputs, general explicit-arity calls and escaped forms
outside the bounded C99 literal below. The interpreter can execute the broader dialect.
`logoc` reports the authored filename, one-based line and byte column for
an unsupported form. A failed compile preserves an existing output file.

Rich C99 accepts a quoted expression literal consisting of one complete
vertical-bar run: `"|image/svg+xml|`. The enclosing quote and bars do not
become data. Its payload may contain zero through 240 bytes of valid UTF-8,
including printable ASCII spaces, quotes, semicolons, brackets, parentheses
and arithmetic punctuation. Those bytes retain their spelling and
do not split the token. Adjacent closing brackets or parentheses still
terminate the surrounding expression. `"|007|` stays the word `007`, with
normal numeric-word conversion only when used as a numeric input.

This remains a byte-word model: `count "|ä|` reports 2, and `FIRST`, `ITEM`,
`BUTFIRST`, `LAST`, `BUTLAST` and `REVERSE` operate on individual bytes.
A selected or reversed word can therefore contain an incomplete UTF-8
encoding; hosts receive those exact bytes. There is no Unicode normalization
or case folding. For example, precomposed `é` and `e` followed by a combining
accent remain different words. C output uses fixed three-digit octal escapes,
so the C compiler's source encoding cannot change a literal's bytes.

Payloads through 127 bytes use the existing inline storage. Longer payloads
share a 4,096-byte program-owned buffer, including one terminating NUL per
occurrence; repeated literals each consume their own space. Overflow reports
the authored literal without replacing a previous output file. Names and
ordinary words retain their 127-byte limit. The unchanged 255-byte physical
line limit can further restrict a literal's enclosing expression.
[Measured storage decision](qualification/2026-12-14-page-literal-budget.md).

Backslashes, nested or concatenated bar runs, text before or after a bar
run, ASCII control bytes and malformed UTF-8 remain refused. UTF-8 validation
rejects stray or truncated continuation bytes, overlong encodings, surrogates
and values beyond U+10FFFF at the authored literal's byte position. A bar word
must close on its physical line. The interpreter permits broader forms,
including an unmatched bar; the compiler's complete-run rule is a profile
restriction. Data-list atoms and binding names retain their previous
escape restrictions. JavaScript, compact C89 and MCS-51 explicitly refuse
this C99 literal form, including inside unused procedures. This enables
the unchanged `pfs.ext` and `pfs.mime` pair, including SVG's MIME type, and
the complete ten-piece `pfs.head` and seven-piece `pfs.script` helpers through
rich-C99 `LPUT`. Pure `HTTP.ELEMENT` additionally enables unchanged
`pfs.parentlink`, `pfs.direntry` and `pfs.fileentry`, with the latter two using
unchanged `pfs.join`. Returned rows preserve raw markup and unescaped
attributes. If N is the filename byte length, directory/file rows at the
root occupy 71 + 2N and 120 + 3N bytes respectively. A non-root directory
adds its own byte length to either result. Both enclosing `WORD` results
and inner `HTTP.ELEMENT` results independently retain their 255-byte limit.
Complete page assembly, general Unicode names, browser script execution and
filesystem/HTTP operations retain separate scope.

`LPUT element list` appends exactly one element: `lput [red blue] [green]`
reports `[green [red blue]]`. A number becomes a word in its printed Logo
spelling, while a quoted numeric word keeps its leading zeros. Empty words
and empty lists remain distinct values. The container and nested values
stay intact, including across procedure returns and garbage collection.
Inputs run once from left to right, then the container is checked before
the element. Invalid values retain the authored `LPUT` spelling and location.
Parenthesized calls use the existing shared input-staging bound; results use
the existing heap and list-depth bounds. This operation is admitted only by
the rich-C99 profile. JavaScript, compact C89 and MCS-51 still refuse it with
a positioned diagnostic and preserve previous output files.

`HTTP.ELEMENT tag content` builds raw markup. For example,
`(http.element "a [Parent directory] "href "/sd)` reports
`<a href=/sd>Parent directory</a>`. The ordinary form takes two inputs;
parentheses admit up to sixteen inputs, or seven attribute name/value pairs.
Tags and attributes must be words, including empty words or numeric words
such as `"007`. A bare scalar number is rejected. Content accepts a word or
list: the outer list brackets are omitted, nested brackets and element
spacing are retained, and numeric list elements use their Logo spelling.
The formatter preserves raw tag, content and attribute bytes and attribute
order; it does not add HTML escaping or attribute quotes.

Every input evaluates once from left to right. Validation checks the tag,
then the content, then whether attribute pairs are complete, then the
attribute types. Errors preserve the authored spelling and position. The
owned result survives later calls and collection, and parenthesized calls
share the existing staged-input budget. Procedure arguments retain the
compiled profile's required-output rule.

The selected oracle is the default host interpreter without auxiliary word
storage. Although its element scratch buffer is 1,024 bytes, it can retain
word results only through **255 bytes**. Rich C99 preserves that effective
bound; a 256-byte element reports `File <authored spelling> is too big`.
The enclosing `WORD` operations in `pfs.parentlink` separately report
`Out of space`: a parent path of P bytes produces a navigation word of
54 + P bytes, so P = 201 fits and P = 202 fails. No capacity is increased.
JavaScript, compact C89 and MCS-51 continue to refuse `HTTP.ELEMENT` with a
positioned profile diagnostic while preserving previous output files.

Rich C99 supports an unparenthesized direct self-call as the complete input
to `OUTPUT`/`OP`, such as `op pfs.ext :rest`. Inputs run once, left to right,
while the current locals and loop `REPCOUNT` are still visible. The current
activation's bindings then leave dynamic lookup, and the next call inherits
the procedure's entry `REPCOUNT`. The return value, including no output from
`STOP`, passes directly to the original caller. This preserves the
interpreter's binding semantics while retaining the compiled limit of 32
simultaneous calls. The interpreter reuses its frame and can therefore run
longer direct self-call chains. The transfer polls for cancellation at its
authored call, and reaching the call limit reports that position.

This bounded rule is specific to rich C99. Direct command self-calls in a
tail position and direct `OUTPUT` self-calls followed by an infix suffix
remain refused; the
JavaScript, compact C89 and MCS-51 profiles also refuse the new return form.
Grouped recursive calls keep ordinary frames. A call with work left to do
in its caller, including `output -alternate (:n - 1)`, keeps its existing
semantics: each returning call applies its own minus sign. The C99 and
compact C89 compilers both support that form.
[Negated-return examples and execution results](qualification/2026-12-05-deferred-negation.md).

The hosted frontend caps source at 1 MiB, physical lines at 255 bytes,
the source for each procedure definition at the interpreter's 4 KiB buffer, procedures at
128, required inputs at eight per procedure, ordinary words and names at 127 bytes,
numeric literals at 63 bytes,
operations at 8,192 and nesting at 64. Compiled execution caps simultaneous
procedure frames at 32, globals at 254 and executed local declarations per frame at 128, including parameters. Repeating a local declaration consumes this budget while preserving its current value. Names start with an ASCII letter, accept letters, digits, dots and underscores, and can end in a single `?`. Resource exhaustion produces a diagnostic.

For N notation, `2N2` is `0.02`. The interpreter and full C99 target both
round the mantissa to binary32 and divide by ten once per decimal place.
At most 84 divisions cover the entire finite binary32 range. A quoted or
list-derived word retains its spelling when printed. Using `"1n2147483648`
in arithmetic yields zero. The compact C89 profile accepts decimal and E
literals that round to an integer in its admitted range.

`ITEM` requires a finite index whose truncation is a positive `int`.
For example, `item 2.9 "abcd` reports `b`. An invalid numeric word keeps
its spelling in the diagnostic. A positive, representable index past the
end of the word or list still reports `Too few items`.
[Native and Wasm examples](qualification/2026-12-05-numeric-boundaries.md).

## Shipped example coverage

Five of the eleven programs in the reviewed ZIP compile unchanged as C99.
The [startup helpers](qualification/2026-12-05-compiled-startup.md) define arc,
divisibility and insertion-sort procedures. Call them after the definitions.
`games/parcel` prompts for four shelf assignments and reports the totals.
`samples/hello` prints `Hello from Pico Logo`. `samples/square` draws four
80-unit edges and prints `Square complete`. Compile the shipped drawing
from the repository root:

```sh
unzip -p docs/qualification/receipts/2026-12-04-mit-source/pico-logo-example-sources.zip samples/square > square.lgo
build-host/logoc square.lgo -o square.c
cc -std=c99 -O2 -DLOGO_NO_MAIN -include square.c examples/compiler/svg_host.c -lm -o square
./square > square.svg
```

The SVG host writes the picture to stdout and the Logo message to stderr.
The [square acceptance and example audit](qualification/2026-12-04-compiler-square.md)
record the ordered strokes and final pose. The [parcel qualification](qualification/2026-12-04-compiler-parcel.md)
runs the original weight-loop excerpt. The [whole-game receipt](qualification/2026-12-04-compiled-parcel-game.md)
includes four complete input/output transcripts. The [stars receipt](qualification/2026-12-05-compiled-stars.md)
records the seeded drawing. The archived file
defines `stars` and sets the Logo variable `startup`. To render it, append an
explicit seed and call after the archived bytes:

```sh
unzip -p docs/qualification/receipts/2026-12-04-mit-source/pico-logo-example-sources.zip samples/stars > stars.lgo
printf '\n(rerandom 42)\nstars\n' >> stars.lgo
build-host/logoc stars.lgo -o stars.c
clang -std=c99 -O2 -DLOGO_NO_MAIN -include stars.c examples/compiler/svg_host.c -lm -o stars
./stars > stars.svg
```

The SVG adapter uses the board's indexed RGB palette once a program explicitly
selects a pen or background colour. It stores each line's pen index and resolves
background slot 255 when writing the final image. The earlier monochrome examples
still render with black strokes on a transparent background. For distribution,
the palette uses the [Tailwind MIT notice](../third_party/tailwindcss/LICENSE).
Generated C that uses `RERANDOM` contains the [PCG MIT notice](../third_party/pcg/LICENSE-MIT.txt).
Repeat the inventory with `python3 scripts/audit_compiler_examples.py`.

```logo
make "message [Hello from Pico Logo]
print :message
print [007 [a b] :message]
```

This prints `Hello from Pico Logo` and then `007 [a b] :message`. The nested
brackets survive, the leading zeroes survive, and the colon inside the data
list is literal. In `REPEAT 2 [print :message]` the bracketed instruction
body is compiled as code. Literal lists have static storage. Computed lists and their
formatted numeric words live in a per-run heap. A procedure may return a list, and a
caller may retain a selected element after replacing the original binding. The
heap budget defaults to 1 MiB including block headers and can be set at C build
time with `-DLOGO_LIST_HEAP_BYTES=8192`, for example. Computed lists have at most
64 levels. An explicit call in a stored procedure occupies one of eight shared
staging slots while its inputs evaluate. A user procedure used as an input must
return a value. The [qualification](qualification/2026-12-04-compiler-computed-lists.md) records
the file interpreter’s special handling of a missing value at file scope.

## Embedding generated code

Define `LOGO_NO_MAIN` and include the generated translation unit in a C99
adapter. Invoke `logo_run(&host)` with a `LogoHost` structure initialized
using designated fields. Each call starts with fresh variable and turtle state.

| Field | Contract |
| --- | --- |
| `context` | Application-owned pointer passed to callbacks. |
| `write` | Accept a byte range. Returning false fails the run. |
| `cancelled` | Optional cooperative poll at entry, before a procedure call and on each loop iteration, including empty bodies. Return true to stop the whole run. |
| `diagnostic` | Receive file, line, byte column and message for execution failures and cancellation. |
| `read_byte` | Optional synchronous input callback. Return a byte (0–255), `LOGO_INPUT_EOF`, `LOGO_INPUT_ERROR` or `LOGO_INPUT_STOP`. Omitting the callback supplies EOF. |
| `random_u32` | Optional source of a 32-bit device draw for unseeded `RANDOM`. Without it, an unseeded draw reports a positioned error. |
| `viewport_width`, `viewport_height` | Optional unsigned 16-bit dimensions. To support movement in explicit `WRAP` mode, set both to positive values. Zero in either field leaves the viewport unknown and the first wrapped move reports its Logo source position. The initial mode is `WINDOW`. |
| `turtle` | Receive lines, poses, clears, fullscreen/window/wrap transitions and pen/background selections. Events carry coordinates, accumulated heading, visibility, pen state and both palette indices. A clear discards previous strokes. Two following poses home the turtle, first its position, then its heading. Return false to reject a drawing event. |

`logo_run` returns 0 on completion, 1 on execution or host failure and 2 on
host cancellation. Logo `STOP` returns from the current procedure. Host
callbacks execute synchronously. A long-running callback must return before
the next poll. A missing output or drawing callback raises an error when the
program uses that capability. The [process tests](../tests/test_compiler.py)
exercise cancellation, restart and diagnostic locations.

The native console host reads from stdin and flushes printed prompts before
waiting for a reply. Input words may contain up to 255 bytes, including spaces,
tabs and high bytes. LF ends a line and a final CR is stripped. A final
unterminated word is returned before EOF. Embedded NUL and oversized input
produce a diagnostic at the reporter.

## Run a compiled application in a browser worker

The same Wasm bytes run under Node/WASI and in a browser's
`WebAssembly` engine. To build the square above with the pinned Emscripten
toolchain, use:

```sh
emcc -std=c99 -O2 -sSTANDALONE_WASM=1 -sSUPPORT_LONGJMP=wasm \
  -sALLOW_MEMORY_GROWTH=0 -sINITIAL_MEMORY=2097152 -sSTACK_SIZE=262144 \
  -DLOGO_NO_MAIN -include square.c examples/compiler/svg_host.c -o square.wasm
```

Serve the compiled application with the [runner](../examples/compiler/compiled_runner.mjs),
[module worker](../examples/compiler/compiled_worker.mjs) and [WASI adapter](../examples/compiler/browser_wasi.mjs).
Keep the three JavaScript files together. Use HTTPS or localhost so the worker
can check the application with Web Crypto. Record the lowercase SHA-256 hex
digest when building or admitting each Wasm file. The page takes that expected
value from its trusted build manifest so it can detect a substituted or
outdated application before the program runs.

```js
import {CompiledLogoRunner} from './compiled_runner.mjs';

const runner = new CompiledLogoRunner();
document.querySelector('#stop').addEventListener('click', () => runner.stop());

export async function runSquare(expectedSha256) {
    const response = await fetch('./square.wasm');
    if (!response.ok) throw new Error(`square.wasm: HTTP ${response.status}`);
    const result = await runner.run(await response.arrayBuffer(), {sha256: expectedSha256});
    const decoder = new TextDecoder();
    return {status: result.status, svg: decoder.decode(result.stdout), console: decoder.decode(result.stderr)};
}
```

The runner accepts an `ArrayBuffer` or `Uint8Array` and starts a fresh worker
and instance for each run. One runner owns one active application. Calling
`stop()` synchronously retires that worker, returns `true` and rejects the
pending promise with `AbortError`. The page can immediately start another run.
Output already delivered to the page stays visible. Queued output, errors and
completion from the retired worker are discarded. Calling `stop()` when idle
returns `false`.

An ordinary console program writes Logo output to stdout. The square's SVG
adapter writes its drawing to stdout and Logo text and diagnostics to stderr.
Pass `onOutput(fd, bytes)` to observe each nonempty WASI write in order, with
descriptor 1 for stdout and 2 for stderr. A successful run also returns the
complete streams. Both streams share a 1 MiB default output limit. Set
`maxOutputBytes` in the run options to change it. A write that would exceed
the remaining budget rejects the run before that write reaches the callback.
The build above fixes Wasm linear memory at 2 MiB and the stack at 256 KiB.

The WASI adapter supplies Preview 1 writes, close, seek, process exit and
optional reads from stdin. Pass the complete input as a byte array when
starting the parcel game. The worker reads EOF after the supplied bytes.

```js
const stdin = new TextEncoder().encode("bLuE\ngold\ngold\nBLUE\n");
const {status, stdout} = await runner.run(parcelBytes, {sha256: parcelSha256, stdin});
```

Omitting both input options supplies immediate EOF. For an existing worker with its own
lifecycle, the lower-level `runCompiledLogo(bytesOrModule, options)` adapter
also accepts a precompiled `WebAssembly.Module`. It executes the application's
entry point synchronously.
The [parcel qualification](qualification/2026-12-04-compiled-parcel-game.md)
records the runtime and module identities.

The [execution receipt](qualification/2026-12-04-compiler-square.md) ties
the browser observations to the same nine module hashes as the Node replay.
For an ES module emitted directly from the same frontend, use the [JavaScript target](#export-a-standalone-javascript-module).

### Play Parcel with live keyboard input

With the host compiler and Emscripten 4.0.23 available, run the following
commands from the repository root. The Wasm test builds the reviewed games
and prints their SHA-256 digests alongside the interpreter comparisons.

```sh
python3 tests/test_compiled_wasm.py --compiler build-host/logoc --oracle build-host/logo --keep-modules /tmp/logo-apps
python3 examples/compiler/serve_terminal.py
```

Open the printed URL, select `/tmp/logo-apps/archived-parcel.wasm` and enter
the digest printed for `archived-parcel`. Choose **Run**. After each weight
appears, type `blue`, `gold`, `gold`, then `blue`, pressing Enter after
each reply. The last score is `Blue 7 Gold 7`. **End input (EOF)** closes
stdin for the current run. **Stop** interrupts a pending read or a running
program. **Run** starts the selected application again with fresh input.

The [terminal page](../examples/compiler/terminal.html) uses the runner's
optional `onInput(signal)` callback. The runner invokes it when a WASI read
needs more bytes. Return a `Uint8Array` of 1–4,096 bytes, `null` for permanent
EOF, or a promise for either value. A one-byte LF submits an empty line.
The worker retains any bytes the guest has yet to consume and can return a
short read as soon as one reply arrives. Supply one input mode per run.
The terminal encodes replies as UTF-8 and includes LF in the transport
limit. Logo's `READWORD` accepts up to 255 bytes of word content.

The callback receives an `AbortSignal` that fires when its run retires.
Use it to release pending input listeners. A callback rejection ends the
run, and a late reply from an earlier run is ignored. The runner creates a
fresh shared buffer for each live run. Only the application's worker waits.
For other deployments, serve the page and worker from the same origin over
HTTPS or loopback, with these response headers. The example server supplies
both. Pre-supplied `stdin` works on ordinary non-isolated hosting.

```http
Cross-Origin-Opener-Policy: same-origin
Cross-Origin-Embedder-Policy: require-corp
```

[Keyboard, Stop and EOF qualification](qualification/2026-12-05-compiled-terminal.md)

## What to borrow

| Project | Existing interface | Application to Logo |
| --- | --- | --- |
| [CrispBASIC compiler](https://github.com/CrispStrobe/crispbasic/blob/80d53fa36c5c9874c63b3a5dd7f9f99eb8e5f9cd/COMPILER.md) | The independent compiler emits C with a support runtime for an explicit BBC BASIC subset. Its CLI also offers a separate interpreter bundle. Native debug builds carry source and frame information. | Offer run, bundle and compile as distinct operations. Keep the Logo interpreter as an executable oracle. Emit ordinary C functions and control flow, with a small Logo runtime for observable language behaviour. Attach source locations before lowering. |
| [Cowgol toolchain](https://github.com/CrispStrobe/cowgol/blob/8e9d82b0be6fa39b0f815b97913a29cb8225f0b7/doc/toolchain.md) | `cowfe` emits statement trees and metadata. The table-driven `cowbe` selects instructions. `cowlink` analyses the call graph and overlays workspace for subroutines whose activations cannot coexist. | Keep a Logo-owned intermediate representation, an explicit calling convention and independent backends. Apply static workspace allocation only to a proven bounded subset. Ordinary recursive Logo needs a separate activation for each live call, and dynamic name lookup can reach into a caller. |
| [ACK external EM](https://github.com/CrispStrobe/ack/blob/6b85d95111b34461ef181f4b2bb1bb0abc4b5b41/doc/EXTERNAL-EM.md) | External producers can emit readable EM, select a word/pointer model and runtime, then link and execute with ACK. EM44 supports an interpreted image and a separate Linux/i386 native route. EM22 has separate narrow-machine routes. | Add EM only after the Logo semantics and ABI have a working implementation. Start with console output and bounded arithmetic on EM44, link Logo helpers explicitly, compare both execution routes. Measure EM22 memory and helper costs before choosing one retro machine. |

## How the toolchains could work together

The hosted C11 compiler emits C99 with the Logo runtime. Generated programs
already execute on Linux and as application Wasm with a console or turtle
host. The [target roadmap](COMPILER-TARGETS.md) specifies how to qualify
Clang-based desktop builds, Pico firmware, compact ACK applications and
local browser exports. Building the Logo frontend to run in a browser is a
separate deliverable. Cowgol already distinguishes those two uses in its
[application and compiler workflows](https://github.com/CrispStrobe/cowgol/blob/8e9d82b0be6fa39b0f815b97913a29cb8225f0b7/doc/compilation-workflows.md).

For a second independent backend, emit a static JavaScript module from the
Logo representation. It gives Brickwright an inspectable web export and
exercises whether the frontend has really specified eval order, numeric
conversions, errors and source locations. Represent printing and turtle
operations as calls into a supplied host. A REPEAT remains a loop so an
input-dependent count and cancellation both work. Both C and JavaScript
must distinguish a procedure's STOP from a host Stop request.

There are two practical paths into ACK. CrispBASIC's
[compact EM route](https://github.com/CrispStrobe/crispbasic/blob/80d53fa36c5c9874c63b3a5dd7f9f99eb8e5f9cd/docs/ack-em-roadmap.md)
feeds its restricted C89 output to ACK's C frontend. A small Logo pilot can
try this route first by emitting a C dialect accepted by ACK, with only the
helpers available for the named target. The baseline C99 profile and the
binary32 requirement still need their own toolchain checks. If the C route
already achieves the target's size and diagnostics goals, keep using it.

Cowgol gives a concrete pattern for an eventual direct EM backend. Its
[EM44 backend](https://github.com/CrispStrobe/cowgol/blob/8e9d82b0be6fa39b0f815b97913a29cb8225f0b7/doc/ack-em-backend.md)
writes readable EM and bridges to the C calling convention at the runtime
boundary. Its [EM22 backend](https://github.com/CrispStrobe/cowgol/blob/8e9d82b0be6fa39b0f815b97913a29cb8225f0b7/doc/ack-em22-backend.md)
has its own word size, pointer size, operations, runtime and machine tests.
A Logo backend could share ACK's public ingress and execution tooling while
implementing its own frames, values and operations. Exercise the EM interpreter
and a real or emulated target with the same inputs. A working EM44 program
alone says nothing about the size of a linked CP/M program.

Translating Logo source into Cowgol would force the general runtime to
simulate recursion and dynamic bindings inside Cowgol's static allocation
model. A compact profile could earn that route if its call graph is fixed,
the needed activation/storage bounds can be proved, and a representative
program is smaller on a named target. Cowgol's [Brickwright host interface](https://github.com/CrispStrobe/cowgol/blob/8e9d82b0be6fa39b0f815b97913a29cb8225f0b7/rt/cgen/brickwright.coh)
uses integer coordinates. Preserve Logo's fractional turtle state and define rounding at the
rendering boundary before adopting a coordinate interface.
A recursive spiral drawing is a good
counterexample for the general design. The same procedure must preserve a
different length at each level when it has work to do after returning.
Until code-size and RAM measurements justify another backend, the C emitter
and ACK's existing EM machinery cover the first experiments.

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
4. **Target experiments.** [CL11.3–5](COMPILER-TARGETS.md#generated-firmware)
   qualify generated C99 on the offline Pico 2, then RP2040. Independently,
   [CL12.1–4](COMPILER-TARGETS.md#compact-c89-and-ack) try compact C89 through
   ACK, using EM44, EM22 and CP/M in order. Record linked code, helpers,
   frame/stack use and memory headroom. Open a direct EM or bytecode experiment
   when a measured shortfall supplies a concrete target for comparison.

Use an original parameterized square for turtle acceptance. Call it twice at
different lengths and run a variant that lifts the pen for one edge. Compare
ordered segments, pen state, final position/heading and rendered output using
the same origin and tolerance as the browser harness. Console and turtle
capabilities should remain independently selectable. A useful subsequent
fixture prompts for a length and draws multiple squares from that input.

## Drawing across viewport edges

The origin is the pixel at integer (width/2, height/2) counting from the
top left. In Logo coordinates, x increases right and y increases up.
For a 320 × 320 canvas, the wrapped interval is −160 ≤ x < 160 and
−160 < y ≤ 160. The host receives one continuous line for a pen-down move.
Drawing directly to its final folded pose would lose full turns around the
viewport and can draw a spurious diagonal through the middle.

The [PicoCalc comparison and browser replay](qualification/2026-12-05-compiled-wrap.md)
cover horizontal, vertical, corner and repeated crossings. The example SVG
host declares 640 × 480 and emits a separate line for each visible piece.
For one pen-down move it accepts |Δx|/640 + |Δy|/480 up to 1,024. A longer
stroke fails at the authored instruction before any of its pieces are added.

Use the same [predicate fixture](../tests/fixtures/compiler/predicates.lgo),
[dynamic-scope fixture](../tests/fixtures/compiler/semantics.lgo) and
[turtle trace](../tests/fixtures/compiler/turtle-reset.json) for the future
static ES module emitter. The target must preserve binary32 arithmetic,
numeric-word coercion, caller mutation and error locations. Measure the
helpers, frame storage and output size of an EM44 prototype on these same
programs before choosing a smaller ACK target.

## Optional CrispLib checksum reporters

Set `CRISPLIB_ROOT` to an absolute [CrispLib SDK checkout](https://github.com/CrispStrobe/CrispLib)
when configuring the host interpreter and compiler. Both `clcrc16hi hi lo octet`
and `clcrc16lo hi lo octet` take three integer bytes and return one byte of
the next CRC-16/CCITT-FALSE state. Start with 255 for each state byte and
compute both results using the original pair before updating it. Integer inputs
outside 0…255 return −1. This representation fits the compact integer model.

```sh
cmake --preset=host -DCRISPLIB_ROOT="$SDK"
cmake --build --preset=host --target logo logoc
build-host/logoc --target c89 checksum.lgo -o checksum.c
clang -std=c89 -I"$SDK" -I"$SDK/include" checksum.c "$SDK/c/core/crc16.c" -lm -o checksum
```

Use `--target c99` and `-std=c99` for the rich route. Programs that use
neither reporter compile without SDK headers. See the SDK's `tests/logo`
for a runnable streaming example.

The browser interpreter uses its separate admitted-source build. To enable the
same C-backed reporters, stage the five named SDK inputs under `core/crisplib`
as described in the SDK's `docs/basic-logo.md`, then run
`python3 scripts/build_wasm.py --with-crisplib-crc16`. The normal build
requires no CrispLib inputs. The build receipt records the two extra translation
units, all transitive headers and the opt-in flags.

## Indexed signed-16 search

Set `-DCRISPLIB_SEARCH_ROOT="$SDK"` when configuring a host build to register
`clsearchmid` and `clsearchstep` with the compiler and interpreter. Rich C99
and compact C89 applications with these reporters link `$SDK/c/core/search.c`
using `-I"$SDK" -I"$SDK/include"`. The supplied `cllowerbound` procedure
searches through a zero-based reader, with values represented by a signed
high byte and an unsigned low byte. The rich dialect also has a supplied list
reader. The browser worker builder accepts `--with-crisplib-search` using the
named SDK inputs documented in the [supplier guide](https://github.com/CrispStrobe/CrispLib/blob/work/i16-search-consumers/docs/search-basic-logo.md).

## Bounded signed-16 sort

Use `-DCRISPLIB_SORT_ROOT="$SDK"` for the host compiler and interpreter or
`--with-crisplib-sort` for the browser interpreter. The SDK supplies
`clsort capacity first limit` for indexed, writable data and the rich
`clsortlist entries first limit` for lists of signed-high/unsigned-low
pairs. Both use zero-based, half-open bounds and return status in `clstatus`.
The list routine places its result in `clsorted`. Generated C links the
SDK's `c/core/sort.c` with `-I"$SDK" -I"$SDK/include"`.

[Supplier revision](https://github.com/CrispStrobe/CrispLib/tree/08c26a51778de3a2a2a24c6f5822eb4b8474a530).

## Explicit PRNG state

Build the host interpreter and compiler with `-DCRISPLIB_PRNG_ROOT="$SDK"`
to enable the unary reporter `clprngnext`. For example,
`print clprngnext (clprngnext 1)` prints 29241. Each call accepts an
integer state from 1 through 30268 and returns the next state. Out-of-range
numeric states return 0. In the rich profile, fractional states return 0.
The compact profile retains its signed integer input limits.

Link generated C89 or C99 with `c/core/prng.c` and
`-I"$SDK" -I"$SDK/include"`. For the browser interpreter, stage the supplier
inputs in `core/crisplib` and pass `--with-crisplib-prng` to the Wasm builder.
Those inputs are `prng.c`, `prng-interpreter.c`, `prng-number.h`, and
`include/crisp/prng.h`.

[Supplier adapters](https://github.com/CrispStrobe/CrispLib/tree/f7b42383265c24af9b7f8d49d561cd743e910f9f/bindings/logo)

## Bounded hexadecimal decoding

Configure the host interpreter and compiler with `-DCRISPLIB_HEX_ROOT="$SDK"`.
`clhexpair 70 102` reports 255. It takes the ASCII codes of two hexadecimal
digits and reports −1 for an invalid pair. The SDK's `bindings/logo/hex.lgo`
validates a complete input before writing to caller-owned storage through
`clhexread` and `clhexwrite`. The browser Wasm builder accepts
`--with-crisplib-hex` when the SDK's input files are present under
`core/crisplib`. Generated applications link `c/core/hex.c`.

## Bounded JSON tokenization

Configure with `-DCRISPLIB_JSON_ROOT=/path/to/CrispLib`. The native interpreter
and both compiler profiles accept the same reporters. Compile generated C with
the SDK root and its `include` directory on the include path and link
`c/core/json.c`.

```logo
make "r cljsonput 0 91
make "r cljsonput 1 55
make "r cljsonput 2 93
print cljsontokens 3 2
print cljsonfield 1 1
print cljsonfield 1 2
```

This stages the ASCII bytes of `[7]`, prints a token count of 2, then prints
the value's start and end offsets, 1 and 2. Stage bytes in consecutive order
from index zero, up to 127 bytes. The second input to `cljsontokens` is the
token capacity (0–12). After success, `cljsonfield index field` reports kind
(0), byte start (1), end-exclusive byte offset (2) or child count (3).
Each new put or count invalidates the previous inspection. Tokenizer semantics
and status codes are in the supplier's JSON guide.

For a browser build, stage the SDK's `c/core/json.c`, `include/crisp` headers,
`bindings/logo/json-interpreter.c`, `bindings/logo/json-number.h`,
`bindings/shared/json-stage.h`, `vendor/jsmn/jsmn.h`, `vendor/jsmn/LICENSE`
and `LICENSE` with the same relative paths under `core/crisplib`. Pass
`--with-crisplib-json` to `scripts/build_wasm.py`. Ship the two generated MIT
notice files with the runtime and with other applications that link this parser.

## Bounded INI lookup

Configure with `-DCRISPLIB_INI_ROOT=/path/to/CrispLib`. The interpreter and
both compiled profiles accept `cliniput index byte` and `clinifield capacity
field`. Compile generated C with the SDK root and its `include` on the include
path, and link `c/core/ini.c`.

```logo
make "r cliniput 0 10
make "r cliniput 1 120
make "r cliniput 2 10
make "r cliniput 3 120
make "r cliniput 4 61
make "r cliniput 5 55
print clinifield 1 (0 - 1)
print clinifield 1 0
```

This stages the global key `x` and the document `x=7`. The length is 1 and
the value byte is 55. The full request is section, LF, key, LF, document, up
to 127 ASCII bytes. A new write at zero begins a new request. Supply subsequent
indices consecutively and check each put result. Field −1 returns length.
Nonnegative fields select bytes. A malformed request returns −1, a missing
key −2, insufficient capacity −3, and an invalid argument or field −4.

For the browser runtime, copy the following SDK files into `core/crisplib`
with their relative paths, then run `scripts/build_wasm.py --with-crisplib-ini`.
Include both licenses when distributing linked applications.

- `include/crisp/ini.h`, `c/core/ini.c` and `bindings/shared/ini-stage.h`
- `bindings/logo/ini-interpreter.c` and `bindings/logo/ini-number.h`
- `vendor/inih/ini.c`, `vendor/inih/ini.h`, `vendor/inih/LICENSE.txt` and `LICENSE`

The browser package includes `licenses/INIH-LICENSE.txt` and
`licenses/CRISPLIB-LICENSE.txt`. The packager checks the BSD and MIT texts for
the selected feature set before creating the archive.

## Signed Q8.8 multiplication

Configure the native interpreter and compiler with
`-DCRISPLIB_Q8_ROOT=/path/to/CrispLib`. The reporter takes two signed integers
in −32768 through 32767, each measured in units of 1/256. For example,
`print clq8mul 384 384` prints 576, representing 1.5 × 1.5 = 2.25.
Products round to the closest integer, with exact half steps away from zero,
and saturate at the signed endpoints. Fractional and out-of-range inputs fail.

For generated C99 or compact C89, include the SDK root and its `include`
directory and link `c/core/q8.c`. Compact programs that call this reporter
can store, print and reuse −32768, and require a C `int` that can hold it.
The browser build takes `--with-crisplib-q8`. Stage the following SDK paths
under `core/crisplib/` before building. The package carries the MIT notice.

- `include/crisp/{q8,search,types}.h` and `c/core/q8.c`
- `bindings/logo/q8-interpreter.c`, `bindings/logo/q8-number.h` and `LICENSE`

### CRC-8/SMBUS

Set `-DCRISPLIB_CRC8_ROOT=/path/to/CrispLib` when configuring the host
interpreter and compiler. In a Logo file, the following program prints
244 (hexadecimal F4), the checksum of the ASCII string `123456789`.

```logo
make "crc 0
repeat 9 [make "crc crispcrc8 :crc (48 + repcount)]
print :crc
```

`crispcrc8` requires two numeric inputs. Each whole number from 0 to 255
represents one byte. Numeric inputs outside that domain report −1.
The compact C89 profile accepts its usual integer expressions. The initial
state is zero, the polynomial is 0x07, and the returned state is ready to use
as the final checksum.

When compiling generated programs, link `c/core/crc8.c` and add both the
CrispLib checkout and its `include` directory to the include search path.
For the browser interpreter, copy the following paths from the supplier
into matching paths under `core/crisplib/`, then run
`python3 scripts/build_wasm.py --with-crisplib-crc8`.

- `bindings/logo/crc8-interpreter.c` and `bindings/logo/crc8-number.h`
- `c/core/crc8.c` and `include/crisp/crc8.h`
- `LICENSE` (included as `licenses/CRISPLIB-LICENSE.txt` in the package)

The [supplier replay](https://github.com/CrispStrobe/CrispLib/blob/6853a00c06262bc176011669f12f6dbfca8ca506/tools/test-crc8-basic-logo.py)
runs the same byte transitions against the interpreter and generated code.


### Decoding packed BCD bytes

Build the host with `-DCRISPLIB_BCD_DECODE_ROOT=/path/to/CrispLib` to
enable the unary reporter `clbcddecode` in Logo and logoc. For example,
`print clbcddecode 66` prints `42` because the input byte is 0x42.
Each nibble must be 0 through 9. Invalid digits, fractions and numbers outside
0 through 255 report −1. A nonnumeric word produces a Logo input error.
Link generated C89 or C99 with `c/core/bcd_decode.c` and include the SDK
root and `include/`. The JavaScript export is self-contained. The optional
browser interpreter profile uses `--with-crisplib-bcd-decode` with sources
staged under `core/crisplib`.
