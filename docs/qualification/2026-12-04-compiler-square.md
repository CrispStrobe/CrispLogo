# Shipped square and shared Logo reporters

[PR #22](https://github.com/CrispStrobe/pico-logo/pull/22) includes the full
histories of the native compiler and literal-list work from #20 and #21.
The compiler and native tests were rebuilt from the [implementation
checkpoint](https://github.com/CrispStrobe/pico-logo/commit/7b10f29ebe3b70622018d1afd4ff9a5464d6f07f).
The [earlier list receipt](2026-12-04-compiler-lists.md) gives the comparison
before the drawing and language changes.

## The unchanged square

The reviewed source has SHA-256
`d33fc5b67c544b4b3ac78432968b34addc821949f8fa4e799c941f4e7f392c79`.
The native and standalone Wasm applications printed `Square complete` with
a newline. Each rendered four ordered 80-unit edges. The turtle finished
within 0.0001 of the origin, heading 360°, hidden, with the pen down. The
[rendered SVG](receipts/2026-12-04-compiler/shipped-square.svg) has SHA-256
`20213f3152736b8ffd13d256cc015524bb6a9a443a7ccf3e077df01c9dc8d43e`.

A [second drawing](../../tests/fixtures/compiler/turtle-reset.json) clears
after moving, turning, lifting the pen and hiding the turtle. The 20 ordered
events match the interpreter after its two device startup events. The final
picture contains two strokes. Hiding the turtle leaves its pen active. Clear
moves it home without drawing a connecting line. A rejecting callback stops
the program at its authored instruction. A second call to `logo_run` on the
same host starts with a visible turtle at the origin and its pen down.

The SVG adapter keeps the four coordinates of each surviving segment until
the final picture is written. Its storage grows with the maximum number
of segments between clears. C emitted by the previous list compiler builds
against this adapter and reproduces the original seven-segment SVG byte for
byte. This buffering increased that standalone drawing module from 40,183
to 49,571 bytes in the measured build.

## Language and execution

The [reporter fixture](../../tests/fixtures/compiler/predicates.lgo) checks
nested-list counts, numeric words, both predicate spellings and a local count
that shadows a global. In another test, a `LOCALMAKE` initializer calls a
reporter that changes the outer balance from 4 to 7. The new local then
changes to 17, and the caller still sees 7. Comparing the source interpreter
with the generated applications also caught two diagnostic differences. A
failed unary minus now describes its operand and points to the minus sign.
`COUNT` and `EMPTY?` retain the user's capitalization in a type error.

| Local execution | Result |
| --- | --- |
| Native generated C99 | 26 compiler process tests and five drawing tests with GCC 14.2 and Clang 22. Programs were compiled and executed after relocation. |
| Interpreter regression | 84 native CTest targets, 50 file/CLI cases, 11 host packaging tests, four REPL goldens and three PLE fixtures. |
| Wasm interpreter | 20 adapter tests passed on a freshly built module. The published interpreter also passed the new reset trace. |
| Standalone application Wasm | Nine modules executed under Node 24.22.3 with WASI Preview 1. Two builds reproduced all nine byte for byte. Native and Wasm SVG output matched for the archived square, the two-square drawing and the reset scene. |

The application build used Emscripten revision
`7a5d93b50f6a3a35e85a0d2fc9e667b8498e6aed` (locally marked
`4.0.23-git`), `-O2`, fixed 2 MiB linear memory, and a 256 KiB stack.
The interpreter adapter was rebuilt from the source manifest with this same
revision. Release-package qualification uses the workflow's pinned SDK.

| Application | Wasm bytes | SHA-256 |
| --- | ---: | --- |
| `archived-hello` | 12,687 | `8fbba243f4808c6386be6b8f9986b360047a5e93d4a74dabdc3bcaa27658faca` |
| `literal-lists` | 16,100 | `ed4c339e59d7631df3395cf97a078ce805d6739dd02579f8e3c5ed13d767337e` |
| `predicates` | 38,229 | `327eb04cfbad02957f4cebf326bb5ea55b100798c926edce927db054ee5b3955` |
| `semantics` | 38,347 | `e0bb6dbf9899142e2f9791226cb8fb35a2d44b3a8f8cabcbd3a73282ddb398f3` |
| `runtime-error` | 30,797 | `0af0292e34c1853c54c60b502978b33755d00a8abd991458ef42c4328640a075` |
| `turtle-svg` | 49,571 | `e3ca89f6760a14a852fbefc7716509ceacc73189b42eb970d435fd713ca52c94` |
| `archived-square` | 48,235 | `ebc636d24491599d9adb3050f2b179a73f0396259d9533c114f8552b4dc23f59` |
| `turtle-reset` | 45,921 | `d0b7eb03fd61072760fac42225a7f8bf7d0b686472a8ca140fec96272e925894` |
| `cancel-restart` | 14,774 | `98eeb96250efc87b8f3d99243d167a492008d26d8e45741abb50ca446f7f96d7` |

## Standalone application execution in real browsers

The [browser host](../../examples/compiler/browser_wasi.mjs) instantiated
the same nine binaries in dedicated workers in three Playwright 1.62.1
Linux browser engines. The [browser replay](../../tests/test_compiled_browser.mjs)
served the host and those modules over loopback HTTP. Each engine computed
the expected console results and source-positioned runtime error. The SVG
from each drawing module was decoded and rendered to a 640 × 480 canvas.

| Engine | Run receipt | Archived square raster |
| --- | --- | --- |
| Chromium 151.0.7922.34 | [module hashes and pixels](receipts/2026-12-04-compiler/compiled-chromium.json) | Pixel alpha 128 at four edge midpoints, 0 at the interior and exterior controls. |
| Firefox 153.0 | [module hashes and pixels](receipts/2026-12-04-compiler/compiled-firefox.json) | Same six observations. |
| WebKit 26.5 | [module hashes and pixels](receipts/2026-12-04-compiler/compiled-webkit.json) | Same six observations in the Linux Playwright build. |

Rendering tests also checked the pen-up gap and the final two strokes left
after clearing. Each worker ran a compiled module twice with fresh instances,
accepted an exact combined output budget, rejected a budget one byte lower,
rejected an unknown import and then ran hello again. The interpreter supplies language and turtle observations. Native generated
code supplies the comparison SVG. Each browser supplies the pixel samples.

Replay after building the compiler on Linux:

```sh
python3 tests/test_compiled_wasm.py --compiler build-host/logoc --oracle build-host/logo --keep-modules /tmp/logo-apps
node tests/test_compiled_browser.mjs --modules /tmp/logo-apps --engine chromium
```

The first command uses the pinned Emscripten revision and Node/WASI. The
second uses Playwright and its matching browser. It also accepts `firefox`
and `webkit`. The repository browser workflow builds the modules once and
reuses the binaries for all three engines. The static JavaScript emitter,
in-browser compilation of Logo source and interactive UI Stop/replacement
remain separate milestones.

## All eleven packaged programs

The audit reads the reviewed ZIP, verifies each source digest against the
inventory and runs the normal file compiler. Each refusal below denotes the
first encountered diagnostic. Programs can depend on additional operations.

| Shipped program | Result or first diagnostic (line, byte column) |
| --- | --- |
| `samples/hello` | Compiles and runs. Prints `Hello from Pico Logo`. |
| `samples/square` | Compiles and runs. Draws the four-edge square. |
| `games/parcel` | 8, 13. The `REPEAT` block continues on another physical line. |
| `samples/stars` | 2, 6. Screen-mode command `fs`. |
| `pfs` | 30, 6. Logical reporter `not`. |
| `tools/migrate` | 4, 29. Word constructor `word`. |
| `startup` | 6, 25. Numeric reporter `int`. |
| `network/ping` | 6, 3. Iteration command `foreach`. |
| `demos/graphics` | 32, 1. A procedure definition follows top-level executable code. |
| `demos/sound` | 39, 6. Device reporter `playing?`. |
| `samples/webturtle` | 17, 7. Explicit-arity call to `http.element`. |

Replay the [archive audit](../../scripts/audit_compiler_examples.py) and
[native compiler tests](../../tests/test_compiler.py) with a host build.
The [standalone Wasm replay](../../tests/test_compiled_wasm.py) checks the
import set, memory size, console, statuses and SVG geometry.
