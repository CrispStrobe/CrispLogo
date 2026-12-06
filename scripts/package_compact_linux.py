#!/usr/bin/env python3
"""Build or verify the reviewed compact-console application for Linux x86-64."""
# Copyright 2026 Pico Logo fork contributors. See LICENSE (MIT).

import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import re
import stat
import tempfile
import zipfile

from qualify_compact_musl import PROVIDER_RECEIPT, ROOT, sha

RECEIPTS = ROOT / "docs/qualification/receipts/2026-12-05-compact-linux"
NOTICES = ROOT / "examples/compiler/compact-linux-notices"
ELF = "relocated Größe/application"
README = b"""CrispLogo compact console example for Linux x86-64

Extract this archive and run ./compact-console on Linux x86-64.
The program prints five lines:
5
40
007
9
done

The standalone application was compiled from tests/fixtures/compiler/compact-console.lgo
using CrispLogo's C89 backend, Clang 19.1.7, LLD 19.1.7 and static musl 1.2.5.
The Linux kernel supplies its system calls. See LICENSE and MUSL-COPYRIGHT.
Source and rebuild instructions: https://github.com/CrispStrobe/CrispLogo
"""


def require_equal(actual, expected, label):
    if actual != expected:
        raise ValueError(f"{label} differs from the reviewed compact-console build")


def check_driver(directory):
    # Clang embeds the original absolute build and install directories, even
    # when the replay is subsequently moved. Compare every other byte.
    trace = (directory / "driver.trace").read_text()
    install = re.search(r"^InstalledDir: (.+)/lib/llvm-19/bin$", trace, re.M)
    build = re.search(r'"-fdebug-compilation-dir=([^"]+)"', trace)
    if not install or not build:
        raise ValueError("unexpected Clang driver trace")
    trace = trace.replace(build[1], "${BUILD}").replace(install[1], "${MUSL_PROVIDER}")
    require_equal(trace, PROVIDER_RECEIPT.with_name("driver.trace").read_text(), "driver.trace")


def read_replay(replay, release):
    provider = json.loads(PROVIDER_RECEIPT.read_text())
    observed = json.loads((replay / "receipt.json").read_text())
    for key in ("inputs", "headers", "extractedMembers", "mapContributors", "toolVersions",
                "fixture", "stdout", "stdoutBytes", "extractionLedger", "linkTrace"):
        require_equal(observed[key], provider[key], key)
    for key in ("compile", "link"):
        require_equal(observed[key][1:], provider[key][1:], f"{key} arguments")
    for key in ("clang", "lld", "readelf"):
        require_equal(observed["tools"][key], provider["tools"][key], key)
    for key in ("source", "object", "elf", "elfBytes", "map"):
        require_equal(observed[key], release[key], key)

    files = {**provider["inputs"], **provider["headers"],
             "compact-console.lgo": provider["fixture"], "compact-console.c": release["source"],
             "application.o": release["object"], "application.map": release["map"],
             "link.trace": provider["linkTrace"], "members.tsv": provider["extractionLedger"],
             "stdout": provider["stdout"], "headers.d": release["headerList"],
             "elf.txt": release["elfInspection"]}
    for name in ("first", "second"):
        directory = replay / name
        for filename, digest in files.items():
            require_equal(sha(directory / filename), digest, f"{name}/{filename}")
        check_driver(directory)
        executable = (directory / ELF).read_bytes()
        require_equal(hashlib.sha256(executable).hexdigest(), release["elf"], f"{name}/{ELF}")
    return executable


def make_zip(executable, release):
    payload = {"compact-console": executable, "README.txt": README}
    for member, filename in (("LICENSE", "CrispLogo-MIT.txt"), ("MUSL-COPYRIGHT", "musl-COPYRIGHT")):
        notice = (NOTICES / filename).read_bytes()
        require_equal(hashlib.sha256(notice).hexdigest(), release["notices"][member], member)
        payload[member] = notice
    return executable_zip(payload, "compact-console")


def executable_zip(payload, executable_name):
    result = io.BytesIO()
    with zipfile.ZipFile(result, "w") as archive:
        for name, data in sorted(payload.items()):
            # Stored bytes, a fixed DOS timestamp and Unix permissions make
            # this ZIP identical across compression-library versions and umasks.
            info = zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            mode = 0o755 if name == executable_name else 0o644
            info.external_attr = (stat.S_IFREG | mode) << 16
            archive.writestr(info, data)
    return result.getvalue()


def build(replay, output, release):
    data = make_zip(read_replay(replay, release), release)
    require_equal(hashlib.sha256(data).hexdigest(), release["zip"], "complete ZIP")
    write_verified_zip(output, data)


def write_verified_zip(output, data):
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as temporary:
        path = Path(temporary) / "package.zip"
        path.write_bytes(data)
        path.chmod(0o644)
        os.replace(path, output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    create = sub.add_parser("build")
    create.add_argument("--replay", type=Path, required=True)
    create.add_argument("--output", type=Path, required=True)
    verify = sub.add_parser("verify")
    verify.add_argument("archive", type=Path)
    args = parser.parse_args()
    try:
        release = json.loads((RECEIPTS / "admission.json").read_text())
        if args.command == "build":
            build(args.replay, args.output, release)
        else:
            # This is a fixed release. Authenticating the complete ZIP against
            # the checkout also covers names, permissions, notices and trailing bytes.
            require_equal(sha(args.archive), release["zip"], "complete ZIP")
        print(f"compact-console Linux x86-64 ZIP sha256 {release['zip']}")
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(1, f"compact-console: {error}\n")


if __name__ == "__main__":
    main()
