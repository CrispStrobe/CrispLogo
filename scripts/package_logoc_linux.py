#!/usr/bin/env python3
"""Build or verify the reviewed static Linux x86-64 logoc package."""
# Copyright 2026 Pico Logo fork contributors. See LICENSE (MIT).

import argparse
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path

from package_compact_linux import executable_zip, write_verified_zip
from qualify_compact_musl import ROOT, sha


RELEASE = ROOT / "docs/qualification/receipts/2026-12-05-logoc-linux"
NOTICES = ROOT / "examples/compiler/logoc-linux-notices/NOTICES.txt"
README = b"""CrispLogo compiler for Linux x86-64

Extract this archive and run these commands from the extraction directory:

  echo 'print sum 20 22' > answer.lgo
  ./logoc answer.lgo -o answer.c
  cc -std=c99 answer.c -lm -o answer
  ./answer

The program prints 42. The compiler runs on the Linux x86-64 system call ABI.
Compiling the generated C requires a separate C compiler. To emit JavaScript
instead, run ./logoc --target js answer.lgo -o answer.mjs.

See LICENSE and NOTICES.txt for the notices accompanying this executable.
Source and rebuild instructions: https://github.com/CrispStrobe/CrispLogo
"""


def reviewed(actual, expected, label):
    if actual != expected:
        raise ValueError(f"{label} differs from the reviewed Linux logoc package")


def check_notice_inventory(build):
    with NOTICES.with_name("linked-inputs.tsv").open() as source:
        covered = Counter((row["input"], row["extraction_symbol"])
                          for row in csv.DictReader(source, delimiter="\t"))
    with (build / "members.tsv").open() as source:
        linked = Counter((row["extracted"], row["symbol"])
                         for row in csv.DictReader(source, delimiter="\t"))
    # LLD records direct objects in --trace without an extraction symbol.
    for name in (build / "link.trace").read_text().splitlines():
        if "(" not in name:
            linked[name, ""] += 1
    reviewed(linked, covered, "notice inventory")


def package_bytes(replay):
    receipt = json.loads((RELEASE / "receipt.json").read_bytes())
    observed = json.loads((replay / "receipt.json").read_bytes())
    reviewed(observed, receipt, "build receipt")
    for name in ("first", "second"):
        for path, expected in receipt["files"].items():
            reviewed(sha(replay / name / path), expected, f"{name}/{path}")
    check_notice_inventory(replay / "first")
    return executable_zip({
        "logoc": (replay / "first/logoc").read_bytes(),
        "LICENSE": (ROOT / "LICENSE").read_bytes(),
        "NOTICES.txt": NOTICES.read_bytes(),
        "README.txt": README,
    }, "logoc")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    build = sub.add_parser("build")
    build.add_argument("--replay", type=Path, required=True)
    build.add_argument("--output", type=Path, required=True)
    sub.add_parser("verify").add_argument("archive", type=Path)
    args = parser.parse_args()
    try:
        expected = json.loads((RELEASE / "admission.json").read_bytes())["zip"]
        if args.command == "build":
            data = package_bytes(args.replay)
            reviewed(hashlib.sha256(data).hexdigest(), expected, "ZIP")
            write_verified_zip(args.output, data)
        else:
            reviewed(sha(args.archive), expected, "ZIP")
        print(f"logoc Linux x86-64 ZIP sha256 {expected}")
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(1, f"logoc: {error}\n")


if __name__ == "__main__":
    main()
