# Seeded PCG32 generator

The portable runtime uses Melissa O'Neill and the PCG Project contributors'
fixed-stream PCG32 under their MIT option. The selected upstream is the
[full C implementation at `83252d9c23df9c82ecb42210afed61a7b42402d7`](https://github.com/imneme/pcg-c/tree/83252d9c23df9c82ecb42210afed61a7b42402d7).
The grant is in the [source header](https://github.com/imneme/pcg-c/blob/83252d9c23df9c82ecb42210afed61a7b42402d7/include/pcg_variants.h)
and the verbatim [MIT notice](LICENSE-MIT.txt).

[The shared internal header](pcg32_impl.h) contains the 64-bit state type, default
64-bit multiplier and increment, portable 32-bit rotate, XSH-RR output
permutation, single-stream state advance, seed and draw functions from that
header. The functions have internal linkage and the rotate uses the portable
C branch. The header credits the 2014–2019 contributors. The author's
separate license file carries its 2014–2017 copyright line. The SHA-256 of
that notice is `67cce7e631a9068dad37306bd8fbf51753c918bcbd3acaf312b8ecc4707a3dae`.

The [interpreter](../../core/random.c) includes this header. For C99 applications
that contain a `RERANDOM` instruction the compiler embeds the header and the
complete MIT grant in the generated translation unit. The C89 target excludes
these random operations.

The interpreter takes device randomness until RERANDOM selects a seed.
A no-input RERANDOM uses zero. Both the preceding implementation and this
one advance the state once from zero, add the seed, then advance again.
Each subsequent draw permutes the previous state and advances it with
the same multiplier and increment. RANDOM, PICK and SHUFFLE share this
stream. The [native regression](../../tests/test_primitives_arithmetic.c)
checks full 32-bit outputs after Logo seed commands for zero, 42,
2³¹ and −1, alongside the existing device-random and repeatability tests.
