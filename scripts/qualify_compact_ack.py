#!/usr/bin/env python3
"""Run the compact Logo console fixtures through ACK EM44 and Linux/i386."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import shutil
import struct
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests/fixtures/compiler"
SUCCESS = (0, b"5\n40\n007\n9\ndone\n", b"")
RANGE_FAILURE = (1, b"before\n", b"compact-range-failure.lgo:4:7: "
                 b"numeric word outside compact range -32767..32767\n")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def execute(argv, work, env):
    result = subprocess.run(argv, cwd=work, env=env, stdin=subprocess.DEVNULL,
                            capture_output=True, timeout=30)
    return result.returncode, result.stdout, result.stderr


def checked(argv, work, env):
    status, out, err = execute(argv, work, env)
    if status:
        raise ValueError(f"{argv} exited {status}: {out!r} {err!r}")
    return out


def verify(observed, expected, context):
    if observed != expected:
        raise ValueError(f"{context}: expected {expected!r}, got {observed!r}")


def elf_sections(image):
    data = image.read_bytes()
    verify(data[:6], b"\x7fELF\x01\x01", "little-endian ELF32")
    verify(struct.unpack_from("<HH", data, 16), (2, 3), "i386 executable")
    offset, = struct.unpack_from("<I", data, 32)
    entry_size, count, string_index = struct.unpack_from("<HHH", data, 46)
    entries = [struct.unpack_from("<10I", data, offset + i * entry_size) for i in range(count)]
    strings = entries[string_index][4]
    sections = {}
    for name_at, _, flags, _, _, size, *_ in entries:
        if flags & 2:  # SHF_ALLOC
            name = data[strings + name_at:].split(b"\0", 1)[0].decode("ascii")
            sections[name] = size
    return sections


def budget(interpreter, image, work, expected):
    # Keep guest argv/environment fixed. Count only a verified stack trap as
    # "insufficient": a broken guest must not pass merely by exiting nonzero.
    low, high = 1, 16384
    while low < high:
        middle = (low + high) // 2
        observed = execute([interpreter, f"-s{middle}", image.name], work, {})
        if observed == expected:
            high = middle
        elif observed[0] != 0 and b'Stack overflow' in observed[2]:
            low = middle + 1
        else:
            raise ValueError(f"unexpected -s{middle} probe: {observed!r}")
    verify(execute([interpreter, f"-s{low}", image.name], work, {}), expected, "minimum stack limit")
    previous = execute([interpreter, f"-s{low-1}", image.name], work, {})
    if previous[0] == 0 or b'Stack overflow' not in previous[2]:
        raise ValueError(f"missing one-byte-below stack trap at {low-1}: {previous!r}")
    return low


def missing_startup(ack, interpreter, work, env):
    status, out, err = execute([ack, "-mem44", "status.e", "-o", "bare.img"], work, env)
    if status == 0:
        verify(execute([interpreter, "bare.img"], work, {}), (0, b"", b""), "missing startup")
        return {"link_status": 0, "runtime_status": 0, "image_created": True}
    if (status != 1 or out or b"Unresolved references" not in err or
            b"_m_a_i_n" not in err or (work / "bare.img").exists()):
        raise ValueError(f"unexpected missing-startup rejection: {status} {out!r} {err!r}")
    return {"link_status": status, "stderr": err.decode(), "image_created": False}


def qualify(args, work):
    ack = args.sdk / "bin/ack"
    interpreter = args.em_int or args.sdk / "lib/ack/em_int"
    env = dict(os.environ, ACKDIR=str(args.sdk))
    wrap = [sys.executable, args.external_em, "--ack", ack, "--model", "em44", "--runtime", "c"]
    report = {"sha256": {name: digest(path) for name, path in (
        ("logoc", args.logoc), ("ack", ack), ("em_int", interpreter),
        ("external-em.py", args.external_em))}, "cases": {}}
    report["host"] = {"system": platform.system(), "machine": platform.machine()}
    # SDK releases carry their supplier revision; a development staging tree
    # may only have tool hashes. Keep the two forms distinguishable.
    package_source = args.sdk / "SOURCE.json"
    if package_source.is_file():
        identity = json.loads(package_source.read_text(encoding="utf-8"))
        report["sdk"] = {key: identity[key] for key in ("repository", "revision", "sourceTree", "host")}
        report["sdk"]["source_manifest_sha256"] = digest(package_source)
    report["compiler_source_sha256"] = {
        "compiler/" + name: digest(ROOT / "compiler" / name) for name in
        ("main.c", "frontend.c", "compiler.h", "compact.c", "compact_runtime.h", "emit.c",
         "embed_runtime.cmake")}
    if args.qemu:
        report["sha256"]["qemu-i386"] = digest(args.qemu)
        report["i386_runner"] = checked([args.qemu, "--version"], work, {}).decode().splitlines()[0]
    else:
        report["i386_runner"] = "direct execution"
    for stem, expected in (("compact-console", SUCCESS), ("compact-range-failure", RANGE_FAILURE)):
        source = work / (stem + ".lgo")
        c_file, module = source.with_suffix(".c"), source.with_suffix(".e")
        image, elf = source.with_suffix(".img"), source.with_suffix(".elf")
        shutil.copyfile(FIXTURES / source.name, source)
        checked([args.logoc, "--target", "c89", source.name, "-o", c_file.name], work, env)
        checked([ack, "-mem44", "-c.e", c_file.name], work, env)
        em = module.read_text(encoding="ascii")
        verify(em.splitlines()[0].strip(), "mes 2,4,4", "EM44 frontend")
        module_identity = digest(module)
        checked(wrap + ["-o", image.name, module.name], work, env)
        checked(wrap + ["--target", "linux386", "-o", elf.name, module.name], work, env)
        verify(digest(module), module_identity, "same input to both links")

        verify(execute([interpreter, image.name], work, {}), expected, stem + " em_int")
        native = [args.qemu] if args.qemu else []
        verify(execute(native + [elf.resolve()], work, {}), expected, stem + " linux386")
        code, out, err = expected
        em_text, _, procedures, _, _, static_data = struct.unpack_from("<6I", image.read_bytes(), 16)
        local_bytes = dict((name, int(size)) for name, size in
                           re.findall(r"^ pro \$(\w+),(\d+)$", em, re.M))
        # ACK's i386 object keeps the compact support before the generated
        # procedures/main in the same .text section; anm prints hex offsets.
        # external-em.py keeps link intermediates private, so request the
        # measured object explicitly from the same validated EM module.
        obj = source.with_suffix(".o")
        checked([ack, "-mlinux386", "-.c", "-c.o", module.name, "-o", obj.name], work, env)
        symbols = checked([args.sdk / "bin/anm", "-n", obj.name], work, env).decode()
        starts = {name: int(address, 16) for address, name in
                  re.findall(r"^\s*([\da-f]+)\s+0\s+[-E]\s+_(\w+)$", symbols, re.M)}
        asize = checked([args.sdk / "bin/asize", obj.name], work, env).decode()
        text, rom, data, bss = map(int, asize.split(" = ")[0].split("+"))
        body_start = min(address for name, address in starts.items()
                         if name == "main" or re.fullmatch(r"procedure\d+", name))
        helper_offsets = [address for name, address in starts.items() if name.startswith("c_")]
        if not helper_offsets or min(helper_offsets) != 0 or max(helper_offsets) >= body_start:
            raise ValueError("unexpected compact helper layout in ACK i386 object")
        report["cases"][stem] = {
            "sha256": {p.suffix[1:]: digest(p) for p in (source, c_file, module, image, elf)},
            "observed_on_both": {"status": code, "stdout": out.decode(), "stderr": err.decode()},
            "em44": {"image_bytes": image.stat().st_size, "text_bytes": em_text,
                     "global_data_bytes": static_data, "procedure_count": procedures,
                     "procedure_local_bytes": local_bytes,
                     "minimum_passing_stack_limit": budget(interpreter, image, work, expected)},
            "linux386": {"elf_bytes": elf.stat().st_size, "allocated_sections": elf_sections(elf),
                         "program_object": {"compact_support_text": body_start,
                                            "generated_procedures_and_main_text": text - body_start,
                                            "rom": rom, "data": data, "bss": bss}}}
    # A constant status distinguishes the explicit C startup from either a
    # rejected bare module or the legacy startup's silent reset to zero.
    (work / "status.c").write_text("int main(void) { return 23; }\n", encoding="ascii")
    checked([ack, "-mem44", "-c.e", "status.c"], work, env)
    checked(wrap + ["-o", "status.img", "status.e"], work, env)
    verify(execute([interpreter, "status.img"], work, {}), (23, b"", b""), "C startup")
    report["startup_control"] = {"c_runtime": 23,
                                 "runtime_omitted": missing_startup(ack, interpreter, work, env)}
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--logoc", type=Path, required=True)
    parser.add_argument("--sdk", type=Path, required=True, help="unpacked ACK SDK root")
    parser.add_argument("--external-em", type=Path, required=True, help="matching ACK scripts/external-em.py")
    parser.add_argument("--em-int", type=Path, help="default: SDK lib/ack/em_int")
    parser.add_argument("--qemu", type=Path, help="qemu-i386 executable for hosts without direct i386 support")
    parser.add_argument("--report", type=Path, help="write JSON here (default stdout)")
    args = parser.parse_args()
    for name in ("logoc", "sdk", "external_em", "em_int", "qemu"):
        if getattr(args, name):
            setattr(args, name, getattr(args, name).resolve())
    with tempfile.TemporaryDirectory(prefix="logo-ack-") as directory:
        report = qualify(args, Path(directory))
    encoded = json.dumps(report, indent=2, sort_keys=True) + "\n"
    if args.report:
        args.report.write_text(encoded, encoding="utf-8")
    else:
        sys.stdout.write(encoded)


if __name__ == "__main__":
    main()
