# Ceiling division in Logo

`clceildiv numerator denominator` reports the number of blocks needed to hold a nonnegative quantity. The numerator must be an integer from 0 to 32767. The denominator must be an integer from 1 to 32767. Numeric arguments outside these bounds, including fractions, report `-1` in the interpreter, rich C99 and JavaScript. A nonnumeric word raises Logo’s usual input error. Compact C89 checks the language’s integer range before calling the provider.

```logo
make "blocks clceildiv 32767 128
print :blocks
print clceildiv :blocks 16
```

This prints `256` blocks of 128 bytes, followed by `16` batches of 16 blocks.

## Build the host and compiler

Set `SDK` to the absolute directory of the [CrispLib revision used in CI](https://github.com/CrispStrobe/CrispLib/tree/d5c90cdcff5355a69f3b9c2fd8bc149874656f22).

```sh
cmake -S . -B build-ceildiv -DBUILD_FOR_HOST=ON -DCRISPLIB_CEILDIV_ROOT="$SDK"
cmake --build build-ceildiv --target logo logoc
build-ceildiv/logo "$SDK/tests/ceildiv-logo/combined.lgo"
build-ceildiv/logoc --target c89 "$SDK/tests/ceildiv-logo/combined.lgo" -o batches.c
cc -std=c89 -pedantic-errors -I"$SDK" -I"$SDK/include" batches.c "$SDK/c/core/ceildiv.c" -lm -o batches
./batches
```

Use `--target c99` and `-std=c99` for rich C. Generated C applications that use the reporter link CrispLib’s C provider. Use `--target js` to export a standalone JavaScript module with `runLogo(host)`. For the browser editor, configure its Emscripten compiler with the same `CRISPLIB_CEILDIV_ROOT` option.

## Replay

```sh
python3 "$SDK/tools/test-ceildiv-logo.py" --logo "$PWD"
```

The host replay checks both C targets, JavaScript and the interpreter against the shared vector table. It also checks arity, input types and the batch calculation. In a second program the batch count `16` becomes a CRC-16/CCITT-FALSE input byte. The resulting checksum bytes are `243` and `193`.

Pass `--emcc /path/to/emcc --browser --chromium /path/to/chrome` to check standalone WASI and run the extracted interpreter packages in Chromium with Python Playwright and Emscripten 4.0.23. The browser workflow also compiles the batch example in the editable Logo page, checks the downloaded JavaScript against native compiler output, and runs it twice in disconnected Chromium. The replay’s `--help` lists runner options for compact C89 on ACK EM22, EM44, Linux/i386 and CP/M-80.
