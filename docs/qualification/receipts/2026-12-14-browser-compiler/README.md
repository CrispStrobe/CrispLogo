# Browser compiler for JavaScript, C99 and compact C89

[Download logoc-browser.tar.gz](../2026-12-14-js-wrap/package/logoc-browser.tar.gz) (235,184 bytes).
This package compiles Logo locally in a module worker in browsers or Node.
It includes the default compiler without optional CrispLib providers.
For MCS-51, use the [native Linux compiler](../2026-12-14-logoc-linux/README.md)
or build the native compiler from source.

## Use the package

Compare the archive's SHA-256 to
`88bf429e81934f06b697db532e70a0248025dd131dcd482ccfc70e15edda7061`.
Extract it into an empty directory. Run these commands there with Node 24.

```sh
cat > example.mjs <<'JS'
import {compileLogo} from './compiler/compile-logo.mjs';
import {writeFile} from 'node:fs/promises';
const code = await compileLogo('print sum 20 22\n', {profile: 'js', filename: 'answer.lgo'});
await writeFile('answer.mjs', code);
const {runLogo} = await import('./answer.mjs');
process.exitCode = runLogo({write: text => process.stdout.write(text)});
JS
node example.mjs
```

The program prints `42`. To use the compiler in a web page, serve the
`compiler/` directory from your application origin and import the same
`compileLogo` function. [Worker API](../../../LOGO-COMPILER.md#compile-from-a-webassembly-worker)
· [Drawing with Stars](../../../LOGO-COMPILER.md#run-stars-with-a-viewport)

## What was verified

Two fresh checkouts at [aeb1f429](https://github.com/CrispStrobe/CrispLogo/commit/aeb1f42923d75b47b72e86b894dbfeec16ba800f)
reproduced the entire archived file byte for byte on Linux x86-64.
This revision is a parent of the #101 merge and shares its tree
`42645bf5dda136c0378dc0147045a5530a421569`. The package records the source
commit, so rebuilding a different commit changes the manifest.
The 16 files comprise the [manifest](../2026-12-14-js-wrap/package/manifest.json),
four compiler files, a
[build receipt](../2026-12-14-js-wrap/package/build.json), the package guide and
nine notice files. The verifier compares the notices to reviewed originals.
[Six package tests](../2026-12-14-js-wrap/package/tests.txt) cover valid input,
extra or missing files, changed code and inconsistent provenance.

The [replay](replay.mjs) verified the archive, extracted it outside the
checkout into a path containing spaces and Unicode, then verified the
extracted directory. It compared the worker in Node with native `logoc`
for all eleven [reviewed sources](../2026-12-04-mit-source/pico-logo-example-sources.zip).
Each pair used the same flat `.lgo` filename because the worker requires
a basename. Output comparisons include every byte. Refusals match the
complete diagnostic including the authored line and column, with the
native CLI's final newline removed.

| Target | Identical generated files | Identical refusals |
| --- | ---: | ---: |
| JavaScript | 4 | 7 |
| C99 | 5 | 6 |
| Compact C89 | 0 | 11 |

[All 33 results](comparison.json) · [Separate execution checks in three browser engines](../../2026-12-14-js-wrap.md#browser-and-package-checks)

## Reproduce the checks

From the repository root with CMake, Ninja and the pinned Emscripten 4.0.23
environment active, use two new build directories in separate worktrees.
The build commands assume the sibling paths below are unused.

```sh
set -eu
for n in 1 2; do
  git worktree add --detach "../logoc rebuild $n" aeb1f42923d75b47b72e86b894dbfeec16ba800f
  (
    cd "../logoc rebuild $n"
    emcmake cmake -S . -B build-logoc-wasm -G Ninja -DBUILD_FOR_HOST=ON \
      -DLOGO_BUILD_WASM_COMPILER=ON -DCMAKE_BUILD_TYPE=Release
    cmake --build build-logoc-wasm --target logo-browser-export -j4
    python3 scripts/package_logoc_browser.py build --build-dir build-logoc-wasm \
      --output "../logoc-$n.tar.gz"
  )
done
cmake --preset host
cmake --build --preset host --target logoc
record=docs/qualification/receipts/2026-12-14-browser-compiler
node "$record/replay.mjs" ../logoc-1.tar.gz ../logoc-2.tar.gz > ../logoc-comparison.json
cmp "$record/comparison.json" ../logoc-comparison.json
```

Use the matching native revision for this comparison. If your checkout has
advanced, set `LOGOC_NATIVE` to a native compiler built from `aeb1f429`.
Omit both archive arguments to compare the retained package directly with
native `logoc`. A later release of the Linux executable needs its own
linked-input inventory and rebuild.
