# Long N exponents and one-based ITEM indices

[PR #51](https://github.com/CrispStrobe/CrispLogo/pull/51) fixes B120 and
B121. The regression checkpoint is `b08e19ab9dcc23d53f31419718261ef278aae8b9`.
The implementation and permanent browser fixtures are at
[`02fe8c3`](https://github.com/CrispStrobe/CrispLogo/commit/02fe8c343e517a5ca5e2ae1156b8dabe6104a286).
The comparison baseline is `c2a26a619e0348b16e473a16e4b63b6337cf3621`.

## What a program observes

| Logo instruction | Expected observation |
| --- | --- |
| `print 2N2` | `0.02` |
| `print 1n2147483648` | `0`. The baseline native and browser interpreters printed `1`. |
| `print sum "1n2147483648 2` | `2` |
| `print item 1 [1n2147483648]` | `1n2147483648`. Reading an element retains the spelling of the word. Arithmetic subsequently converts it. |
| `print item 2.9 "abcd` | `b` |
| `print ItEm "2147483648 [a b]` | On the tested 32-bit-int ABIs, execution stops with `ItEm doesn't like 2147483648 as input`. A previous output line survives. |

The core and the full C99 target share a mantissa conversion and successive
binary32 divisions for N notation. Under round-to-nearest, dividing the
largest finite binary32 value by ten 83 times leaves two units of the
smallest subnormal. The 84th division produces zero. Saturating the
exponent at 84 bounds the work and preserves signed underflow.
The former word path stopped after 45 divisions even when the mantissa
was large enough to produce a nonzero result. Tests also exercise leading
zeroes in the exponent, ordinary fractions and malformed words.

The `ITEM` check uses the exclusive upper bound `INT_MAX + 1`, formed
in unsigned arithmetic. A binary32 conversion of `INT_MAX` alone can
round up to that value. The positive interval check excludes NaN and
infinity before the cast and retains truncation for a valid fraction.
Clang's float-cast-overflow sanitizer stopped on the baseline conversion
of 2147483648. After the repair the reporter supplies the normal Logo
input diagnostic, including original case and quoted argument spelling.

The full compiler admits finite N literals within its 63-byte numeric
literal limit. Compact C89 keeps its documented exact-integer profile.
It permits N spellings as printable words and diagnoses their arithmetic
use. Its bare-literal checks run before output replacement.

## Execution on Linux x86-64

| Runner or check | Result |
| --- | --- |
| Native Clang 22, CMake tests preset | 85/85 CTest targets |
| Native compiler process tests against the file interpreter | 56/56 full C99 and 17/17 compact C89 |
| Clang signed-integer-overflow and float-cast-overflow traps | Value conversion, evaluator and word/list suites passed |
| Host and graphics regressions | 50 CLI cases, 11 host package cases, four REPL golden files, four PLE tests and 20 turtle, stars and viewport cases passed |
| Generated standalone Wasm | All 19 application fixtures passed under Node/WASI and in Chromium 151.0.7922.34, Firefox 153.0 and WebKit 26.5 |
| Browser interpreter | The relocated Chromium harness passed 13/13 scenarios. The Node API and worker suites passed 66/66 and the browser package suite passed 18/18. Eight focused input, error and recovery checks also passed in each of the three browser engines. |

Emscripten 4.0.23 built the 286,627-byte interpreter module with SHA-256
`3b3f4e3eb740a6ba5fb6ff8317c4a90b6962a7a1ecd0248e66e17811eb47859b`.
Two separate builds at the first implementation checkpoint agreed byte for
byte. Rebuilding `02fe8c3` reproduced the module and loader. Its verified
177,467-byte browser archive has SHA-256
`d058b984dc8ab8bbb8258cb4d7501842d602be8a01b338dabbbb086ef15dd821`.

The checked-in `boundary-n` and `boundary-item` cases run through the
real compiler and their own standalone application Wasm modules. The
first emits four lines (`0`, `1n2147483648`, `0`, `1`) and exits 0. The
second emits its earlier `before` line and exits 1. The generated diagnostic
identifies `program.lgo:2:7`. The file interpreter identifies line 2.

| Generated module | Bytes | SHA-256 at `02fe8c3` |
| --- | ---: | --- |
| `boundary-n.wasm` | 32,650 | `234333a8750c506cea583318623f29564a976f7eeada915243df5872d261a033` |
| `boundary-item.wasm` | 32,173 | `8b42309dcd5d31f09fda8249c801436c29264d6368ea135e4a878cd2fd806783` |

## Replay

From the repository root with Clang and Ninja available, run

```sh
cmake --preset=tests -DCMAKE_C_COMPILER=clang
cmake --build --preset=tests
ctest --preset=tests --output-on-failure
cmake --preset=host -DCMAKE_C_COMPILER=clang
cmake --build --preset=host
python3 tests/test_compiler.py --compiler build-host/logoc --oracle build-host/logo --cc clang
python3 tests/test_compact_compiler.py --compiler build-host/logoc --oracle build-host/logo --cc clang
```

With the pinned Emscripten toolchain active, the following command generates
the applications and checks their process status and byte streams in Node.
The browser workflow supplies the pinned Playwright version, runs those
same modules in three engines, verifies the interpreter archive and tests
the extracted harness. [Browser replay](../../.github/workflows/browser.yml).

```sh
python3 tests/test_compiled_wasm.py --compiler build-host/logoc --oracle build-host/logo --cc clang --keep-modules build-numeric-wasm
```

## Empty-word ITEM with GCC 14

GCC 14.2 rejected the generated C for `ItEm 1 "` at `555c2c4` under
the compiler suite's `-O2 -Werror=array-bounds`. The runtime now computes
the zero-based byte offset once, checks it against the length of the word
and uses that same offset for the access. The existing empty-word regression
builds and runs, preserving preceding output before the positioned Logo error.
[Compiler correction](https://github.com/CrispStrobe/CrispLogo/commit/9e8e10afb866703caf08f7531676d1cfcae59020).

At that commit all 56 C99 process cases passed with both GCC 14.2 and
Clang 22, along with 85 native CTest targets, 50 CLI cases and 17 compact
C89 cases. The 19 standalone Wasm fixtures and an additional empty-word
application ran in Node/WASI and in Chromium 151, Firefox 153 and WebKit 26.5
on Linux. The two published boundary modules retained their sizes and hashes
in the table above. The additional 15,775-byte application printed `before`,
reported the Logo error at line 2, column 7 and exited 1. Its SHA-256 was
`9076eb95068c7b13ef9afa3a95988c35d0c35888150e876553395215e83a578d`.
