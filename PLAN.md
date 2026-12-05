# CrispLogo work plan

Check [open PRs](https://github.com/CrispStrobe/CrispLogo/pulls) before picking a task. Push checkpoints to the working branch. When a task lands on `main`, move its result and evidence to [HISTORY.md](HISTORY.md).

## Work in review

- [ ] **CL11.6 · Live terminal.** Land [#67](https://github.com/CrispStrobe/CrispLogo/pull/67) after its applicable checks pass. On the integrated revision, verify a typed Parcel reply, Stop during a pending read, and EOF on a fresh run.
- [ ] **CrispLib bindings.** Land the [open integration PRs](https://github.com/CrispStrobe/CrispLogo/pulls?q=is%3Apr+is%3Aopen+head%3Awork%2F) against their pinned suppliers. Verify each reporter in the host interpreter, browser package and both C compiler profiles.
- [ ] **CL10/CL11 · JavaScript `ITEM`.** Land [#78](https://github.com/CrispStrobe/CrispLogo/pull/78) after the host and browser checks pass. Replay the shared `item.lgo` fixture on the integrated compiler.
- [ ] **CL10/CL11 · JavaScript computed lists.** Land [#81](https://github.com/CrispStrobe/CrispLogo/pull/81) after [#78](https://github.com/CrispStrobe/CrispLogo/pull/78). Replay the [computed-list fixture](tests/fixtures/compiler/computed-lists.lgo) with the integrated compiler and compare its downloaded module with native output.
- [ ] **CL10/CL11 · JavaScript Parcel.** Land [#82](https://github.com/CrispStrobe/CrispLogo/pull/82) after [#81](https://github.com/CrispStrobe/CrispLogo/pull/81). Replay the [four transcripts](tests/fixtures/compiler/parcel-transcripts.json) and verify the editor download with the integrated compiler. [Qualification](docs/qualification/2026-12-05-javascript-parcel.md)

## Next in Brickwright

1. [ ] **CL04 · Refresh the runtime pin.** Update `pico-logo-browser.lock.json`, staged files and notices from the [23-file supplier archive](docs/qualification/2026-12-05-merged-interpreter-browser.md#build-identities). Rebuild in a clean directory, verify its digest against the lock, then run `node scripts/package-pico-logo.mjs --check` and `node --test test/pico-logo-package.test.mjs` in Brickwright. [Package guide](https://github.com/CrispStrobe/brickwright/blob/main/docs/LOGO-WASM.md)
2. [ ] **CL04 · Run editable Logo from Code.** Use the pinned runtime for a distinct Pico Logo profile. In the assembled editor, draw a square and a pen-up gap, edit a length, then save and reopen the edited `.sb3` in fresh storage. Check Controller output, rendered edges, a source error, Stop/restart and the existing Berkeley Logo profile. [Consumer acceptance](https://github.com/CrispStrobe/brickwright/blob/main/docs/LOGO-LANGUAGE-PLAN.md)

## Next in this fork

- [ ] **CL00.1 · Package Linux x86-64 `logoc`.** Adapt the [compact application packaging script](scripts/qualify_compact_musl.py) to the compiler. Match linked inputs to notices, reproduce the archive twice and compile Hello after relocation. Verify the package check rejects an extra file. [Distribution criteria](docs/COMPILER-TARGETS.md#desktop-and-distribution)
- [ ] **CL08/CL11 · Extend example coverage by one program.** Run the [compiler audit](scripts/audit_compiler_examples.py), select one rejected source from the reviewed archive and reduce its first failure to a fixture. Match interpreter output or drawing for the unchanged program and rerun the eleven-source audit. [Language contract](docs/LOGO-COMPILER.md)
- [ ] **CL11.2 · Qualify Intel macOS and Windows ARM64 independently.** On each native runner, build `logoc`, regenerate the four reference applications, compare C output and run both sets. Record the ABI, failure location and preservation of existing output. [Desktop replay criteria](docs/COMPILER-TARGETS.md#desktop-and-distribution)
- [ ] **CL10/CL11 · JavaScript Stars display mode.** Run `python3 scripts/audit_compiler_examples.py --target js`. Reduce the first failure in `samples/stars` (`FS`, line 2) to a fixture. Compare the fullscreen event and its order after `CS` with the C99 turtle host, then rerun the audit and record the next diagnostic.

## Tasks with prerequisites

| Task | Start when | Finish the first slice when |
| --- | --- | --- |
| CL00 · Pico 2 UF2 distribution | An offline Pico 2 release image is selected | Trace linked SDK and toolchain objects to their notices and verify the exact files to ship. [Firmware inventory](docs/EXAMPLE-PROVENANCE.md#runtime-and-board-dependencies) |
| CL05 · Code-tab stepping | CL04 runs edited source | Step into, over and out of a nested call, inspect a dynamic variable, then Stop and restart on the authored lines. |
| CL06 · Linux SDL host | A Linux graphics runner is available | Render a square, accept keyboard input and verify quit and restart after relocation. |
| CL07 · Simulated GPIO | A Brickwright board adapter is selected | A Logo program writes and reads a simulated pin. Unsupported access gives a diagnostic and Stop resets pin ownership. |
| CL09 · Bundle an interpreted program | A runtime is qualified for the chosen profile | Build the program bundle twice, verify notices and matching hashes, then run it outside the checkout. |
| CL11.4 · Physical Pico 2 | Board and serial capture are available | Capture four Parcel transcripts, Square’s four edges, a positioned failure and stack/heap headroom. [Board procedure](docs/COMPILER-TARGETS.md#generated-firmware) |
| CL11.5 · Original Pico | CL11.4 supplies the board host | Build for RP2040, flash it and record its own output, trace and memory measurements. |
| CL13 · First Academy lesson | CL04 save/reopen works | Ship an attributed turtle lesson a learner can edit, run, save and reopen on its named profile. |

[Full milestone scope](docs/CRISPLOGO-PLAN.md) · [Target criteria](docs/COMPILER-TARGETS.md) · [Interpreter defects](docs/bugs.md)
