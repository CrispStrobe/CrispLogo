#!/usr/bin/env python3
"""Build a compact Logo CP/M-80 COM with a per-program stack reservation."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile


ACK_REVISION = "734ac2999c30323dda7d699130ee4fa4abbd3ff5"
BOOT_SHA256 = "0da23993c34b526d7f9877652b0d30520f7cffc20ad0d7e98b97b12d89398178"
STOCK_STACK = 512
# With BDOS at FF00h, the pinned startup keeps 806h bytes for the CCP.
RUNNER_HEAP_CEILING = 0xff00 - 0x806


def build(args, work):
    sdk = args.sdk
    ack = sdk / "bin/ack"
    env = dict(os.environ, ACKDIR=str(sdk))
    env.pop("ACKFE", None)
    manifest = json.loads((sdk / "SOURCE.json").read_text(encoding="utf-8"))
    if manifest.get("revision") != ACK_REVISION:
        raise ValueError(f"requires the ACK SDK at {ACK_REVISION}")

    machine = "-mcpm"
    if args.ack_source is not None:
        startup = (args.ack_source / "plat/cpm/boot.s").read_bytes()
        if hashlib.sha256(startup).hexdigest() != BOOT_SHA256:
            raise ValueError(f"expected plat/cpm/boot.s from ACK {ACK_REVISION}")
        # Keep the distribution's restart helpers and exact descriptor/link order.
        (work / "boot.s").write_bytes(startup.replace(
            b"STACKSIZE = 512", f"STACKSIZE = {args.stack_bytes}".encode("ascii")))
        subprocess.run([ack, machine, "-DUSE_I80_RSTS", "-c.o", "boot.s"],
                       cwd=work, env=env, check=True)
        descriptor = (sdk / "share/ack/descr/cpm").read_bytes()
        boot = b"{PLATFORMDIR}/boot.o"
        if descriptor.count(boot) != 1:
            raise ValueError("unexpected ACK CP/M startup in the target descriptor")
        (work / "cpm-stack").write_bytes(descriptor.replace(boot, b"boot.o"))
        machine = "-mcpm-stack"

    # Preserve the Logo basename in runtime diagnostics, independently of checkout location.
    subprocess.run([args.logoc, "--target", "c89", args.source.name, "-o", work / "program.c"],
                   cwd=args.source.parent, check=True)
    subprocess.run([ack, "-mem22", "-c.e", "program.c"], cwd=work, env=env, check=True)
    subprocess.run([ack, machine, "-.c", "-c.out", "-o", "program.out", "program.e"],
                   cwd=work, env=env, check=True)
    names = subprocess.check_output([sdk / "bin/anm", "-n", "program.out"], cwd=work, text=True)
    symbols = {name: int(value, 16) for value, name in re.findall(
        r"^\s*([0-9a-f]+)\s+[A0-4]\s+[-E]\s+(STACKSIZE|stack|endbss)$", names, re.M)}
    if symbols.get("STACKSIZE") != args.stack_bytes:
        raise ValueError("linked stack reservation differs from the requested size")
    if not (0x100 <= symbols["stack"] < symbols["stack"] + args.stack_bytes
            <= symbols["endbss"] < RUNNER_HEAP_CEILING):
        raise ValueError("static storage and stack do not fit below the runner's F6FAh heap ceiling")
    subprocess.run([sdk / "bin/aslod", "program.out", "program.com"], cwd=work, check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("-o", "--output", required=True, type=Path)
    parser.add_argument("--logoc", required=True, type=Path, help="native logoc executable")
    parser.add_argument("--sdk", required=True, type=Path, help="unpacked pinned ACK SDK")
    parser.add_argument("--ack-source", type=Path, help="pinned ACK source tree for rebuilding boot.o")
    parser.add_argument("--stack-bytes", default=STOCK_STACK, type=int,
                        help="guest stack bytes to reserve in BSS (default: 512)")
    parser.add_argument("--linked-output", type=Path, help="also save the symbol-bearing ACK executable")
    args = parser.parse_args()
    if not 1 <= args.stack_bytes <= 0xffff:
        parser.error("--stack-bytes must fit in a positive 16-bit value")
    if args.stack_bytes != STOCK_STACK and args.ack_source is None:
        parser.error("a custom stack requires --ack-source")
    args.sdk = args.sdk.resolve()
    args.logoc = args.logoc.resolve()
    args.source = args.source.absolute()
    outputs = [args.output] + ([args.linked_output] if args.linked_output else [])
    inputs = [args.source.resolve(), args.logoc]
    for path in outputs:
        dest = path.resolve()
        if (dest in inputs or args.sdk in dest.parents
                or (args.ack_source and args.ack_source.resolve() in dest.parents)):
            parser.error(f"output aliases a build input: {path}")
        if path.exists() and not path.is_file():
            parser.error(f"expected a regular output file: {path}")
        inputs.append(dest)

    try:
        with tempfile.TemporaryDirectory(dir=args.output.parent) as directory:
            work = Path(directory).resolve()
            build(args, work)
            image = work / "program.com"
            if args.linked_output is None:
                image.replace(args.output)
                return
            # Keep the previous map if publishing the corresponding COM fails.
            with tempfile.TemporaryDirectory(dir=args.linked_output.parent) as staging:
                previous = Path(staging) / "previous.out"
                if os.path.lexists(args.linked_output):
                    shutil.copy2(args.linked_output, previous, follow_symlinks=False)
                staged = Path(staging) / "program.out"
                shutil.copyfile(work / "program.out", staged)
                staged.replace(args.linked_output)
                try:
                    image.replace(args.output)
                except OSError:
                    if os.path.lexists(previous):
                        previous.replace(args.linked_output)
                    else:
                        args.linked_output.unlink()
                    raise
    except (ValueError, KeyError, OSError, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"{parser.prog}: {exc}\n")


if __name__ == "__main__":
    main()
