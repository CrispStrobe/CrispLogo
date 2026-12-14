# Original hosted ACK and CrispLLVM receipts

[Workflow 49214207909](https://github.com/CrispStrobe/CrispLogo/actions/runs/49214207909)
completed successfully for PR #105. Both jobs were observed as
`completed` / `success`; their step states are retained in [jobs.json](jobs.json).

## Source identity

The PR head was `c64f7074b959754d553dac0ac2e3ec6c0a531329`. The workflow
checked out GitHub's synthetic merge
`b3ca03f754beb99c3820e15cb15ee778ce1c25e5`, whose parents are baseline
`26ea8d122f10953ce2fa0272ed431871cc6650c0` and that PR head. Both commits
have tree `4796bd8cb1b66730cb244c2a656689e237d31fae`, verified from the
fetched Git objects in [source-identity.json](source-identity.json).
The original reports retain the synthetic merge identity.

## Original artifacts

Each ZIP's size and SHA-256 were checked against GitHub's artifact metadata
before extracting its original files. The extracted bytes are unchanged.

| Artifact | GitHub ID | Bytes | SHA-256 |
| --- | ---: | ---: | --- |
| [ACK ZIP](crisplogo-ack-16718465792.zip) | 16718465792 | 4,693 | `b69566188be8df9240208c8dc5369ebe4e74ce1fd33b9a7edd171e484bddb407` |
| [CrispLLVM ZIP](crisplogo-crispllvm-16716984931.zip) | 16716984931 | 3,957 | `31a2ab4a994c7edbcc43bebeb039103675d7de370455f12965da93c0a029de36` |

[Artifact metadata](artifacts.json), [workflow status](workflow-run.json),
[ACK verification](ack-verification.json) and
[CrispLLVM verification](crispllvm-verification.json) preserve the checks
and per-member digests separately from the original reports.

## Results

- [CrispLLVM report](crispllvm/crispllvm.json): **17/17** required checks
  passed with released package **0.6.1**, adapter **0.8.0** and supplier
  source `3092ee5f34b8a6a2df91f9eff43df1aa3d7ce6c3`. The new
  `word-member` and `pfs-parent` cases executed as generated native C99 and
  as Wasm through the released runner. Their complete 17-line and 12-line
  transcripts match the independent expected fixture files. Fixture and
  qualification-script hashes match the integrated checkout.
- [ACK EM44/i386 report](ack/ack-em44-i386.json): both established compact
  fixtures produced the required observations on both targets.
- [ACK EM22 report](ack/ack-em22.json): all six established fixtures passed,
  including checked bounds, depth/underflow/product failures, measured
  stack/heap limits and execution without traps at the paired limits.
  The missing-runtime and mixed-memory-model negative controls also passed.
  The ACK supplier is `9314c7160650612a94a2ef047fa7de18faf96174`.

The ACK report's seven compiler-source hashes match the integrated checkout.
Both jobs record native `logoc` SHA-256
`5c27ae34924c9f92c312416364b7866f8331764817f15c9bfde2006cfc3f70bd`.
The [CrispLLVM job log](crispllvm-job-151400722472.log) and the explicitly
labelled [ACK qualification log excerpt](ack-qualification-log-excerpt.log)
retain execution and artifact-upload observations. The latter omits the
large preceding supplier build log; its bounds are recorded in
[excerpt metadata](ack-log-excerpt-metadata.json).

These are generated application/toolchain receipts. JavaScript and browser
acceptance have their separate reports, and word `MEMBER` remains outside
the compact C89/MCS-51 profiles.
