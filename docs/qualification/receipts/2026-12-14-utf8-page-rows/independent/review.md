# Independent emission-preservation review

Result: PASS.

Compared 35 unchanged source/profile cases (70 compiler invocations): 33 archive/profile combinations and two compact fixtures.

| Input | Value |
| --- | --- |
| Baseline revision | `ccd5e82f3e774137192e2098af8a5c4d2a48bda5` |
| Candidate revision | `1da1ba1ee613f0601ed4ce280f9b6dbbf2c6b2ca` |
| Baseline compiler SHA-256 | `f0d7bd72914f6df5bcd6b604c610b2359f7f2763dff2f4742d9d7b166abc8659` |
| Candidate compiler SHA-256 | `0d39481c7bb78ecfdb6f9f470e118d9432c0088fb50995c6069143de200e596a` |
| Source archive SHA-256 | `00b2899c94de48cd295b294b287e5a8d55510a7fe7ba0bbd2d1608a5011fe130` |
| Audit script SHA-256 | `1320a858efe563186a64b651bf9e728d3b402ce70a2f3cc684c29cde7034ce06` |
| Report SHA-256 | `532d19dfd8c1c94a039915f13a7ec6629a311573092475393c8f7c8aca42ac13` |

| Classification | Cases |
| --- | ---: |
| unchanged-refusal | 20 |
| exact-runtime-replacement | 5 |
| byte-identical-output | 7 |
| exact-pfs-diagnostic-advance | 3 |

Output preservation: 46/46 refusals. Authored source preservation: 70/70 invocations. No temporary output: 70/70 invocations.

Successful C99 comparisons require solely the exact three-line lg_item comment/guard replacement recorded in report.json; that same replacement accounts for the complete runtime.h source diff. Successful JavaScript and compact C89 comparisons require byte-identical output. No normalization is applied.

PFS diagnostic comparisons require exactly line 131, column 16 (UTF-8 bar word) in the baseline and line 143, column 19 (unsupported prefix) in the candidate, in all three profiles. Every other refusal comparison requires an identical diagnostic and exit code.

Candidate archive admissions: C99=5, JavaScript=5, compact C89=0. The two additional compact fixtures compile successfully; they are outside the archive admission counts.

Archive entries, declared SHA-256 digests, checkout files, and both Git revisions were cross-checked byte-for-byte; both compact fixtures are unchanged. Compiler inputs and source inventory remained unchanged during execution. Per-invocation source, output, stdout, and stderr are retained in cases/.

Scope: emission preservation and refusal atomicity only. This audit does not replace execution, browser, Wasm, or supplier-toolchain qualification.
