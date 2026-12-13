# Independent REMAINDER review probes

These scripts preserve the independent arithmetic and error checks performed
against `compiler/js_runtime.mjs` at source commit
`59e52d252ba1849dda40baa3bec60f28f561b60e`.

The first execution's stdout was returned in the review conversation but was
not saved to disk. The attached `.stdout.json` and `.stderr.txt` files are the
unaltered output of one preservation rerun of each check. They are **not**
presented as files captured during the first execution. The reruns use the
same algorithms, seed, iteration count, edge inputs, and error inputs. The
arithmetic JSON omits the original hard-coded source field because source
identity is now recorded independently in `manifest.json`.

Run against the source runtime, using Node.js:

```sh
node remainder-exact-bigint.mjs /path/to/CrispLogo/compiler/js_runtime.mjs
node remainder-errors.mjs /path/to/CrispLogo/compiler/js_runtime.mjs
```

The arithmetic oracle calculates exact integer remainder with `BigInt` after
truncating each binary32 input. It compares with `Object.is`, including zero
sign. Invalid and zero-divisor input pairs are counted and skipped there;
the separate error probe checks representative refusal behavior. The error
probe also verifies mixed-case spelling, file, line, column, and procedure
name.

The scripts invoke the actual runtime implementation in a fresh VM context.
They do not compile Logo, run the interpreter or C99 emitter, execute workers,
or qualify browser/package integration. Those require separate receipts.

## Additional compiled diagnostic regression

`compiled-nonfinite-regressions.*` records the first execution after adding
six arithmetic-produced nonfinite cases to the existing REMAINDER diagnostic
test in `tests/test_js_export.mjs`. Each new case compares the interpreter,
linked C99 program, and two runs of a relocated JavaScript module. The cases
cover positive infinity, negative infinity, and NaN in either operand, with
invalid second operands in two dividend cases to verify error precedence.
The targeted test passed. Its command file records the modified test's hash,
the unchanged runtime hash, and the native compiler/interpreter hashes.

This additional receipt is separate from the direct-runtime preservation
reruns listed in `manifest.json`; it is not evidence that the full suite ran
after the test-only edit.
