# Stopping a compiled Logo application in a browser

The [page runner](../../examples/compiler/compiled_runner.mjs) owns one worker
per application run. A page can stop a busy application and start a second
one in the same event handler. The [compiler guide](../LOGO-COMPILER.md#run-a-compiled-application-in-a-browser-worker)
shows how to supply the expected SHA-256, collect output and handle Stop.
This qualification uses pre-supplied input on Linux x86-64.

## What the browser observed

1. The [occupied Logo program](../../tests/fixtures/compiler/occupied-loop.lgo)
   enters a literal `FOREVER` block, prints `occupied\n` once and enters
   `FOREVER []`. Its initial `READWORD` selects the generated console host's
   line-buffered output and reads EOF. The page waits for the nine actual
   bytes before calling Stop.
2. The page terminates that worker and starts the archived Parcel application
   before awaiting the previous promise. The stopped run rejects with
   `AbortError`. Parcel receives the balanced replies plus one extra line.
   It produces the expected 276-byte transcript. A further invocation with
   empty input produces the 106-byte EOF transcript.
3. While the replacement runs, the test invokes the retired worker's captured
   handlers with late output, completion, a reported failure and a worker
   error. The original marker and both new transcripts stay exact. Removing
   the message handler's current-run check in a separate copy makes this
   assertion fail in Chromium.
4. The Square application rejects the Parcel digest before sending any
   output. With its own digest, it reproduces the SVG and console text at
   the combined 359-byte budget. At 358 bytes the write crossing the limit
   fails, and earlier streamed bytes stay within budget. Every worker is
   terminated once, including workers retired after errors and normal exits.

The [browser regression](../../tests/compiled_worker_lifecycle.mjs) exercises
the public API. Each engine also runs the existing console, four Parcel
replays, import refusals and rendered drawing checks. The
[Wasm builder](../../tests/test_compiled_wasm.py) verifies the occupied
module's WASI imports, entry point, initial 32 memory pages and refusal to
grow by one page. The pinned build uses a 256 KiB stack.
The [execution data](receipts/2026-12-05-compiled-worker.json) records
the tools, three application hashes and per-engine observations. The 17
existing application binaries and the separate stdin probe were byte-identical
to the previous viewport qualification build.

## Compiler and integration checks

The rich C99 compiler polls cancellation on every `FOREVER` iteration.
All 57 rich compiler tests and 16 compact compiler tests passed.
Finite fixtures compare interpreter and native application output across
nested loops, calls, procedure returns and the enclosing `REPCOUNT`.
A host test cancels an empty loop cooperatively and reuses the process.
A target-limit test lowers `INT_MAX` to three in the test translation.
The loop keeps running until a direct or inherited counter is read past
that limit, then reports the authored reporter location. Compact C89 gives
a positioned refusal and preserves the previous generated file.

The native suite passed all 85 CTest targets in a serial run. An earlier run
on the shared host exceeded a timing threshold in the interpreter throughput
benchmark. The serial replay used the same executable and thresholds. The
50 CLI tests, 11 native package tests, four golden cases, four PLE cases
and 20 turtle, Stars and WRAP compiler tests passed.

The qualification includes the signed-16 sort integration from PR #38.
With [its pinned supplier](https://github.com/CrispStrobe/CrispLib/tree/08c26a51778de3a2a2a24c6f5822eb4b8474a530)
enabled, the file interpreter and generated C99 both print `1` and `2`
from `clsortindex repcount` inside a procedure that stops on its second
iteration.

## Replay

Start at [the qualified source](https://github.com/CrispStrobe/CrispLogo/commit/1238f6419a15eab9c842dabb9b2b6a882303ebf7)
with Clang, Emscripten 4.0.23, Node 24 and Playwright 1.62.1 with its three
browser engines available. The [browser workflow](../../.github/workflows/browser.yml)
has the tool installation commands. Set `PLAYWRIGHT_MODULE` when Playwright
is installed outside Node's module search path.

```sh
cmake --preset=host -DCMAKE_C_COMPILER=clang
cmake --build --preset=host --target logoc logo
python3 tests/test_compiler.py --compiler build-host/logoc --oracle build-host/logo --cc clang
python3 tests/test_compact_compiler.py --compiler build-host/logoc --oracle build-host/logo --cc clang
python3 tests/test_compiled_wasm.py --compiler build-host/logoc --oracle build-host/logo --cc clang --keep-modules /tmp/logo-worker-apps
for engine in chromium firefox webkit
do
    node tests/test_compiled_browser.mjs --engine "$engine" --modules /tmp/logo-worker-apps --report "/tmp/logo-worker-$engine.json"
done
```
