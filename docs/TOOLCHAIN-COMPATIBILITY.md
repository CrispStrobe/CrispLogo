# Compile CrispLogo with ACK and CrispLLVM

The [13 December execution record](qualification/2026-12-13-toolchains.md)
contains the completed source-build, runtime and native regression receipts.
The [earlier hosted qualification](qualification/2026-12-13-language-slices.md#hosted-ack-and-crispllvm)
also retains the original ACK and CrispLLVM reports, verified supplier
identities and browser evidence from the language-slice revision (CL11.7).
The [14 December word-reporter qualification](qualification/2026-12-14-word-reporters.md#hosted-qualification)
adds the unchanged parent-path helper and word `MEMBER` to the released
CrispLLVM corpus: all 17 cases pass, alongside fresh ACK and desktop-baseline
results from the same implementation tree.
The [UTF-8/page-row qualification](qualification/2026-12-14-utf8-page-rows.md#hosted-qualification)
extends the released-CrispLLVM corpus to **51 outcomes**: 50 exact native/WASI
comparisons and one positioned refusal preserving the previous output.
This includes unchanged script and row helpers, raw high-byte output and
twelve separate row-size boundaries. Its retained desktop receipts cover
the established desktop corpus; rendered CrispLLVM browser integration
remains its own task.

CrispLogo works with both toolchains through explicit compiler profiles.
Choose compact C89 for ACK's small data models and rich C99 for CrispLLVM's
WebAssembly console target. Each route accepts a documented subset of Logo;
neither establishes that every interpreter command or every backend target works.

## What the checks cover

| Route | Logo profile | Executed checks | Boundary |
| --- | --- | --- | --- |
| ACK EM44 | `--target c89` | Console output, dynamic variable bindings, word spelling, positioned range error, explicit C startup and stack measurements | Checked integers from −32767 through 32767; the compact profile does not provide general lists, floating point, interactive input or turtle drawing. |
| ACK Linux/i386 | `--target c89` | The same two generated EM44 modules linked to i386 and run under QEMU in CI | This qualifies the named Linux/i386 applications. |
| ACK EM22 | `--target c89` | Six success/error cases, actual 16-bit ABI widths, numeric limits, call-depth limit, measured heap/stack boundaries and mixed-model rejection | Two-byte words and pointers require the compact runtime and its limits. |
| CrispLLVM `wasm32-wasi-console` | Default C99 | A fixed corpus with native comparison and independent expected observations: procedures, computed lists, four Parcel transcripts, changed input/source, runtime/input diagnostics, Square callbacks and cancellation/restart | The released runner supplies buffered stdin. Turtle events are tested through a C host callback; a rendered browser UI is a separate integration. |
| ACK CP/M-80 and DOS | `--target c89` | Earlier [CP/M](qualification/2026-12-04-cpm-stack.md) and [DOS](qualification/2026-12-05-compact-dos.md) receipts | These historical results do not replace a replay against a newly selected SDK. |
| Other CrispLLVM targets | Profile and host depend on target | Separate work is required for each board ABI, provider and executable runner | Availability of a C backend alone does not qualify a Logo application on that target. |

The [automatic compatibility workflow](../.github/workflows/toolchain-compatibility.yml)
builds `logoc` from the checkout being tested. It pins ACK source revision
`9314c7160650612a94a2ef047fa7de18faf96174` and the released CrispLLVM
**v0.6.1** compiler package, including its archive and manifest digests.
It retains JSON observations as Actions artifacts. The
[workflow runs](https://github.com/CrispStrobe/CrispLogo/actions/workflows/toolchain-compatibility.yml)
identify the exact CrispLogo commit tested.

The separate native `--target mcs51` emitter produces integer firmware C for
SDCC. It has procedure-local variables and a restricted primitive set; see
[its profile and calling convention](COMPACT-C89.md#mcs-51-firmware).
The existing browser compiler API continues to expose C89, C99 and JavaScript.

## Build the Logo compiler

Use a native C compiler, CMake and Ninja:

```sh
cmake --preset=host
cmake --build --preset=host --target logo logoc
```

The ordinary interpreter remains useful as a language reference. The
[compiler guide](LOGO-COMPILER.md) lists the rich C99 operations, and the
[compact guide](COMPACT-C89.md) defines the integer and storage limits.

## Replay ACK

Build or unpack a matching ACK SDK with EM22, EM44, Linux/i386 and the full
EM interpreter. For the source revision selected by CI, an untracked build
file selects the three required platforms:

```sh
cd /path/to/ack
python3 - <<'PY'
import re
from pathlib import Path
selected, count = re.subn(r'^PLATS = all$', 'PLATS = em22 em44 linux386',
                          Path('Makefile').read_text(), flags=re.MULTILINE)
if count != 1:
    raise SystemExit('Review the ACK platform configuration before building')
Path('.obj').mkdir(exist_ok=True)
Path('.obj/logo.mk').write_text(selected)
PY
make -f .obj/logo.mk NINJA='ninja -j2' PREFIX="$PWD/.obj/staging" \
  +common plat/em22/+all plat/em44/+all plat/linux386/+all +em-interpreter
```

Run the following from the CrispLogo repository, replacing the ACK paths:

```sh
python3 scripts/qualify_compact_ack.py --logoc build-host/logoc \
  --sdk /path/to/ack/.obj/staging \
  --external-em /path/to/ack/scripts/external-em.py \
  --qemu /usr/bin/qemu-i386 --report ack-em44-i386.json

python3 scripts/qualify_compact_em22.py --logoc build-host/logoc \
  --sdk /path/to/ack/.obj/staging \
  --external-em /path/to/ack/scripts/external-em.py \
  --report ack-em22.json
```

On a host that executes Linux/i386 binaries directly, omit `--qemu`.
Use the external-EM wrapper from the chosen ACK source revision.

The EM44 check generates one module per Logo fixture and uses that same
module for both links. For size measurements it explicitly requests an
i386 object; it does not depend on temporary files left by the linker.
The startup control must preserve exit status 23 when the C runtime is
linked. A runtime-less module either receives the known missing-startup
link error from current ACK or exhibits the recorded legacy zero-status
behavior. Other failures fail the check.

The reports include tool and source hashes, output bytes, statuses and
memory measurements. SDKs carrying `SOURCE.json` also report their
supplier identity; source-built CI runs retain the selected ACK commit.

## Replay the released CrispLLVM package

Download
[`crispllvm-wasm-minimal-0.6.1.tar.gz`](https://github.com/CrispStrobe/CrispLLVM/releases/download/v0.6.1/crispllvm-wasm-minimal-0.6.1.tar.gz).
Verify the archive before extracting it:

```sh
echo '67b42b0f7b1151ef65936c572721d9c8b9358fe3ef4592053cbe106125a03966  crispllvm-wasm-minimal-0.6.1.tar.gz' | sha256sum --check -
mkdir crispllvm-package
tar -xzf crispllvm-wasm-minimal-0.6.1.tar.gz -C crispllvm-package

node scripts/qualify_crispllvm.mjs --compiler build-host/logoc \
  --package crispllvm-package \
  --manifest-sha256 3165971c11cc11074bc7c68db43978ad981bf5d6e400a19de6e99c1dbb53da55 \
  --cc cc --report crispllvm.json
```

The harness verifies the manifest and package inventory before importing
the released adapter. It uses that package's own compiler, linker and WASI
runner. Each required case must run; unsupported source cannot silently
reduce the passing corpus.

Parcel receives each recorded input stream before execution. These runs
cover balanced and uneven deliveries, invalid input and EOF, but do not
establish prompt-by-prompt keyboard input. The existing
[compiled live terminal](LOGO-COMPILER.md#play-parcel-with-live-keyboard-input)
is a separate runner and qualification.

The Square check supplies a C callback host and verifies the four ordered
edges and their pen/visibility flags. The cancellation check interrupts an occupied loop
through the generated program's host callback and starts a fresh run in
the same application. These exercise the generated C99 runtime through
CrispLLVM without claiming a particular browser renderer or board driver.

## Remaining integration work

The [current plan](../PLAN.md) orders the work. Each linked roadmap task
defines its prerequisite, deliverable, completion evidence and boundary.

| Gap | Scoped task |
| --- | --- |
| Adopt the qualified compiler and interpreter packages in the consumer, preserving the separate circuit compiler | [CL04.1](CRISPLOGO-PLAN.md#cl041-reconcile-and-refresh-consumer-pins) |
| Actual CrispLLVM browser rendering/lifecycle and edited-source save/reopen | [CL11.8](COMPILER-TARGETS.md#cl118-crispllvm-browser-application-acceptance), [CL04.2](CRISPLOGO-PLAN.md#cl042-qualify-the-edited-source-consumer-route) |
| Prompt-by-prompt CrispLLVM input when the runner exposes it | [CL11.9](COMPILER-TARGETS.md#cl119-crispllvm-live-terminal-input) |
| Optional reporter combinations on their specific supplier/profile routes | [CL08.1](COMPILER-TARGETS.md#cl081-optional-crisplib-provider-matrix) |
| CP/M and DOS replay after selecting the next ACK SDK | [CL12.7](COMPILER-TARGETS.md#cl127-refresh-ack-cpm-execution), [CL12.8](COMPILER-TARGETS.md#cl128-refresh-ack-dos-execution) |
| Current SDCC/MCS-51 firmware evidence; conditional browser exposure | [CL12.9](COMPILER-TARGETS.md#cl129-current-source-mcs-51-firmware-replay), [CL12.10](COMPILER-TARGETS.md#cl1210-optional-browser-mcs-51-route) |
| One additional board, with its host, image and executable runner | [CL11.10](COMPILER-TARGETS.md#cl1110-one-additional-crispllvm-board-target) |
| Named C99/JS language gaps and conditional compact extensions | [Reviewed-source matrix](COMPILER-TARGETS.md#remaining-reviewed-source-coverage), [CL12.11](COMPILER-TARGETS.md#cl1211-conditional-compact-profile-extension) |

The existing compiled-terminal and historical retro milestones remain
complete for their named runners. Default compact limitations and the
positioned refusal of dynamic `RUN :commands` stay explicit unless a
separate measured workload justifies extending the profile.
