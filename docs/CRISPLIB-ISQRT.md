# Integer square root in Logo

`clisqrt value` reports the largest integer whose square fits in `value`. It accepts integers from 0 through 32767. The Logo interpreter and rich C99 reporter return `-1` for negative, fractional or larger numbers. A nonnumeric word gives a Logo input error. Compact C89 checks its ordinary integer bounds during compilation and evaluation.

```logo
to side :area
  output (clisqrt :area)
end
print side 32760
print side 32761
```

The two lines print `180` and `181`. The same source runs in a host interpreter or browser worker built with this provider, and as an application compiled to C99 or compact C89. Standalone JavaScript export has its own set of supported operations.

## Build and replay

Set `SDK` to the absolute path to the [CrispLib revision used by CI](https://github.com/CrispStrobe/CrispLib/tree/a279b2f86c4a05dee4a5251c2d9fde16ddc32c91).

```sh
cmake -S . -B build-isqrt -DBUILD_FOR_HOST=ON -DCRISPLIB_ISQRT_ROOT="$SDK"
cmake --build build-isqrt --target logo logoc
build-isqrt/logo "$SDK/tests/isqrt-logo/check.lgo"
build-isqrt/logoc --target c89 "$SDK/tests/isqrt-logo/check.lgo" -o side.c
cc -std=c89 -pedantic-errors -I"$SDK" -I"$SDK/include" side.c "$SDK/c/core/isqrt.c" -lm -o side
./side
```

For rich C, use `--target c99` and `-std=c99`. The SDK object is needed only for generated programs that call `clisqrt`.

```sh
python3 "$SDK/tools/test-isqrt-logo.py" --logo "$PWD"
```

The replay checks all rows of the shared vector file and the procedure above. A second application feeds `clisqrt 32767` into CRC-16/CCITT-FALSE and prints the checksum bytes `22` and `142`. Add `--emcc /path/to/emcc --browser --chromium /path/to/chromium` with Emscripten 4.0.23 and Python Playwright installed to run standalone Wasm and both extracted browser packages. The package builder verifies the source inventory and ships the SDK’s MIT notice. See `--help` for ACK EM22, EM44, Linux/i386 and CP/M runner options.
