# Compact C89 console applications

Use `logoc --target c89` to turn a Logo console program into a standalone C89
application. The generated file includes its integer, word, variable and
console support. Each Logo procedure becomes a C function. The normal
`logoc SOURCE -o PROGRAM.c` command selects the C99 profile with its
broader language and host callbacks.

## Compile the example

From the repository root on Linux, build the hosted compiler and compile the
[console example](../tests/fixtures/compiler/compact-console.lgo).

```sh
cmake --preset=host -DCMAKE_C_COMPILER=clang
cmake --build --preset=host --target logoc
build-host/logoc --target c89 tests/fixtures/compiler/compact-console.lgo -o lesson.c
clang -std=c89 -pedantic-errors -Wall -Wextra -Werror -O2 lesson.c -o lesson
./lesson
```

```text
5
40
007
9
done
```

In the fixture, `first.over` takes a local argument named `score`. Each
call to `add.points` updates that argument. The second update reaches 5,
where `OUTPUT` returns from inside the loop. The global score still prints
as 40. Later, `announce -1` returns at `STOP`, while `announce "007`
prints the original word and then the result of adding two.

## MCS-51 firmware

Select `logoc --target mcs51 SOURCE.lgo -o PROGRAM.c` for the
STC89C52RC. This emits freestanding C99 with integer values passed directly
to C functions. Build the compiler with `LOGO_ENABLE_CIRCUIT=ON` to use
CrispLib's named GPIO and motor functions. The [CrispLib STC89 build and
replay](https://github.com/CrispStrobe/CrispLib/blob/main/docs/stc89-circuit.md)
links that C with SDCC and the board's Port 1, timer, and serial provider.
That build uses `--stack-auto` for the generated functions and their providers.
Keep that calling convention when building them separately. Procedure calls
use the target's stack; this profile does not emit a recursion-depth guard.

Use integer literals and values from −32767 through 32767. Declare a
variable with `LOCALMAKE` at the outer level of the procedure or main
program. `MAKE` updates a parameter or an existing local variable. Pass
values explicitly between procedures. Reporter procedures must use
`OUTPUT` on every path that returns, and command procedures may use
`STOP`. The profile supports addition, subtraction, negation, integer
`REMAINDER`, comparisons in `IF` and `IFELSE`, and `FOREVER` loops.
`PRINT` accepts a literal word and sends it through the platform's
`putchar`. An unsupported construct produces a source diagnostic during
compilation. Arithmetic overflow and a zero remainder divisor halt the
program on the target.

## Build for CP/M-80

Set `ACKDIR` to the pinned ACK SDK and `ACK_SRC` to its matching source
checkout. Build `logoc` as above. The following command reserves 2,048
bytes of RAM for the stack in this application.

```sh
python3 scripts/build_compact_cpm.py tests/fixtures/compiler/compact-console.lgo \
  -o lesson.com --logoc build-host/logoc --sdk "$ACKDIR" \
  --ack-source "$ACK_SRC" --stack-bytes 2048
```

The builder uses the installed 512-byte startup when both `--ack-source`
and `--stack-bytes` are omitted. A larger stack uses zero-initialized RAM
and leaves less room for the heap. For the console example, both reservations
produce a 13,738-byte file. Add `--linked-output lesson.out` to retain the
symbol map. The builder checks that static storage fits the pinned runner’s
memory layout. For a new program, allow for its deepest call path, expression
temporaries and errors, then measure the exact image on the intended target.
[ACK SDK, stack measurements and replay](qualification/2026-12-04-cpm-stack.md).

## Build for 16-bit DOS

Set `LOGOC` to the absolute path of the native compiler and `ACKDIR` to
the unpacked ACK SDK. From a directory containing a copy of the
[console example](../tests/fixtures/compiler/compact-console.lgo), run the
two commands below. For your own program, substitute its Logo filename.
The compiler embeds that filename in runtime diagnostics.

```sh
"$LOGOC" --target c89 compact-console.lgo -o lesson.c
"$ACKDIR/bin/ack" -mmsdos86 -o lesson.com lesson.c
```

Copy `lesson.com` to your DOS drive and run `LESSON`. It prints the five
lines shown above. Both this fixture and the range-error fixture ran with the
8086, 80186 and 286 CPU settings of DOSBox-X. [Pinned SDK, image sizes,
exact output and replay](qualification/2026-12-05-compact-dos.md).

## Compile in a browser or Node worker

The same `logoc` is built for WebAssembly and packaged with its worker as
`logoc-browser.tar.gz`. The browser workflow builds it with Emscripten
4.0.23, verifies it, unpacks it into a fresh directory, and checks that the
unpacked compiler produces the same output as the native `logoc`. It then
attaches the archive to the workflow run's evidence artifact. To build the
package yourself, use an Emscripten build of the compiler:

```sh
emcmake cmake -S . -B build-logoc-wasm -G Ninja -DBUILD_FOR_HOST=ON \
  -DLOGO_BUILD_WASM_COMPILER=ON -DCMAKE_BUILD_TYPE=Release
cmake --build build-logoc-wasm --target logo-browser-export
python3 scripts/package_logoc_browser.py build --output dist/logoc-browser.tar.gz
python3 scripts/package_logoc_browser.py verify dist/logoc-browser.tar.gz
```

Import `compiler/compile-logo.mjs` from the unpacked package:

```js
const c = await compileLogo(source, {profile: 'c89', filename: 'lesson.lgo'});
```

Each call runs `logoc --target c89` in a new module worker and returns the
generated file. On a diagnostic, the promise rejects with the same
`FILE:LINE:COLUMN` message that the native compiler prints. The package
compiles only; building and running the C is the consumer's job.
`compiler/build.json` records the source revision, the `emcc` version, the
link options and the output hashes. `manifest.json` lists every file.
Authenticate the archive by its SHA-256 against a trusted record before use.

Brickwright pins this package to run Logo in its Code tab. The Compact
Logo profiles compile with `logoc --target c89`, build the C with ACK and
run the result on the EM44 or EM22 console
([Brickwright #2436](https://github.com/CrispStrobe/brickwright/pull/2436)).

## Values and operations

| Logo source | Compact behavior |
| --- | --- |
| Bare numeric literals | The shared frontend parses a finite decimal or E-notation literal to Pico's binary32 value. The compact compiler accepts it if that value is an integer in −32767…32767. Both `7.0` and `7e0` produce the number 7. |
| Quoted words | Printable ASCII words retain their original bytes, including case and leading zeroes. `PRINT "007` writes `007` and a newline. |
| Numeric word conversion | Arithmetic, numeric ordering and repeat counts accept an optional sign followed by decimal digits within the same range. `SUM "007 2` yields 9. A decimal point or exponent in a numeric word causes an error at the operation requesting conversion. |
| Arithmetic | Two-input `SUM`, `DIFFERENCE`, `PRODUCT`, `QUOTIENT`, infix `+ - * /`, unary minus and grouped expressions. Operands evaluate left to right. Each arithmetic operation checks its own result. Division requires a nonzero divisor and zero remainder. |
| Comparison | `<` and `>` compare numeric inputs. `=`, `EQUAL?` and `NOTEQUAL?` compare two words case-insensitively, including their spelling. Thus `"007 = "7` is false and `"007 = 7` is true. An ordinary nonnumeric word compared to a number is unequal. Numeric word conversion errors apply to mixed numeric comparisons. The predicate aliases `EQUALP` and `NOTEQUALP` also work. |
| Control and output | `PRINT/PR`, `IF`, `REPEAT`, `FOREVER`, `REPCOUNT`, procedure `OUTPUT/OP` and `STOP`. Conditions accept the words true and false, ignoring case. Square brackets in `IF`, `REPEAT`, and `FOREVER` contain instructions. A procedure called inside a loop can read its one-based counter. Outside a loop, `REPCOUNT` is −1. A `FOREVER` block keeps running after 32,767 iterations. Reading its counter beyond that point raises a compact integer range error. |

The compact profile covers console output. List data, general floating-point
arithmetic, interactive input and turtle drawing require other profiles.
The [shared frontend guide](LOGO-COMPILER.md#language-accepted-by-the-native-pilot)
describes source syntax, procedure ordering, tail-call restrictions and the
limits on source size, nesting and name length.

## Bindings and capacity

A procedure's parameters and declared locals shadow matching caller names.
`:name` reads the nearest binding. `MAKE "name value` updates that binding
or creates a global when the name is new. `LOCALMAKE` evaluates its
initializer before declaring the local. A fresh procedure-local declared by
`LOCAL` prints as an empty line until assigned. Reading an unassigned
global reports an error.

| Runtime resource | Limit |
| --- | ---: |
| Simultaneously active procedure calls, excluding the top level | 16 |
| Distinct global bindings | 32 |
| Distinct live local bindings summed across all active procedures | 64 |
| Executed local declarations per activation, including parameters | 16 |

Repeating a local declaration counts toward the per-call limit even when
the name already has a slot. Updating an existing name with `MAKE` uses
its existing slot. Each return releases the procedure's local slots and
declaration count. Words and binding names refer to static strings in the
generated file, with at most 127 source bytes per word or name. The compact
Logo runtime uses fixed binding pools and allocates no Logo values on the
heap.

## Failures and replay

The compiler checks every procedure, including unreachable ones. For an
unsupported form, `logoc` returns status 1 and identifies the Logo file,
one-based line and byte column. It preserves a previously generated file
and refuses output paths that alias the input. The application also
reports execution errors on stderr and returns status 1. For example,
the [range fixture](../tests/fixtures/compiler/compact-range-failure.lgo)
stores the word `"32768` and prints `before`. The subsequent
`DIFFERENCE` tries to convert that word and fails at line 4, column 7.
The earlier output remains visible.

On Linux x86-64 you can [download and run the compiled console example](qualification/receipts/2026-12-05-compact-linux/README.md).
The ZIP contains the 20,448-byte static application, its notices and a short
README. The [original musl build](qualification/receipts/2026-12-04-compact/musl/README.md)
records the toolchain and the earlier executable's identity. The
[compact and ACK roadmap](COMPILER-TARGETS.md#compact-c89-and-ack) tracks
each data model and retro target separately.
