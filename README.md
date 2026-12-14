# CrispLogo

CrispLogo is a portable Logo interpreter and compiler derived from [Blair Leduc’s Pico Logo](https://github.com/BlairLeduc/pico-logo) for the PicoCalc. You can draw with a turtle in a browser, run Logo files from a shell, or compile a program into a standalone application. The PicoCalc edition puts the editor, turtle graphics, sound and filesystem on the handheld itself.

This fork lives at **`CrispStrobe/CrispLogo`**. Its interpreter is `logo` and its compiler is `logoc`. The language follows the Pico Logo dialect, modeled on Apple Logo II. The [Pico Logo Reference](reference/Pico_Logo_Reference.md) documents the interpreter’s commands. Each compiler target supports a defined subset.


## Draw in a browser

[Download the browser interpreter](https://raw.githubusercontent.com/CrispStrobe/pico-logo/f5fa0f97c2a985d1ff8194f12e88bf17c5a650b4/docs/qualification/receipts/2026-12-04-distribution/pico-logo-browser.tar.gz). Extract it and start a local server from the directory containing the download.

```sh
mkdir crisplogo-browser
tar -xzf pico-logo-browser.tar.gz -C crisplogo-browser
python3 -m http.server 8000 --bind 127.0.0.1 --directory crisplogo-browser
```

Open [the local editor](http://127.0.0.1:8000/) and select **Run**. The starter program draws a square with four 80-unit sides. To turn that square into a spiral, enter the following program in the editor or at the PicoCalc prompt.

```logo
clearscreen
repeat 220 [forward repcount right 88]
```

![A square spiral drawn by the PicoCalc turtle](assets/sqiral.png)

`repcount` gives the current iteration, so the turtle moves one unit farther each time. The 88-degree turn rotates each new side slightly away from a right angle. In the browser, the interpreter runs in a WebAssembly worker. **Stop** can interrupt a busy loop, and the next run starts with a fresh workspace. [Browser guide](docs/BROWSER-HARNESS.md) · [Verified downloads and checksums](https://github.com/CrispStrobe/pico-logo/blob/f5fa0f97c2a985d1ff8194f12e88bf17c5a650b4/docs/qualification/receipts/2026-12-04-distribution/README.md)

The optional CrispLib reporter `clisqrt` computes integer square roots. For example, `print clisqrt 32767` prints `181`. [Enable it for interpreted and compiled Logo](docs/CRISPLIB-ISQRT.md)

## Run Logo from a shell

To play **Parcel** on Linux x86-64, [download the interpreted game](docs/qualification/receipts/2026-12-05-interpreted-parcel/README.md), extract it and run `./play`. The ZIP includes its interpreter. Edit `parcel.lgo` in the extracted directory to change the next game.

On Linux x86-64, you can [download and run a compiled Logo example](docs/qualification/receipts/2026-12-05-compact-linux/README.md) with no compiler or Logo installation.

The Linux host build uses Clang, CMake, Ninja and Python 3. Run these commands from the repository root.

```sh
cmake --preset=host -DCMAKE_C_COMPILER=clang
cmake --build --preset=host --target logo logoc
./build-host/logo --eval 'print sum 20 22'
./build-host/logo examples/portable/hello.lgo
```

The expression prints `42`. The example file prints `Hello from Pico Logo`. Run `./build-host/logo` on its own for the interactive prompt. The native CLI is text-only. File and batch runs send uncaught errors to stderr and return a nonzero exit status. Applications embedding the C11 interpreter can use `logo_session` for input, output, cancellation and optional turtle callbacks. [CLI guide](docs/HOST-CLI.md) · [Embedding guide](docs/HOST-SESSIONS.md)

The optional CrispLib calendar reporters give Gregorian month lengths and validate complete dates. For example, `print crispdatevalid 2000 2 29` prints `1`. [Build and language guide](docs/CRISPLIB-CALENDAR.md)

## Draw in a Linux window

Build the optional SDL2 interpreter and run the editable square from the repository root:

```sh
cmake --preset=host -DLOGO_BUILD_SDL_HOST=ON
cmake --build --preset=host --target logo-sdl
build-host/devices/sdl/logo-sdl web/examples/square.lgo
```

Type program input in the graphics window and read printed output in the terminal. Edit the file and press **F5** to start a fresh drawing. **Escape** closes the window, including during an input prompt. [Linux dependencies, installation and controls](docs/LINUX-SDL.md)

## Compile a Logo program

For a browser or Node, [download the WebAssembly compiler and run an example](docs/qualification/receipts/2026-12-14-browser-compiler/README.md). It emits standalone JavaScript, C99 and compact C89. The browser package includes the new Stars and WRAP support.

On Linux x86-64, [download the 14 December standalone `logoc` compiler](docs/qualification/receipts/2026-12-14-logoc-linux/README.md) and use the extracted `./logoc` in place of `./build-host/logoc` below. The package includes C99, compact C89, JavaScript and native MCS-51 emission. To run the generated C as a native application, compile it with Clang or GCC.

```sh
./build-host/logoc examples/portable/hello.lgo -o hello.c
clang -std=c99 -O2 hello.c -lm -o hello
./hello
```

For the C targets, `logoc` translates each Logo procedure into a C function. The executable runs without a Logo interpreter. Choose a target according to the operations your program uses.

| Target | Language and execution |
| --- | --- |
| **C99** (default) | Procedures, dynamically scoped variables, words, lists and single-turtle drawing through host callbacks. The reviewed hello, square, [seeded stars drawing](docs/qualification/2026-12-05-compiled-stars.md), the interactive parcel game and the [startup arc and sorting helpers](docs/qualification/2026-12-05-compiled-startup.md) compile directly from their archived source. The compiler and its C99 applications run natively on [Linux, macOS and Windows on x86-64 and ARM64](docs/qualification/2026-12-14-js-wrap.md#desktop-compiler-qualification). Generated applications also run as standalone WebAssembly under Node/WASI and in Chromium, Firefox and WebKit workers. [Compiler guide and SVG example](docs/LOGO-COMPILER.md) · [Parcel transcripts](docs/qualification/2026-12-04-compiled-parcel-game.md) |
| **JavaScript** (`--target js`) | A standalone ES module for Node and browsers. The current native and browser packages can compile Hello, Square, [Stars](docs/LOGO-COMPILER.md#run-stars-with-a-viewport) and [Parcel](docs/LOGO-COMPILER.md#run-parcel-with-byte-input). The profile covers dynamic scope, binary32 arithmetic, word and list operations, byte input and single-turtle drawing with `WINDOW` and `WRAP`. [Compile Hello and run it in Node](docs/LOGO-COMPILER.md#export-a-standalone-javascript-module) · [Browser results](docs/qualification/2026-12-14-js-wrap.md) |
| **Compact C89** (`--target c89`) | A console subset with procedures, words and checked integers from −32767 through 32767. Through the Amsterdam Compiler Kit (ACK), the test programs ran on the full EM44 and EM22 interpreters, on Linux/i386 under QEMU, and as CP/M-80 executables in an 8080 emulator. Two programs also ran as [16-bit DOS COM files](docs/qualification/2026-12-05-compact-dos.md) under the 8086, 80186 and 286 settings of DOSBox-X. The CP/M console example occupies 13,738 bytes on disk and uses 270 bytes of stack. A per-program stack reservation of 2,048 bytes also covers the tested 16-call recursion and its depth-error path. [Build the compact example](docs/COMPACT-C89.md) · [CP/M measurements](docs/qualification/2026-12-04-cpm-stack.md) · [Run in Brickwright's Code tab on EM44/EM22](https://github.com/CrispStrobe/brickwright/pull/2436) |

To play the compiled Parcel game in a browser, open the local terminal and enter
each shelf choice when its parcel weight appears. The same terminal can run
other compiled console Wasm applications from disk. [Build Parcel and start the terminal](docs/LOGO-COMPILER.md#play-parcel-with-live-keyboard-input)

### ACK and CrispLLVM

Compile with `logoc --target c89` for ACK's compact integer profile, or use
the default C99 output with CrispLLVM's `wasm32-wasi-console` target.
The [compatibility guide](docs/TOOLCHAIN-COMPATIBILITY.md) gives reproducible
commands, the pinned toolchains and the limits of each route. Automatic
checks rebuild this checkout's compiler and cover ACK EM22/EM44/i386 plus
CrispLLVM input, turtle callbacks, runtime errors and cancellation.

Build native `logoc` from current source for `--target mcs51` integer firmware
compiled with SDCC. Its [restricted profile and calling convention](docs/COMPACT-C89.md#mcs-51-firmware)
are separate from the compact ACK runtime.

## CrispLib library functions

JavaScript exports also support `LIST`, `SENTENCE` and `ITEM`. For example,
`print item 2 sentence [red] [blue green]` prints `blue`. The [computed-list fixture](tests/fixtures/compiler/computed-lists.lgo) runs in the interpreter, as a compiled C99 program and as a JavaScript module.

For a shared arithmetic example, enable the [CrispLib greatest common divisor reporter](docs/CRISPLIB-GCD.md). The same Logo source runs in the interpreter and compiles to C99 or compact C89.

The optional CrispLib provider adds `clceildiv numerator denominator` to the interpreter and the C99, C89 and JavaScript compiler profiles. Use it to calculate buffer, page or packet counts. [Example and build commands](docs/CRISPLIB-CEILDIV.md)

### Bounded Base64 encoding

Configure the host with `CRISPLIB_BASE64_ENCODE_ROOT` or select `--with-crisplib-base64-encode` for the browser build. The interpreter and C99/C89 compilers expose `clb64eput index byte` and `clb64eread capacity field`. Link generated programs with `c/core/base64_encode.c` and include the CrispLib root and its `include` directory.

Stage 0–93 binary bytes in order. Index zero starts a new request. Use `clb64eput (0 - 1) 0` for empty input. Capacities run from 0 to 124. Field −1 returns the encoded length, and a zero-based field returns an ASCII code. A short capacity returns −2 and permits a retry. For example, `clb64eput 0 255` yields the four output bytes 47, 119, 61, 61 (`/w==`). An enabled decoder has its own buffer, so the program can pass those bytes to it directly.

### Bounded Base64 decoding

Set `CRISPLIB_BASE64_ROOT` to a matching CrispLib checkout when configuring the host CMake build. This enables `clb64put index byte` and `clb64read capacity field` in the interpreter and the C99/C89 compilers. Link generated programs with CrispLib's `c/core/base64.c`, with the SDK root and its `include` directory on the include path. The browser build accepts `--with-crisplib-base64` when the reviewed sources are installed under `core/crisplib`.

Stage up to 124 ASCII codes at consecutive indices from zero. Read field −1 for the output length or a zero-based index for a decoded byte. A capacity of 0 through 93 is valid. Index zero starts a new input, and `clb64put (0 - 1) 0` starts an empty one. Each program begins with an empty buffer. For example, staging the four codes 81, 81, 61, 61 (`QQ==`) makes `clb64read 1 0` report 65. The [CrispLib guide](https://github.com/CrispStrobe/CrispLib/blob/work/base64-consumers/docs/base64-basic-logo.md) describes return codes and includes runnable programs for both languages.

To count set bits in two bytes with `clpopcount16 high low`, see [the CrispLib reporter and build example](docs/CRISPLIB-POPCOUNT16.md).

### CRC-8/SMBUS

`crispcrc8 state octet` updates an eight-bit checksum with one byte.
Initialize the state to zero and pass the result into the next call. For
example, `print crispcrc8 0 65` prints 192 for the ASCII letter A. The
host interpreter, both C compiler profiles and the optional browser
runtime support this reporter. See the [build instructions and complete
check string](docs/LOGO-COMPILER.md#crc-8smbus).

The optional [CrispLib hexadecimal encoder](docs/CRISPLIB-HEX-ENCODE.md) exposes
`clhexeput` and `clhexeread` in the interpreter, browser worker and compiled Logo.

### Circuit peripherals

Brickwright's **Run in Circuit** action uses compact C89 compilation with
`LOGO_ENABLE_CIRCUIT=ON`. Write `(clcircuit service a b c d)` to call the
linked CrispLib Circuit provider. The reporter takes five integers and returns
the provider result. Use zero for unused arguments. The ordinary Logo
interpreter and other code generation profiles continue to use their existing
primitive sets. See the [CrispLib circuit ABI](https://github.com/CrispStrobe/CrispLib/blob/main/include/crisp/circuit.h).

## Use a PicoCalc

The firmware interpreter runs on a PicoCalc fitted with a Raspberry Pi Pico 2, Raspberry Pi Pico 2 W or Pimoroni Pico Plus 2 W. From the board prompt you can edit procedures, draw with up to eight turtles, play sound and save your work. The wireless boards also support network commands.

To install the fork on a device, follow the [firmware build instructions](CONTRIBUTING.md) and the [installation chapter](reference/Pico_Logo_Reference.md#installation). Choose the UF2 for the board inside your PicoCalc. The separate `logo.img` supplies the curated filesystem. Restoring it replaces the current internal filesystem, so save any programs you want to keep first.

## Examples, development and licensing

- [Download the example sources](docs/qualification/receipts/2026-12-04-mit-source/pico-logo-example-sources.zip) for eleven reviewed Logo programs and their MIT notice. Run `./dist.sh` to reproduce the ZIP. The [example inventory](docs/EXAMPLE-PROVENANCE.md) describes the collection and the optional Turtle Trails game.
- [Build and contribute](CONTRIBUTING.md) or read the [project plan](PLAN.md) and [compiler target roadmap](docs/COMPILER-TARGETS.md). Brickwright integration, Logo source stepping and generated Pico firmware have their own milestones. The existing PicoCalc firmware runs the interpreter.
- Blair Leduc created Pico Logo. CrispStrobe maintains this portable fork. The [MIT license](LICENSE) carries the upstream copyright and permission notice. Native, browser and board builds have additional component notices, including those for the wireless firmware. See the [runtime and board dependency inventory](docs/EXAMPLE-PROVENANCE.md#runtime-and-board-dependencies).

Raspberry Pi is a trademark of Raspberry Pi Ltd.
