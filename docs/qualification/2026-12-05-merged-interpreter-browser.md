# Browser replay of the merged Logo interpreter

A clean checkout of [merge 22754ea](https://github.com/CrispStrobe/CrispLogo/commit/22754ea767e43813bf3e95a6de8a6d5d8062990b) passed all 13 interpreter scenarios in each of three Linux browser engines on 5 December 2026. [PR #62](https://github.com/CrispStrobe/CrispLogo/pull/62) brought together five previously qualified fixes for deferred unary negation, numeric boundaries, READWORD, temporary REPEAT lists and native text input.

| Browser | Passed | Requests to the local package | External requests |
| --- | ---: | ---: | ---: |
| Chromium 151.0.7922.34 | 13/13 | 180 | 0 |
| Firefox 153.0 | 13/13 | 179 | 0 |
| WebKit 26.5 | 13/13 | 180 | 0 |

Each engine loaded the same archive, extracted into a directory containing spaces and a Greek letter. The tests exercised source execution and errors, supplied input and storage capability checks, turtle drawing, Stop/restart, stale callbacks, disposal, cancellation during startup, four resource limits, the rendered harness and a missing-Wasm diagnostic. The complete event and request records for each engine are in the [three JSON reports](receipts/2026-12-05-merged-interpreter-browser.zip).

The same clean checkout passed 68/68 Node session, adapter and real-worker cases and 19/19 browser package tests. The raw Wasm adapter tests cover counted text containing NUL. The public JavaScript session rejects such input before creating a worker.

## Build identities

| Item | Bytes | SHA-256 |
| --- | ---: | --- |
| Emscripten Wasm interpreter | 288,825 | `56f39107bf42f432ad922c704611019b871051eca88033ec6c98488be46b196c` |
| JavaScript loader | 28,829 | `7a26a75d59315e412b4b66a0e516aff7ec44d42f3f36cb1215b0648b181d477e` |
| Verified 23-file browser archive | 178,393 | `2e318377d047bde2a6205a09da5093f54ce43e32e2c70728ef21f6949a88ff2c` |
| ZIP containing the three raw test reports | 19,080 | `eee36d4f611b6fd89060fc554cd3e93704fd032abb11161d6b8e2873d5878ee2` |

The build receipt reports a clean checkout at tree `9332e8470a9676d9d57c96df2ffcf32775609764`. An independent build of the earlier integration tree `cebef48b5329ce75dc5205ac3ea14cf8df660cad` produced the same Wasm and JavaScript bytes. The package manifest records the source revision and tree for each build.

## Replay

Activate the pinned Emscripten 4.0.23 toolchain and use Node 24 with Playwright Core 1.62.1. In a clean checkout of the merge commit, run:

```sh
python3 scripts/build_wasm.py
node --test --test-concurrency=1 tests/test_browser_session.mjs tests/test_browser_channel.mjs tests/test_wasm_adapter.mjs tests/test_worker_execution.mjs
python3 tests/test_package_browser.py --runtime web/runtime
python3 scripts/package_browser.py build --output /tmp/logo-browser.tar.gz
python3 scripts/package_browser.py verify /tmp/logo-browser.tar.gz
mkdir -p '/tmp/logo replay λ'
tar -xf /tmp/logo-browser.tar.gz -C '/tmp/logo replay λ'
node tests/test_browser.mjs --root '/tmp/logo replay λ' --report /tmp/chromium.json
```

The runner imports the `chromium` export from the module named in `PLAYWRIGHT_MODULE`. For Firefox or WebKit, point that variable at a local ES module that re-exports Playwright's `firefox` or `webkit` as `chromium`. Run the same command with a separate report path for each engine.
