#!/usr/bin/env python3
"""Independent archived-source emission/refusal comparison for CL10.16/CL11.16."""
import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import tempfile
from zipfile import ZipFile


def sha(data):
    return hashlib.sha256(data).hexdigest()


def source_hashes(repo, ref=None):
    paths = sorted(repo.glob("compiler/*")) + [repo / "core/limits.h"]
    result = {}
    for path in paths:
        if not path.is_file():
            continue
        name = path.relative_to(repo).as_posix()
        data = (subprocess.check_output(["git", "show", f"{ref}:{name}"], cwd=repo)
                if ref else path.read_bytes())
        result[name] = sha(data)
    return result


def compile_one(compiler, source, data, profile, destination):
    sentinel = b"previous-output\x00\xff\nMUST SURVIVE REJECTION\n"
    with tempfile.TemporaryDirectory(prefix="tail-lput-compare-") as temporary:
        work = Path(temporary)
        path = work / source
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        output = work / ("generated.mjs" if profile == "js" else "generated.c")
        output.write_bytes(sentinel)
        expected = {p.relative_to(work).as_posix() for p in work.rglob("*") if p.is_file()}
        process = subprocess.run([compiler, "--target", profile, source, "-o", output.name],
                                 cwd=work, capture_output=True, timeout=15)
        actual = {p.relative_to(work).as_posix() for p in work.rglob("*") if p.is_file()}
        record = {
            "exit_code": process.returncode,
            "stdout": process.stdout.decode("utf8"),
            "stderr": process.stderr.decode("utf8"),
            "no_temporary_output_left": actual == expected,
        }
        assert actual == expected, (source, profile, actual - expected)
        produced = output.read_bytes()
        assert not process.stdout, (source, profile, process.stdout)
        if process.returncode == 0:
            assert not process.stderr and produced != sentinel
            record.update(bytes=len(produced), sha256=sha(produced))
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(produced)
        else:
            assert process.returncode == 1, (source, profile, process.returncode, process.stderr)
            assert process.stderr.startswith((source + ":").encode()), process.stderr
            record["previous_output_preserved"] = produced == sentinel
            assert record["previous_output_preserved"], (source, profile)
            produced = None
        return record, produced


def classify(source, profile, baseline, candidate, base_bytes, new_bytes, runtime_additions):
    if baseline == candidate:
        return "unchanged-refusal" if baseline["exit_code"] else "byte-identical-output"
    if not baseline["exit_code"] and not candidate["exit_code"]:
        marker = b"\nconst numericWords = new Map([\n" if profile == "js" else b"\n/* Logo program */\n"
        if base_bytes.count(marker) == 1 and new_bytes.count(marker) == 1:
            old_program = base_bytes.split(marker, 1)[1]
            new_program = new_bytes.split(marker, 1)[1]
            addition = runtime_additions.get(profile)
            if old_program == new_program and addition and new_bytes.count(addition) == 1 and new_bytes.replace(addition, b"", 1) == base_bytes:
                candidate["program_emission_sha256"] = sha(new_program)
                baseline["program_emission_sha256"] = sha(old_program)
                candidate["only_added_runtime_block_sha256"] = sha(addition)
                return "expected-runtime-only-change"
    if source == "startup" and profile == "js":
        if baseline["stderr"] == "startup:39:19: butfirst is outside the JavaScript profile\n" and candidate["exit_code"] == 0:
            return "expected-startup-admission"
    if source == "pfs" and baseline["stderr"] == "pfs:82:11: unsupported or unknown procedure (lput)\n":
        if candidate["stderr"] == "pfs:97:20: parenthesized primitive calls are outside the compiler pilot (http.element)\n":
            return "expected-pfs-lput-advancement"
    return "UNEXPECTED"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--baseline", type=Path, required=True)
    parser.add_argument("--candidate", type=Path)
    parser.add_argument("--baseline-ref", default="28557a3849e7ff4f14a741f663fb2b8401d7017d")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    repo = args.repo.resolve()
    spec = importlib.util.spec_from_file_location("package_device_image", repo / "scripts/package_device_image.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    archive_path = repo / "docs/qualification/receipts/2026-12-04-mit-source/pico-logo-example-sources.zip"
    report = {
        "baseline_revision": args.baseline_ref,
        "baseline_compiler_sha256": sha(args.baseline.read_bytes()),
        "archive_sha256": sha(archive_path.read_bytes()),
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "baseline_source_hashes": source_hashes(repo, args.baseline_ref),
        "rows": [],
    }
    if args.candidate:
        report["candidate_compiler_sha256"] = sha(args.candidate.read_bytes())
        report["candidate_source_hashes"] = source_hashes(repo)
    runtime_additions = {}
    if args.candidate:
        for profile, path, start, end in (
            ("c99", "compiler/sequence_runtime.h", b"LG_INLINE LgValue lg_lput(", b"LG_INLINE LgValue lg_reverse("),
            ("js", "compiler/js_runtime.mjs", b'            case "butfirst":\n', b'            case "reverse":\n'),
        ):
            data = (repo / path).read_bytes()
            begin = data.index(start)
            runtime_additions[profile] = data[begin:data.index(end, begin)]
    cases = []
    with ZipFile(archive_path) as bundle:
        for name, _, expected in module.FILES:
            if name == "LICENSE":
                continue
            data = bundle.read(name)
            assert sha(data) == expected, name
            for profile in ("c99", "c89", "js"):
                cases.append((name, profile, data, "reviewed-archive"))
    for name in ("compact-console.lgo", "unary-reporters.lgo"):
        source = "tests/fixtures/compiler/" + name
        cases.append((source, "c89", (repo / source).read_bytes(), "compact-fixture"))
    output_root = args.output.resolve().parent / "emission-outputs"
    for source, profile, data, corpus in cases:
        filename = source.replace("/", "_") + "." + profile
        row = dict(source=source, profile=profile, corpus=corpus, source_sha256=sha(data))
        row["baseline"], baseline_bytes = compile_one(str(args.baseline.resolve()), source, data,
                                                     profile, output_root / "baseline" / filename)
        if args.candidate:
            row["candidate"], candidate_bytes = compile_one(str(args.candidate.resolve()), source, data,
                                                           profile, output_root / "candidate" / filename)
            row["classification"] = classify(source, profile, row["baseline"], row["candidate"],
                                              baseline_bytes, candidate_bytes, runtime_additions)
        report["rows"].append(row)
    if args.candidate:
        report["summary"] = dict(Counter(row["classification"] for row in report["rows"]))
        report["unexpected"] = report["summary"].get("UNEXPECTED", 0)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({key: report[key] for key in ("summary", "unexpected") if key in report}, indent=2))
    raise SystemExit(bool(report.get("unexpected")))


if __name__ == "__main__":
    main()
