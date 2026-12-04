# Native Logo compiler and compiled application Wasm

The CL11 compiler turns the supported language into independently executable C99.
[PR #20](https://github.com/CrispStrobe/pico-logo/pull/20) contains the
[guide and host interface](../LOGO-COMPILER.md). The compiler and runtime
measurements below use implementation
[`08d1927`](https://github.com/CrispStrobe/pico-logo/commit/08d192747534d58f05a38511481bf48fe93831fc).
The intake covered 39 remote branches and 19 earlier pull requests. The
compiler design arrived through #17. The integration base `42ba07d`
includes the LOAD line-length fix in #18 and grouped-expression fix in #19.

## Execution

| Check | Observed on Linux x86-64 |
| --- | --- |
| Compiled console | All 17 process tests passed. Each success fixture was compiled as C99 outside the repository and exercised after removing the authored source. Cases include caller mutation, forward procedure calls, binary32 rounding, numeric words, non-tail recursion, nested loops, empty values, evaluation order and authored failure sites. |
| Cancellation and errors | A host stopped an empty loop and recursive calls, then completed a fresh run. A rejected console write returned an error. A division by zero retained prior output and reported the authored operator. A procedure that used STOP while serving as a reporter produced an explicit missing-output error. |
| Compile failures | Source-positioned refusals preserved an existing target and left no new C file when none existed. Input/output aliases, including hard links and symbolic links to the input, were rejected. |
| Compiler and generated code under sanitizers | The 17 console and two turtle tests passed with GCC AddressSanitizer and UndefinedBehaviorSanitizer. LeakSanitizer could not inspect processes on this execution host and was disabled for that run. |
| Interpreter regression | All 84 CTest targets, 50 native CLI cases, 11 host package tests, four REPL golden cases and the native PLE suite passed. |
| Compiled turtle | Both drawing-host tests passed. The SVG host emitted seven segments for two calls to the same procedure, and the recorded final pose was within 0.0001 of (60, 0) at 720 degrees with the pen down. Missing or rejecting drawing hosts raised an authored error. |
| Independent turtle oracle | The published interpreter package from the [combined #19 qualification](https://github.com/CrispStrobe/pico-logo/blob/43c30a7017854bf7952443517b21ba4d98b9d3ac/docs/qualification/receipts/2026-12-04-combined-cl08-compiler/README.md) passed all 19 Node adapter cases, including the same seven segments and final pose. The interpreter archive SHA-256 was `c15318df2ad70236262b6507986e7c9f7caeb8a68de27fe6190c1003407012fd`. |

The [drawing from the compiled program](receipts/2026-12-04-compiler/squares.svg)
is 541 bytes, SHA-256
`1f0e9bdd9a43e959de28e7b6c8c013d7d4d579dafe7e5eefab5472be0545563c`.
Its geometry is checked against [independent coordinates](../../tests/fixtures/compiler/squares-trace.json).
Rasterizing the SVG with MuPDF 1.26.6 at 640 by 480 pixels produced ink on
all seven expected edges. The midpoint of the lifted edge (390, 219), large
square interior (340, 220), and repositioning path (371, 240) were transparent.

The [original semantics program](../../tests/fixtures/compiler/semantics.lgo)
printed eight lines with empty stderr and status zero:

```text
5
90
0
-1
120
9
3
done
```

File-scope and stored-procedure arithmetic, word coercion and user calls were
also compared in generated expression probes. Deliberately changing the final
word in the emitted C caused the fixture comparison to fail. Two discrepancies
in the interpreter, B119 and B120, have [individual reproductions](../bugs.md#open)
and explicit compiler refusals.

## Application Wasm

The [application test](../../tests/test_compiled_wasm.py) uses Emscripten
4.0.23 revision `7a5d93b50f6a3a35e85a0d2fc9e667b8498e6aed`. Node
24.22.3 instantiated the standalone WebAssembly binary through WASI Preview 1.
The run used no preopened directories. Each test checks the import allowlist
and moves the module to a new directory before execution. The compiler runs
on the build host. The Wasm module contains the compiled Logo application.

```sh
python3 tests/test_compiled_wasm.py --compiler build-host/logoc --oracle build-host/logo
```

| Application | Bytes | Observation |
| --- | ---: | --- |
| Semantics fixture | 39,107 | All eight lines and status zero |
| Arithmetic failure | 30,824 | Output `before`, then a division-by-zero error at line 2, column 9 and status 1 |
| Host cancellation and restart | 14,766 | Fourth poll interrupted the first run. The same module completed the second run. |
| Turtle SVG | 40,610 | Seven segments with the same coordinates as the native SVG. The local SVG bytes matched exactly. |

With the test input named `program.lgo`, the respective module SHA-256 hashes were
`05d793e954ae62530aa7250ebfe0ece592a5b4573ef35c08ccf16e579df34534`,
`ecc82fcce9b6b1b6050a6ff96d046d10de9e94e1132525d02f807e791518c0b9`,
`6c1b45868adcc52e6c69a5ae2688f7bc3ee2de59f57c6c73fa6eb345884878e7`
and `df79a29332311c4118b55941bb426671cd7b5757e291fec17543b8d2d24ccd3a`.

The compile flags were `-std=c99 -O2 -sSTANDALONE_WASM=1
-sSUPPORT_LONGJMP=wasm -sALLOW_MEMORY_GROWTH=0 -sINITIAL_MEMORY=2097152
-sSTACK_SIZE=262144`. The modules used a fixed 2 MiB linear memory and
256 KiB stack. Module identities depend on the source name embedded for
diagnostics and the build toolchain. Application execution in a real
browser, browser-hosted compilation, JS emission and ACK targets remain open.

## Native size and one measured workload

On Debian 13 x86-64, GCC 14.2.0 with `-std=c99 -O2` generated a
25,088-byte unstripped, dynamically linked ELF for the semantics fixture.
The input was named `program.lgo`. Its standalone C was 27,681 bytes.
GNU `size` reported 13,245 bytes of text, 648 bytes of initialized data
and 48 bytes of BSS. These figures exclude the dynamically linked system
libraries and fluctuating stack use.

The workload below performs 24,000 loop iterations, updates the nearest
binding at each iteration, and prints `20100` once. Both executables
produced that value. After one warm-up each, eleven alternating fresh
process runs took a median 15.882 ms with the native file interpreter and
1.244 ms with the compiled executable. The intervals included process
startup and captured stdout. They exclude generating or compiling C.
The compiled ELF was 20,824 bytes. This single workload on a shared Linux
host does not establish a speed or size result for another target.

```logo
to triangle :n
  local "total
  make "total 0
  repeat :n [make "total sum :total repcount]
  output :total
end
make "answer 0
repeat 120 [make "answer triangle 200]
print :answer
```
