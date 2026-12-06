#!/usr/bin/env python3
"""Rebuild the Linux x86-64 logoc twice using the reviewed musl/LLVM provider."""
# Copyright 2026 Pico Logo fork contributors. See LICENSE (MIT).

import argparse
from collections import Counter
import csv
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess

from qualify_compact_musl import PROVIDER_RECEIPT, ROOT, link_inputs, sha

HELLO = Path("tests/fixtures/ple/logo/hello.lgo")
RELOCATED = Path("relocated Größe")
TOOLS = ("clang", "lld", "readelf")


def run(command, cwd=None):
    result = subprocess.run(command, cwd=cwd, env={"LC_ALL": "C", "PATH": os.defpath},
                            capture_output=True, timeout=240)
    if result.returncode:
        raise ValueError(f"{command[0]} exited {result.returncode}:\n"
                         + (result.stdout + result.stderr).decode(errors="replace")[-8000:])
    return result


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def check_provider(args):
    pinned = json.loads(PROVIDER_RECEIPT.read_text())
    inputs = link_inputs(args)
    for name, file in inputs.items():
        if sha(file) != pinned["inputs"][name]:
            raise ValueError(f"unreviewed linker input: {name}")
    for name in TOOLS:
        if sha(getattr(args, name)) != pinned["tools"][name]:
            raise ValueError(f"unreviewed tool: {name}")
    for name, digest in pinned["headers"].items():
        if sha(args.includes / Path(name).relative_to("musl-include")) != digest:
            raise ValueError(f"unreviewed header: {name}")
    # musl implements libm in libc. Authorize CMake's -lm only against the
    # provider's empty compatibility archive, searched in the build directory.
    inputs["libm.a"] = inputs["libc.a"].with_name("libm.a")
    if inputs["libm.a"].read_bytes() != b"!<arch>\n":
        raise ValueError("expected an empty libm.a")
    return inputs


def normalized(text, directory, args):
    replacements = {directory: "${BUILD}", args.source: "${SOURCE}",
                    args.includes: "${MUSL_HEADERS}", args.clang.parent.parent: "${LLVM}"}
    for path, replacement in sorted(replacements.items(), key=lambda item: -len(str(item[0]))):
        text = text.replace(str(path), replacement)
    return text


def configure(directory, args):
    # Retain the logoc target and its CMake-generated objects and libraries.
    # Replace the implicit host C driver link with a closed static LLD link.
    rule = directory / "logoc-link.cmake"
    rule.write_text(
        'set(CMAKE_C_LINK_EXECUTABLE [=[' + shlex.quote(str(args.lld)) +
        " -m elf_x86_64 --static --gc-sections --build-id=none --trace "
        "--why-extract=members.tsv -Map=link.map -o <TARGET> crt1.o crti.o <OBJECTS> "
        "--start-group -L. <LINK_LIBRARIES> libc.a builtins.a --end-group crtn.o > link.trace]=])\n")
    flags = ["--no-default-config", "--target=x86_64-linux-musl", "-nostdinc",
             "-isystem", str(args.includes), "-ffunction-sections", "-fdata-sections",
             "-fno-ident", "-fdebug-compilation-dir=.", f"-ffile-prefix-map={args.source}=source",
             f"-ffile-prefix-map={directory}=build"]
    run([args.cmake, "-G", "Ninja", "-S", args.source, "-B", directory, "-DBUILD_FOR_HOST=ON",
         "-DBUILD_TESTING=OFF", "-DCMAKE_BUILD_TYPE=Release", "-DCMAKE_C_FLAGS_RELEASE=-O2 -DNDEBUG",
         "-DCMAKE_TRY_COMPILE_TARGET_TYPE=STATIC_LIBRARY", f"-DCMAKE_C_COMPILER={args.clang}",
         f"-DCMAKE_USER_MAKE_RULES_OVERRIDE={rule}", f"-DCMAKE_MAKE_PROGRAM={args.ninja}",
         "-DCMAKE_AR=/usr/bin/ar", "-DCMAKE_RANLIB=/usr/bin/ranlib",
         f"-DCMAKE_C_FLAGS={shlex.join(flags)}"])
    run([args.ninja, "-j4", "logoc"], directory)


def record_build_inputs(directory, args):
    # Ninja owns Clang's depfiles after the build. Include the source inputs to
    # custom commands as well (embedded runtimes, help, licenses, generators).
    deps = run([args.ninja, "-t", "deps"], directory).stdout.decode()
    names = {line[4:] for line in deps.splitlines() if line.startswith("    ")}
    source_files = {args.source / "CMakeLists.txt"}
    generated = set()
    headers = {}
    for name in names:
        file = (directory / name).resolve()
        if file.is_relative_to(args.includes):
            headers["musl-include/" + file.relative_to(args.includes).as_posix()] = sha(file)
        elif file.is_relative_to(directory):
            generated.add(file)
        elif file.is_relative_to(args.source):
            source_files.add(file)
        else:
            raise ValueError(f"compiler read a dependency outside the build, source or provider: {file}")
    for name in run([args.ninja, "-t", "inputs", "logoc"], directory).stdout.decode().splitlines():
        # Ninja shell-escapes paths with spaces in the default output.
        file = (directory / shlex.split(name)[0]).resolve()
        if file.is_relative_to(args.source) and not file.is_relative_to(directory):
            source_files.add(file)
    if not headers or not generated:
        raise ValueError("missing compiler dependencies")
    write_json(directory / "sources.json", {
        "source": {f.relative_to(args.source).as_posix(): sha(f) for f in source_files},
        "generated": {f.relative_to(directory).as_posix(): sha(f) for f in generated}})
    write_json(directory / "headers.json", headers)
    return headers


def record_commands(directory, args):
    commands = json.loads((directory / "compile_commands.json").read_text())
    target_commands = []
    for entry in commands:
        argv = shlex.split(entry["command"])
        # Limit the compilation database to the objects actually built for logoc.
        obj = Path(argv[argv.index("-o") + 1])
        if not (directory / obj).is_file():
            continue
        target_commands.append([normalized(arg, directory, args) for arg in argv])
        if Path(entry["file"]) == args.source / "compiler/main.c":
            trace = run([*argv, "-###"], directory).stderr.decode()
            (directory / "driver.trace").write_text(normalized(trace, directory, args))
    if not target_commands or not (directory / "driver.trace").exists():
        raise ValueError("missing logoc compiler commands")
    write_json(directory / "compile.json", sorted(target_commands))
    # Retain the actual expanded LLD command, including CMake's libraries.
    command = run([args.ninja, "-t", "commands", "logoc"], directory).stdout.decode().splitlines()[-1]
    start = command.index(" -m elf_x86_64")
    end = command.index(" > link.trace", start)
    write_json(directory / "link.json", ["ld.lld", *shlex.split(command[start:end])])


def inspect_link(directory, args):
    with (directory / "members.tsv").open() as stream:
        members = [row["extracted"] for row in csv.DictReader(stream, delimiter="\t")]
    if not all(re.fullmatch(r"(?:liblogo_(?:core|devices)|libc|builtins)\.a\([^()]+\)", m)
               for m in members):
        raise ValueError("unexpected archive in extraction ledger")
    linked = (directory / "link.trace").read_text().splitlines()
    objects = [name for name in json.loads((directory / "link.json").read_text()) if name.endswith(".o")]
    if Counter(linked) != Counter(members + objects):
        raise ValueError("LLD input trace disagrees with the extraction ledger and link command")
    maps = set(re.findall(r"^\s*\S+\s+\S+\s+\S+\s+\d+\s+(\S+):\(.*$",
                          (directory / "link.map").read_text(), re.M)) - {"<internal>"}
    if not maps or maps - set(linked) or not all(m in maps for m in objects):
        raise ValueError("unexpected LLD map contributors")
    elf = run([args.readelf, "-hW", "-lW", "-dW", "logoc"], directory).stdout
    (directory / "elf.txt").write_bytes(elf)
    if (b"ELF64" not in elf or b"Advanced Micro Devices X86-64" not in elf
            or b"EXEC (Executable file)" not in elf or b"INTERP" in elf or b"DYNAMIC" in elf
            or b"There is no dynamic section" not in elf):
        raise ValueError("expected a statically linked Linux x86-64 executable")
    return sorted(members), sorted(maps), objects


def run_relocated(directory, args):
    moved = directory / RELOCATED
    moved.mkdir()
    shutil.copy2(directory / "logoc", moved / "logoc")
    shutil.copyfile(args.source / HELLO, moved / "hello.lgo")
    result = run(["./logoc", "--target", "c99", "hello.lgo", "-o", "hello.c"], moved)
    if result.stdout or result.stderr:
        raise ValueError("unexpected compiler output for Hello")
    # This native C toolchain is an execution oracle, outside the shipped ELF.
    run(["cc", "-std=c99", "hello.c", "-lm", "-o", "hello"], moved)
    result = run(["./hello"], moved)
    if result.stdout != b"Hello, World!\n" or result.stderr:
        raise ValueError("relocated compiler's Hello application returned unexpected output")
    (moved / "stdout").write_bytes(result.stdout)


def build(directory, args, inputs):
    directory.mkdir()
    for name, file in inputs.items():
        (directory / name).symlink_to(file)
    configure(directory, args)
    headers = record_build_inputs(directory, args)
    record_commands(directory, args)
    members, maps, objects = inspect_link(directory, args)
    run_relocated(directory, args)
    names = ["logoc", "driver.trace", "compile.json", "link.json", "link.trace", "members.tsv",
             "link.map", "elf.txt", "sources.json", "headers.json", "liblogo_core.a", "liblogo_devices.a",
             *objects, *inputs, *(str(RELOCATED / f) for f in ("logoc", "hello.lgo", "hello.c", "stdout"))]
    files = {name: sha(directory / name) for name in sorted(set(names))}
    return {"files": files, "headers": headers, "extractedMembers": members, "mapContributors": maps,
            "elf": files["logoc"], "elfBytes": (directory / "logoc").stat().st_size,
            "inputs": {name: files[name] for name in inputs}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=ROOT, help="compiler source checkout")
    for name in (*TOOLS, "builtins", "musl-root", "output"):
        parser.add_argument("--" + name, required=True, type=Path)
    for name in ("cmake", "ninja"):
        parser.add_argument("--" + name, type=Path, default=shutil.which(name),
                            help=f"build-only {name} executable (defaults to PATH)")
    args = parser.parse_args()
    if not args.cmake or not args.ninja:
        parser.error("cmake and ninja must be installed, or supplied with --cmake and --ninja")
    try:
        for key, path in vars(args).items():
            # Retain ld.lld's basename, which selects the LLD frontend.
            setattr(args, key, Path(path).absolute() if key == "lld" else Path(path).resolve())
        args.includes = args.musl_root / "include/x86_64-linux-musl"
        inputs = check_provider(args)
        args.output.mkdir()
        first = build(args.output / "first", args, inputs)
        second = build(args.output / "second", args, inputs)
        if first != second:
            changed = [key for key in first["files"] if first["files"][key] != second["files"].get(key)]
            raise ValueError(f"clean builds differ: {', '.join(changed)}")
        first["tools"] = {name: sha(getattr(args, name)) for name in TOOLS}
        first["toolVersions"] = {name: run([getattr(args, name), "--version"]).stdout
                                 .decode().splitlines()[0] for name in TOOLS}
        write_json(args.output / "receipt.json", first)
        print(f"{first['elfBytes']} bytes, ELF sha256 {first['elf']}, "
              f"{len(first['extractedMembers'])} archive extractions, two relocated Hello executions")
    except (OSError, ValueError, subprocess.TimeoutExpired) as error:
        parser.exit(1, f"logoc qualification: {error}\n")


if __name__ == "__main__":
    main()
