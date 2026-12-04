# Turtle Trails rules on the pinned WASM runtime

The complete optional source loaded in the fork's released C interpreter. All 5,120 logical costume pixels matched the original upstream bitmaps. The game reported a 36-row, 28-column maze with 236 paintable cells. Crossing the two ends of the tunnels wrapped correctly. Painting a cell reduced the remaining count to 235. Adding ten points updated both score fields to ten. The quit predicate returned true.

Starting the full game reached the single-turtle adapter's unsupported `setpalette` operation. Raw costume data and movement rules can execute independently of this capability. Drawing the full game, keyboard interaction on the mock PicoCalc, actual board frame timing and sound require their respective execution paths. The recorded run used the real release WASM binary with a JavaScript implementation of WebAssembly on the host. It did not run Chromium or the C mock.

## Replay

Run these commands at the receipt commit with Node installed.

```sh
tmpdir=$(mktemp -d)
tar -xzf docs/qualification/receipts/2026-12-04-browser/pico-logo-browser-7b9519e.tar.gz -C "$tmpdir"
git show 7cca284a2ca9d4077c9bc099c685099558b45d3d:logo/games/trails > "$tmpdir/original-trails"
node docs/qualification/receipts/2026-12-04-trails/verify.mjs "$tmpdir/runtime/pico-logo.wasm" examples/optional/turtle-trails/trails "$tmpdir/original-trails"
```

[Machine-readable identities and observations](result.json)

## Native mock-device qualification

On 2026-12-04 the standard native Debug preset, built with GCC 14.2.0 on Linux x86_64, passed all 82 CTest targets on the optional source PR head `f5187cab9a231269a2dad907314af22de5ebff00`. The three tests inside `test_optional_turtle_trails` passed. The working-tree merge with the curated device branch `95e128b517e8ca454129b92e0feebd65d4789b03` (tree `e4f72399af162f11c503aa19af47a801a94cc5a2`) also passed 82/82. The full CTest outputs are [on the optional source head](native-ctest.txt) and [on the combined tree](native-merged-ctest.txt).

The [additional fixture check](startup-mock.patch) loads the actual device startup program and then the reviewed game as two files through the production `load` primitive, the same order as a device session. Its [native test output](native-small-profile.txt) records all three scenarios passing with a 98,304-byte Logo memory pool and an operand stack of 256. These are the smallest individual limits among the three supported board presets. The native process uses the mock PicoCalc display, keyboard, clock and sound, so this test does not establish physical display behaviour, frame rate or board C-stack use.

The cases enter and leave the title, start with Space, quit from a running game, compare the first indexed costume pixel by pixel, observe the maze drawing callbacks, run 200 frames after a device left-arrow key, verify an increase in score and a decrease in unpainted cells, then run the genuine level-complete transition. The separate browser results above cover all 20 converted sprites and document its graphics restriction.

To replay from the clean optional port checkout, run the following commands. Set `receipt` to the directory containing this file.

```sh
git checkout f5187cab9a231269a2dad907314af22de5ebff00
cmake --preset=tests
cmake --build --preset=tests
ctest --preset=tests --output-on-failure

git apply "$receipt/startup-mock.patch"
cmake --preset=tests -B build-trails-small -DLOGO_MEMORY_SIZE=98304 -DLOGO_OP_STACK_DEPTH=256
cmake --build build-trails-small --target test_optional_turtle_trails
ctest --test-dir build-trails-small -V -R '^test_optional_turtle_trails$'
```
