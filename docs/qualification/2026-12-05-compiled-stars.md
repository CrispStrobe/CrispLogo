# Compiling the shipped stars drawing

The C99 compiler accepts the 227-byte `samples/stars` from the reviewed source
archive. It defines a procedure and assigns `[stars]` to `startup`. Executing
the file alone produced zero drawing events in both the native interpreter and
the compiled application. The replay preserves every archived byte and appends
`(rerandom 42)` and `stars` to request a deterministic drawing.

![Seed 42. Fifty five-pointed stars drawn by the compiled Logo program.](receipts/2026-12-05-stars/seed42.svg)

## Interpreter comparison

The [recording device](../../tests/stars_oracle.c) runs the production
interpreter with the repository's native mock turtle. The
[regression](../../tests/test_compiler_stars.py) checks each compiled event
against that execution. A separate geometry calculation checks every
coordinate and the pen palette index of each edge within 0.0001 Logo units.
Seeds zero and 42 give different placements. Each seed reproduced its trace
on two consecutive calls to the same compiled application in one process.

| Observed operation | Count per run |
| --- | ---: |
| Clear, fullscreen, window, background selection | 4 |
| Lines from 50 five-pointed stars | 250 |
| Pen-up absolute moves | 50 |
| Pen colour selections | 50 |
| Final switch to wrap | 1 |
| Total recorded events | 355 |

With seed 42 the first star starts at the origin in slot 254 (white). The
second starts at (−74, 9) in slot 26. The last move lands at (36, −35),
selects slot 74 and leaves the turtle visible, facing north, with the pen
down. The [placement fixture](../../tests/fixtures/compiler/stars-seed42.json)
includes that final position, where no further star is drawn. The compiler
exposes the accumulated heading in callbacks and the comparison uses its
bearing modulo 360 degrees.

The same tests cover a rejected callback followed by a fresh run, missing host
capabilities, source-positioned errors, argument evaluation order, fractional
palette inputs and the complete PCG notice in seeded C. An unseeded draw uses
the host's `random_u32` callback. The final `WRAP` in the example selects the
mode. The compiler at this checkpoint reported a positioned diagnostic on
further movement. The later [viewport qualification](2026-12-05-compiled-wrap.md) covers those moves.
The regression also exercises returning to `WINDOW` and moving successfully.

## Native and WebAssembly rendering

Linux x86-64 Clang 19.1.7 and Node 24.22.3/WASI produced the same 19,437-byte
SVG. Two builds with Emscripten 4.0.23 reproduced the 58,947-byte stars module.
All sixteen application Wasm files and the stdin probe also matched between
builds. The Wasm runner checked the import allowlist and fixed 2 MiB linear
memory, with a 256 KiB stack. This fixture builds a generated application
using the example SVG host.

The same module ran in dedicated Chromium 151.0.7922.34, Firefox 153.0 and
WebKit 26.5 workers under Linux with Playwright 1.62.1. Each returned the
complete validated SVG. The browsers rendered it onto a 640 × 480 canvas.
The first two sampled edges had RGBA (128,128,128,255) and (97,32,6,255)
after antialiasing, and the background pixel was (0,0,0,255). The
[machine-readable receipt](receipts/2026-12-05-stars/execution.json)
records module, SVG and source hashes, samples per engine and the compiler
diagnostic for each of the seven refused archive programs. The other
three accepted programs are hello, square and parcel.

## Replay

The [compiler guide](../LOGO-COMPILER.md#shipped-example-coverage) gives the
short Logo-to-SVG command. To repeat the interpreter and worker comparisons,
build both presets with Clang and use the pinned Emscripten and Playwright
versions from the browser workflow.

```sh
cmake --preset=tests -DCMAKE_C_COMPILER=clang
cmake --build --preset=tests
cmake --preset=host -DCMAKE_C_COMPILER=clang
cmake --build --preset=host
python3 tests/test_compiler_stars.py --compiler build-host/logoc --oracle build-tests/tests/stars_oracle --cc clang
python3 tests/test_compiled_wasm.py --compiler build-host/logoc --oracle build-host/logo --cc clang --keep-modules /tmp/logo-star-apps
for engine in chromium firefox webkit; do
  node tests/test_compiled_browser.mjs --engine "$engine" --modules /tmp/logo-star-apps
done
```

The local interpreter regression passed all 84 CTest targets in a serial run.
Earlier runs missed timing thresholds in the throughput benchmark. Building
merged #31 and this compiler change with the same Clang, flags and paths
produced identical executable instructions for the benchmark and all 60
interpreter archive members. The benchmark thresholds are unchanged.
