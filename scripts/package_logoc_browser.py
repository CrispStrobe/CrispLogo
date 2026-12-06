#!/usr/bin/env python3
"""Build/verify the browser package of the logoc compiler worker.

The package holds the Emscripten build of logoc, its worker and the
compileLogo() entry point. It compiles Logo to C99, compact C89 or
JavaScript source inside a dedicated worker; it does not run programs.

The manifest checks integrity, not authenticity. Authenticate the archive's
SHA-256 through a separately trusted qualification record before using it.
"""

import argparse
import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import re
import shlex
import stat
import subprocess
import sys
import tarfile
import tempfile


ROOT = Path(__file__).resolve().parent.parent
PRODUCT = "logoc-browser"
REPOSITORY = "https://github.com/CrispStrobe/CrispLogo"
EMSCRIPTEN_VERSION = "4.0.23"
COMPILER_FILES = ("compile-logo.mjs", "compiler-worker.mjs", "logoc.mjs", "logoc.wasm")
# The link options CMake applies to the logoc target under Emscripten.
LINK_FLAGS = [
    "-sMODULARIZE=1", "-sEXPORT_ES6=1", "-sEXPORT_NAME=createLogoc",
    "-sENVIRONMENT=web,worker,node", "-sDYNAMIC_EXECUTION=0",
    "-sALLOW_MEMORY_GROWTH=0", "-sINITIAL_MEMORY=33554432", "-sSTACK_SIZE=1048576",
    "-sEXPORTED_RUNTIME_METHODS=callMain,FS",
]
PROFILES = ["c89", "c99", "js"]
# The runtime notices of the interpreter package, without its stylesheet palette.
NOTICES = (
    "pico-logo-MIT.txt", "pcg-MIT.txt", "emscripten-MIT-NCSA.txt", "emscripten-AUTHORS.txt",
    "emscripten-runtime-notices.txt", "musl-MIT.txt", "musl-extra-notices.txt",
    "musl-math-notices.txt", "compiler-rt-Apache-LLVM.txt",
)
FILES = (*("compiler/" + name for name in COMPILER_FILES), "compiler/build.json",
         *("licenses/" + name for name in NOTICES), "README.md")
MEMBERS = (*FILES, "manifest.json")
DIRECTORIES = {"compiler", "licenses"}
MAX_WASM = 8 * 1024 * 1024
MAX_TEXT = 512 * 1024
HEX40 = re.compile(r"[0-9a-f]{40}\Z")
HEX64 = re.compile(r"[0-9a-f]{64}\Z")
README = b"""# logoc browser compiler package

This directory contains the CrispLogo compiler, logoc, built for WebAssembly
with Emscripten. Import compiler/compile-logo.mjs and call

    const source = await compileLogo(logoText, {profile: 'c89', filename: 'lesson.lgo'});

The profile is c89 (the compact console subset), c99 or js. Each call starts
a dedicated module worker, writes the Logo file into that worker's in-memory
filesystem, runs logoc with --target PROFILE and returns the generated source.
The worker is terminated after every job, on cancellation through an
AbortSignal, or at the deadline (timeoutMs, default 10 seconds). Logo outside
the selected profile is refused with logoc's own FILE:LINE:COLUMN diagnostic.
The same module runs in browsers and in Node through worker_threads.

The package compiles; it does not build or run the generated program. Compact
C89 output is intended for a C89 compiler such as the Amsterdam Compiler Kit.
See docs/COMPACT-C89.md in the source repository for the accepted subset.

compiler/build.json records the compilation source, the Emscripten version,
the link options and the output hashes. manifest.json binds those files to
this archive. Neither file is a signed attestation. Authenticate the whole
archive against the SHA-256 in a separately trusted release or qualification
record.

Notices for the Logo sources, the Emscripten runtime and the linked C library
and compiler builtins are in licenses/.

Source: https://github.com/CrispStrobe/CrispLogo
"""


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def json_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def parse_json(data):
    return json.loads(data, object_pairs_hook=json_object)


def encode_json(value):
    return (json.dumps(value, indent=2, sort_keys=True) + "\n").encode()


def source_identity(value):
    return (isinstance(value, dict) and set(value) == {"repository", "revision", "tree", "dirty"}
            and value["repository"] == REPOSITORY
            and isinstance(value["revision"], str) and HEX40.fullmatch(value["revision"]) is not None
            and isinstance(value["tree"], str) and HEX40.fullmatch(value["tree"]) is not None
            and type(value["dirty"]) is bool)


def limit_for(name):
    return MAX_WASM if name.endswith(".wasm") else MAX_TEXT


def read_regular(path, limit):
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_size > limit:
        raise ValueError(f"not an admitted regular file: {path}")
    return path.read_bytes()


def git(*args):
    return subprocess.run(["git", "-C", str(ROOT), *args], check=True,
                          capture_output=True, text=True).stdout.strip()


def current_source():
    return {"repository": REPOSITORY, "revision": git("rev-parse", "HEAD"),
            "tree": git("rev-parse", "HEAD^{tree}"),
            "dirty": bool(git("status", "--porcelain", "--untracked-files=no"))}


def link_flags(build_dir):
    commands = subprocess.run(["ninja", "-C", str(build_dir), "-t", "commands", "logoc.mjs"],
                              check=True, capture_output=True, text=True).stdout.splitlines()
    link = [line for line in commands if " -o logoc.mjs" in line]
    if len(link) != 1:
        raise ValueError("cannot identify the logoc.mjs link command")
    return [arg for arg in shlex.split(link[0]) if arg.startswith("-s")]


def check_build(payload):
    receipt = parse_json(payload["compiler/build.json"])
    if (not isinstance(receipt, dict) or receipt.get("schema") != "logoc-wasm-build-v1"
            or not source_identity(receipt.get("source"))
            or receipt.get("profiles") != PROFILES
            or receipt.get("linkFlags") != LINK_FLAGS):
        raise ValueError("unsupported or incomplete logoc build receipt")
    emcc = receipt.get("emccVersion")
    if not isinstance(emcc, str) or not emcc.startswith("emcc "):
        raise ValueError("build receipt does not identify emcc")
    outputs = receipt.get("outputs")
    if not isinstance(outputs, dict) or set(outputs) != {"logoc.mjs", "logoc.wasm"}:
        raise ValueError("build output inventory must contain the loader and WASM only")
    for name, record in outputs.items():
        data = payload["compiler/" + name]
        if record != {"sha256": sha256(data), "size": len(data)}:
            raise ValueError(f"build output identity mismatch: {name}")
    if payload["compiler/logoc.wasm"][:8] != b"\x00asm\x01\x00\x00\x00":
        raise ValueError("logoc.wasm is not a WebAssembly version 1 module")
    return receipt


def check_payload(payload, modes):
    if set(payload) != set(MEMBERS) or any(modes[name] != 0o644 for name in MEMBERS):
        raise ValueError("package members or modes differ from the fixed allowlist")
    receipt = check_build(payload)
    manifest = parse_json(payload["manifest.json"])
    if (not isinstance(manifest, dict) or manifest.get("schemaVersion") != 1
            or manifest.get("product") != PRODUCT
            or manifest.get("authenticity") != "external-sha256-required"
            or not source_identity(manifest.get("source"))):
        raise ValueError("unsupported or incomplete logoc package manifest")
    if manifest["source"] != receipt["source"]:
        raise ValueError("package source differs from the build receipt")
    files = manifest.get("files")
    if not isinstance(files, dict) or set(files) != set(FILES):
        raise ValueError("manifest files differ from the fixed allowlist")
    for name in FILES:
        if files[name] != {"mode": "0644", "sha256": sha256(payload[name]), "size": len(payload[name])}:
            raise ValueError(f"payload digest, size or mode mismatch: {name}")
    for name in NOTICES:
        if payload["licenses/" + name] != (ROOT / "web/licenses" / name).read_bytes():
            raise ValueError(f"notice differs from the reviewed text: {name}")
    if payload["README.md"] != README:
        raise ValueError("package guide differs from the reviewed text")
    if manifest.get("compilerBuild") != {"receipt": "compiler/build.json",
                                         "sha256": sha256(payload["compiler/build.json"]),
                                         "source": receipt["source"]}:
        raise ValueError("manifest does not bind the logoc build receipt")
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
                name = item.relative_to(path).as_posix()
                if name not in MEMBERS:
                    raise ValueError(f"unexpected package member: {name}")
                payload[name] = read_regular(item, limit_for(name))
                modes[name] = stat.S_IMODE(item.lstat().st_mode)
    else:
        info = path.lstat()
        maximum = MAX_WASM + len(MEMBERS) * (MAX_TEXT + 1024) + 10240
        if not stat.S_ISREG(info.st_mode) or info.st_size > maximum:
            raise ValueError("package archive must be a bounded regular file")
        with gzip.open(path, "rb") as stream:
            raw = stream.read(maximum + 1)
        if len(raw) > maximum:
            raise ValueError("expanded package exceeds the archive limit")
        with tarfile.open(fileobj=io.BytesIO(raw), mode="r:", ignore_zeros=True) as archive:
            for item in archive:
                limit = limit_for(item.name)
                if (item.name not in MEMBERS or item.name in payload or not item.isfile()
                        or not 0 <= item.size <= limit or item.uid or item.gid or item.mtime
                        or item.uname or item.gname or item.pax_headers):
                    raise ValueError(f"unexpected or noncanonical package member: {item.name}")
                with archive.extractfile(item) as stream:
                    payload[item.name] = stream.read(limit + 1)
                modes[item.name] = item.mode
                if len(payload[item.name]) != item.size:
                    raise ValueError(f"truncated package member: {item.name}")
    return check_payload(payload, modes)


def build(build_dir, output):
    build_dir = build_dir.resolve()
    payload = {}
    for name in COMPILER_FILES:
        payload["compiler/" + name] = read_regular(build_dir / name, limit_for(name))
    flags = link_flags(build_dir)
    if flags != LINK_FLAGS:
        raise ValueError(f"logoc link options differ from the reviewed profile: {flags}")
    emcc = subprocess.run(["emcc", "--version"], check=True, capture_output=True,
                          text=True).stdout.splitlines()[0].strip()
    source = current_source()
    if source["dirty"]:
        raise ValueError("package a clean checkout")
    for name in ("compile-logo.mjs", "compiler-worker.mjs"):
        if payload["compiler/" + name] != (ROOT / "compiler" / name).read_bytes():
            raise ValueError(f"{name} in the build differs from the checkout")
    payload["compiler/build.json"] = encode_json({
        "schema": "logoc-wasm-build-v1", "source": source, "emccVersion": emcc,
        "profiles": PROFILES, "linkFlags": flags,
        "outputs": {name: {"sha256": sha256(payload["compiler/" + name]),
                           "size": len(payload["compiler/" + name])}
                    for name in ("logoc.mjs", "logoc.wasm")},
    })
    for name in NOTICES:
        payload["licenses/" + name] = (ROOT / "web/licenses" / name).read_bytes()
    payload["README.md"] = README
    payload["manifest.json"] = encode_json({
        "schemaVersion": 1, "product": PRODUCT, "authenticity": "external-sha256-required",
        "source": source,
        "compilerBuild": {"receipt": "compiler/build.json",
                          "sha256": sha256(payload["compiler/build.json"]), "source": source},
        "files": {name: {"mode": "0644", "sha256": sha256(payload[name]), "size": len(payload[name])}
                  for name in FILES},
    })
    check_payload(payload, dict.fromkeys(payload, 0o644))
    output.parent.mkdir(parents=True, exist_ok=True)
    raw = io.BytesIO()
    with tarfile.open(fileobj=raw, mode="w", format=tarfile.USTAR_FORMAT) as archive:
        for name in sorted(payload):
            info = tarfile.TarInfo(name)
            info.size, info.mode, info.mtime = len(payload[name]), 0o644, 0
            info.uid = info.gid = 0
            info.uname = info.gname = ""
            archive.addfile(info, io.BytesIO(payload[name]))
    with tempfile.NamedTemporaryFile(dir=output.parent, delete=False) as temp:
        with gzip.GzipFile(fileobj=temp, mode="wb", mtime=0, filename="") as stream:
            stream.write(raw.getvalue())
    os.replace(temp.name, output)
    os.chmod(output, 0o644)
    return payload


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    make = commands.add_parser("build", help="package an Emscripten logoc build directory")
    make.add_argument("--build-dir", type=Path, default=ROOT / "build-logoc-wasm")
    make.add_argument("--output", type=Path, default=ROOT / "dist/logoc-browser.tar.gz")
    check = commands.add_parser("verify", help="verify an archive or unpacked package")
    check.add_argument("package", type=Path)
    args = parser.parse_args(argv)
    if args.command == "build":
        build(args.build_dir, args.output)
        data = args.output.read_bytes()
        print(f"{args.output}: {len(data)} bytes, sha256 {sha256(data)}")
    else:
        manifest = verify(args.package)
        print(f"{args.package}: verified {len(manifest['files']) + 1} files from {manifest['source']['revision']}")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        print(f"error: {error}", file=sys.stderr)
        sys.exit(1)
