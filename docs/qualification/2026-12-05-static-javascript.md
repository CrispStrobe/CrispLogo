# Standalone JavaScript execution and browser downloads

The Linux host compiler at [0eab2c2](https://github.com/CrispStrobe/CrispLogo/commit/0eab2c29846d7dea2e35086578deb54084e6090e) compiled seven Logo programs to independent ES modules. The same seven module hashes ran in Chromium 156.0.8078.79, Firefox 153.0 and WebKit 26.5 on Linux. Each engine loaded its programs over loopback HTTP under `default-src 'none'; script-src 'self'; worker-src 'self'; connect-src 'none'`. The harness checks that its inline control script was blocked.

| Program or operation | Observed result |
| --- | --- |
| Unchanged `samples/hello` | Printed `Hello from Pico Logo` followed by a newline. |
| Unchanged `samples/square` | Printed `Square complete`, drew four ordered 80-unit edges, and returned to the origin at heading 360 with the pen down and the turtle hidden. |
| Console semantics | Printed `5, 90, 0, -1, 120, 9, 3, done` on separate lines. Covers dynamic caller bindings, single-precision arithmetic, order of reporter calls, recursion and procedure STOP. |
| Predicate fixture | All 18 lines matched the production file interpreter, including COUNT of nested lists and the word `007`, numeric formatting, and the question-mark and P aliases. |
| Fractional squares | 26 ordered line/pose events, including seven drawn strokes. Two direct calls on the same imported module reproduced the full event stream. The Node suite also rasterized the strokes with the PicoCalc code and compared the ink with the interpreted drawing. |
| Failure after output | Printed `007` and reported division by zero at `failure.lgo:2:9`. |
| Occupied loop | The worker printed `occupied` after entering the Logo loop. Parent Stop terminated the worker. Three deliberately delivered callbacks from the retired run left the immediate replacement’s output and completion intact. |

The program hashes and engine observations are in the [Chromium](receipts/2026-12-05-static-javascript/chromium.json), [Firefox](receipts/2026-12-05-static-javascript/firefox.json) and [WebKit](receipts/2026-12-05-static-javascript/webkit.json) records. For example, `predicates.mjs` had SHA-256 `255799a7fdea9d369b9d60cb45163ca3c82dd06216ed2319e0198c2fef7e11cb` in all three. The browser test extracts the reviewed ZIP entries itself and compiles all sources in a temporary directory.

## Reproduce the native and browser checks

The host used GCC 14.2.0 and Node 24.22.3. The native `logoc` SHA-256 was `f8d63d863d46fb5e726e8c2bad2946ea8f5143b79d67be784a0a82d42437b8cc`. The build uses the repository presets. Install Playwright 1.62.1 and its browser engines as in the browser workflow. Set `PLAYWRIGHT_MODULE` to Playwright's `index.mjs` if it is installed outside the checkout. An existing compatible Chromium may be selected with `--browser PATH`.

```sh
cmake --preset tests
cmake --build --preset tests
ctest --preset tests
cmake --preset host
cmake --build --preset host
node --test tests/test_js_export.mjs
for engine in chromium firefox webkit; do
  node tests/test_javascript_browser.mjs --compiler build-host/logoc \
    --engine "$engine" --report "$engine.json"
done
```

The Node suite passed all 12 cases. In particular, `COUNT` evaluated an effectful procedure argument exactly once. An unassigned procedure local made `WORD?`, `LIST?` and `NUMBER?` report false. `CoUnT` and `EmPtYp` preserved their original spelling and reported the authored position and procedure name.

The native suite passed all 85 CTest entries in a serial run. Two earlier runs reported timing failures in `test_bench_throughput` at different assertions. The test thresholds were unchanged. The four REPL golden cases, 50 host CLI tests and 11 host-package tests passed. The C99 and compact C89 process suites passed 56 and 16 cases respectively. The separate C turtle, stars and wrap suites passed 6, 9 and 5 cases.

## Edit, download and run offline

[PR #55](https://github.com/CrispStrobe/CrispLogo/pull/55) qualifies the generated program. [PR #56](https://github.com/CrispStrobe/CrispLogo/pull/56) adds the browser compiler, editor and download. The [combined, tested source](https://github.com/CrispStrobe/CrispLogo/commit/09a10fab6d6dd0bdbba24fccfbc589e9283c25ff) has the exact Git tree `66ca62091fc8d0fd4dde39d6d3dd3fd8b04b2cad`. It brings together the native file driver, Emscripten worker and canonical JavaScript emitter. The module exports `runLogo` and its compatibility alias `run`.

In Chromium, the browser compiler built the initial program, a literal edit and a procedure-body edit. Each download matched the native compiler's bytes. The three programs printed `42`, `48` and `26` respectively. Each ran twice in the disconnected application host, with zero network requests during the offline executions. A bad edit reported `lesson.lgo:2:3` and left the last successful download available. The six WebAssembly compiler tests passed, including the C89 and C99 paths and cancellation/restart. The Emscripten 4.0.23 compiler module had SHA-256 `83b446a08968948d9e1f8b15971356ff2025616ae4a465a68631b6aa3f27f21c`. The [download record](receipts/2026-12-05-static-javascript/download.json) contains the three application hashes. The static-application checks above ran on all three engines; the complete editor/download journey here ran on Chromium.
