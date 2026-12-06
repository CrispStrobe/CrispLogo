#!/usr/bin/env python3
"""Exercise the native logoc file driver and write its observations as JSON."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import tempfile


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def limit_output_size():
    # Let stdio report EFBIG to the driver so its real failed-write cleanup runs.
    import resource
    import signal
    signal.signal(signal.SIGXFSZ, signal.SIG_IGN)
    resource.setrlimit(resource.RLIMIT_FSIZE, (1024, 1024))


def qualify(compiler, work, report):
    binary = work / "relocated compiler 🐢" / compiler.name
    binary.parent.mkdir()
    shutil.copy2(compiler, binary)
    require(sha256(binary) == report["compiler_sha256"], "relocated compiler differs")
    project = work / "Logo 教室"
    project.mkdir()
    original = project / "my 程式.lgo"
    generated = project / "生成 🐢.c"

    def run(name, source, destination, status, diagnostic="", *, limited=False):
        args = [str(source.relative_to(work)), "-o", str(destination.relative_to(work))]
        before = set(p.name for p in destination.parent.iterdir())
        observation = {"case": name, "argv": [str(binary.relative_to(work)), *args],
                       "source_sha256": sha256(source)}
        report["runs"].append(observation)
        if limited:
            observation["file_size_limit_bytes"] = 1024
        result = subprocess.run([binary, *args], cwd=work, stdin=subprocess.DEVNULL,
                                capture_output=True, timeout=30,
                                preexec_fn=limit_output_size if limited else None)
        stderr = result.stderr.decode("utf-8", errors="replace")
        observation.update(status=result.returncode, stderr=stderr,
                           stdout=result.stdout.decode("utf-8", errors="replace"),
                           temporary_files=sorted(p.name for p in destination.parent.iterdir()
                                                  if p.name not in before and p != destination))
        if destination.is_file():
            observation["destination_sha256"] = sha256(destination)
        require(result.returncode == status, f"{name}: unexpected status {result.returncode}: {stderr}")
        require(not result.stdout, f"{name}: unexpected stdout")
        require(diagnostic.encode("utf-8") in result.stderr if diagnostic else not result.stderr,
                f"{name}: unexpected stderr: {stderr}")
        require(not observation["temporary_files"], f"{name}: temporary output left behind")

    original.write_bytes(b"print 42\n")
    run("compile", original, generated, 0)
    require(generated.stat().st_size > 1024 and b"logo_run" in generated.read_bytes(),
            "compiler did not emit the expected C99 application")
    previous = sha256(generated)

    invalid = project / "broken 🐢.lgo"
    invalid.write_bytes(b'print "first\n  run :body\n')
    run("positioned-error", invalid, generated, 1,
        f"{invalid.relative_to(work)}:2:3: unsupported or unknown procedure (run)")
    require(sha256(generated) == previous, "parse failure replaced the prior C output")

    hard = project / "hard link"
    symbolic = project / "symbolic link"
    os.link(original, hard)
    symbolic.symlink_to(original.name)
    source_hash = sha256(original)
    aliases = [("same-file", original), ("hard-link", hard), ("symbolic-link", symbolic)]
    if os.name == "nt":
        aliases.append(("case-only-alias", original.with_name(original.name.upper())))
    for name, alias in aliases:
        run(name, original, alias, 1, f"{alias.relative_to(work)}: output names the input file")
        require(alias.samefile(original) and sha256(original) == source_hash,
                f"{name}: input or alias changed")
    require(symbolic.is_symlink(), "symbolic link was replaced")

    original.write_bytes(b"print 43\n")
    if os.name == "nt":
        # A normal Windows read handle denies delete sharing. Temporary output
        # can be written beside it, but replacing this open destination fails.
        with generated.open("rb"):
            run("locked-replacement", original, generated, 1,
                f"{generated.relative_to(work)}: cannot replace output")
    else:
        run("failed-write", original, generated, 1,
            f"{generated.relative_to(work)}: unable to write generated program", limited=True)
    require(sha256(generated) == previous, "failed compilation replaced the prior C output")
    run("successful-replacement", original, generated, 0)
    require(sha256(generated) != previous, "fresh program did not replace the prior C output")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compiler", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    report = {"os": platform.system(), "machine": platform.machine(),
              "release": platform.release(), "runs": [], "passed": False}
    try:
        report["compiler_sha256"] = sha256(args.compiler)
        with tempfile.TemporaryDirectory(prefix="Logo driver qualification ") as work:
            qualify(args.compiler, Path(work), report)
        report["passed"] = True
    except (OSError, RuntimeError, subprocess.SubprocessError) as exc:
        report["error"] = str(exc)
        raise
    finally:
        (args.output / "report.json").write_text(
            json.dumps(report, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
