# Grouped infix expressions with a zero-input reporter (B90)

A procedure could produce a wrong number or report an unmatched closing
parenthesis when a grouped infix expression started with a primitive such
as `repcount` or `ticks` and its right operand called a user procedure.

Save the following source as `group.lgo` and run `build-host/logo group.lgo`.

```logo
to twice :n
  output 2 * :n
end
to sample
  repeat 2 [print (repcount - (twice 3) - (twice 1))]
end
sample
```

The baseline [a46f520](https://github.com/CrispStrobe/pico-logo/commit/a46f520cf8132996bfad501e2871aaccb5e9c620)
printed `4` and then failed. The
[corrected interpreter](https://github.com/CrispStrobe/pico-logo/commit/a97a0489eee4dec896e9bb7f1f62661aeb783c2c)
completed both iterations, printing `-7` and `-6`. Each result is the current
iteration number minus six minus two.

The [regression checkpoint](https://github.com/CrispStrobe/pico-logo/commit/f417f9a)
also exposed both failure modes using a fixed clock. With seven ticks, storing
and printing `(ticks + (10 * offset 2 3)) * 2` failed before it could print
`114`. With 37 ticks, `(ticks - (twice 3) - (twice 1))` returned `4`. It
now returns `29`. Both failures reproduced in the evaluator suite before
the repair. All 75 evaluator cases and all 84 native CTest targets passed
afterwards. The evaluator and token-source tests also passed under GCC
AddressSanitizer and UndefinedBehaviorSanitizer with leak checking disabled.

For source tree `c3fccebd03bec6167dae2243454869f978ce1519`, two independent
Emscripten 4.0.23 links produced identical loader, WASM and build receipt
bytes. The WASM was 286,581 bytes with SHA-256
`940201a5a9b6f7fdae26e8bca132afa7485095f1aec361d63a5be09dec64ada8`.
All 63 Node worker/session/adapter tests passed. After a local host restart,
a fresh checkout of the public implementation reproduced those runtime
hashes and passed all 18 packaging cases. The extracted 23-file package
passed all 13 browser scenarios in both Linux Chromium 151 and Firefox 153.
On each engine, the program above printed `4` and reported the stray `)`
with the earlier published package. With the rebuilt package it printed
`-7` and `-6` and completed successfully. The
[browser observations](receipts/2026-12-04-grouped-infix.json) identify
the packages, input, engine versions, scenario results and console streams.

The Raspberry Pi Pico 2, Pico 2 W and Pimoroni Pico Plus 2 W presets all built
against Pico SDK 2.3.0 and the Arm GNU 14.2.Rel1 toolchain. The linked-image
verifier recovered all 430 help entries and the reviewed font from each image
and checked its UF2 contents. Physical board execution remains unverified.
