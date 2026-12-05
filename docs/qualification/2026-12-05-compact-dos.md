# Compact Logo on 16-bit DOS

The compact console and range-error fixtures compile into raw DOS COM
programs. The same two images ran on the 8086, 80186 and 286 settings of
DOSBox-X 2025.02.01 on Linux x86-64. Each run read back its CPU setting and
the normal core from the DOS shell. The six runs use ACK's `msdos86` target.
[Machine-readable results and tool hashes](receipts/2026-12-05-compact-dos/dos.json).

| Program | COM bytes | BSS bytes | End of BSS (exclusive) | DOS stdout | DOS stderr | Child result bytes |
| --- | ---: | ---: | ---: | --- | --- | --- |
| [Console](../../tests/fixtures/compiler/compact-console.lgo) | 9,198 | 662 | 0x2784 | Five lines, `5`, `40`, `007`, `9`, `done` | Empty | `00 00` |
| [Range error](../../tests/fixtures/compiler/compact-range-failure.lgo) | 7,456 | 662 | 0x20B6 | One line, `before` | `compact-range-failure.lgo:4:7: numeric word outside compact range -32767..32767` | `01 00` |

Each output line, including the diagnostic, ends in CRLF. The parent DOS
program redirects the child's handles 1 and 2 to separate files and obtains
the result with INT 21h, function 4Dh. The first byte is the child's exit
code. The second is zero for normal termination. DOSBox-X itself exited
successfully for both fixtures.
[ACK launcher source](https://github.com/CrispStrobe/ack/blob/734ac2999c30323dda7d699130ee4fa4abbd3ff5/tests/occam/dos-runner.s).

## Build and replay

Build the native `logoc` with the [compact C89 guide](../COMPACT-C89.md).
The Linux x86-64 ACK SDK and matching source are pinned at
`734ac2999c30323dda7d699130ee4fa4abbd3ff5`. The inner SDK archive
has SHA-256 `1f3e0901753d0369ea7d49a612a2481bbcf364022eb8ea7c944433eebb9cac1a`.
Set `ACKDIR` to the absolute path of the extracted SDK and `ACK_SRC`
to the matching source checkout. [SDK and download details](2026-12-04-compact.md#replay)
· [ACK source](https://github.com/CrispStrobe/ack/tree/734ac2999c30323dda7d699130ee4fa4abbd3ff5).

From the CrispLogo root, use Bash and a fresh destination for the external
DOS test tools. The supplier provisioner verifies its download hashes.
It supports Linux x86-64 with glibc 2.38 or newer. Its
`--apt-dependencies` flag lists the host libraries it expects.

```sh
python3 "$ACK_SRC/scripts/fetch-dos-test-deps.py" --output "$PWD/build-dos-tools"
source "$PWD/build-dos-tools/env.sh"
python3 scripts/qualify_compact_dos.py --logoc build-host/logoc \
  --sdk "$ACKDIR" --ack-source "$ACK_SRC" --dosbox "$ACK_DOSBOX" \
  --report dos.json
```

The [qualifier](../../scripts/qualify_compact_dos.py) checks the two-command
build in the user guide against a separate link of the readable EM22 module
with the explicit C startup. It then relinks the module to a symbol-bearing
ACK object, flattens that object and checks the image hash again before
reading the section map. A second clean build under a path containing
spaces and Unicode reproduced the entire JSON report byte for byte. In
three independent 8086 checks, changing the expected exit code, stdout or
stderr caused the qualifier to reject the range-error image at that check.

The text starts at 0100h, immediately after the DOS
program segment prefix. The static layout leaves 55,420 and 57,162 bytes
respectively to the end of the 64 KiB segment. That space also accommodates
the stack, heap and startup data. Runtime high-water marks were not measured.

The [tested qualifier](https://github.com/CrispStrobe/CrispLogo/commit/a42670fd2ac037e9cf08ded7c23d385d00a73353)
used a native Clang 22 build of the compiler from
[main at c2a26a6](https://github.com/CrispStrobe/CrispLogo/commit/c2a26a619e0348b16e473a16e4b63b6337cf3621).
[PR #32](https://github.com/CrispStrobe/CrispLogo/pull/32) separately exercised
the Brickwright DOS screen and exit code with browser-generated C. The
results here cover native compilation, raw redirected bytes and child
termination under DOSBox-X. Physical machines and distribution of DOS tools
or binary packages remain outside this qualification.
