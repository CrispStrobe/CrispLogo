# PR 113 hosted qualification collection

**available receipts verified; explicit gaps remain.** Observed 2026-12-14T10:30:08.988687+00:00.

Published head `e84cfffcc8bee771185268044e9db4dbe63d7f97` and tested local commit `1da1ba1ee613f0601ed4ce280f9b6dbbf2c6b2ca` share tree `37aba34a579cfa7e6ca0593e7176b564b3cd586e`. Toolchain source commits are checked against the same tree before their receipts are accepted.

## Preserved results

| Route | Verified results |
| --- | --- |
| Desktop | 5/6 hosts; 81 application observations; 37 driver observations; 41 ABI binaries |
| Released CrispLLVM | 51/51 outcomes; 50 exact native/WASI comparisons; three raw-byte fixtures and 12 row boundaries; one refusal preserving previous output |
| ACK | Six EM22 cases; two EM44 and two i386 executions; mixed-model and omitted-startup rejection controls |

Desktop qualification covers the existing four-program corpus. Its stdout/stderr comparisons allow platform CRLF differences; inputs and all other observation fields remain exact. The new UTF-8/row fixtures are directly covered by the released CrispLLVM receipt.

## Remaining cells

| Job | Observed state | Runner labels |
| --- | --- | --- |
| Execute transferred C99 and native logoc on Apple Silicon | queued | macos-15 |

These observations remain explicit qualification gaps; completed receipts are preserved independently. No rerun or cancellation was requested.

## Original artifact identities

| Original archive | Bytes | SHA-256 |
| --- | ---: | --- |
| `desktop/desktop-generated-c99.zip` | 49048 | `712192eeffca058e186763b5246cf25d11f69939ebb7ac2a9730e7528e268d61` |
| `desktop/desktop-linux-receipts.zip` | 4089 | `0c5e0913358ab9c5cd38de049d22759921b589d0541a14062e4e6d2b6459a4c0` |
| `desktop/desktop-macos-x86_64-receipts.zip` | 7261 | `8f1861331ba7c170a9cc412709ee433f00f262d315b76ee0ef9155d104bf988d` |
| `desktop/desktop-windows-arm64-receipts.zip` | 9633 | `d4b93df7fdc5ba580d17d9e093d1a66a699f26035fbf3e8616e0ecc4e99e8e9e` |
| `desktop/desktop-windows-x64-receipts.zip` | 9675 | `474eef28469f4402f355e4458ae99040d302e546d5aa8edcef33f25d548e5536` |
| `desktop/desktop-linux-arm64-receipts.zip` | 7164 | `94937d2530379eda3b7c9e017fc330cc9140007dc1251c9b22da0dc3bc28df2e` |
| `toolchains/crisplogo-crispllvm-a68a5abbcbf09682fa00ae07c6ee997ec3060c00.zip` | 12413 | `e01aad4420e880200aedcae39b1f0f44daa6c73b670ca40ba9afb6bb37158ee9` |
| `toolchains/crisplogo-ack-a68a5abbcbf09682fa00ae07c6ee997ec3060c00.zip` | 4693 | `902030edbfb1e7477b5f93dfd04c0a6404225b4a8ff93a5f563f25257aaf2bd6` |

8 original ZIPs are retained. GitHub sizes and SHA-256 digests were verified before extraction; exact extracted member hashes are in artifact-inventory.json. Raw run, jobs, and artifact API metadata are retained for each observation. verification.json records the metadata files used for this assessment.

## Supplier pins

- CrispLLVM release: `0.6.1`.
- CrispLLVM archive SHA-256: `67b42b0f7b1151ef65936c572721d9c8b9358fe3ef4592053cbe106125a03966`.
- CrispLLVM manifest SHA-256: `3165971c11cc11074bc7c68db43978ad981bf5d6e400a19de6e99c1dbb53da55`.
- ACK revision: `9314c7160650612a94a2ef047fa7de18faf96174`.

Verification uses the tested Git tree and preserved originals. It performs no remote mutation or root source edit.
