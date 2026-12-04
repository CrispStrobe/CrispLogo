# Contributing to Pico Logo

Pico Logo is a Logo interpreter written in C11 for the RP2350, targeting the
PicoCalc. This document covers setting up a development environment, building,
and running the tests.

## Where things are

- `core/` — the interpreter: lexer, evaluator, memory, and the primitives
- `devices/` — device-specific code (`host/` for the desktop build,
  `picocalc/` for the real thing)
- `logo/` — source for the device programs. The [image builder](scripts/package_device_image.py) selects the files that ship.
- `reference/` — the language reference, error messages and documentation
- `tests/` — unit tests (Unity), end-to-end scripts, and Logo test programs
- `tools/` — host-side utilities, such as `mklfsimg`, the LittleFS image builder
- `docs/` — design documents, the [roadmap](docs/roadmap.md) and the
  [bug tracker](docs/bugs.md)

## Dependencies

The native presets use CMake, Ninja, Python 3 and a C compiler. On macOS you can install the build tools with `brew install cmake ninja python`. Firmware builds also use the Pico SDK and ARM toolchain described below.

## Visual Studio Code

Visual Studio Code is recommended to build Pico Logo. You will need the
following extensions:

- [Raspberry Pi Pico](https://marketplace.visualstudio.com/items?itemName=raspberry-pi.raspberry-pi-pico)
- [C/C++](https://marketplace.visualstudio.com/items?itemName=ms-vscode.cpptools)
- [C/C++ Extension Pack](https://marketplace.visualstudio.com/items?itemName=ms-vscode.cpptools-extension-pack)

The [CMake Tools](https://marketplace.visualstudio.com/items?itemName=ms-vscode.cmake-tools)
extension should be installed; it is worth learning how it integrates with the
test explorer.

## Building

This project uses CMake presets for all common configurations. Each preset
builds into its own `build-<preset>` directory.

### Unit tests

Tests run natively on the host, against the mock device in
`tests/mock_device.*`. This is how new functionality should be developed — not
by poking at the interactive host REPL.

```sh
cmake --preset=tests
cmake --build --preset=tests
ctest --preset=tests
```

Use the `tests-coverage` preset instead of `tests` for a coverage build.

### Host (desktop) REPL

Useful for a quick look at the language, but it has no graphics, sound or
keyboard — those live only on the PicoCalc.

```sh
cmake --preset=host
cmake --build --preset=host
./build-host/logo
```

The `host-debug` preset builds the same thing with debug symbols into
`build-host-debug/`.

This fork also provides explicit `logo FILE`, `logo --eval SOURCE` and
`logo --batch` modes for automated execution, plus a minimal Linux host
package. See [the host CLI guide](docs/HOST-CLI.md). After building the host,
run its actual-process checks as well as the native CTest suite:

```sh
python3 tests/test_host_cli.py build-host/logo
python3 tests/test_package_host.py --binary build-host/logo -v
```

### Pico firmware (RP2350)

Choose the preset for the board in your PicoCalc:

- `pico2` — Raspberry Pi Pico 2 (offline)
- `pico2w` — Raspberry Pi Pico 2 W (WiFi, `http://` only)
- `pico+2w` — Pimoroni Pico Plus 2 W (WiFi + PSRAM, optional HTTPS)

```sh
cmake --preset=pico2w
cmake --build --preset=pico2w
```

This produces `build-pico2w/pico-logo.uf2`, which you can flash with
`picotool` or by copying it onto the Pico's USB mass-storage device.

Both wireless presets support plain HTTP. The default firmware carries no
CA certificates. An HTTPS request on a wireless board without configured
trust roots reports `I can't run https on this device` before connecting.

To enable HTTPS on the Pimoroni Pico Plus 2 W, supply a PEM file containing
the public CA certificates you intend to trust and can distribute with
your firmware. The TLS handshake uses the board's PSRAM.

```sh
cmake --preset=pico+2w -DLOGO_TLS_CA_BUNDLE=/absolute/path/to/roots.pem
cmake --build --preset=pico+2w
```

Keep private keys and annotations out of that file. The generator validates
each certificate and embeds only the selected public roots. Rebuild after
changing the PEM. To return an existing build directory to the default,
configure it with `-DLOGO_TLS_CA_BUNDLE=` and rebuild. With HTTPS enabled
the client requires a trusted chain and verifies the hostname. This board
configuration does not check certificate validity dates against wall time.

## Scripts

### flash.sh

Flashes the Pico firmware over SWD, using `openocd` under the hood.

```sh
./flash.sh
```

### dist.sh

Run `./dist.sh` to create `dist/pico-logo-example-sources.zip`. It contains the reviewed Logo programs and their MIT license. Only Python 3 is required. Changes to a program's bytes must pass the [device source inventory](scripts/package_device_image.py) before packaging.

Run `./dist.sh --device` to also create the three board-specific UF2 files and `dist/logo.img` for local installation. This command clears any cached CA bundle for each preset. Use the individual preset commands above to build with your own trust roots. Firmware has additional runtime and wireless terms. The [image-only command](docs/EXAMPLE-PROVENANCE.md#building-the-curated-device-filesystem) works without the Pico SDK. Each invocation replaces the previous contents of `dist/`.

## House rules

These are the conventions the codebase is held to; `CLAUDE.md` carries the
same list for agent sessions.

- **Standard C11+ only**, for Pico SDK compatibility and cross-compilation.
  Avoid new dependencies.
- **Single-precision floats** (32-bit) for all maths; the RP2350 does those in
  hardware.
- **SRAM (~520 KB) is nearly full.** Large static or global buffers can crash
  `repl_init` with an out-of-memory panic. New fixed capacities belong in
  `core/limits.h`, not in scattered `#define`s.
- **Simplicity first.** The minimum code that solves the problem: no
  speculative features, no abstractions for single-use code, no error handling
  for impossible scenarios.
- **Surgical changes.** Touch only what the change requires and match the
  surrounding style.
- **Found a bug?** Write the test that reproduces it first, then fix it, and
  record it in [`docs/bugs.md`](docs/bugs.md) — the Fixed table if you are
  fixing it now, the open list if you are not. Never change a test just to make
  it pass.
- **Run all tests** after any feature or fix.
- Features go in [`docs/roadmap.md`](docs/roadmap.md); defects go in
  [`docs/bugs.md`](docs/bugs.md). Anything substantial gets a design document
  in `docs/` first.
- The interpreter aims to be strictly compatible with the semantics in
  [`reference/Pico_Logo_Reference.md`](reference/Pico_Logo_Reference.md); a
  change to behaviour is a change to that manual too.

## Continuous integration

For changes to code and build inputs, CI runs the host tests and package checks
on pull requests and pushes to `main`. The reference manual is compiled into
HELP, and third-party notices are included in packages. Changes under
`reference/` or `third_party/` therefore count as build inputs. The host job
also checks changes to the pinned example-source ZIP used for byte comparison.
Ordinary Markdown and other files under `docs/` skip these builds. A separate
workflow checks reference anchors when the manual, checker or its workflow changes.

Firmware and browser qualification run automatically on matching pushes to
`main`. On a pull request with matching files, use `ci:firmware` for all three
boards, `ci:browser` for the standalone browser, or `ci:full` for both. Adding a
label starts its selected jobs without interrupting an existing code run. To
qualify a documentation-only branch or repeat qualification on a chosen ref,
use **Run workflow** in **CI** (host and firmware) or **Standalone browser
qualification**. Push in batches and fold small related PRs into one so the
shared runner pool stays available.
