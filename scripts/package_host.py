#!/usr/bin/env python3
"""Package an already-built Linux x86-64 Logo CLI; no build or asset discovery.

Only Python's standard library is needed. Git metadata is recorded when the
source checkout is available; it is not an attestation of the supplied binary.
"""

import argparse
import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import stat
import struct
import subprocess
import sys
import tarfile
import tempfile


ROOT = Path(__file__).resolve().parent.parent
FILES = {
    "bin/logo": 0o755,
    "licenses/pico-logo-MIT.txt": 0o644,
    "licenses/littlefs-BSD-3-Clause.txt": 0o644,
    "licenses/tailwindcss-MIT.txt": 0o644,
    "licenses/pcg-MIT.txt": 0o644,
    "examples/hello.lgo": 0o644,
    "README.md": 0o644,
}
MEMBERS = {**FILES, "manifest.json": 0o644}
DIRECTORIES = {"bin", "licenses", "examples"}
NOTICE_HASHES = {
    "licenses/tailwindcss-MIT.txt": "60e0b68c0f35c078eef3a5d29419d0b03ff84ec1df9c3f9d6e39a519a5ae7985",
    "licenses/pcg-MIT.txt": "67cce7e631a9068dad37306bd8fbf51753c918bcbd3acaf312b8ecc4707a3dae",
    "licenses/pico-logo-MIT.txt": "56797e8f6e7dc62df3b6478ec470142b00fe3e20ace88c51f7ecbef77845a28e",
    "licenses/littlefs-BSD-3-Clause.txt": "0cb4ff1daf5fdc1359c6a6ee3116092f08fc100c9d58b1b77ab17bfd801f856d",
}
MAX_BINARY = 64 * 1024 * 1024
MAX_TEXT = 1024 * 1024
README = b"""# Pico Logo native console package

This package contains the Linux x86-64 console interpreter, an original MIT
example, and notices for Pico Logo, littlefs, the palette and PCG.
The palette uses Tailwind Labs' MIT-licensed colours. The PCG source carries
Copyright 2014-2019 Melissa O'Neill <oneill@pcg-random.org>, and the PCG
Project contributors. The upstream MIT license records the 2014-2017 notice.
Portable host additions: Copyright 2026 CrispStrobe contributors, under MIT.

From the extracted directory:

    ./bin/logo examples/hello.lgo
    ./bin/logo --eval 'print sum 20 22'
    printf 'print [Hello]\\n' | ./bin/logo --batch

With no arguments, Logo starts its interactive REPL. The noninteractive
forms above keep source input separate from program input where possible,
report uncaught errors through a nonzero status, and skip ambient startup.
This is a text interpreter; this package does not provide turtle graphics,
sound, a browser runtime or a Logo compiler.

The host must supply the ELF loader and shared libraries listed in
manifest.json under target. The usual host build needs libc.so.6 and
libm.so.6; these and their transitive dependencies are not shipped here.
The archive does not establish a minimum supported glibc version, a full
system-library license review or compatibility with every Linux system.

manifest.json records exact payload hashes and source-checkout metadata.
The executable was supplied to the packager: that metadata does not attest
that the executable was built from the recorded revision. Verification
detects changed members; authenticate the complete archive using the SHA-256
from a separately trusted release or qualification record.

Source: https://github.com/CrispStrobe/pico-logo
Upstream: https://github.com/BlairLeduc/pico-logo
"""


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def read_regular(path, limit):
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_size > limit:
        raise ValueError(f"not an admitted regular file: {path}")
    data = path.read_bytes()
    if len(data) > limit:
        raise ValueError(f"file exceeds package limit: {path}")
    return data


def elf_target(data):
    """Read the target and direct runtime dependencies without running a binary."""
    if (len(data) < 64 or data[:7] != b"\x7fELF\x02\x01\x01"
            or data[7] not in (0, 3)):
        raise ValueError("binary must be a Linux x86-64 ELF executable")
    kind, machine, version = struct.unpack_from("<HHI", data, 16)
    offset = struct.unpack_from("<Q", data, 32)[0]
    entry_size, count = struct.unpack_from("<HH", data, 54)
    if (kind not in (2, 3) or machine != 62 or version != 1
            or entry_size != 56 or not 1 <= count <= 128
            or offset + entry_size * count > len(data)):
        raise ValueError("invalid or unsupported ELF header")
    loads, dynamic, interpreter = [], [], None
    for i in range(count):
        ptype, _, pos, address, _, size, _, _ = struct.unpack_from(
            "<IIQQQQQQ", data, offset + i * entry_size)
        if pos + size > len(data):
            raise ValueError("ELF segment exceeds the binary")
        if ptype == 1:
            loads.append((address, pos, size))
        elif ptype == 3:
            raw = data[pos:pos + size]
            if not raw or raw[-1:] != b"\0" or interpreter is not None:
                raise ValueError("invalid ELF interpreter")
            interpreter = raw[:-1].decode("ascii")
        elif ptype == 2:
            if size % 16:
                raise ValueError("invalid ELF dynamic table")
            dynamic.extend(struct.iter_unpack("<QQ", data[pos:pos + size]))
    needed, strings, string_size = [], None, None
    for tag, value in dynamic:
        if tag == 0:
            break
        if tag == 1:
            needed.append(value)
        elif tag == 5:
            strings = value
        elif tag == 10:
            string_size = value
    libraries = []
    if needed:
        if strings is None or string_size is None:
            raise ValueError("ELF has no dynamic string table")
        table = None
        for address, pos, size in loads:
            if address <= strings and strings + string_size <= address + size:
                start = pos + strings - address
                table = data[start:start + string_size]
                break
        if table is None:
            raise ValueError("ELF dynamic strings are outside loadable data")
        for index in needed:
            end = table.find(b"\0", index)
            if index >= len(table) or end < 0:
                raise ValueError("invalid ELF library name")
            libraries.append(table[index:end].decode("ascii"))
    return {"platform": "linux-x86_64", "interpreter": interpreter,
            "neededSharedLibraries": libraries,
            "systemLibrariesBundled": False,
            "transitiveDependenciesAudited": False}


def source_metadata():
    result = {"repository": "https://github.com/CrispStrobe/pico-logo",
              "revision": None, "worktreeDirty": None,
              "suppliedBinaryBuildAttested": False}
    try:
        result["revision"] = subprocess.check_output(
            ["git", "-C", str(ROOT), "rev-parse", "HEAD"],
            text=True, stderr=subprocess.DEVNULL).strip()
        result["worktreeDirty"] = bool(subprocess.check_output(
            ["git", "-C", str(ROOT), "status", "--porcelain"],
            text=True, stderr=subprocess.DEVNULL))
    except (OSError, subprocess.CalledProcessError):
        pass
    return result


def check_payload(payload, modes):
    if set(payload) != set(MEMBERS) or modes != MEMBERS:
        raise ValueError("package members or modes differ from the fixed allowlist")
    manifest = json.loads(payload["manifest.json"])
    if (not isinstance(manifest, dict) or manifest.get("schemaVersion") != 1
            or manifest.get("product") != "pico-logo-host"):
        raise ValueError("unsupported package manifest")
    files = manifest.get("files")
    if not isinstance(files, dict) or set(files) != set(FILES):
        raise ValueError("manifest files differ from the fixed allowlist")
    for name in FILES:
        expected = {"sha256": sha256(payload[name]), "size": len(payload[name]),
                    "mode": format(FILES[name], "04o")}
        if files[name] != expected:
            raise ValueError(f"payload digest, size or mode mismatch: {name}")
    for name, digest in NOTICE_HASHES.items():
        if sha256(payload[name]) != digest:
            raise ValueError(f"required notice differs from the reviewed text: {name}")
    if manifest.get("target") != elf_target(payload["bin/logo"]):
        raise ValueError("manifest target differs from the executable")
    source = manifest.get("source")
    if not isinstance(source, dict) or source.get("suppliedBinaryBuildAttested") is not False:
        raise ValueError("package must not claim unverified binary build provenance")
    return manifest


def verify(path):
    payload, modes = {}, {}
    if path.is_symlink():
        raise ValueError("package path must not be a symlink")
    if path.is_dir():
        for directory, directories, filenames in os.walk(path, followlinks=False):
            for name in directories:
                item = Path(directory) / name
                if item.is_symlink() or item.relative_to(path).as_posix() not in DIRECTORIES:
                    raise ValueError(f"unexpected package directory: {item}")
            for name in filenames:
                item = Path(directory) / name
                relative = item.relative_to(path).as_posix()
                if relative not in MEMBERS:
                    raise ValueError(f"unexpected package member: {relative}")
                payload[relative] = read_regular(item, MAX_BINARY if relative == "bin/logo" else MAX_TEXT)
                modes[relative] = stat.S_IMODE(item.lstat().st_mode)
    else:
        info = path.lstat()
        if not stat.S_ISREG(info.st_mode) or info.st_size > MAX_BINARY + len(MEMBERS) * MAX_TEXT:
            raise ValueError("package archive must be a bounded regular file")
        with tarfile.open(path, "r:gz") as archive:
            for member in archive:
                limit = MAX_BINARY if member.name == "bin/logo" else MAX_TEXT
                if (member.name not in MEMBERS or member.name in payload
                        or not member.isfile() or not 0 <= member.size <= limit):
                    raise ValueError(f"unexpected or invalid package member: {member.name}")
                with archive.extractfile(member) as stream:
                    payload[member.name] = stream.read(limit + 1)
                modes[member.name] = member.mode
                if len(payload[member.name]) != member.size:
                    raise ValueError(f"truncated package member: {member.name}")
    return check_payload(payload, modes)


def build(binary, output):
    payload = {
        "bin/logo": read_regular(binary, MAX_BINARY),
        "licenses/pico-logo-MIT.txt": read_regular(ROOT / "LICENSE", MAX_TEXT),
        "licenses/tailwindcss-MIT.txt": read_regular(ROOT / "third_party/tailwindcss/LICENSE", MAX_TEXT),
        "licenses/pcg-MIT.txt": read_regular(ROOT / "third_party/pcg/LICENSE-MIT.txt", MAX_TEXT),
        "licenses/littlefs-BSD-3-Clause.txt": read_regular(ROOT / "third_party/littlefs/LICENSE.md", MAX_TEXT),
        "examples/hello.lgo": read_regular(ROOT / "examples/portable/hello.lgo", MAX_TEXT),
        "README.md": README,
    }
    manifest = {"schemaVersion": 1, "product": "pico-logo-host",
                "source": source_metadata(), "target": elf_target(payload["bin/logo"]),
                "files": {name: {"sha256": sha256(data), "size": len(data),
                                 "mode": format(FILES[name], "04o")}
                          for name, data in payload.items()}}
    payload["manifest.json"] = (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode()
    check_payload(payload, MEMBERS)
    output.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=output.parent, delete=False) as raw:
            temporary = Path(raw.name)
            with gzip.GzipFile(filename="", fileobj=raw, mode="wb", mtime=0) as compressed:
                with tarfile.open(fileobj=compressed, mode="w", format=tarfile.USTAR_FORMAT) as archive:
                    for name in sorted(payload):
                        member = tarfile.TarInfo(name)
                        member.size, member.mode, member.mtime = len(payload[name]), MEMBERS[name], 0
                        archive.addfile(member, io.BytesIO(payload[name]))
        verify(temporary)
        os.chmod(temporary, 0o644)
        # Publish only a complete package, without replacing an existing path.
        os.link(temporary, output)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
    return {"archive": str(output), "sha256": sha256(output.read_bytes()),
            "size": output.stat().st_size, "members": sorted(payload)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    create = commands.add_parser("build", help="package a supplied binary; does not compile it")
    create.add_argument("--binary", type=Path, required=True)
    create.add_argument("--output", type=Path, required=True, help="new .tar.gz path; existing files are preserved")
    check = commands.add_parser("verify", help="verify an archive or extracted package without executing it")
    check.add_argument("package", type=Path)
    args = parser.parse_args()
    try:
        result = build(args.binary, args.output) if args.command == "build" else verify(args.package)
        print(json.dumps(result, indent=2, sort_keys=True))
    except (OSError, ValueError, UnicodeError, struct.error, tarfile.TarError) as error:
        print(f"package_host: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
