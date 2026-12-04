#!/usr/bin/env python3
"""Profile compact Logo recursion and expression temporaries on ACK's 8080 CP/M emulator."""

import argparse
import json
import os
from pathlib import Path
import sys
import tempfile

from qualify_compact_ack import FIXTURES, RANGE_FAILURE, SUCCESS, checked, digest, execute, verify
from qualify_compact_cpm import guest_memory, load_map

REFERENCE_STACK = 4096
BUILDER = Path(__file__).with_name("build_compact_cpm.py").resolve()
GUARD_BYTES = 16  # The pinned ACK debugger has 16 one-byte watchpoints.


def programs():
    for name, result in (("compact-console", SUCCESS), ("compact-range-failure", RANGE_FAILURE)):
        yield name, (FIXTURES / (name + ".lgo")).read_text(), result[1] + result[2]
    recursive = ('to descend :n\n  if :n = 0 [output 7]\n'
                 '  output 0 + descend (:n - 1)\nend\n')
    yield "depth16", recursive + "print descend 15\n", b"7\n"
    yield "depth17", recursive + 'print "before\nprint descend 16\nprint "after\n', (
        b"before\ndepth17.lgo:3:14: compact procedure depth limit exceeded\n")
    # Both expressions perform 31 additions of the same variable. The right-
    # nested one keeps 31 left operands live as the emitter evaluates inputs.
    left = right = ":x"
    for _ in range(31):
        left = f"({left} + :x)"
        right = f"(:x + {right})"
    for name, expression in (("left32", left), ("right32", right)):
        yield name, 'make "x 1\nprint ' + expression + "\n", b"32\n"


def measure(args, work, stack_bytes, name, program, transcript):
    source = work / (name + ".lgo")
    source.write_text(program, encoding="ascii")
    image = source.with_suffix(".com")
    obj = source.with_suffix(".out")
    env = dict(os.environ, ACKDIR=str(args.sdk))
    checked([sys.executable, BUILDER, source, "-o", image, "--logoc", args.logoc, "--sdk", args.sdk,
             "--ack-source", args.ack_source, "--stack-bytes", str(stack_bytes),
             "--linked-output", obj], work, env)
    sections, symbols = load_map(args.sdk, obj, image, work, env)
    verify(symbols["STACKSIZE"], stack_bytes, "stack reservation")
    memory = guest_memory(args.runner, image, symbols, work, guard=GUARD_BYTES)
    memory["minimum_sp"] = symbols["stack"] + stack_bytes - memory["stack_peak"]
    console = transcript.replace(b"\n", b"\r\n")
    verify(execute([args.runner, image], work, {}), (0, console, b""), name + " CP/M console")
    return {"logo_sha256": digest(source), "com_sha256": digest(image), "com_bytes": image.stat().st_size,
            "console": console.decode("ascii"), "memory": memory,
            "sections": {key: {"base": base, "size": size} for key, (base, size) in
                         zip(("text", "rom", "data", "bss"), sections)}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("logoc", "sdk", "ack-source", "runner"):
        parser.add_argument("--" + name, required=True, type=lambda p: Path(p).resolve())
    parser.add_argument("--stack-bytes", type=int, default=2048)
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    if not GUARD_BYTES < args.stack_bytes <= 0xffff:
        parser.error("reservation must fit a 16-bit address and leave room for the stack guard")

    def profile(directory, reserve):
        return {name: measure(args, directory, reserve, name, program, transcript)
                for name, program, transcript in programs()}

    with tempfile.TemporaryDirectory(prefix="logo-cpm-stack-") as tmp:
        work = Path(tmp)
        # Keep the constrained image out of the emulator until a generous
        # reference run has left enough space for the debugger guard.
        if args.stack_bytes < REFERENCE_STACK:
            reference = profile(work, REFERENCE_STACK)
            worst = max(reference, key=lambda name: reference[name]["memory"]["stack_peak"])
            peak = reference[worst]["memory"]["stack_peak"]
            if args.stack_bytes < peak + GUARD_BYTES:
                parser.exit(1, f"{worst} needs {peak} stack bytes + {GUARD_BYTES} guard bytes; "
                            f"requested {args.stack_bytes}. Smaller images were not run.\n")
        cases = profile(work, args.stack_bytes)
    report = {"stack_reservation": args.stack_bytes, "stack_guard_bytes": GUARD_BYTES, "cases": cases,
              "sha256": {name: digest(path) for name, path in (("logoc", args.logoc), ("runner", args.runner),
                         ("ack", args.sdk / "bin/ack"), ("boot.s", args.ack_source / "plat/cpm/boot.s"))}}
    data = json.dumps(report, indent=2, sort_keys=True) + "\n"
    if args.report:
        args.report.write_text(data, encoding="ascii")
    else:
        sys.stdout.write(data)


if __name__ == "__main__":
    main()
