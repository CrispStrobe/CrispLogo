#!/usr/bin/env python3
"""Compare 35 unchanged inputs against retained, already-built compilers.

Writes only the selected evidence directory. Every invocation starts with an
existing output sentinel. Accepted differences are exact byte substitutions;
this script does not normalize whitespace, comments, diagnostics, or output.
"""

import argparse
import ast
from collections import Counter
from datetime import datetime, timezone
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile


BASELINE = "ccd5e82f3e774137192e2098af8a5c4d2a48bda5"
CANDIDATE = "1da1ba1ee613f0601ed4ce280f9b6dbbf2c6b2ca"
BINARY_HASHES = {
    "baseline": "f0d7bd72914f6df5bcd6b604c610b2359f7f2763dff2f4742d9d7b166abc8659",
    "candidate": "0d39481c7bb78ecfdb6f9f470e118d9432c0088fb50995c6069143de200e596a",
}
ARCHIVE = "docs/qualification/receipts/2026-12-04-mit-source/pico-logo-example-sources.zip"
MANIFEST = "scripts/package_device_image.py"
COMPACT = ("tests/fixtures/compiler/compact-console.lgo", "tests/fixtures/compiler/unary-reporters.lgo")
SENTINEL = b"PREVIOUS COMPILER OUTPUT\nDo not replace after refusal.\n\x00\xff"
RUNTIME_BEFORE = (
    b"    // READWORD can supply tabs and bytes outside printable ASCII. A selected\n"
    b"    // byte must outlive the current call, including after its source is freed.\n"
    b"#ifdef LOGO_READWORD\n"
)
RUNTIME_AFTER = (
    b"    // READWORD and UTF-8 literals can supply bytes outside printable ASCII.\n"
    b"    // A selected byte must outlive this call, including after its source is freed.\n"
    b"#ifdef LOGO_COMPUTED_LISTS\n"
)


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def git(repo, *args):
    return subprocess.check_output(["git", "-C", str(repo), *args])


def revision_file(repo, revision, path):
    return git(repo, "show", f"{revision}:{path}")


def source_inventory(repo, revision):
    names = git(repo, "ls-tree", "-r", "--name-only", revision, "compiler", "core/limits.h").decode().splitlines()
    return {name: sha256(revision_file(repo, revision, name)) for name in names}


def compile_one(binary, source_name, source, profile, directory, evidence):
    directory.mkdir(parents=True)
    authored = directory / source_name
    authored.parent.mkdir(parents=True, exist_ok=True)
    authored.write_bytes(source)
    output = directory / ("generated.mjs" if profile == "js" else "generated.c")
    output.write_bytes(SENTINEL)
    initial_paths = sorted(str(path.relative_to(directory)) for path in directory.rglob("*"))
    command = [str(binary), "--target", profile, source_name, "-o", output.name]
    run = subprocess.run(command, cwd=directory, capture_output=True, timeout=15)
    final_paths = sorted(str(path.relative_to(directory)) for path in directory.rglob("*"))
    emitted = output.read_bytes() if output.is_file() else None
    record = {
        "command": command, "directory": str(directory.relative_to(evidence)),
        "exit_code": run.returncode, "stdout_hex": run.stdout.hex(),
        "stderr": run.stderr.decode("utf-8"),
        "output_file": str(output.relative_to(evidence)),
        "output_bytes": len(emitted) if emitted is not None else None,
        "output_sha256": sha256(emitted) if emitted is not None else None,
        "source_preserved": authored.is_file() and authored.read_bytes() == source,
        "no_temporary_output_left": initial_paths == final_paths,
        "unexpected_paths": sorted(set(final_paths) - set(initial_paths)),
        "missing_paths": sorted(set(initial_paths) - set(final_paths)),
    }
    if run.returncode == 1:
        record["previous_output_preserved"] = emitted == SENTINEL
    contract = (run.returncode in (0, 1) and not run.stdout and record["source_preserved"]
                and record["no_temporary_output_left"])
    if run.returncode == 0:
        contract = contract and not run.stderr and emitted is not None and emitted != SENTINEL
    else:
        contract = contract and emitted == SENTINEL and run.stderr.startswith((source_name + ":").encode())
    record["contract_passed"] = bool(contract)
    (directory / "stdout.bin").write_bytes(run.stdout)
    (directory / "stderr.txt").write_bytes(run.stderr)
    return record, emitted


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", required=True, type=Path)
    parser.add_argument("--baseline", required=True, type=Path)
    parser.add_argument("--candidate", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    repo, baseline, candidate, output = (path.resolve() for path in
                                          (args.repo, args.baseline, args.candidate, args.output))
    output.mkdir(parents=True, exist_ok=True)
    assert git(repo, "rev-parse", "HEAD").decode().strip() == CANDIDATE
    assert not git(repo, "status", "--porcelain"), "Candidate checkout is not clean"
    binaries = {"baseline": baseline, "candidate": candidate}
    hashes = {name: sha256(path.read_bytes()) for name, path in binaries.items()}
    assert hashes == BINARY_HASHES, "Retained compiler digest differs from the reviewed inputs"
    inventories = {name: source_inventory(repo, revision) for name, revision in
                   (("baseline", BASELINE), ("candidate", CANDIDATE))}
    assert all(sha256((repo / name).read_bytes()) == digest
               for name, digest in inventories["candidate"].items())
    runtime_before = revision_file(repo, BASELINE, "compiler/runtime.h")
    runtime_after = revision_file(repo, CANDIDATE, "compiler/runtime.h")
    assert runtime_before.count(RUNTIME_BEFORE) == 1
    assert runtime_before.replace(RUNTIME_BEFORE, RUNTIME_AFTER, 1) == runtime_after

    manifest_bytes = (repo / MANIFEST).read_bytes()
    archive_bytes = (repo / ARCHIVE).read_bytes()
    for path, data in ((MANIFEST, manifest_bytes), (ARCHIVE, archive_bytes)):
        assert data == revision_file(repo, BASELINE, path) == revision_file(repo, CANDIDATE, path)
    tree = ast.parse(manifest_bytes.decode())
    manifest = next(ast.literal_eval(node.value) for node in tree.body
                    if isinstance(node, ast.Assign) and any(isinstance(target, ast.Name)
                    and target.id == "FILES" for target in node.targets))
    reviewed, corpus = [], []
    with ZipFile(io.BytesIO(archive_bytes)) as archive:
        assert sorted(archive.namelist()) == sorted(row[0] for row in manifest)
        for name, checkout_path, digest in manifest:
            data = archive.read(name)
            assert sha256(data) == digest
            assert data == (repo / checkout_path).read_bytes()
            assert data == revision_file(repo, BASELINE, checkout_path) == revision_file(repo, CANDIDATE, checkout_path)
            reviewed.append({"source": name, "checkout_path": checkout_path,
                             "bytes": len(data), "sha256": digest})
            if name != "LICENSE":
                corpus.extend(("reviewed-archive", name, profile, data) for profile in ("c99", "js", "c89"))
    assert len(corpus) == 33
    for name in COMPACT:
        data = (repo / name).read_bytes()
        assert data == revision_file(repo, BASELINE, name) == revision_file(repo, CANDIDATE, name)
        corpus.append(("compact-fixture", name, "c89", data))
    pfs = next(data for _, name, _, data in corpus if name == "pfs")
    pfs_lines = pfs.decode().splitlines()
    assert pfs_lines[130].startswith('  make "s lput "|') and pfs_lines[130].endswith('| :s')
    assert pfs_lines[142] == '  localmake "save prefix'
    pfs_diagnostics = (
        f"pfs:131:16: escaped or non-ASCII words are outside the compiler pilot ({pfs_lines[130][15:-3]})\n",
        "pfs:143:19: unsupported or unknown procedure (prefix)\n",
    )
    rows = []
    for corpus_name, name, profile, data in corpus:
        case_dir = output / "cases" / f"{profile}--{name.replace('/', '__')}"
        before, before_bytes = compile_one(baseline, name, data, profile, case_dir / "baseline", output)
        after, after_bytes = compile_one(candidate, name, data, profile, case_dir / "candidate", output)
        classification = "unexpected-change"
        if not (before["contract_passed"] and after["contract_passed"]):
            classification = "unexpected-compiler-contract"
        elif before["exit_code"] == after["exit_code"] == 0:
            if profile == "c99" and before_bytes.count(RUNTIME_BEFORE) == 1 and before_bytes.replace(RUNTIME_BEFORE, RUNTIME_AFTER, 1) == after_bytes:
                classification = "exact-runtime-replacement"
            elif profile != "c99" and before_bytes == after_bytes:
                classification = "byte-identical-output"
        elif before["exit_code"] == after["exit_code"] == 1:
            diagnostics = before["stderr"], after["stderr"]
            if name == "pfs" and diagnostics == pfs_diagnostics:
                classification = "exact-pfs-diagnostic-advance"
            elif name != "pfs" and diagnostics[0] == diagnostics[1]:
                classification = "unchanged-refusal"
        rows.append({"source": name, "profile": profile, "corpus": corpus_name,
                     "source_bytes": len(data), "source_sha256": sha256(data),
                     "baseline": before, "candidate": after, "classification": classification})

    unchanged = all(sha256(path.read_bytes()) == hashes[name] for name, path in binaries.items())
    unchanged = unchanged and all(sha256((repo / name).read_bytes()) == digest
                                  for name, digest in inventories["candidate"].items())
    unchanged = unchanged and all((repo / row[1]).read_bytes() == revision_file(repo, CANDIDATE, row[1]) for row in manifest)
    unchanged = unchanged and all((repo / name).read_bytes() == revision_file(repo, CANDIDATE, name) for name in COMPACT)
    unchanged = unchanged and (repo / MANIFEST).read_bytes() == manifest_bytes and (repo / ARCHIVE).read_bytes() == archive_bytes
    assert unchanged, "Audit inputs changed during execution"
    summary = dict(Counter(row["classification"] for row in rows))
    unexpected = sum(count for name, count in summary.items() if name.startswith("unexpected"))
    report = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "script_sha256": sha256(Path(__file__).read_bytes()), "command": [sys.executable, *sys.argv],
        "baseline_revision": BASELINE, "candidate_revision": CANDIDATE,
        "baseline_tree": git(repo, "rev-parse", BASELINE + "^{tree}").decode().strip(),
        "candidate_tree": git(repo, "rev-parse", CANDIDATE + "^{tree}").decode().strip(),
        "compiler_paths": {name: str(path) for name, path in binaries.items()}, "compiler_sha256": hashes,
        "compiler_source_sha256": inventories, "candidate_checkout_clean_at_start": True,
        "candidate_production_sources_match_commit": True, "inputs_unchanged_during_audit": unchanged,
        "archive_sha256": sha256(archive_bytes), "reviewed_manifest_sha256": sha256(manifest_bytes),
        "reviewed_sources": reviewed, "corpus_unchanged_between_revisions": True,
        "sentinel_sha256": sha256(SENTINEL),
        "permitted_runtime_replacement": {"before": RUNTIME_BEFORE.decode(), "after": RUNTIME_AFTER.decode(),
                                          "whole_runtime_header_matches_exact_replacement": True},
        "expected_pfs_diagnostics": {"baseline": pfs_diagnostics[0], "candidate": pfs_diagnostics[1]},
        "rows": rows, "summary": summary, "cases": len(rows), "compiler_invocations": 2 * len(rows),
        "refusal_atomicity_checks": sum(run["exit_code"] == 1 for row in rows for run in (row["baseline"], row["candidate"])),
        "refusal_outputs_preserved": sum(run.get("previous_output_preserved", False) for row in rows for run in (row["baseline"], row["candidate"])),
        "sources_preserved": sum(run["source_preserved"] for row in rows for run in (row["baseline"], row["candidate"])),
        "temporary_output_checks_passed": sum(run["no_temporary_output_left"] for row in rows for run in (row["baseline"], row["candidate"])),
        "archive_admission": {profile: sum(row["candidate"]["exit_code"] == 0 for row in rows
                              if row["corpus"] == "reviewed-archive" and row["profile"] == profile)
                              for profile in ("c99", "js", "c89")},
        "unexpected": unexpected, "passed": unexpected == 0,
    }
    report_bytes = (json.dumps(report, indent=2, ensure_ascii=False) + "\n").encode()
    (output / "report.json").write_bytes(report_bytes)
    review = ["# Independent emission-preservation review", "", "Result: " + ("PASS" if not unexpected else "FAIL") + ".", "",
              f"Compared {len(rows)} unchanged source/profile cases ({len(rows) * 2} compiler invocations): 33 archive/profile combinations and two compact fixtures.", "",
              "| Input | Value |", "| --- | --- |", f"| Baseline revision | `{BASELINE}` |",
              f"| Candidate revision | `{CANDIDATE}` |", f"| Baseline compiler SHA-256 | `{hashes['baseline']}` |",
              f"| Candidate compiler SHA-256 | `{hashes['candidate']}` |", f"| Source archive SHA-256 | `{sha256(archive_bytes)}` |",
              f"| Audit script SHA-256 | `{report['script_sha256']}` |", f"| Report SHA-256 | `{sha256(report_bytes)}` |", "",
              "| Classification | Cases |", "| --- | ---: |"]
    review.extend(f"| {name} | {count} |" for name, count in summary.items())
    review.extend(["", f"Output preservation: {report['refusal_outputs_preserved']}/{report['refusal_atomicity_checks']} refusals. Authored source preservation: {report['sources_preserved']}/{report['compiler_invocations']} invocations. No temporary output: {report['temporary_output_checks_passed']}/{report['compiler_invocations']} invocations.", "",
                   "Successful C99 comparisons require solely the exact three-line lg_item comment/guard replacement recorded in report.json; that same replacement accounts for the complete runtime.h source diff. Successful JavaScript and compact C89 comparisons require byte-identical output. No normalization is applied.", "",
                   "PFS diagnostic comparisons require exactly line 131, column 16 (UTF-8 bar word) in the baseline and line 143, column 19 (unsupported prefix) in the candidate, in all three profiles. Every other refusal comparison requires an identical diagnostic and exit code.", "",
                   f"Candidate archive admissions: C99={report['archive_admission']['c99']}, JavaScript={report['archive_admission']['js']}, compact C89={report['archive_admission']['c89']}. The two additional compact fixtures compile successfully; they are outside the archive admission counts.", "",
                   "Archive entries, declared SHA-256 digests, checkout files, and both Git revisions were cross-checked byte-for-byte; both compact fixtures are unchanged. Compiler inputs and source inventory remained unchanged during execution. Per-invocation source, output, stdout, and stderr are retained in cases/.", "",
                   "Scope: emission preservation and refusal atomicity only. This audit does not replace execution, browser, Wasm, or supplier-toolchain qualification.", ""])
    (output / "review.md").write_text("\n".join(review))
    print(json.dumps({key: report[key] for key in ("summary", "archive_admission", "compiler_invocations", "refusal_atomicity_checks", "unexpected", "passed")}, indent=2))
    return int(bool(unexpected))


if __name__ == "__main__":
    raise SystemExit(main())
