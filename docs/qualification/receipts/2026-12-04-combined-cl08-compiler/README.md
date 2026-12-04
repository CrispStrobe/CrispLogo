# Combined interpreter and compiler-design qualification

The tested [source commit](https://github.com/CrispStrobe/pico-logo/commit/11f4f5b5de53a55d64627c971e2c2ee53d3deb0f) has Git tree `75f271f8fa596b67b5f85414e99e57df8d5338a4`. Its parents are the CI integration on main at `01fb06e0`, compiler design #17 at `41d2edc8`, LOAD repair #18 at `64efb6ac`, and grouped-expression repair #19 at `093f3fcc`. The serial trial combined #17, #18 and #19 in that order. One conflict at the end of `docs/roadmap.md` was resolved by retaining the compiler-design section followed by the grouped-arithmetic section. This receipt records local candidate qualification on Linux x86-64. Hosted checks and downstream consumer admission have their own records.

## Tested packages

| Candidate archive | Files | Bytes | SHA-256 |
| --- | ---: | ---: | --- |
| [Browser worker and WASM](pico-logo-browser.tar.gz) | 23 | 177,174 | `c15318df2ad70236262b6507986e7c9f7caeb8a68de27fe6190c1003407012fd` |
| [Linux x86-64 CLI](pico-logo-linux-x86_64.tar.gz) | 8 | 240,563 | `d123316a2ca99d789dabdf3ee2c52dbca92bf2d6c454c53418a1cefbec2a42f2` |

Two Emscripten 4.0.23 links in separate work directories produced byte-identical JavaScript, WASM and build receipts. The 286,616-byte module has SHA-256 `d30e10618e5a31eef34649bd17b27e97e0feea2fffe1798c4729f375ed29a4cc`. The package verifier accepted the archive and the extracted directory after relocation through a path containing spaces and Unicode. The [build receipt](wasm-build.json) identifies the published source, dependency hashes and toolchain. [First link](wasm-link-a.json) · [Second link](wasm-link-b.json) · [Browser package manifest](browser-package.json) · [Native package manifest](native-package.json).

## Execution

The native run passed [84 CTest targets](ctest.log), [50 CLI cases](cli.log), [four REPL transcripts](repl-golden.log), [three PLE fixtures](native-ple.log), [11 native-package cases](native-package-tests.log) and [391 reference headings](reference-anchors.log). The default 12-file source ZIP matched the pinned fixture byte for byte. The host CLI ran the [compiler semantics fixture](../../../../tests/fixtures/compiler/semantics.lgo) with status zero and empty stderr. Its [23 output bytes](compiler-fixture.stdout) have SHA-256 `66b9e5d2f1c4066479227ced13f0c5d4329beb13a7712b96934d9a48bb38b62b`. This fixture exercises the interpreter and supplies an oracle for future compiled execution.

The extracted browser package passed 13 of 13 standalone scenarios in Chromium 151.0.7922.34 and Firefox 153.0. Both runs recorded zero external requests. The [64 Node tests](node.log) and [18 package tests](browser-package-tests.log) passed. The browser harness exercised worker execution, Stop and restart, rendering, cancellation, budgets, stale messages and disposal.

| Engine | Harness report | Screenshot | Additional program output |
| --- | --- | --- | --- |
| Chromium 151 | [13 scenarios](chromium.json) | [PNG](chromium.png) | [Five programs](chromium-programs.json) |
| Firefox 153 | [13 scenarios](firefox.json) | [PNG](firefox.png) | [Five programs](firefox-programs.json) |

Both browser workers produced the native transcript for the compiler-design fixture. The grouped-expression regression printed `-7` and `-6`. The three pinned PLE cases reproduced their greeting, 16 ordered Pythagorean triples and expected clockhands dialect error. The LOAD length regression ran through the native host and LittleFS tests. The standalone WASM profile exposes no file-storage capability. Board compilation for the grouped-expression change is recorded in [its own qualification](../../2026-12-04-grouped-infix.md). This run covers the combined native and browser profiles.
