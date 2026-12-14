# Hosted native compiler package replay

[PR #104](https://github.com/CrispStrobe/CrispLogo/pull/104) merged as
`95c2a339d62579fe4b3010a4389e7ff45593183c` after the
[distribution workflow](https://github.com/CrispStrobe/CrispLogo/actions/runs/49210813041),
[host CI](https://github.com/CrispStrobe/CrispLogo/actions/runs/49210812938) and
[hexadecimal-provider workflow](https://github.com/CrispStrobe/CrispLogo/actions/runs/49210812962)
passed. The distribution artifact belongs to PR head
`1af2c05191273f1ab5e5d6926a8915fdc09be4ef`; GitHub tested merge
`56683ed57bf5b209b229eaf66084af9cb0e5d8b4`. The head, tested merge and final
merge share tree `6c3c33c17b7212d55398afda5ef6aa5d10a89bd9`.
The distributed compiler itself is built from its separately pinned
integrated source `d61cc85673d84bf5166a7f2f53dd5d7c0f408cef`.

Artifact `16715809013`, `logoc-linux-package-qualification`, was downloaded
and checked against GitHub's SHA-256
`ab00729e5584fdee7cbaf17c731bdf41930b780b4acdadce33c1f049e75505f2`.
Both rebuilt compiler archives and both full build receipts match their
committed versions byte for byte. All nine uploaded current build/link
records match the hashes in the [release receipt](../2026-12-14-logoc-linux/receipt.json).

The original [acceptance JSON](acceptance.json) and
[10-test output](tests.txt) are retained here. The JSON confirms 33 exact
source/profile comparisons, three interpreter-checked application runs,
and two positioned MCS-51 refusals with prior-output preservation.
The [verification record](verification.json) retains the run, artifact,
commit and per-file identities and the successful workflow conclusions.
Compiler/interpreter and host application executable hashes are the hosted
observations; compiler output and behavior match the local record.

The PR's separate standalone-browser workflow and firmware job were skipped
by their existing gates. The successful host job includes its existing Node
and Chromium export checks. MCS-51 here remains an emitted-C and host-execution
claim; firmware and physical hardware tasks are unchanged.
