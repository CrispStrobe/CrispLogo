# Repeated top-level REPEAT commands under memory pressure

[Pico Logo B93](../bugs.md#b93--a-top-level-repeat-command-abandons-its-body-cells-which-reads-as-atom-loss-below-logo_atom_limit) · [PR #54](https://github.com/CrispStrobe/CrispLogo/pull/54)

On Linux x86-64, the native REPL, the batch interpreter and the packaged
browser worker each ran 5,000 separate `repeat 3 [ignore 42]` commands
while retaining a 25,000-element list. The number of free cells and the
space available to interned words stayed constant after warm-up.

| Runner and source | Free nodes before → after 64 commands | Free atom bytes before → after 64 | 5,000 commands in the same workspace |
| --- | ---: | ---: | --- |
| Original REPL and batch, `c2a26a6` | 7,719 → 7,591 | 30,876 → 30,364 | Batch exited 1 at line 3,867 with `Out of space`. The interactive REPL resumed after errors and reported zero free nodes and atom bytes. |
| Original packaged Chromium worker, `c2a26a6` | 7,719 → 7,591 | 30,876 → 30,364 | Reported `<browser>:3867: Out of space`. |
| Patched REPL and batch, `6d24fdc` | 7,726 → 7,726 | 30,884 → 30,884 | Same free counts, 25,000 retained elements, successful exit. |
| Patched packaged Chromium, Firefox and WebKit workers, `6d24fdc` | 7,726 → 7,726 | 30,884 → 30,884 | Same free counts, 25,000 retained elements, successful completion in each engine. |

## What gets reclaimed

The text parser allocates one cell for each element in the outer instruction
list. The interpreter now returns those cells when a synchronous top-level
`REPEAT` with a directly written literal body finishes. Both
`repeat 3 [ignore 42]` and `(repeat 3 [ignore 42])` exercise this path.
Newly freed cells at the end of the node pool can also return space to
the atom table. With enough free space, its 32 KiB cap hides that effect.

A variable or reporter can supply a shared instruction list. A stored
procedure already owns its body. Elements inside a fresh body can also be
shared, as in `repeat 1 [make "saved [alpha [beta gamma]]]`. These follow
ordinary Logo object lifetimes. Partially parsed literals, nested list
contents and grouped body expressions such as `repeat 1 ([print 1])`
continue to use explicit `RECYCLE`. The change adds no automatic collection
or per-operation-stack storage.

## Replay from source

Build the host with the repository's `host` preset, then generate the two
plain-text sources below. Each observation comes from a single run. The first
pair of counter reads warms the names of both reporters. Compare the second
pair with the last pair. The final number is the length of the retained list.

```sh
python3 - <<'PY'
from pathlib import Path
setup = 'make "held []\nrepeat 25000 [make "held fput 9 :held]\n'
line = 'repeat 3 [ignore 42]\n'
snapshot = 'print nodes\nprint atoms\n'
for count in (64, 5000):
    source = setup + line + snapshot * 2 + line * count + snapshot + 'print count :held\n'
    Path(f'/tmp/repeat-{count}.lg').write_bytes(source.encode('ascii'))
PY
build-host/logo --batch < /tmp/repeat-64.lg
build-host/logo --batch < /tmp/repeat-5000.lg
build-host/logo < /tmp/repeat-5000.lg
```

The 5,000-command source has 105,164 bytes and SHA-256
`a5b4754e163d7ba133894ed51ffd610f226ddd8eeeadfa9dbcd65a931bad48a9`.
For a browser replay, serve the extracted package over local HTTP, open it
and pass the same source text to its session in the page console.

```js
const {LogoBrowserSession} = await import('./session.mjs');
const line = 'repeat 3 [ignore 42]\n';
const counters = 'print nodes\nprint atoms\n';
const setup = 'make "held []\nrepeat 25000 [make "held fput 9 :held]\n';
const source = setup + line + counters.repeat(2) + line.repeat(5000) +
    counters + 'print count :held\n';
const session = new LogoBrowserSession({
    limits: {sourceBytes: 262144, maxPolls: 10000000, maxElapsedMs: 60000, timeoutMs: 100000},
    onEvent(event) {
        if (event.kind === 'stdout' || event.kind === 'stderr') console.log(event.text);
    },
});
try {
    console.log(await session.run(source));
} finally {
    session.dispose();
}
```

## Builds and regression coverage

- Baseline [`c2a26a6`](https://github.com/CrispStrobe/CrispLogo/commit/c2a26a619e0348b16e473a16e4b63b6337cf3621) and tested implementation [`6d24fdc`](https://github.com/CrispStrobe/CrispLogo/commit/6d24fdc03099b4d21c63ded28ef244fdc5d9d7ff).
- GCC 14.2 native release host. All 85 CTest targets passed serially, including all 76 control-flow cases. The [focused regressions](../../tests/test_primitives_control_flow.c) cover zero iterations, parenthesized calls, errors and throws, a computed body, saved nested data and an explicit collection during execution. All 50 CLI tests, four golden REPL scripts, 11 native package tests, three PLE fixtures and 91 compiler tests passed. The memory, evaluator and control-flow suites also passed with AddressSanitizer and UndefinedBehaviorSanitizer. LeakSanitizer was disabled.
- Emscripten 4.0.23. Two clean builds of the implementation reproduced the Wasm, loader and build manifest byte for byte. The 287,339-byte Wasm has SHA-256 `3e22e384274c1125056d1ec95bebf846570cb9883456b09829c0391bd0ad888a`. The verified 23-file archive has 177,598 bytes and SHA-256 `e820e6746e2fa37004860edae33c1ff29501977c94a19d948e10391cfb0f80e5`.
- The pressure and saved-list replays used an extracted package at a relocated path in Linux Chromium 151.0.7922.34, Firefox 153.0 and WebKit 26.5. Each printed `alpha`, `alpha` and `[alpha [beta gamma]]` on three successive lines in the saved-list replay. The standard 13-scenario suite passed in Chromium. All 66 Node worker/session checks and 18 browser-package tests passed.

## Combined evaluator and input fixes

The [integration code](https://github.com/CrispStrobe/CrispLogo/commit/ccb860dd34027862d585ded40956debe0cf7545f)
includes the four branches below. The combined bug tracker retains B124 as
open and records B93, B119, B120, B121 and B123 under Fixed.

| Pull request | Change | Tested code commit |
| --- | --- | --- |
| [#50](https://github.com/CrispStrobe/CrispLogo/pull/50) | Deferred reporter negation | `04d534d` |
| [#51](https://github.com/CrispStrobe/CrispLogo/pull/51) | Numeric boundaries and generated C99 word indexing | `9e8e10a` |
| [#52](https://github.com/CrispStrobe/CrispLogo/pull/52) | Oversized READWORD input and recovery | `da5e7d8` |
| [#54](https://github.com/CrispStrobe/CrispLogo/pull/54) | Direct REPEAT literal cell reclamation | `6d24fdc` |

Fresh builds of the combined tree passed 85/85 native CTest targets and
53/53 CLI cases. Both GCC 14.2 and Clang 22 passed 58/58 C99 and 19/19
compact C89 cases. In a single batch run, top-level loops exercised deferred
negation, numeric conversion, caught ITEM errors and READWORD recovery.
Standard output was `-2\n-2\n0\n0\nindex.caught\nindex.caught\nfollowing\n9\n`,
standard error was empty and the process exited 0. The 5,000-command pressure
replay on this same build retained all 25,000 elements and finished with
7,726 free nodes and 30,884 free atom bytes.
