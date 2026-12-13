# CrispLogo work plan

Check [open PRs](https://github.com/CrispStrobe/CrispLogo/pulls) before picking a task. Push checkpoints to the working branch. When a task lands on `main`, move its result and evidence to [HISTORY.md](HISTORY.md).

## Work in review

- [ ] **CL11.2 · Windows ARM64 native replay.** The [Intel macOS qualification](docs/qualification/2026-12-05-intel-macos-windows-arm64.md#native-intel-macos-result) passed. Verify the corrected [Windows ARM64 job in #71](https://github.com/CrispStrobe/CrispLogo/pull/71/checks), archive its driver, application and ABI receipts, and close the [desktop matrix](docs/COMPILER-TARGETS.md#desktop-and-distribution) once all four regenerated C files match and both application sets run.
- [ ] **CrispLib bindings.** Land the [open integration PRs](https://github.com/CrispStrobe/CrispLogo/pulls?q=is%3Apr+is%3Aopen+head%3Awork%2F) against their pinned suppliers. Verify each reporter in the host interpreter, browser package and both C compiler profiles.

## Next in Brickwright

1. [ ] **CL04 · Refresh the runtime pin.** Update `pico-logo-browser.lock.json`, staged files and notices from the [23-file supplier archive](docs/qualification/2026-12-05-merged-interpreter-browser.md#build-identities). Rebuild in a clean directory, verify its digest against the lock, then run `node scripts/package-pico-logo.mjs --check` and `node --test test/pico-logo-package.test.mjs` in Brickwright. [Package guide](https://github.com/CrispStrobe/brickwright/blob/main/docs/LOGO-WASM.md)
2. [ ] **CL04 · Run editable Logo from Code.** Use the pinned runtime for a distinct Pico Logo profile. In the assembled editor, draw a square and a pen-up gap, edit a length, then save and reopen the edited `.sb3` in fresh storage. Check Controller output, rendered edges, a source error, Stop/restart and the existing Berkeley Logo profile. [Consumer acceptance](https://github.com/CrispStrobe/brickwright/blob/main/docs/LOGO-LANGUAGE-PLAN.md)

## Toolchain integration

The [compatibility guide](docs/TOOLCHAIN-COMPATIBILITY.md) separates the
supported ACK and CrispLLVM profiles and gives the automatic replay commands.

- [ ] **CL11 · CrispLLVM live input.** Add prompt-by-prompt keyboard acceptance when the consumer runner provides it. The current released package replay covers buffered input, four Parcel transcripts and EOF.
- [ ] **CL12 · Refresh retro execution.** Re-run the CP/M and DOS receipts against the next selected ACK SDK before extending their distribution claim.
- [ ] **CL11 · Additional CrispLLVM targets.** Select one board host and qualify its generated program, runtime, image and execution together. The current console result does not qualify every backend target.

## Next in this fork

- [ ] **CL10/CL11 · JavaScript Stars palette commands.** The archive audit reaches `setbg 0` at 3:3. Implement `SETBG`/`SETBACKGROUND` and `SETPC`/`SETPENCOLOR`. Compare palette indices in subsequent stroke events and out-of-range diagnostics with the C99 host, then rerun the [eleven-source JavaScript audit](https://github.com/CrispStrobe/CrispLogo/pull/82).
- [ ] **CL08/CL11 · Compile the archived `pfs.trim` path helper as rich C99.** The [file server](logo/pfs) first fails at `LAST` (line 30, column 17). Implement the `LAST` and `BUTLAST` operations used by the unchanged helper. Compare its outputs for `/`, `/sd/` and `/sd` with the native interpreter, then rerun the [eleven-source audit](scripts/audit_compiler_examples.py) and record the next failure in the full server.
- [ ] **CL10/CL11 · JavaScript Stars display mode.** Run `python3 scripts/audit_compiler_examples.py --target js`. Reduce the first failure in `samples/stars` (`FS`, line 2) to a fixture. Compare the fullscreen event and its order after `CS` with the C99 turtle host, then rerun the audit and record the next diagnostic.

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
