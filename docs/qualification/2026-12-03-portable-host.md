# Portable host qualification — 2026-12-03

## Accepted scope

The initial **CL01 Linux x86-64 text CLI** and **CL00 minimal host package**
are implemented in [PR #2](https://github.com/CrispStrobe/pico-logo/pull/2).
File, expression and stdin-source execution have explicit exit status and
diagnostics, deterministic startup, separate program input and bounded source
buffers. The ordinary no-argument REPL retains its behavior. This record
qualifies the stated host profile; CL02–CL13 retain their separate scope.

The [machine-readable receipt](2026-12-03-portable-host.json) records the
build, archive inventory, hashes, dependency metadata and test counts. The
[host guide](../HOST-CLI.md) documents commands and limits.

## Source and build identity

- Tested source: [`c59560beb00702cb26574dc40ac7580220bb41ff`](https://github.com/CrispStrobe/pico-logo/commit/c59560beb00702cb26574dc40ac7580220bb41ff).
- Source tree: `3a8707a28f36b6c7952928e994df2e6a2cd7e3d9`.
- Original comparison source: `9fc26ed547e9d5153a3cc8b415e81e6460536287`.
- Native host: Linux x86-64, glibc 2.41; GCC 14.2.0 (Debian 14.2.0-19).
- Build tools: CMake 4.5.1 and Ninja 1.13.2.git.kitware.jobserver-pipe-1;
  Python 3.12.16 for the standard-library-only process/package checks.

The local index tree was compared with the remotely saved source tree before
aligning the checkout to that commit. The worktree was clean during the clean
host rebuild and packaging. The final CTest run used the same tracked source
and test contents before that commit was saved; CLI, packaging and golden
checks were repeated against the clean rebuild. This evidence-only successor
adds the receipts and links; it does not change the qualified implementation.

```sh
cmake --preset=host
cmake --build --preset=host --clean-first -j 2
cmake --preset=tests
cmake --build --preset=tests -j 2
ctest --preset=tests --output-on-failure
python3 tests/test_host_cli.py build-host/logo
python3 tests/test_package_host.py --binary build-host/logo -v
tests/e2e/run_e2e.sh
python3 scripts/check_reference_anchors.py
```

The [configure log](2026-12-03-portable-host/host-configure.txt) and
[build log](2026-12-03-portable-host/host-build.txt) preserve the successful
82-step clean host build. Logs replace the checkout's absolute path with
`<checkout>`; the receipt hashes those saved log files.

## Executed checks

| Check | Result | Evidence |
| --- | --- | --- |
| Full native CTest suite | 88/88 targets passed; 239.62 seconds | [CTest log](2026-12-03-portable-host/native-ctest.txt) |
| Actual-process CLI suite | 39/39 passed; no skips | [CLI log](2026-12-03-portable-host/host-cli.txt) |
| Actual-package suite | 11/11 passed; no skips | [Package log](2026-12-03-portable-host/package-tests.txt) |
| Original REPL golden cases | basics, errors, help and procedures all passed | [Golden log](2026-12-03-portable-host/repl-golden.txt) |
| Reference anchors | All internal links resolve across 455 headings | [Reference log](2026-12-03-portable-host/reference-anchors.txt) |
| CLI negative control | The first 37-test version fails 45 checks/subchecks on the original executable, as expected | [Negative-control log](2026-12-03-portable-host/baseline-cli-negative.txt) |

The original interpreter also passed all 88 native targets and four golden
cases before implementation. The negative control establishes that the new
CLI checks distinguish the missing behavior; it is not a regression in the
new executable.

The process suite exercises real files/stdin/stdout/stderr, factorial and
dynamic scope, lists and RUN, comments and multiline expressions, source/input
isolation, startup isolation, relative LOAD, missing/invalid files, fail-fast
errors and throws, incomplete/oversized/NUL source, line attribution, output
failure, and no-argument REPL recovery. The existing debug-control target also
has two new checks for PAUSE's noninteractive refusal without input consumption
and restoration of the default interactive policy during initialization.

The package checks cover exact inventory and notices, deterministic archives,
extraction, relocation to a path containing spaces and Unicode, and execution
of the packaged original example. Deliberately changed, extra, missing,
duplicate, symlink, traversal, mode and malformed-manifest inputs are refused;
rewriting a manifest cannot authorize an extra member or a changed notice.

An independent integration review found no blocking defect in the combined
host/package implementation, workflow or documentation. No hosted CI pass is
claimed: the repository reported **zero Actions runs** when these local
receipts were captured. CI now runs the CLI/package checks and uploads a
verified archive after the existing host tests. Existing firmware and reference
jobs remain in the workflow. Graphify was unavailable in this environment
(`graphify: command not found`); no generated graph was produced.

## Package identity and relocation

```sh
python3 scripts/package_host.py build --binary build-host/logo \
  --output dist/pico-logo-linux-x86_64-c59560b.tar.gz
python3 scripts/package_host.py verify dist/pico-logo-linux-x86_64-c59560b.tar.gz
```

| Object | Bytes | SHA-256 |
| --- | ---: | --- |
| `bin/logo` | 653,336 | `ac0d10c5bbad4528c3fa177f524ecd89e53b4afa9620f3f54c5f163606ae6ec2` |
| `pico-logo-linux-x86_64-c59560b.tar.gz` | 264,043 | `e92da49c72cb73af4139d66f66a937350a66251a2e08f9b7a1e89ae9ca26fa1c` |

After archive verification, the actual archive was extracted into a directory
whose name contained a space and `λ`, then verified as a directory and executed
with that directory as the working directory. The packaged example printed
`Hello from Pico Logo`; `--eval 'print sum 20 22'` printed `42`. Both returned
zero with empty stderr. The archive is a local qualification artifact, not a
published release or signed binary. The committed recipe and receipt preserve
how it was produced and checked.

The manifest records a clean source revision and hashes, but deliberately
sets `suppliedBinaryBuildAttested` to false: the packaging command accepts an
already-built binary and cannot itself prove the source used to build it.
This qualification record ties the clean build and tested package together;
it is not a cryptographic build attestation. Identical payload and checkout
metadata produce an identical archive; a different compiler/build environment
is not promised to produce identical executable bytes.

## Licensing and remaining boundaries

The six admitted files are the executable, original Pico Logo MIT notice,
littlefs BSD-3-Clause notice, one original MIT example, package README and
manifest. No inherited games, historical disassemblies, artwork, fonts,
Pico SDK or firmware filesystem image enters this package. The root MIT
notice does not grant rights to every item in the inherited repository.

The ELF uses `/lib64/ld-linux-x86-64.so.2`, `libm.so.6` and `libc.so.6` from
the host. These system libraries are not bundled. This is neither a complete
toolchain/system-library license closure nor a minimum-glibc claim.

The following remain open: macOS/Windows/ARM host qualification, static or
signed distributions, concurrent/reentrant sessions, cancellation and resource
budgets, graphical/SDL or browser/WASM execution, Brickwright adoption,
firmware execution, language compilation and wider corpus compatibility.
Existing parser defects remain visible, including the inherited bare-TO issue
[B110](../bugs.md#b110--a-bare-to-line-can-take-end-as-the-procedure-name).

Next acceptance is CL02's explicit session lifecycle and cancellation contract,
followed by CL03's real worker/browser qualification and CL04 consumer work.
