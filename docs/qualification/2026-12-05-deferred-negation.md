# Unary minus on Logo reporters (B119)

Inside a stored procedure, unary minus could disappear while its operand
called another Logo procedure. Run this file through the file interpreter
or the browser worker.

```logo
to two.p
  output 2
end
to sample
  print -two.p
  print 10 + -(two.p)
end
sample
```

The worker built from [main at intake](https://github.com/CrispStrobe/CrispLogo/commit/c2a26a619e0348b16e473a16e4b63b6337cf3621)
printed `2` and `12`. The [qualified implementation](https://github.com/CrispStrobe/CrispLogo/commit/27f258947573bd740d3ab8434378d51b55fee888)
prints `-2` and `8`. The suspended expression now stores its sign and
applies it as soon as the value returns, before reducing any pending infix
operator. For `output -alternate (:n - 1)`, each call keeps the frame that
still has a negation to perform. A procedure returning a numeric word such as
`"007` undergoes numeric conversion at the minus sign. A nonnumeric value
is named in the diagnostic. A reporter error retains its original cause.

## Native and browser interpreters

On the [test-only checkpoint](https://github.com/CrispStrobe/CrispLogo/commit/ebf2dee7a95341f88380306f7e3c6966bb9fe23c),
three new evaluator cases reproduced the failures. Four precedence and
coercion checks printed `10, 34, 10, 007` in place of `-4, 6, -10, 7`.
Both recursive calls returned positive two, and two minus signs around a
nonnumeric reporter silently succeeded.

On Linux x86-64 with Clang 22.0.0git, all 85 CTest targets passed,
including all 80 evaluator cases. The evaluator also passed with
`-fsanitize=undefined -fsanitize-trap=undefined`. The host CLI passed 50
cases, the four golden transcripts matched, and the 11 host packaging cases
passed. The default example-source ZIP reproduced byte for byte.

Two independent Emscripten 4.0.23 builds of the implementation produced
identical WASM, loader and build receipt. Chromium 151.0.7922.34 and Firefox
153.0 each passed 13/13 scenarios using the extracted 23-file package.
The same test harness failed only the new assertion on each baseline package.
The 66 Node session/worker tests and 18 browser packaging tests passed.
The [browser receipt](receipts/2026-12-05-unary-reporters-browser.json)
records both revisions, hashes, actual streams and engine versions.

## Compiled applications

The [shared fixture](../../tests/fixtures/compiler/unary-reporters.lgo) uses
a reporter that increments a counter and a recursive reporter that returns
the numeric word `"007` at its base case. Each run printed seven lines,
`-1, -5, 12, 4, -7, 7, -5`, with empty stderr. Both compiler profiles now
accept the source. All 56 C99 and 18 compact C89 compiler process tests
passed, plus 20 turtle, stars and viewport cases.

| Runner | Artifact or observation |
| --- | --- |
| Native Linux x86-64 | File interpreter, C99 executable and strict C89 executable agreed on every line. |
| Node 24.22.3 / WASI | Generated C99 built with Emscripten 4.0.23 and the flags and WASI runner in `tests/test_compiled_wasm.py`. The 37,368-byte standalone module exited 0. SHA-256 `26309603ceee2e39c1d3569e09dbcf85320d0ccf4a5b4094c11a518a9c69a633`. |
| ACK full EM interpreter | EM22 (6,274 bytes) and EM44 (6,668 bytes) each exited 0 and produced the same LF-delimited transcript. |
| Emulated CP/M-80 | The 14,368-byte COM produced all seven numbers using CRLF. The emulator returned within the 20-second timeout. SHA-256 `bf8b3257994844b5ba9481970f32df78b382e5a2215e246c9aa7b778ace3282b`. The stack reservation was 2,048 bytes. Peak usage on this fixture was not measured. |

From the repository root, build and replay the permanent checks with Clang,
CMake, Ninja and Python 3.

```sh
cmake --preset=tests -DCMAKE_C_COMPILER=clang
cmake --build --preset=tests
ctest --preset=tests
cmake --preset=host -DCMAKE_C_COMPILER=clang
cmake --build --preset=host
python3 tests/test_compiler.py --compiler build-host/logoc --oracle build-host/logo --cc clang
python3 tests/test_compact_compiler.py --compiler build-host/logoc --oracle build-host/logo --cc clang
```

For the ACK replay, use the [pinned SDK, source and CP/M emulator](2026-12-04-compact.md).
Set `LOGO_SRC`, `LOGOC`, `ACKDIR`, `ACK_SRC` and `CPMEMU` to absolute paths.
In an empty working directory, keep the fixture basename so diagnostics
embedded in the output use the same spelling.

```sh
cp "$LOGO_SRC/tests/fixtures/compiler/unary-reporters.lgo" .
"$LOGOC" --target c89 unary-reporters.lgo -o neg.c
for model in em22 em44; do
  "$ACKDIR/bin/ack" -m"$model" -c.e neg.c
  python3 "$ACK_SRC/scripts/external-em.py" --ack "$ACKDIR/bin/ack" \
    --model "$model" --runtime c -o "$model.img" neg.e
  "$ACKDIR/lib/ack/em_int" "$model.img"
done
python3 "$LOGO_SRC/scripts/build_compact_cpm.py" unary-reporters.lgo -o neg.com \
  --logoc "$LOGOC" --sdk "$ACKDIR" --ack-source "$ACK_SRC" --stack-bytes 2048
timeout 20 "$CPMEMU" neg.com
```

ACK revision was `734ac2999c30323dda7d699130ee4fa4abbd3ff5`. The emitted
C89 source SHA-256 was `7e0b54bfd8ae686f9dcd3deb1653bcc51792399a674f2042ea83c100192bbc49`.

## Pico 2 evaluator layout

On the Arm Cortex-M33 target, the sign fits the former one-byte phase field
at offset 72 in the 76-byte saved expression. For the Pico 2 preset's 768
entries, the base and repaired operation stacks compared equal in both
enum configurations tested (105,480 bytes with four-byte enums and 102,408
bytes with short enums). The three changed interpreter C files also compiled
to relocatable Thumb ARM EABI5 objects. These local checks cover object code
and type layout. Board linking and physical execution require separate runs.
