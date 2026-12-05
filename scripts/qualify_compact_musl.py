#!/usr/bin/env python3
"""Build the compact-console fixture twice and inspect a static Linux x86-64 link."""
# Copyright 2026 Pico Logo fork contributors. See LICENSE (MIT).
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests/fixtures/compiler/compact-console.lgo"
PROVIDER_RECEIPT = ROOT / "docs/qualification/receipts/2026-12-04-compact/musl/receipt.json"
EXPECTED = b"5\n40\n007\n9\ndone\n"


def sha(path):
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def run(args, cwd):
    # Keep user CFLAGS, CPATH, and linker/search-path overrides out of the probe.
    return subprocess.run(args, cwd=cwd, env={"LC_ALL": "C", "PATH": os.defpath},
                          check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=60)


def link_inputs(args):
    musl_lib = args.musl_root / "lib/x86_64-linux-musl"
    return {**{name: musl_lib / name for name in ("crt1.o", "crti.o", "libc.a", "crtn.o")},
            "builtins.a": args.builtins}


def check_provider(args):
    reviewed = json.loads(PROVIDER_RECEIPT.read_text())
    if sha(args.fixture) != reviewed["fixture"]:
        raise ValueError("unreviewed compact-console fixture")
    inputs = link_inputs(args)
    for name, digest in reviewed["inputs"].items():
        if sha(inputs[name]) != digest:
            raise ValueError(f"unreviewed linker input: {name}")
    for name in ("clang", "lld", "readelf"):
        if sha(getattr(args, name)) != reviewed["tools"][name]:
            raise ValueError(f"unreviewed build tool: {name}")
    for name, digest in reviewed["headers"].items():
        path = args.musl_root / "include/x86_64-linux-musl" / Path(name).relative_to("musl-include")
        if sha(path) != digest:
            raise ValueError(f"unreviewed header: {name}")


def build(root, args):
    root.mkdir()
    shutil.copyfile(args.fixture, root / FIXTURE.name)
    (root / "musl-include").symlink_to(args.musl_root / "include/x86_64-linux-musl")
    inputs = link_inputs(args)
    for name, path in inputs.items():
        (root / name).symlink_to(path)

    run([args.logoc, "--target", "c89", FIXTURE.name, "-o", "compact-console.c"], root)
    oracle = run([args.oracle, FIXTURE.name], root)
    if oracle.stdout != EXPECTED or oracle.stderr:
        raise ValueError("interpreter output differs from the compact-console fixture oracle")

    compile_args = [str(args.clang), "--no-default-config", "--target=x86_64-linux-musl",
                    "-nostdinc", "-isystem", "musl-include", "-std=c89", "-pedantic-errors",
                    "-Wall", "-Wextra", "-Werror", "-O2", "-ffunction-sections", "-fdata-sections",
                    "-MD", "-MF", "headers.d", "-c", "compact-console.c", "-o", "application.o"]
    (root / "driver.trace").write_bytes(run([*compile_args, "-###"], root).stderr)
    run(compile_args, root)
    link_args = [str(args.lld), "-m", "elf_x86_64", "--static", "--gc-sections", "--build-id=none",
                 "--trace", "--why-extract=members.tsv", "-Map=application.map", "-o",
                 "compact-console", "crt1.o", "crti.o", "application.o", "--start-group",
                 "libc.a", "builtins.a", "--end-group", "crtn.o"]
    trace = run(link_args, root).stdout
    (root / "link.trace").write_bytes(trace)
    linked = set(trace.decode().splitlines())
    objects = {"crt1.o", "crti.o", "application.o", "crtn.o"}
    with (root / "members.tsv").open() as stream:
        members = {row["extracted"] for row in csv.DictReader(stream, delimiter="\t")}
    if not all(re.fullmatch(r"(libc|builtins)\.a\([^()]+\)", m) for m in members):
        raise ValueError("unexpected archive in LLD extraction ledger")
    if linked != members | objects:
        raise ValueError("LLD input trace disagrees with startup and archive extraction ledger")
    maps = set(re.findall(r"^\s*\S+\s+\S+\s+\S+\s+\d+\s+(\S+):\(.*$",
                          (root / "application.map").read_text(), re.M)) - {"<internal>"}
    if maps - linked or "application.o" not in maps:
        raise ValueError("LLD map contributors disagree with the input trace")

    elf = run([args.readelf, "-hW", "-lW", "-dW", "compact-console"], root).stdout
    (root / "elf.txt").write_bytes(elf)
    if (b"ELF64" not in elf or b"Advanced Micro Devices X86-64" not in elf
            or b"EXEC (Executable file)" not in elf or b"INTERP" in elf or b"DYNAMIC" in elf
            or b"There is no dynamic section" not in elf):
        raise ValueError("expected a static Linux x86-64 executable")

    moved = root / "relocated Größe"
    moved.mkdir()
    (root / "compact-console").rename(moved / "application")
    result = run(["./application"], moved)
    if result.stdout != oracle.stdout or result.stderr:
        raise ValueError("relocated application differs from file interpreter")
    (root / "stdout").write_bytes(result.stdout)
    deps = (root / "headers.d").read_text().replace("\\\n", " ").split()[2:]
    if not deps or any(not h.startswith("musl-include/") for h in deps):
        raise ValueError(f"unexpected compiler header dependencies: {deps}")
    return {
        "compile": compile_args, "link": link_args,
        "fixture": sha(root / FIXTURE.name), "source": sha(root / "compact-console.c"),
        "object": sha(root / "application.o"), "elf": sha(moved / "application"),
        "elfBytes": (moved / "application").stat().st_size, "stdout": sha(root / "stdout"),
        "stdoutBytes": len(result.stdout), "inputs": {k: sha(v) for k, v in inputs.items()},
        "headers": {h: sha(root / h) for h in deps}, "extractedMembers": sorted(members),
        "mapContributors": sorted(maps), "map": sha(root / "application.map"),
        "linkTrace": sha(root / "link.trace"), "extractionLedger": sha(root / "members.tsv"),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("logoc", "oracle", "clang", "lld", "builtins", "readelf"):
        parser.add_argument("--" + name, required=True, type=Path)
    parser.add_argument("--musl-root", required=True, type=Path,
                        help="Debian musl-dev usr directory containing include/ and lib/")
    parser.add_argument("--fixture", type=Path, default=FIXTURE,
                        help="compact-console.lgo from the compiler checkout being qualified")
    parser.add_argument("--output", required=True, type=Path, help="new directory for both builds and receipts")
    parser.add_argument("--check-provider", action="store_true",
                        help="require the reviewed runtime, headers and LLVM/readelf tools before building")
    args = parser.parse_args()
    for key, path in vars(args).items():
        # Preserve ld.lld's basename: LLD selects its frontend by argv[0].
        if isinstance(path, Path):
            setattr(args, key, path.absolute())
    if args.check_provider:
        try:
            check_provider(args)
        except (OSError, ValueError) as error:
            parser.exit(1, f"compact-console: {error}\n")
    args.output.mkdir()
    first = build(args.output / "first", args)
    second = build(args.output / "second", args)
    if first != second:
        raise ValueError("clean builds differ")
    first["toolVersions"] = {k: run([getattr(args, k), "--version"], args.output).stdout.decode().splitlines()[0]
                             for k in ("clang", "lld", "readelf")}
    first["tools"] = {k: sha(getattr(args, k)) for k in ("logoc", "oracle", "clang", "lld", "readelf")}
    (args.output / "receipt.json").write_text(json.dumps(first, indent=2) + "\n")
    print(f"{first['elfBytes']} bytes, ELF sha256 {first['elf']}, "
          f"{len(first['extractedMembers'])} extracted members, two relocated runs")


if __name__ == "__main__":
    main()
