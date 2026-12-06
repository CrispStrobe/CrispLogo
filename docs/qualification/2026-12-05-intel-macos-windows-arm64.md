# Desktop qualification on Intel macOS and Windows ARM64

[PR #71](https://github.com/CrispStrobe/CrispLogo/pull/71) adds the two desktop targets to the [native compiler workflow](../../.github/workflows/compiler-desktop.yml). The local runs below used [source `3e503ed`](https://github.com/CrispStrobe/CrispLogo/commit/3e503ed9cf535775479696ea78b0961a95299c9b). The [PR checks](https://github.com/CrispStrobe/CrispLogo/pull/71/checks) track the hosted runs. Each target records its own ABI, driver and application receipts.

## Linux execution and Windows cross-build

| Build | Observations |
| --- | --- |
| Linux x86-64, Clang 19.1.7 | Seven compiler-driver cases and nine application replays passed. The compiler and four relocated applications were inspected as x86-64 ELF executables. |
| Linux x86-64, GCC 14.2.0 | All 85 CTest targets and seven driver cases passed. The four emitted C99 files matched the Clang-built compiler's files byte for byte. |
| Windows ARM64, cross-built on Linux with LLVM-MinGW UCRT 20251104, Clang 21.1.5 | Built `logoc.exe`, Hello, Squares, Runtime Error and Parcel for `aarch64-w64-windows-gnu`. All five retained their SHA-256 after relocation to a directory containing spaces and Chinese characters. Each was an ARM64 PE32+ console executable and imported only `KERNEL32.dll` and UCRT API-set DLLs. This run inspected the Windows files on Linux. |

The Linux applications printed Hello, drew seven ordered edges and reported division by zero at `runtime-error.lgo:2:9` after printing `before`. Parcel matched the balanced, uneven, invalid and EOF transcripts. A live process accepted four CRLF replies after their prompts appeared. A Ctrl-Z byte exercised invalid input. The driver reported an unsupported instruction at line 2, column 3. A forced output write failure preserved the existing generated file, removed temporary output and allowed the next compile to succeed.

The [build and replay ZIP](receipts/2026-12-05-desktop-intel-windows-arm64/linux-build-and-replay.zip) contains the original Linux ABI, driver, application and manifest JSON files and the Windows ARM64 cross-build inspection. Its SHA-256 is `0e6d88b89096966abe3d9e2e48971792f522c3332eee84fa2fdf3dffc8552f14`. The Linux-hosted LLVM-MinGW archive SHA-256 is `3aed6fa47be909884cb3e5634d6b7254604d7104832d6312f8435fb23d5a9bab`.

The local regression runs also passed 64 rich and 19 compact compiler tests, 20 turtle, Stars and Wrap cases, 61 host CLI cases and 11 host package cases. The eleven-source audit admitted Hello, Square, Stars and Parcel. Standalone JavaScript exports ran in Chromium, Firefox and WebKit. Each engine checked seven fractional drawing segments, the positioned error and Stop/restart.

## Native execution criteria

On each target, the workflow compiles the four Linux-generated files, runs them, then builds its own compiler and regenerates the four C files. It compares each C file byte for byte, replays the regenerated set and inspects all nine executables. The driver checks Unicode paths, aliases of the input, preservation of an existing output on failure and successful replacement after recovery.

| Native target | Host and binary checks | Workflow artifact |
| --- | --- | --- |
| Intel macOS | Intel CPU vendor, x86-64 process, translation flag, macOS and SDK versions, thin x86-64 Mach-O executables and their linked libraries | `desktop-macos-x86_64-receipts` |
| Windows ARM64 | Native ARM64 Python process and OS machine from `IsWow64Process2`, ARM64 PE32+ executables, console subsystem, entry point, hybrid metadata and imported DLLs | `desktop-windows-arm64-receipts` |

## Native Intel macOS result

[The Intel job at `5cbd4bd`](https://github.com/CrispStrobe/CrispLogo/actions/runs/47542555262/job/145825954287) ran on a GenuineIntel machine with macOS 15.7.9 (24G830), Apple Clang 17.0.0 and SDK 15.5. The native compiler regenerated Hello, Squares, Runtime Error and Parcel byte for byte. The ABI inspection found nine thin x86-64 Mach-O executables. Each application set passed nine cases after relocation, including seven ordered drawing segments, a failure at `runtime-error.lgo:2:9` and a live Parcel process that waited for each reply.

All seven driver checks passed through the relocated `logoc`. The invalid program reported line 2, column 3. A forced write failure preserved the prior destination hash and left no temporary file. The next compile replaced the destination successfully. The [original seven-file job archive](receipts/2026-12-05-desktop-intel-windows-arm64/desktop-macos-x86_64-receipts.zip) has SHA-256 `e89818dd8bdc1389cda3da6d04a77468631d0ce1acc110f0605c5ebe1c0b90e4`.

## Windows checkout correction

[The native Windows ARM64 job at `5cbd4bd`](https://github.com/CrispStrobe/CrispLogo/actions/runs/47542555262/job/145825953994) passed the transferred application replay and the native compiler driver checks. The first regenerated file, `hello.c`, differed at byte 7,278 on line 247. Its checkout had converted the line endings in the embedded number parser, `core/n_number_impl.h`.

Two Linux checkouts exercised that diagnosis with `core.autocrlf=true` and ordinary LF checkout. The old Windows-style checkout reproduced the hosted byte offset. After integrating [the LF attribute](https://github.com/CrispStrobe/CrispLogo/commit/1ac4fc7), the two rebuilt compilers emitted identical bytes for all four C files. The Windows ARM64 job must still execute both complete sets and inspect all nine native PE images on the corrected revision.
