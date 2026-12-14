#!/usr/bin/env python3
"""Compare a relocated Linux compiler package with independent native tools."""
# Copyright 2026 Pico Logo fork contributors. See LICENSE (MIT).

import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import zipfile

from package_device_image import FILES, ROOT
from package_logoc_linux import CURRENT_RELEASE, RECEIPTS


RELEASE = RECEIPTS / f"{CURRENT_RELEASE}-logoc-linux"
ARCHIVE = RELEASE / "logoc-linux-x86_64.zip"
SOURCES = ROOT / "docs/qualification/receipts/2026-12-04-mit-source/pico-logo-example-sources.zip"
ADMITTED = {
    "c89": set(),
    "c99": {"games/parcel", "samples/hello", "samples/square", "samples/stars", "startup"},
    "js": {"games/parcel", "samples/hello", "samples/square", "samples/stars"},
}
DIAGNOSTICS = {
    ("samples/hello", "c89"): "samples/hello:3:7: a literal list is outside the compact C89 profile\n",
    ("pfs", "c99"): "pfs:43:23: unsupported or unknown procedure (member)\n",
    ("startup", "js"): "startup:35:8: before? is outside the JavaScript profile\n",
}
MCS51_SOURCE = b'''to first.input
  print "first
  output -7
end
to second.input
  print "second
  output 3
end
to show.result :left :right
  localmake "value (remainder (:left - :right) 3)
  forever [
    make "value (1 + :value)
    ifelse :value = 1 [print "done stop] [print "next]
  ]
end
show.result first.input second.input
'''
SENTINEL = b"previous successful application\n"


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def run(command, cwd):
    return subprocess.run(command, cwd=cwd, stdin=subprocess.DEVNULL, capture_output=True,
                          env={"LC_ALL": "C", "PATH": os.defpath}, timeout=30)


def observation(result):
    return {"status": result.returncode, "stdout": result.stdout.decode("utf-8"),
            "stderr": result.stderr.decode("utf-8")}


def compare(compilers, project, source, target, admitted, diagnostic=None):
    """Use identical source/output arguments, including an existing destination."""
    output = project / ("program.mjs" if target == "js" else "program.c")
    results = []
    for compiler in compilers:
        output.write_bytes(SENTINEL)
        before = set(project.iterdir())
        result = run([compiler, "--target", target, source, "-o", output.name], project)
        data = output.read_bytes()
        require(set(project.iterdir()) == before, f"{source}/{target}: temporary output left behind")
        require(result.returncode == (0 if admitted else 1),
                f"{source}/{target}: unexpected status {result.returncode}: {result.stderr!r}")
        require(not result.stdout, f"{source}/{target}: unexpected compiler stdout")
        if admitted:
            require(not result.stderr and data and data != SENTINEL,
                    f"{source}/{target}: missing output or unexpected diagnostic")
        else:
            require(data == SENTINEL, f"{source}/{target}: refusal replaced previous output")
            require(re.match(re.escape(source).encode() + rb":\d+:\d+: ", result.stderr),
                    f"{source}/{target}: missing positioned diagnostic")
        if diagnostic is not None:
            require(result.stderr == diagnostic.encode(), f"{source}/{target}: diagnostic changed")
        results.append((result.returncode, result.stdout, result.stderr, data))
    require(results[0] == results[1], f"{source}/{target}: packaged and source-built compilers differ")
    row = {"source": source, "target": target, "admitted": admitted,
           "source_sha256": sha256((project / source).read_bytes()), **observation(result),
           "matches_reference": True}
    if admitted:
        row.update(output_sha256=sha256(data), output_bytes=len(data))
    else:
        row["previous_output_preserved"] = True
    return row, data


def execute_application(compilers, oracle, cc, project, source, target, expected):
    row, generated = compare(compilers, project, source, target, True)
    path = project / "application.c"
    path.write_bytes(generated)
    standard = "c89" if target == "c89" else "c99"
    built = run([cc, f"-std={standard}", "-pedantic-errors", "-Wall", "-Wextra", "-Werror",
                 "-O2", path.name, "-lm", "-o", "application"], project)
    require(built.returncode == 0, f"{source}: host C build failed: {built.stderr!r}")
    native = run([oracle, source], project)
    application = run([project / "application"], project)
    for name, result in (("interpreter", native), ("application", application)):
        require((result.returncode, result.stdout, result.stderr) == (0, expected, b""),
                f"{source}: {name} differs from the expected transcript: {observation(result)}")
    row.update(execution=observation(application), interpreter=observation(native),
               executable_sha256=sha256((project / "application").read_bytes()))
    if target == "mcs51":
        row["scope"] = "Generated MCS-51 C executed on the host; no SDCC or hardware qualification."
    return row


def qualify(archive, reference, oracle, cc):
    require(sys.platform == "linux" and platform.machine() == "x86_64",
            "the packaged compiler requires Linux x86-64")
    verified = run([sys.executable, ROOT / "scripts/package_logoc_linux.py", "verify", archive], ROOT)
    require(verified.returncode == 0, "archive admission failed: " + verified.stderr.decode().strip())
    admission = json.loads((RELEASE / "admission.json").read_text())
    report = {"passed": False, "compiler_revision": admission["compilerRevision"],
              "archive_sha256": sha256(archive.read_bytes()), "sources_sha256": sha256(SOURCES.read_bytes()),
              "reference_sha256": sha256(reference.read_bytes()), "oracle_sha256": sha256(oracle.read_bytes()),
              "host": {"system": platform.system(), "machine": platform.machine()},
              "files": {}, "matrix": [], "applications": [], "mcs51_refusals": []}
    with tempfile.TemporaryDirectory(prefix="logoc package acceptance ") as temporary:
        work = Path(temporary)
        install = work / "installation"
        install.mkdir()
        with zipfile.ZipFile(archive) as bundle:
            entries = bundle.infolist()
            require(len(entries) == 4 and {e.filename for e in entries} ==
                    {"logoc", "LICENSE", "NOTICES.txt", "README.txt"}, "unexpected package inventory")
            for entry in entries:
                mode = 0o755 if entry.filename == "logoc" else 0o644
                require(entry.external_attr >> 16 == stat.S_IFREG | mode,
                        f"{entry.filename}: unexpected package permissions")
                data = bundle.read(entry)
                path = install / entry.filename
                path.write_bytes(data)
                path.chmod(mode)
                report["files"][entry.filename] = {"sha256": sha256(data), "bytes": len(data), "mode": oct(mode)}
        moved = work / "Werkzeuge für Logo"
        install.rename(moved)
        require(not install.exists(), "original installation still exists")
        require(report["reference_sha256"] != report["files"]["logoc"]["sha256"],
                "reference must be an independently built compiler, not the packaged executable")
        compilers = (reference, moved / "logoc")
        project = work / "Logo 程式"
        project.mkdir()
        report["relocation"] = {"compiler_directory": moved.name, "project_directory": project.name,
                                "original_installation_absent": True}
        with zipfile.ZipFile(SOURCES) as sources:
            require(len(sources.namelist()) == len(FILES) and set(sources.namelist()) ==
                    {name for name, _, _ in FILES}, "unexpected reviewed-source archive inventory")
            for name, _, digest in FILES:
                data = sources.read(name)
                require(sha256(data) == digest, f"{name}: reviewed source digest differs")
                if name == "LICENSE":
                    continue
                source = project / name
                source.parent.mkdir(parents=True, exist_ok=True)
                source.write_bytes(data)
                for target, admitted in ADMITTED.items():
                    row, _ = compare(compilers, project, name, target, name in admitted,
                                     DIAGNOSTICS.get((name, target)))
                    report["matrix"].append(row)
        require(len(report["matrix"]) == 33, "expected eleven sources and three compiler profiles")
        report["admitted"] = {target: sum(row["admitted"] for row in report["matrix"]
                                          if row["target"] == target) for target in ADMITTED}
        version = run([cc, "--version"], project)
        require(version.returncode == 0 and version.stdout, "cannot identify host C compiler")
        report["host_c_compiler"] = {"name": cc.name, "sha256": sha256(cc.read_bytes()),
                                     "version": version.stdout.decode().splitlines()[0]}
        (project / "compact-console.lgo").write_bytes((ROOT / "tests/fixtures/compiler/compact-console.lgo").read_bytes())
        (project / "mcs51-control.lgo").write_bytes(MCS51_SOURCE)
        for source, target, expected in (
            ("samples/hello", "c99", b"Hello from Pico Logo\n"),
            ("compact-console.lgo", "c89", b"5\n40\n007\n9\ndone\n"),
            ("mcs51-control.lgo", "mcs51", b"first\nsecond\nnext\ndone\n"),
        ):
            report["applications"].append(execute_application(compilers, oracle, cc, project,
                                                                source, target, expected))
        for source, text, diagnostic in (
            ("mcs51-print.lgo", b"print 7\n", ":1:1: MCS-51 PRINT requires a literal word\n"),
            ("mcs51-dynamic.lgo", b"to report\noutput :outer\nend\n",
             ":2:8: MCS-51 requires a parameter or an earlier LOCALMAKE in this procedure\n"),
        ):
            (project / source).write_bytes(text)
            row, _ = compare(compilers, project, source, "mcs51", False, source + diagnostic)
            report["mcs51_refusals"].append(row)
    report["passed"] = True
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, default=ARCHIVE)
    parser.add_argument("--reference", required=True, type=Path, help="independently source-built logoc")
    parser.add_argument("--oracle", required=True, type=Path, help="native Logo interpreter")
    parser.add_argument("--cc", default="cc", help="host C compiler for executing generated programs")
    parser.add_argument("--output", type=Path, help="write a JSON receipt after all checks pass")
    args = parser.parse_args()
    try:
        cc = shutil.which(args.cc)
        require(cc is not None, f"C compiler unavailable: {args.cc}")
        report = qualify(args.archive.resolve(), args.reference.resolve(), args.oracle.resolve(), Path(cc).resolve())
        text = json.dumps(report, indent=2, sort_keys=True) + "\n"
        if args.output is not None:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.TemporaryDirectory(dir=args.output.parent) as temporary:
                staged = Path(temporary) / "report.json"
                staged.write_text(text, encoding="utf-8")
                staged.replace(args.output)
        print(text, end="")
    except (OSError, ValueError, KeyError, TypeError, zipfile.BadZipFile, subprocess.SubprocessError) as error:
        parser.exit(1, f"logoc package qualification: {error}\n")


if __name__ == "__main__":
    main()
