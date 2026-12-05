# Compiled WRAP across viewport edges

[Implementation and regression checkpoint](https://github.com/CrispStrobe/CrispLogo/commit/4ae9d888e5543b0dde1754c217f4a1f2ba6d30a0)

The generated C99 application accepts a viewport from its host. A pen-down
move supplies the original stroke, then reports a pose folded into the
viewport. The next move starts at that pose. Each run starts in window mode.
Hosts can select a viewport independently of the compiler. The
[host contract](../LOGO-COMPILER.md#drawing-across-viewport-edges) gives the
coordinate intervals and the SVG adapter's per-stroke limit.

## PicoCalc framebuffer

The [reference executable](../../tests/wrap_oracle.c) runs the file interpreter
with the production PicoCalc turtle, screen rasteriser and a host LCD stub on
Linux x86-64. The [Logo fixture](../../tests/fixtures/compiler/wrap-viewport.lgo)
sets the pen colour between strokes so the comparison detects overdraw order.
The [recorded trace](../../tests/fixtures/compiler/wrap-viewport.trace)
contains 17 movement or mode observations and 13 runs of coloured pixels
over the 320 × 320 canvas.

The [compiled regression](../../tests/test_compiler_wrap.py) compares
position changes and every WRAP transition with the interpreter, including
the heading at each observation. It replays the generated program's original
line endpoints and pen colours through the same board rasteriser. Every
coloured run and the background between runs matched. The executable ran on
the host with a simulated LCD. Physical Pico execution is tracked in CL11.4–5.

A 700-unit horizontal stroke and a 60-unit stroke end at the same folded
position. Replacing 700 by 60 in the reference fixture preserved all 17
position and mode observations. The original painted all 320 pixels in row
212. The replacement painted only x = 160 through 220. This catches an
implementation that draws straight to the wrapped endpoint.

The native host cases also cover odd, non-square and partially unspecified
viewports, an offscreen switch from WINDOW to WRAP, pen-up positioning a
billion units from home, and a failure at the authored movement instruction
when either dimension is missing.

## SVG and standalone WebAssembly

The [SVG fixture](../../tests/fixtures/compiler/svg-wrap-viewport.lgo) uses
a 640 × 480 host and crosses all four sides, an exact corner and multiple
viewport widths. A final WINDOW stroke tests ordinary clipping. The
[expected segments and sample pixels](../../tests/fixtures/compiler/svg-wrap-viewport.json)
specify 20 visible vector pieces, 12 inked pixels and six transparent pixels.
These are antialiased SVG observations. The PicoCalc comparison above uses
its integer line rasteriser.

| Execution | Result |
| --- | --- |
| Native Clang 19.1.7 and Node 24.22.3/WASI | Identical 1,053-byte SVG |
| Emscripten 4.0.23 | Two clean builds reproduced the 47,216-byte WRAP module, all 16 other application modules and the separate stdin probe |
| Chromium 151.0.7922.34, Firefox 153.0 and WebKit 26.5 on Linux | Each ran all 17 applications in workers. Each verified the 20 ordered segments within 0.0001 Logo units and all 18 pixel samples |
| SVG work limit | One horizontal stroke spanning 1,024 viewport widths emitted 1,025 pieces. A second stroke one unit over the limit failed at line 3, column 1 and preserved the previous stroke |

The [execution record](receipts/2026-12-05-wrap/svg.json) identifies the
fixture, generated C, Wasm module, native/WASI SVG, tool versions and browser
results. Four of the eleven reviewed programs in the example-source archive
continue to compile unchanged.

## Replay

Build with the host and tests presets. The browser commands use the pinned
Emscripten and Playwright environment described in the
[browser workflow](../../.github/workflows/browser.yml).

```sh
cmake --preset=tests -DCMAKE_C_COMPILER=clang
cmake --build --preset=tests
ctest --preset=tests
cmake --preset=host -DCMAKE_C_COMPILER=clang
cmake --build --preset=host
python3 tests/test_compiler_wrap.py --compiler build-host/logoc --oracle build-tests/tests/wrap_oracle --cc clang
python3 tests/test_compiled_wasm.py --compiler build-host/logoc --oracle build-host/logo --cc clang --keep-modules /tmp/logo-wrap-modules
for engine in chromium firefox webkit; do
  node tests/test_compiled_browser.mjs --engine "$engine" --modules /tmp/logo-wrap-modules
done
```
