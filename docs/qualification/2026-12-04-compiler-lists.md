# Compiling the shipped Logo programs

The [literal-list compiler](https://github.com/CrispStrobe/pico-logo/pull/21)
at [`2941485`](https://github.com/CrispStrobe/pico-logo/commit/294148517607467bf4eef97d1be02020d1635bb9)
compiled the unchanged `samples/hello` from the reviewed MIT source ZIP.
Both the native executable and the standalone Wasm module printed
`Hello from Pico Logo` followed by a newline, with empty stderr and status 0.
The source SHA-256 was `41f6d76d095c9356e13188c4ce887915c12e4956cf5939e87f75a31221ae3883`.
This is also the [source shipped with the host interpreter](../../examples/portable/hello.lgo).

## Admission of unchanged sources

The ZIP contains eleven programs plus a license. With the first C99 pilot
at `fda4e14` all eleven received a compile-time diagnostic. After adding
literal lists one program compiles and ten receive a diagnostic. The audit
checks each source against the package inventory's SHA-256, invokes the
normal file compiler, and records admission or the first refusal. The
source lines and columns below are one-based. Programs can need additional
features beyond their first diagnostic.

| Shipped path | First result on the list compiler |
| --- | --- |
| `samples/hello` | Compiles and executes unchanged on Linux and Node/WASI |
| `samples/square` | 2:1, `clearscreen` |
| `samples/stars` | 2:3, `cs` |
| `games/parcel` | 4:3, `localmake` |
| `pfs` | 29:6, `emptyp` |
| `tools/migrate` | 4:6, `equalp` |
| `demos/graphics` | 32:1, a procedure definition follows executable code |
| `demos/sound` | 39:6, predicate name `playing?` |
| `network/ping` | 1:4, predicate name `ipaddress?` |
| `startup` | 28:4, predicate name `divisor?` |
| `samples/webturtle` | 17:7, explicit-arity call to `http.element` |

Run the audit from the repository root:

```sh
cmake --preset=host
cmake --build --preset=host
python3 scripts/audit_compiler_examples.py
```

## Language and execution evidence

Literal data lists preserve their nesting and the exact spelling of each
word. The C emitter builds static immutable arrays. A list can travel
through `MAKE`, procedure input and `OUTPUT` and remain valid after the
producing procedure returns. `PRINT` streams complete contents and retains
inner brackets. List equality compares the structure and compares words
case-insensitively. As list elements, `01` and `1` have different spellings.
The frontend still diagnoses computed `RUN` and mutation primitives. Both
forms have positive interpreter controls in the test suite.

All **22 native compiler process tests** passed with GCC 14.2 and Clang 22
using `-std=c99 -O2 -pedantic-errors -Wall -Wextra -Werror`. The two
independent turtle-host tests passed. Replaying the new tests with the
pre-list compiler produced nine failures, including the shipped hello
refusal at line 3, column 7. An additional 360 generated list programs
matched the native interpreter, half at file scope and half returning a list
from a procedure.

The same Emscripten revision and fixed-memory Node/WASI profile as the
[initial native and Wasm qualification](2026-12-04-native-compiler.md)
executed six applications. The seven-segment SVG emitted by the Wasm
program remained byte-identical to the native example on this host.

| Standalone Wasm application | Module bytes | Observed result |
| --- | ---: | --- |
| Shipped hello | 12,686 | `Hello from Pico Logo` |
| Nested literal lists | 16,099 | Preserved nesting, empty lists, variable-looking words and numeric spellings |
| Original semantics fixture | 38,312 | All eight expected lines |
| Arithmetic failure | 30,796 | Prior output preserved, authored operator diagnosed, status 1 |
| Turtle SVG | 40,183 | Seven ordered segments with a pen-up gap |
| Cancellation and restart | 14,773 | First run stopped, second finished in the same instance |

The hello module's SHA-256 was
`4fd19805dea10bc44af028524fcf78b0bb972898207006b0c998ccb0e225e364`.
The nested-list module's SHA-256 was
`4941f95241a9d8ca1860c2ce708a104afbf7b6102e2c5ae8e3680f9bd0de1c84`.
The [process tests](../../tests/test_compiler.py) and
[application Wasm replay](../../tests/test_compiled_wasm.py) include
the archived source, independent expected outputs and original regressions.
