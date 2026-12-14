#!/usr/bin/env python3
"""Independently compare PR 111 emissions and refusal atomicity with #109.

Run against clean, already-built native compilers. This script reads the
repository and writes only the selected evidence directory. Every invoked
compiler sees the same relative source/output names and an existing sentinel.
"""

import argparse
import ast
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile


SENTINEL = b"PREVIOUS COMPILER OUTPUT\nDo not replace after refusal.\n\x00\xff"
ARCHIVE_PATH = "docs/qualification/receipts/2026-12-04-mit-source/pico-logo-example-sources.zip"
PRIOR_REPORT = "docs/qualification/receipts/2026-12-14-butfirst-lput/local/compiler-emission-preservation.json"
COMPACT = ["tests/fixtures/compiler/compact-console.lgo", "tests/fixtures/compiler/unary-reporters.lgo"]


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def git(repo, *args):
    return subprocess.check_output(["git", "-C", str(repo), *args])


def source_inventory(repo, revision):
    names = git(repo, "ls-tree", "-r", "--name-only", revision, "compiler", "core/limits.h").decode().splitlines()
    return {name: sha256(git(repo, "show", f"{revision}:{name}")) for name in names}


def file_inventory(directory):
    return sorted(str(p.relative_to(directory)) for p in directory.rglob("*") if p.is_file())


def compile_one(binary, source_name, source, profile, directory):
    directory.mkdir(parents=True)
    source_path = directory / source_name
    source_path.parent.mkdir(parents=True, exist_ok=True)
    source_path.write_bytes(source)
    output_name = "generated.mjs" if profile == "js" else "generated.c"
    output = directory / output_name
    output.write_bytes(SENTINEL)
    expected_files = sorted([source_name, output_name])
    invocation = [str(binary), "--target", profile, source_name, "-o", output_name]
    result = subprocess.run(invocation, cwd=directory, capture_output=True, timeout=15)
    actual_files = file_inventory(directory)
    emitted = output.read_bytes() if output.is_file() else None
    record = {
        "exit_code": result.returncode,
        "stdout": result.stdout.decode("utf-8"),
        "stderr": result.stderr.decode("utf-8"),
        "output_file": str(output.relative_to(directory.parent.parent.parent)),
        "output_bytes": len(emitted) if emitted is not None else None,
        "output_sha256": sha256(emitted) if emitted is not None else None,
        "source_preserved": source_path.read_bytes() == source,
        "no_temporary_output_left": actual_files == expected_files,
        "unexpected_files": sorted(set(actual_files) - set(expected_files)),
    }
    if result.returncode == 1:
        record["previous_output_preserved"] = emitted == SENTINEL
    (directory / "stdout.bin").write_bytes(result.stdout)
    (directory / "stderr.txt").write_bytes(result.stderr)
    valid = (result.returncode in (0, 1) and not result.stdout and
             record["source_preserved"] and record["no_temporary_output_left"])
    if result.returncode == 0:
        valid = valid and not result.stderr and emitted is not None and emitted != SENTINEL
    else:
        valid = valid and emitted == SENTINEL and record["stderr"].startswith(source_name + ":")
    record["contract_passed"] = bool(valid)
    return record, emitted


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", required=True, type=Path)
    parser.add_argument("--baseline", required=True, type=Path)
    parser.add_argument("--candidate", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--baseline-ref", default="6ce78cc70016e96122fbc3f7feda36d518fdc058")
    parser.add_argument("--candidate-ref", default="1e34c1c322ffc6209d4af832d63a7692b28ba3f2")
    args = parser.parse_args()
    repo, baseline, candidate, output = (p.resolve() for p in [args.repo, args.baseline, args.candidate, args.output])
    output.mkdir(parents=True, exist_ok=True)
    (output / "cases").mkdir()
    baseline_ref = git(repo, "rev-parse", args.baseline_ref).decode().strip()
    candidate_ref = git(repo, "rev-parse", args.candidate_ref).decode().strip()
    compiler_hashes = {"baseline": sha256(baseline.read_bytes()), "candidate": sha256(candidate.read_bytes())}
    baseline_sources = source_inventory(repo, baseline_ref)
    candidate_sources = source_inventory(repo, candidate_ref)
    checkout_matches = {name: sha256((repo / name).read_bytes()) == digest
                        for name, digest in candidate_sources.items()}
    assert all(checkout_matches.values()), "Current production sources differ from the selected candidate"

    manifest_path = "scripts/package_device_image.py"
    manifest_bytes = (repo / manifest_path).read_bytes()
    assert manifest_bytes == git(repo, "show", f"{candidate_ref}:{manifest_path}")
    parsed = ast.parse(manifest_bytes.decode())
    manifest = next(ast.literal_eval(node.value) for node in parsed.body
                    if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "FILES"
                                                           for t in node.targets))
    archive = repo / ARCHIVE_PATH
    corpus = []
    reviewed = []
    with ZipFile(archive) as bundle:
        assert sorted(bundle.namelist()) == sorted(row[0] for row in manifest)
        for name, checkout_path, digest in manifest:
            data = bundle.read(name)
            assert sha256(data) == digest, f"Reviewed archive hash mismatch: {name}"
            checkout = (repo / checkout_path).read_bytes()
            assert checkout == data, f"Checkout source differs from archive bytes: {checkout_path}"
            reviewed.append({"source": name, "checkout_path": checkout_path, "bytes": len(data),
                             "sha256": digest, "reviewed_digest_verified": True,
                             "checkout_matches_archive": True})
            if name != "LICENSE":
                corpus.extend(("reviewed-archive", name, profile, data) for profile in ("c99", "js", "c89"))
    assert len(corpus) == 33
    for name in COMPACT:
        data = (repo / name).read_bytes()
        assert data == git(repo, "show", f"{baseline_ref}:{name}") == git(repo, "show", f"{candidate_ref}:{name}")
        corpus.append(("compact-fixture", name, "c89", data))

    # The source itself supplies the newly reached pfs literal. All three
    # profiles parse the whole source before applying target restrictions.
    pfs = next(data for _, name, _, data in corpus if name == "pfs")
    pfs_line = pfs.decode().splitlines()[130]
    assert pfs_line.startswith('  make "s lput "|') and pfs_line.endswith('| :s')
    pfs_literal = pfs_line[15:-3]
    assert "…" in pfs_literal
    advances = {
        "pfs": (
            "pfs:97:20: parenthesized primitive calls are outside the compiler pilot (http.element)\n",
            f"pfs:131:16: escaped or non-ASCII words are outside the compiler pilot ({pfs_literal})\n",
        ),
        "samples/webturtle": (
            "samples/webturtle:17:7: parenthesized primitive calls are outside the compiler pilot (http.element)\n",
            "samples/webturtle:36:13: unsupported or unknown procedure (http.path)\n",
        ),
    }
    rows = []
    for corpus_name, name, profile, data in corpus:
        case_dir = output / "cases" / f"{profile}--{name.replace('/', '__')}"
        before, before_bytes = compile_one(baseline, name, data, profile, case_dir / "baseline")
        after, after_bytes = compile_one(candidate, name, data, profile, case_dir / "candidate")
        classification = "unexpected-change"
        if not (before["contract_passed"] and after["contract_passed"]):
            classification = "unexpected-compiler-contract"
        elif before["exit_code"] == after["exit_code"] == 0 and before_bytes == after_bytes:
            classification = "byte-identical-output"
        elif before["exit_code"] == after["exit_code"] == 1:
            if before["stderr"] == after["stderr"]:
                classification = "unchanged-refusal"
            elif name in advances and (before["stderr"], after["stderr"]) == advances[name]:
                classification = "expected-http-element-front-end-advance"
        rows.append({"source": name, "profile": profile, "corpus": corpus_name,
                     "source_bytes": len(data), "source_sha256": sha256(data),
                     "baseline": before, "candidate": after, "classification": classification})

    sources_unchanged = all(sha256((repo / name).read_bytes()) == digest for name, digest in candidate_sources.items())
    binaries_unchanged = compiler_hashes == {"baseline": sha256(baseline.read_bytes()), "candidate": sha256(candidate.read_bytes())}
    assert sources_unchanged and binaries_unchanged, "Inputs changed while the audit was running"
    prior = json.loads((repo / PRIOR_REPORT).read_text())
    summary = dict(Counter(row["classification"] for row in rows))
    unexpected = sum(count for name, count in summary.items() if name.startswith("unexpected"))
    report = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "script_sha256": sha256(Path(__file__).read_bytes()),
        "command": [sys.executable, *sys.argv],
        "baseline_revision": baseline_ref,
        "candidate_revision": candidate_ref,
        "baseline_tree": git(repo, "rev-parse", baseline_ref + "^{tree}").decode().strip(),
        "candidate_tree": git(repo, "rev-parse", candidate_ref + "^{tree}").decode().strip(),
        "compiler_sha256": compiler_hashes,
        "baseline_binary_matches_retained_109_compiler": compiler_hashes["baseline"] == prior["candidate_compiler_sha256"],
        "baseline_source_hashes": baseline_sources,
        "candidate_source_hashes": candidate_sources,
        "candidate_checkout_sources_match_commit": all(checkout_matches.values()),
        "inputs_unchanged_during_audit": sources_unchanged and binaries_unchanged,
        "archive_sha256": sha256(archive.read_bytes()),
        "reviewed_manifest_sha256": sha256(manifest_bytes),
        "reviewed_sources": reviewed,
        "sentinel_sha256": sha256(SENTINEL),
        "rows": rows,
        "summary": summary,
        "archive_admission": {profile: sum(row["candidate"]["exit_code"] == 0 for row in rows
                                           if row["corpus"] == "reviewed-archive" and row["profile"] == profile)
                              for profile in ("c99", "js", "c89")},
        "compiler_invocations": len(rows) * 2,
        "refusal_atomicity_checks": sum(run["exit_code"] == 1 for row in rows for run in (row["baseline"], row["candidate"])),
        "unexpected": unexpected,
    }
    (output / "report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n")
    print(json.dumps({key: report[key] for key in ["summary", "archive_admission", "compiler_invocations",
                                                  "refusal_atomicity_checks", "unexpected"]}, indent=2))
    return 1 if unexpected else 0


if __name__ == "__main__":
    raise SystemExit(main())
