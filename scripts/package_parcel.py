#!/usr/bin/env python3
"""Build or verify the interpreted Parcel application for Linux x86-64."""

import argparse
import io
import json
import os
from pathlib import Path
import stat
import tarfile
import tempfile
import zipfile

from package_host import MEMBERS, ROOT, read_regular, sha256


RUNTIME_SHA = "5c9e8030276be783adf9debb512b26677cd85e52698b3a69da59013c4e57b501"
SOURCES = ROOT / "docs/qualification/receipts/2026-12-04-mit-source/pico-logo-example-sources.zip"
SOURCES_SHA = "00b2899c94de48cd295b294b287e5a8d55510a7fe7ba0bbd2d1608a5011fe130"
BUNDLE_SHA = "2ff065a17187b5de80d56e05f59660ecddeda15ea49e11de9442292b4093851b"
LAUNCHER_DIR = ROOT / "examples/portable/parcel-linux"
MAX_BYTES = 1024 * 1024


def check_digest(data, expected, label):
    if sha256(data) != expected:
        raise ValueError(f"SHA-256 mismatch for {label}")


def make_bundle(runtime):
    # Authenticate the exact two archives before reading any of their members.
    native = read_regular(runtime, MAX_BYTES)
    check_digest(native, RUNTIME_SHA, "qualified Linux host archive")
    sources = read_regular(SOURCES, MAX_BYTES)
    check_digest(sources, SOURCES_SHA, "reviewed example source ZIP")

    with tarfile.open(fileobj=io.BytesIO(native), mode="r:gz") as archive:
        files = {"runtime/" + name: (archive.extractfile(name).read(), mode)
                 for name, mode in MEMBERS.items()}
    with zipfile.ZipFile(io.BytesIO(sources)) as archive:
        files["parcel.lgo"] = (archive.read("games/parcel"), 0o644)
    for name, mode in (("play", 0o755), ("README.md", 0o644)):
        files[name] = (read_regular(LAUNCHER_DIR / name, MAX_BYTES).replace(b"\r\n", b"\n"), mode)

    manifest = {
        "schemaVersion": 1,
        "product": "crisplogo-interpreted-parcel",
        "entryPoint": "play",
        "program": "parcel.lgo",
        "runtime": {"manifest": "runtime/manifest.json", "archiveSha256": RUNTIME_SHA},
        "source": {"member": "games/parcel", "archiveSha256": SOURCES_SHA},
        "files": {name: {"sha256": sha256(data), "size": len(data), "mode": format(mode, "04o")}
                  for name, (data, mode) in files.items()},
    }
    files["manifest.json"] = ((json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode(), 0o644)

    output = io.BytesIO()
    with zipfile.ZipFile(output, "w") as archive:
        for name, (data, mode) in sorted(files.items()):
            # Stored members, fixed timestamps and Unix modes match the fork's source ZIP format.
            entry = zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            entry.create_system = 3
            entry.external_attr = (stat.S_IFREG | mode) << 16
            archive.writestr(entry, data)
    return output.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    build = commands.add_parser("build")
    build.add_argument("--runtime", type=Path, required=True, help="qualified Linux host .tar.gz")
    build.add_argument("--output", type=Path, required=True, help="new ZIP path")
    verify = commands.add_parser("verify")
    verify.add_argument("archive", type=Path)
    args = parser.parse_args()
    try:
        if args.command == "verify":
            check_digest(read_regular(args.archive, MAX_BYTES), BUNDLE_SHA, "Parcel ZIP")
        else:
            data = make_bundle(args.runtime)
            check_digest(data, BUNDLE_SHA, "rebuilt Parcel ZIP")
            args.output.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.TemporaryDirectory(dir=args.output.parent) as temporary:
                staged = Path(temporary) / "parcel.zip"
                staged.write_bytes(data)
                staged.chmod(0o644)
                os.link(staged, args.output)
    except (OSError, ValueError, tarfile.TarError, zipfile.BadZipFile, KeyError) as error:
        parser.exit(1, f"package_parcel: {error}\n")
    print(f"Parcel Linux x86-64 ZIP sha256 {BUNDLE_SHA}")


if __name__ == "__main__":
    main()
