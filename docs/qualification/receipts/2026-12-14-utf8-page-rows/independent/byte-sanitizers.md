# Focused byte-selection sanitizer replay

All **24 final executions passed** with exact raw stdout, exit status zero,
and empty diagnostic output. This is a focused memory-safety check for B130
and the new UTF-8 literal route, not a full test-suite replay.

## Identity

- PR implementation commit: `e84cfffcc8bee771185268044e9db4dbe63d7f97`.
- Source tree: `37aba34a579cfa7e6ca0593e7176b564b3cd586e`.
- Local commit: `1da1ba1ee613f0601ed4ce280f9b6dbbf2c6b2ca`; its tree matched
  the implementation commit before testing.
- `logoc` SHA-256:
  `0d39481c7bb78ecfdb6f9f470e118d9432c0088fb50995c6069143de200e596a`.
- Downstream compiler: GCC `14.2.0` (`Debian 14.2.0-19`).
- The compiler executable's hash was unchanged after the checks.

## Scope and results

The six cases are the committed `utf8-word` and `pfs-script` fixtures,
bare FIRST and ITEM selections from a two-byte literal, and FIRST/ITEM
selections from a 240-byte arena-backed literal. The long FIRST source is
also exactly 255 bytes on its physical line. The four bare selections
expect raw bytes `c3`, `a4`, `c3`, and `a9`, each followed by a newline.

Each case also passed the file interpreter with the independently specified
byte transcript. The two committed fixtures and transcripts were compared
against `git show` at the implementation commit. All six generated programs
enabled the existing bounded heap and left READWORD disabled.

| Instrumentation | Plain `char` mode | Passed |
| --- | --- | ---: |
| UBSan and bounds | signed | 6/6 |
| UBSan and bounds | unsigned | 6/6 |
| ASan, UBSan and bounds | signed | 6/6 |
| ASan, UBSan and bounds | unsigned | 6/6 |

All builds used C99 with pedantic errors, warnings as errors, `-O1`,
`-fno-sanitize-recover=all`, `-fno-omit-frame-pointer`, and
`-DLOGO_LIST_HEAP_BYTES=4096`. The JSON report retains the full commands,
environment settings, source/generated/binary hashes, and per-run receipts.
Executables were removed after hashing; source and raw output receipts remain.

## LeakSanitizer limitation

The first ASan attempts ran with leak detection enabled. Each built
successfully but exited with the environment's LeakSanitizer fatal refusal:
`LeakSanitizer does not work under ptrace (strace, gdb, etc)`.

That complete attempt is retained in `byte-sanitizers-lsan-attempt.json`,
`byte-sanitizers-lsan-attempt.log`, and the `byte-sanitizers/` raw receipts.
Only the twelve ASan cases were replayed with `detect_leaks=0`.
AddressSanitizer, UBSan and bounds instrumentation stayed enabled; the twelve
UBSan/bounds-only successes were retained from the original run. **This
record does not establish LeakSanitizer coverage.**

The final consolidated report is `byte-sanitizers.json`; the ASan replay
receipts are in `byte-sanitizers-asan/` and `byte-sanitizers.log`.

## Reproduction

From the evidence directory, run the initial script against a host build of
the implementation tree:

```bash
python3 byte-sanitizers.py \
  --repo /tmp/crisplogo-03e0374778c6 \
  --compiler /tmp/crisplogo-03e0374778c6/build-host/logoc \
  --oracle /tmp/crisplogo-03e0374778c6/build-host/logo \
  --source-ref e84cfffcc8bee771185268044e9db4dbe63d7f97 \
  --out /tmp/crisplogo-03e-evidence/independent/byte-sanitizers
```

If the same LeakSanitizer environment refusal occurs, retain the original
report and replay only ASan:

```bash
mv byte-sanitizers.json byte-sanitizers-lsan-attempt.json
python3 byte-sanitizers-asan-replay.py
```
