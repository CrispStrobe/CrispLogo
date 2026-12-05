# Standalone browser harness (CL03)

## Qualified standalone contract

CL03 builds the existing C interpreter and serial session API with the pinned
Emscripten 4.0.23 toolchain. The standalone harness is the supplier acceptance
surface before CL04 imports a reviewed package into Brickwright. The initial
Linux Chromium scope passed all 13 real-browser scenarios and is merged in
[PR #5](https://github.com/CrispStrobe/pico-logo/pull/5). The
[hosted receipt](qualification/2026-12-04-browser.md) binds that result to the
extracted package and source. Brickwright consumer integration remains separate.

The parent owns a dedicated worker and terminates it on Stop, disposal, startup
failure or a parent deadline. A synchronous C evaluation does not need to
process a Stop message. The next run creates a replacement worker immediately.
Ordinary completed runs may reuse their worker, with fresh language state and
the native session's increasing run IDs.

Every execution message carries the worker generation, request ID, native run
ID and sequence. A begin message binds the next native run ID. The parent
checks the actual worker owner as well as the identifiers; retired workers,
retired requests and wrong native run IDs cannot affect a later run. A stopped
run may have no native ID if it was retired before native initialization.

Source and input have separate byte limits. The C session bounds console
bytes, cooperative polls and elapsed time. The turtle adapter independently
bounds emitted events. The worker batches events and caps both message count
and serialized message bytes, reserving room for begin/result controls. The
parent admits one active request and checks the same message/event budgets.
These are delivery bounds, not a claim that arbitrary browser memory use is
fully bounded. The WASM build has its own finite linear-memory ceiling.

The initial turtle profile uses one turtle, a centered origin, x to the right,
y upward, and heading zero to the north. It supports explicit basic movement,
heading and pen operations in window mode. Unsupported device operations must
report their lack of support. No filesystem, network, live input suspension,
audio, multiple turtles or firmware capability is implied.

## Required acceptance

- Real browser worker/WASM execution, arithmetic and recursive Logo programs.
- Parse/runtime failures and successful recovery on the next run.
- An original square drawing with independently checked edges and rendered
  pixels; pen-up gaps and reset behavior.
- Infinite empty-loop Stop, Stop while loading, immediate restart, disposal
  and navigation retirement.
- Retired-worker and wrong-run message refusal, including captured callbacks
  which fire after listeners are removed.
- Independent console, turtle-event, message-count and message-byte limits.
- Local/offline package loading, missing-package diagnostics, deterministic
  package inventory and rejection of altered or unapproved files.
- Existing full native, CLI, package and golden tests.

The package excludes inherited games, historical assets and generated help
content. Runtime notices and build-tool provenance are reviewed independently.
The archive hash must be authenticated from a separately trusted receipt;
self-contained manifests only detect changes relative to their own contents.

## Build, run and package

The [2026-12-04 qualification record](qualification/2026-12-04-browser.md)
records the exact source pin, hashes and executed browser results. The historical
176,423-byte archive used source `7b9519e`; the earlier 176,419-byte candidate
used `4b0c613`. Fresh redistribution builds use the current notice inventory
and PCG implementation. See the [runtime provenance record](qualification/2026-12-04-runtime-notices.md).

Install and activate Emscripten **4.0.23**, compiler revision
`7a5d93b50f6a3a35e85a0d2fc9e667b8498e6aed`. The build script refuses a different
version/revision and records the actual compiler, linker and optimizer hashes.
The workflow pins the build-only emsdk checkout separately.

```sh
python3 scripts/build_wasm.py --work-dir /tmp/logo-wasm-build
node --test tests/test_browser_session.mjs tests/test_browser_channel.mjs
node --test tests/test_wasm_adapter.mjs tests/test_worker_execution.mjs
python3 tests/test_package_browser.py --runtime web/runtime -v
python3 scripts/package_browser.py build --output dist/pico-logo-browser.tar.gz
python3 scripts/package_browser.py verify dist/pico-logo-browser.tar.gz
```

For a runtime with bounded JSON tokenization, stage the provider as described in
the [compiler guide](LOGO-COMPILER.md#bounded-json-tokenization) and pass
`--with-crisplib-json` to `build_wasm.py`. You can also select the existing
CrispLib modules in the same build. Use the ordinary packager on that output.

```sh
python3 scripts/build_wasm.py --with-crisplib-json --output /tmp/logo-json-runtime
python3 scripts/package_browser.py build --runtime /tmp/logo-json-runtime --output dist/logo-json.tar.gz
python3 scripts/package_browser.py verify dist/logo-json.tar.gz
python3 tests/test_package_browser.py --runtime /tmp/logo-json-runtime -v
```

The package stores the two exact MIT notices from the runtime under
`licenses/CRISPLIB-LICENSE.txt` and `licenses/JSMN-LICENSE.txt`. Its verifier
checks the feature flags against the recorded provider sources and matches both
notice files against their reviewed digests.

The builder requires new output/work directories, preserving an earlier build.
The default output is `web/runtime/`. Use `--output` for an independent build.
The manifest lists the selected translation units; compiler dependency output
adds every included repository header. No filesystem image, generated full help
manual, inherited example, artwork, font, Pico SDK or littlefs is bundled.

Extract the verified archive into a new directory, then serve that directory:

```sh
python3 -m http.server 8000 --bind 127.0.0.1
```

Open `http://127.0.0.1:8000/`. ES modules and WebAssembly need a local HTTP server
or HTTPS; `file://` is unsupported. All package files are local, with no CDN
or external font requests. This is an offline local-server contract, not an
installed PWA or a promise of service-worker caching. The worker reports a
missing, mismatched or unsupported local runtime package explicitly.

Real-browser acceptance uses the extracted package, a pinned Playwright test
installation, and a real Chromium binary:

```sh
node tests/test_browser.mjs --root /path/to/extracted-package \
  --report /tmp/browser.json --screenshot /tmp/browser.png
```

`PLAYWRIGHT_MODULE` may identify an external Playwright `index.mjs`, and
`--browser` may identify a provisioned Chromium executable. These are build/test
tools and are not shipped. The workflow runs the 13 browser scenarios against
an extraction relocated through spaces and Unicode. A report with an
infrastructure error or fewer than 13 executed scenarios is not a pass.

## JavaScript integration

```js
import {LogoBrowserSession} from './session.mjs';

const session = new LogoBrowserSession({
  onEvent(event) {
    // kind is stdout, stderr or turtle. Event carries generation,
    // requestId and nativeRunId; consume it synchronously.
    if (event.kind === 'stdout') console.log(event.text);
  },
});
const result = await session.run('print sum 20 22');
// result.status: ok, error, cancelled or limit.
session.stop();    // Synchronous owner retirement; false if no run is active.
session.dispose(); // Idempotent. Reject future run requests.
```

One session admits one active request. Busy/disposed/invalid-input calls reject
the returned promise; an admitted run settles with an explicit result, including
startup failures. Stop during initialization has a null native run ID because C
has not begun. Normal completions can reuse the worker and receive increasing
native IDs. Fatal native/worker failures retire the worker. Errors thrown by an
old output callback cannot stop a replacement run.

`onState` reports loading/running/idle/disposed. Running means a request was sent;
only the native begin message establishes that C evaluation started. The harness
uses separate view and UI-run ownership so a cancelled promise cannot overwrite
the status of an immediate restart. Hash-route changes and page disposal retire
the session. Async prompt input is unsupported: each run captures its supplied
input text and sees EOF at its end. A line longer than 1023 bytes hits `input-line`.

## Default limits

| Resource | Default | Enforcement |
| --- | ---: | --- |
| Source | 65,536 UTF-8 bytes | Parent and worker, before allocation |
| Supplied program input | 16,384 UTF-8 bytes | Parent and worker |
| Console text | 65,536 bytes | C delivery; parent recomputes decoded UTF-8 bytes |
| Turtle events | 4,096 | C adapter and parent, independently of console output |
| Messages per run | 256 | Worker producer and parent receiver |
| Serialized message bytes per run | 524,288 | Worker producer and parent receiver |
| Events per batch | 32 | Worker and parent |
| Serialized bytes per event batch | 8,192 | Worker and parent |
| Cooperative polls | 1,000,000 | Native session; not an instruction count |
| Native elapsed limit | 10 seconds | Native monotonic clock and cooperative checks |
| Parent deadline / startup deadline | 15 seconds each | Parent-owned termination |
| WASM linear memory / C stack | 32 MiB / 1 MiB | Fixed at link time; no memory growth |

The worker reserves one terminal message and 2,048 serialized bytes so a
message-budget failure can still report its result. Initial turtle clear/pose
count as events. It does not depend on ACKs that synchronous C cannot receive.
Zero may disable cooperative poll/time and parent execution deadlines; queue,
source, input and turtle bounds remain independent. Stop still terminates the
worker. WASM memory bounds do not bound every JavaScript or browser allocation.

## Initial drawing profile

Basic forward/backward motion, home/position and heading reporters/setters,
left/right turns, pen up/down, pen size/color, background, visibility, clear,
clean and window mode use the existing core primitives with a browser device.
Coordinates use 32-bit floats and are limited to absolute values of one billion.
The canvas clips drawing outside its viewport. Pen-up motion emits a pose without
a line. Changing the background preserves existing strokes.

The initial profile resolves stroke colors to RGB. Pen colors are integer palette
slots 0–254; slot 255 is reserved for the background. Palette inspection is
available, while palette mutation is refused because it would require recoloring
already drawn indexed pixels. Wrap/fence modes, reverse/erase pens, multiple
turtles, dots/fill/arcs/text/shapes, motion and pixel sensing are refused rather
than silently succeeding through missing callbacks. Dynamic `run` calls use the
same capability boundary. Native/firmware turtle behavior is unchanged.

## Admission and evidence boundary

The current package has 23 files. They comprise eight harness/example files,
the three generated runtime files, ten notices, the README and the manifest. The actual link map contains only libc, compiler-rt, emmalloc and
stub runtime archive members. Build tools and test browsers stay external.
Manifest verification rejects changed, unapproved, duplicate or unsafe entries,
wrong notices and mismatched compiler/profile/build inputs. The build receipt
records dirty state explicitly. Qualification requires a clean remote source pin.

Local Node module, actual worker-thread, package and native results are separate
from browser execution. The Node worker bridge adapts the message API and local
file fetching for tests; it does not exercise browser loading, CSP, rendering or
navigation. Consult the [qualification receipt](qualification/2026-12-04-browser.md)
for exact commits, hashes, completed checks and remaining gates.

The initial CL03 run used Linux Chromium 151.0.7922.34. The harness ran under
its packaged CSP, including `script-src 'self' 'wasm-unsafe-eval'`,
`worker-src 'self'` and `connect-src 'self'`. The test server served local
HTTP with external requests refused; the report records none. Service workers
were blocked. The later [CL08 package](qualification/2026-12-04-ple.md)
passed all 13 standalone scenarios in both that Chromium version and Linux
Firefox 153.0. The receipts cover local HTTP serving under the packaged CSP.
Safari, mobile WebViews and installed PWA/Tauri packaging remain open.

## Intake and interruption — 2026-12-03

Supplier main was `7d003e4c94a6b28f3afb0c526c623d51e3ba6b91`, with CL02 in
merged PR #4 and prerequisite #3 preserved. All six pre-existing remote branches
were reviewed; there was no competing WASM/browser PR. Brickwright documentation
PR #2198 was still subject to its automatic Controls and Build scope gate.
CL03 was isolated in [draft PR #5](https://github.com/CrispStrobe/pico-logo/pull/5).
CL04 imported no runtime at that checkpoint.

The execution host ran out of workspace storage and disconnected. Prepared
sources were recovered through remote GitHub checkpoints; after recovery, real
compilation and Node/native/package tests ran. Remote checkpoint preservation
is not itself test evidence. A subsequent real-browser attempt was blocked by
the host refusing Chromium's required socket before any page opened; the cloud
browser could not reach the local server. No browser pass follows from those
attempts. The later hosted execution closed that initial standalone gate;
its report and the historical package digest are preserved in the
[2026-12-04 receipt](qualification/2026-12-04-browser.md). PR #5 and Brickwright
documentation PR #2198 are now merged. CL04 needs a refreshed consumer pin. Code
integration must reconcile the live shared UI lanes and pass consumer checks.
