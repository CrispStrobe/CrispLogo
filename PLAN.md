# CrispLogo work plan

Check [open PRs](https://github.com/CrispStrobe/CrispLogo/pulls) before picking a task. Push checkpoints to the working branch. When a task lands on `main`, move its result and evidence to [HISTORY.md](HISTORY.md).

## Work in review

- [ ] **CL11.6 · Live terminal.** Land [#67](https://github.com/CrispStrobe/CrispLogo/pull/67) after its applicable checks pass. On the integrated revision, verify a typed Parcel reply, Stop during a pending read, and EOF on a fresh run.
- [ ] **CrispLib bindings.** Land the [six-reporter integration #49](https://github.com/CrispStrobe/CrispLogo/pull/49) and [integer square root #72](https://github.com/CrispStrobe/CrispLogo/pull/72) against their pinned suppliers. Verify each reporter in the host interpreter, browser package and both C compiler profiles.
- [ ] **CL00.1 · Linux compiler package.** Review the two independent builds, relocated Hello compile and extra-file rejection in [#69](https://github.com/CrispStrobe/CrispLogo/pull/69).
- [ ] **CL08/CL11 · Archived startup.** Replay the unchanged startup helpers and eleven-source compiler audit in [#70](https://github.com/CrispStrobe/CrispLogo/pull/70).
- [ ] **CL11.2 · Intel macOS and Windows ARM64.** Verify the native results for each runner in [#71](https://github.com/CrispStrobe/CrispLogo/pull/71).
- [ ] **CL09 · Interpreted Parcel bundle.** Verify the relocated, editable application against its pinned Linux runtime in [#73](https://github.com/CrispStrobe/CrispLogo/pull/73).
- [ ] **CL06 · Linux SDL host.** Review the X11 replay of the relocated interpreter, including square pixels, typed input, F5 and busy quit, in [#74](https://github.com/CrispStrobe/CrispLogo/pull/74). [Build and replay](docs/LINUX-SDL.md)

## Next in Brickwright

1. [ ] **CL04 · Refresh the runtime pin.** Update `pico-logo-browser.lock.json`, staged files and notices from the [23-file supplier archive](docs/qualification/2026-12-05-merged-interpreter-browser.md#build-identities). Rebuild in a clean directory, verify its digest against the lock, then run `node scripts/package-pico-logo.mjs --check` and `node --test test/pico-logo-package.test.mjs` in Brickwright. [Package guide](https://github.com/CrispStrobe/brickwright/blob/main/docs/LOGO-WASM.md)
2. [ ] **CL04 · Run editable Logo from Code.** Use the pinned runtime for a distinct Pico Logo profile. In the assembled editor, draw a square and a pen-up gap, edit a length, then save and reopen the edited `.sb3` in fresh storage. Check Controller output, rendered edges, a source error, Stop/restart and the existing Berkeley Logo profile. [Consumer acceptance](https://github.com/CrispStrobe/brickwright/blob/main/docs/LOGO-LANGUAGE-PLAN.md)

## Next in this fork

- [ ] **CL08/CL11 · Extend example coverage by one more program.** Start from the [startup audit in #70](https://github.com/CrispStrobe/CrispLogo/pull/70). Select a different rejected source, reduce its first failure to a fixture, compare the unchanged program with the interpreter, then rerun the [eleven-source audit](scripts/audit_compiler_examples.py).

## Tasks with prerequisites

| Task | Start when | Finish the first slice when |
| --- | --- | --- |
| CL00 · Pico 2 UF2 distribution | An offline Pico 2 release image is selected | Trace linked SDK and toolchain objects to their notices and verify the exact files to ship. [Firmware inventory](docs/EXAMPLE-PROVENANCE.md#runtime-and-board-dependencies) |
| CL05 · Code-tab stepping | CL04 runs edited source | Step into, over and out of a nested call, inspect a dynamic variable, then Stop and restart on the authored lines. |
| CL07 · Simulated GPIO | A Brickwright board adapter is selected | A Logo program writes and reads a simulated pin. Unsupported access gives a diagnostic and Stop resets pin ownership. |
| CL11.4 · Physical Pico 2 | Board and serial capture are available | Capture four Parcel transcripts, Square’s four edges, a positioned failure and stack/heap headroom. [Board procedure](docs/COMPILER-TARGETS.md#generated-firmware) |
| CL11.5 · Original Pico | CL11.4 supplies the board host | Build for RP2040, flash it and record its own output, trace and memory measurements. |
| CL13 · First Academy lesson | CL04 save/reopen works | Ship an attributed turtle lesson a learner can edit, run, save and reopen on its named profile. |

[Full milestone scope](docs/CRISPLOGO-PLAN.md) · [Target criteria](docs/COMPILER-TARGETS.md) · [Interpreter defects](docs/bugs.md)
