# CL11.18/19 original qualification evidence

See the [qualification record](../../2026-12-14-utf8-page-rows.md) for the
behavioral contract, test results, identities and limitations. Implementation
PR #113 merged as `dcd7e2b1a11ac3a205bacbe9b6eb6cbfba449673` with tree
`37aba34a579cfa7e6ca0593e7176b564b3cd586e`.

- `local/` retains native/worker/browser logs and reports, source audits and
  the exact supplemental Emscripten 3.1.64 compiler archive.
- `independent/` retains the 35-case emission audit and focused B130 memory
  checks. The two compressed case archives preserve source and raw output
  bytes; `archive-inventory.json` identifies them. Initial timing/cache and
  LeakSanitizer environment failures remain visible in their own receipts.
- `hosted/browser/` retains the original successful Actions artifact, all
  extracted members, the exact Emscripten 4.0.23 compiler archive and its
  verification record. `hosted/native/` retains the completed native job log
  and verified counts. Large native/SDL artifact binaries were not downloaded.
- `hosted/toolchains/` and `hosted/desktop/` retain original artifacts, reports,
  metadata snapshots and completed-job logs. The corresponding
  `hosted/verification.json` reports five qualified desktop hosts and the
  unexecuted Apple Silicon job. `hosted/suppliers/` retains all four successful
  supplier run/job metadata sets. Queued or skipped jobs supply no results.
- `hosted/consumer/` records the separately observed Brickwright pins. None
  was updated by this work.
- `scoping/` retains a small native probe for the next unchanged upload-UI
  helper and the current full-source refusal. Its generated executable is
  omitted; source, output and hashes are preserved. This probe does not
  complete the cross-target CL11.20 milestone.

Original reports contain the execution paths and timestamps of the runners
that produced them. JSON summaries are accompanied by their original logs
or artifact members. The evidence manifest lists every retained file's byte
length and SHA-256; it excludes itself. No hosted result is inferred from a
local run, and the same-tree synthetic merge is distinguished from the PR head.
