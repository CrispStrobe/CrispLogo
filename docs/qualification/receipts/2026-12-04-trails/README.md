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
