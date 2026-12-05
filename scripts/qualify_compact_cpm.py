#!/usr/bin/env python3
"""Run two compact Logo applications on ACK's 8080 CP/M emulator and measure their fit."""
# Copyright 2026 Pico Logo fork contributors. See LICENSE (MIT).
import argparse
import json
from pathlib import Path
import os
import re
import shutil
import subprocess
import sys
import tempfile

from qualify_compact_ack import FIXTURES, RANGE_FAILURE, SUCCESS, checked, digest, execute, verify


def instructions(stream, watchpoints):
    pending = set(watchpoints)
    registers = re.compile(rb" sp=([0-9a-f]{4}) af=\w+ bc=\w+ de=\w+ hl=([0-9a-f]{4})$")
    instruction = re.compile(rb"([0-9a-f]{4}) : [0-9a-f ]+ : ([^\n]+)")
    for line in stream:
        if b"Watchpoint hit:" in line:
            raise ValueError(f"guest wrote to its stack guard: {line.strip()!r}")
        if b"(current value:" in line:
            address = re.search(rb"([0-9a-f]{4}) \(current value:", line)
            pending.discard(int(address[1], 16))
        record = registers.search(line)
        if record:
            op = instruction.fullmatch(next(stream, b"").rstrip(b"\n"))
            if not op:
                raise ValueError("incomplete ACK debugger instruction")
            yield int(record[1], 16), int(record[2], 16), int(op[1], 16), op[2].decode("ascii")
    verify(pending, set(), "debugger armed all requested stack watchpoints")


def guest_memory(runner, com, symbols, cwd, guard=0):
    # boot.s sets up a private stack in BSS and restores the loader's SP on exit.
    stack = symbols["stack"]
    top = stack + symbols["STACKSIZE"]
    if not 0 <= guard <= 16 or guard >= symbols["STACKSIZE"]:
        raise ValueError("invalid debugger watchpoint count")
    active = False
    min_sp = top
    heap_end = symbols["endbss"]
    tpa_limit = None
    stack_switches = 0
    last = None
    setup = f"lxi sp, 0x{top:04x}"
    ramtop = f"shld 0x{symbols['_cpm_ramtop']:04x}"
    ram = f"shld 0x{symbols['_cpm_ram']:04x}"
    # Stream the pre-instruction trace. A larger BSS or recursive procedure can
    # generate millions of debugger lines. GNU stdbuf keeps guest console
    # writes from splitting the register records, and timeout bounds the run.
    watchpoints = range(stack, stack + guard)
    commands = "".join(f"w {addr:x}\n" for addr in watchpoints) + ("w\n" if guard else "")
    with subprocess.Popen(["timeout", "60", "stdbuf", "-oL", runner, "-d", com],
                          cwd=cwd, stdin=subprocess.PIPE, stdout=subprocess.PIPE) as proc:
        try:
            proc.stdin.write((commands + "tracing 1\ng\n").encode())
            proc.stdin.close()
            for sp, hl, pc, op in instructions(proc.stdout, watchpoints):
                if active:
                    if sp < stack + guard or sp > top:
                        raise ValueError(f"guest SP {sp:04x} outside its guarded stack")
                    min_sp = min(min_sp, sp)
                if op == setup:
                    active = True
                    stack_switches += 1
                if pc == symbols["saved_sp"] - 1 and op == "lxi sp, 0xfefc":
                    active = False
                    stack_switches += 1
                if op == ramtop:
                    tpa_limit = hl
                if op == ram:
                    heap_end = max(heap_end, hl)
                last = pc, op
            verify(proc.wait(), 0, "ACK instruction trace exit status")
        finally:
            if proc.poll() is None:
                proc.terminate()
    verify(last, (0xfefe, "out 0xfe"), "guest return to the loader's termination trampoline")
    verify(stack_switches, 2, "guest stack setup and restoration")
    verify(tpa_limit, 0xff00 - 0x806, "ACK CP/M startup's CCP-preserving ceiling")
    # Independently read the four allocator bytes from guest RAM at exit.
    # These fixtures grow their break monotonically through ACK's stdio setup.
    addresses = [symbols[name] + byte for name in ("_cpm_ram", "_cpm_ramtop") for byte in (0, 1)]
    debug = f"b {symbols['__exit']:x}\ng\n" + "".join(f"m {addr:x} 1\n" for addr in addresses) + "g\n"
    snapshot = subprocess.run([runner, "-d", com], input=debug.encode(), capture_output=True,
                              cwd=cwd, timeout=30, check=True)
    values = bytes(int(value, 16) for value in re.findall(
        rb"debug> [0-9a-f]{4} : +([0-9a-f]{2}) +:", snapshot.stdout))
    verify(values, heap_end.to_bytes(2, "little") + tpa_limit.to_bytes(2, "little"),
           "traced heap break and ceiling agree with guest memory at exit")
    if active or not stack < min_sp < top or heap_end >= tpa_limit:
        raise ValueError("compact application did not fit the guest memory budget")
    return {"stack_base": stack, "stack_reservation": top - stack, "stack_peak": top - min_sp,
            "stack_free_at_peak": min_sp - stack, "static_end": symbols["endbss"],
            "peak_program_break": heap_end, "heap_growth": heap_end - symbols["endbss"],
            "heap_ceiling_exclusive": tpa_limit, "gap_to_ceiling": tpa_limit - heap_end,
            "guest_return_pc": last[0]}


def load_map(sdk, obj, image, work, env):
    map_text = checked([sdk / "bin/ashow", obj], work, env).decode()
    sections = [(int(a, 16), int(n, 16)) for a, n in re.findall(
        r"startaddress in machine\s+0x(\w+)\s+section size in machine\s+0x(\w+)", map_text)]
    verify(sections[0][0], 0x100, "COM load address")
    verify(sections[3][0] - 0x100, image.stat().st_size, "COM load size")
    names = checked([sdk / "bin/anm", "-n", obj], work, env).decode()
    symbols = {name: int(address, 16) for address, name in re.findall(
        r"^\s*([0-9a-f]+)\s+[A0-4]\s+[-E]\s+(\S+)$", names, re.M)}
    verify(sum(sections[3]), symbols["endbss"], "end of static storage")
    return sections, symbols


def check_case(args, work, stem, expected):
    env = dict(os.environ, ACKDIR=str(args.sdk))
    ack = args.sdk / "bin/ack"
    source = work / (stem + ".lgo")
    shutil.copyfile(FIXTURES / source.name, source)
    module = work / (stem + ".e")
    image = work / (stem + ".com")
    obj = work / (stem + ".out")
    checked([args.logoc, "--target", "c89", source.name, "-o", stem + ".c"], work, env)
    checked([ack, "-mem22", "-c.e", stem + ".c"], work, env)
    verify(module.read_bytes().splitlines()[0].strip(), b"mes 2,2,2", "EM22 module header")
    checked([sys.executable, args.external_em, "--ack", ack, "--model", "em22", "--runtime", "c",
             "--target", "cpm", "-o", image.name, module.name], work, env)
    # Obtain the section and symbol maps from the same driver. Independently
    # flatten this intermediate and require the result to equal the executed COM.
    checked([ack, "-mcpm", "-.c", "-c.out", "-o", obj.name, module.name], work, env)
    checked([args.sdk / "bin/aslod", obj.name, "from-map.com"], work, env)
    verify(digest(work / "from-map.com"), digest(image), "linked map applies to this COM")
    sections, symbols = load_map(args.sdk, obj, image, work, env)
    moved = work / "relocated Größe" / (stem + ".com")
    moved.parent.mkdir(exist_ok=True)
    image.rename(moved)
    console = (expected[1] + expected[2]).replace(b"\n", b"\r\n")
    # Both streams are mapped to the CP/M console. The host exit reports that
    # the emulator completed; the two different transcripts identify the cases.
    verify(execute([args.runner, moved], work, {}), (0, console, b""), "CP/M console")
    memory = guest_memory(args.runner, moved, symbols, work)
    return {"logo_sha256": digest(source), "module_sha256": digest(module), "com_sha256": digest(moved),
            "com_bytes": moved.stat().st_size, "console": console.decode("ascii"), "memory": memory,
            "sections": {k: {"base": base, "size": size} for k, (base, size) in
                         zip(("text", "rom", "data", "bss"), sections)}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("logoc", "sdk", "external-em", "runner"):
        parser.add_argument("--" + name, required=True, type=lambda p: Path(p).resolve())
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="logo-cpm-") as directory:
        cases = {stem: check_case(args, Path(directory), stem, expected)
                 for stem, expected in (("compact-console", SUCCESS), ("compact-range-failure", RANGE_FAILURE))}
    report = {"runner_sha256": digest(args.runner), "ack_sha256": digest(args.sdk / "bin/ack"),
              "external_em_sha256": digest(args.external_em), "logoc_sha256": digest(args.logoc), "cases": cases}
    data = json.dumps(report, indent=2, sort_keys=True) + "\n"
    if args.report:
        args.report.write_text(data, encoding="utf-8")
    else:
        sys.stdout.write(data)


if __name__ == "__main__":
    main()
