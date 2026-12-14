# CL11.15 page-literal storage decision

This decision was recorded before changing the compiler representation, from
baseline `1b5770f` on 14 December 2026. It scopes only the complete quoted
printable-ASCII bar expression already admitted by CL11.14. Bindings, ordinary
words, literal data-list atoms and other escape forms keep their existing
limits and syntax.

## Measured workload and existing allocation

The reviewed MIT archive's `pfs` is byte-identical to `logo/pfs`: 11,467 bytes,
SHA-256 `0367a02178d1c1c0b7b9b5950aeede8bdf73c6c606426a572df6e1a5e899f75b`.
It contains 30 complete quoted-bar literals. The first HTML shell at 81:22
has a 151-byte payload; the largest payload is 232 bytes, at 86:16 on a
253-byte physical line. Fifteen payloads exceed the existing 127-byte
inline-word limit. Including a terminating NUL for each, those fifteen need
2,888 bytes. Twelve are printable ASCII without backslashes and need 2,290
bytes; the other three contain UTF-8 ellipses and remain outside this slice.

Measured with GCC 14.2.0, C11, on Linux x86-64:

| Existing object or bound | Bytes |
| --- | ---: |
| `LcNode` | 168 |
| `LcProc` | 1,168 |
| `LcProgram` (8,193 node slots and 128 procedure slots) | 1,525,940 |
| Parser, including its 4 KiB record buffer | 4,424 |
| Separate source allocation including NUL | 1,048,577 |
| Inline text, including NUL | 128 |
| Physical line, including NUL | 256 |
| Stored procedure | 4,096 |

The baseline `logoc` is 737,016 bytes, SHA-256
`3aadb1564df184f1fd9ab6166c9fdd73ec9dbcff2f83261481b694a7d37fe3c5`.
GNU `size` reports 639,428 text, 18,984 data and 285,968 BSS bytes. An isolated
`posix_spawn`/`wait4` observation while compiling `bar-word.lgo` reports
9,856 KiB maximum resident size; that environment-specific process
observation is not the fixed allocation budget.

The existing compiler allocates `LcProgram` once with `calloc` and frees it
after emission. Enlarging every node's inline text from 128 to 256 bytes
would add 1,048,704 bytes before any literal is parsed. The browser compiler
already uses a fixed 32 MiB Wasm memory and 1 MiB stack; neither needs to
change for the selected representation. This hosted compiler allocation is
separate from the Pico interpreter's SRAM and the generated application's
runtime heap.

## Selected representation and overflow rules

Admit at most **240 decoded payload bytes** in one complete quoted ASCII
bar expression. This covers the measured 232-byte maximum with eight bytes
of headroom and permits both the exact-capacity and one-byte-overflow tests
within the unchanged 255-byte physical-line payload limit. It does not
claim that every 240-byte literal fits every enclosing source expression.

Retain the 128-byte inline text array for all names and ordinary words, and
for bar literals of at most 127 bytes. Store only longer bar literals in a
**4,096-byte program-owned arena**, including each literal's terminating
NUL. The existing node's callee-index field and a literal offset are distinct
union variants; an additional flag fits the existing Boolean padding. No
per-node growth is intended. A 32-bit used-byte count accompanies the arena,
for an intended `LcProgram` increase of **4,100 bytes**. Identical long
occurrences each consume their own bytes; no interning or allocation growth
is introduced. Short literals do not consume the arena and retain their
previous admission budget.

These fixed hosted capacities are declared in `core/limits.h`. The parser
must reject a 241-byte payload with `quoted bar word exceeds compiler literal
capacity`, and reject an overfull arena with `compiler quoted bar word
storage exhausted`, both at the authored literal's line and byte column.
The failed parse must preserve a previous output file. Syntax validation
continues to reject backslashes, embedded control/non-ASCII bytes, partial
bar runs and concatenated runs.

The C99 emitter selects the stored bytes for a long literal and otherwise
emits the same source as before. JavaScript, compact C89 and MCS-51 retain
their existing explicit quoted-bar-word refusal, including unused procedures.
The arena persists through emission and is freed with `LcProgram`; generated
C strings have their normal static lifetime and add no host pointers to the
application ABI. The source, physical-line, procedure, node, binding-name and
runtime word limits remain unchanged.

## Acceptance boundary

`pfs-page.lgo` retains the first `pfs.head` expression unchanged and returns
its list for exact-byte observations. `page-literal-boundary.lgo` exercises
240-byte payloads, long numeric-looking words, punctuation and retained
results. Native interpreter/C99, standalone Wasm/browser and released
CrispLLVM acceptance use independent expected transcripts. Further native
and packaged-compiler cases cover exact arena fill and overflow, source
positions, previous-output preservation and explicit profile refusals.

This decision does not implement `LPUT`, the rest of page construction,
HTTP, filesystems, general escapes or Unicode. Re-auditing full `pfs` after
the change determines its next actual refusal; unrelated source/profile
outputs must remain stable.

## Implemented allocation check

The post-change C11 measurement confirms `LcNode` remains 168 bytes,
`LcProc` remains 1,168 bytes and the parser remains 4,424 bytes.
`LcProgram` is **1,530,040 bytes**, exactly **4,100 bytes larger** than the
baseline. The 1 MiB source allocation, 255-byte physical-line payload,
4 KiB stored procedure and 127-byte binding/ordinary-word limits are
unchanged. No application runtime capacity or Wasm memory flag changed.

The thirteen focused interpreter/C99 tests pass, including the first
unchanged HTML expression, long-word spelling and lifetime, exact arena fill,
overflow, inline-word exemption, authored errors and other-profile refusals.
The full native C99 suite passes **113/113** tests with GCC 14.2.0.
The complete `pfs` parse now reaches **`LPUT` at 82:11**, its next separate
operation task. This advancement does not claim complete page or server
execution; reviewed C99 source admission remains 5/11.
