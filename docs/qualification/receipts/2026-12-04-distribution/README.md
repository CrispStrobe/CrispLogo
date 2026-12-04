# Pico Logo source and runtime qualification

All products below were built from [b0ebf8a](https://github.com/CrispStrobe/pico-logo/tree/b0ebf8ade54665fcd9b4d14275eba2c3fdcff0c4). The source ZIP is the MIT-only download. The runtime archives carry their own dependency notices.

| Download | Bytes | SHA-256 |
| --- | ---: | --- |
| [Eleven Logo programs and MIT notice](../2026-12-04-mit-source/pico-logo-example-sources.zip) | 44,009 | `00b2899c94de48cd295b294b287e5a8d55510a7fe7ba0bbd2d1608a5011fe130` |
| [PicoCalc restore image](logo.img) | 110,836 | `a9f2ebc033372e0be3a4b99962c18bb17463ef034b62df8585205085bf3739a1` |
| [Linux x86-64 command-line interpreter](pico-logo-linux-x86_64.tar.gz) | 240,486 | `5c9e8030276be783adf9debb512b26677cd85e52698b3a69da59013c4e57b501` |
| [Standalone browser interpreter](pico-logo-browser.tar.gz) | 177,130 | `7cd124859f71039d5f6695a5ad8d97f6550eb97d5330116021f739ea5397e540` |

The source distribution command reproduced the ZIP byte for byte. Reading the [actual restore image](verified-device-image.json) recovered every expected directory and all twelve files with their reviewed bytes.

## Execution

The native suite passed [84 CTest targets](ctest.log), [48 CLI tests](cli.log), [four golden cases](e2e.log), the [PLE fixtures](ple-native.log) and [11 package tests](native-package-tests.log). A separate pass executed every one of the [430 help names and aliases](complete-help.json) and compared its text with the rewritten manual. All 391 reference headings passed the link check. The old and replacement PCG C implementations agreed on [98,304 full-width draws](native-pcg-equivalence.json).

Two pinned Emscripten 4.0.23 builds matched for the loader, WASM and [build receipt](wasm-build.json). The [63 Node cases](node.log) and [18 browser package checks](package-tests.log) passed. The relocated 23-member archive passed all 13 scenarios in both [Chromium 151](chromium.json) and [Firefox 153](firefox.json). The [PLE replay](ple-replay.json) produced the expected greeting, all 16 triples through 40, and the documented clockhands dialect diagnostic in both engines.

## Board builds

The [device distribution command](firmware/device-dist.json) built the three RP2350 images with Pico SDK 2.3.0 and Arm GNU 14.2.1. Each UF2 matched the linked flash data. All 430 embedded help entries matched the new reference, the compiled 1,280-byte font matched its reviewed digest, and the retired font and default PEM roots were absent. The [Pimoroni opt-in build](firmware-trust-qualification.json) embedded exactly the builder-supplied public certificate. Its private key and the test certificate are outside this evidence.

The board checks exercised cross-built images and the native renderer. Physical PicoCalc use, panel readability and a live hardware TLS handshake still require a board. The [raw flash comparison](firmware/radio-firmware.json) found the exact 225,240-byte CYW43439 firmware and CLM payload once in each wireless image and zero times in the offline image. Board binaries require further distribution review. See the [runtime notices](../../2026-12-04-runtime-notices.md) and [source admission decisions](../../../EXAMPLE-PROVENANCE.md).
