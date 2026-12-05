#!/usr/bin/env python3
"""Measure compact C89 programs on ACK's full EM22 interpreter."""

import argparse
import json
import os
from pathlib import Path
import re
import shutil
import struct
import sys
import tempfile

from qualify_compact_ack import FIXTURES, RANGE_FAILURE, SUCCESS, budget, checked, digest, execute, verify


def heap_budget(interpreter, image, work, expected):
    # ACK stdio can recover from an arena allocation failure and still produce the
    # exact transcript. Count caught heap traps in the interpreter's message log.
    def without_heap_trap(limit):
        log = work / "int.mess"
        log.unlink(missing_ok=True)
        observed = execute([interpreter, f"-h{limit}", image.name], work, {})
        if b"Heap overflow" in log.read_bytes():
            return False
        verify(observed, expected, f"{image.name} with -h{limit}")
        return True

    low, high = 1, 16384
    while low < high:
        middle = (low + high) // 2
        if without_heap_trap(middle):
            high = middle
        else:
            low = middle + 1
    if not without_heap_trap(low) or (low > 1 and without_heap_trap(low - 1)):
        raise ValueError(f"heap limit boundary unconfirmed for {image.name}")
    # Zero disables the option; a result of 1 would only be an upper bound.
    return low


def qualify(args, work):
    env = dict(os.environ, ACKDIR=str(args.sdk))
    ack = args.sdk / "bin/ack"
    interpreter = args.em_int or args.sdk / "lib/ack/em_int"
    link = [sys.executable, args.external_em, "--ack", ack, "--model", "em22", "--runtime", "c"]
    report = {"sha256": {name: digest(path) for name, path in (
              ("logoc", args.logoc), ("ack", ack), ("em_int", interpreter),
              ("external-em.py", args.external_em))}, "cases": {}}

    def build(stem):
        checked([ack, "-mem22", "-c.e", stem + ".c"], work, env)
        module = work / (stem + ".e")
        verify(module.read_bytes().splitlines()[0].strip(), b"mes 2,2,2", "EM22 module")
        image = work / (stem + ".img")
        checked(link + ["-o", image.name, module.name], work, env)
        verify(struct.unpack_from("<HH", image.read_bytes(), 8), (2, 2), "image ABI")
        return module, image

    # In addition to the original success/error fixtures, exercise the two
    # bounds together in one process, then each failure in a fresh process.
    recursive = ('to descend :n\n  if :n = 0 [output 7]\n'
                 '  output 0 + descend (:n - 1)\nend\n')
    cases = {
        "compact-console": ((FIXTURES / "compact-console.lgo").read_text(), SUCCESS),
        "compact-range-failure": ((FIXTURES / "compact-range-failure.lgo").read_text(), RANGE_FAILURE),
        "bounds": (recursive + 'print product 151 217\nprint difference 0 32767\n'
                   'print sum "32767 "-32767\nprint descend 15\n',
                   (0, b"32767\n-32767\n0\n7\n", b"")),
        "depth": (recursive + 'print "before\nprint descend 16\nprint "after\n',
                  (1, b"before\n", b"depth.lgo:3:14: compact procedure depth limit exceeded\n")),
        "underflow": ('make "n -32767\nprint "before\nprint difference :n 1\n',
                      (1, b"before\n", b"underflow.lgo:3:7: integer outside compact range -32767..32767\n")),
        "wide-product": ('make "n 32767\nprint product :n :n\n',
                         (1, b"", b"wide-product.lgo:2:7: integer outside compact range -32767..32767\n")),
    }
    for stem, (program, expected) in cases.items():
        source = work / (stem + ".lgo")
        source.write_text(program, encoding="ascii")
        c_file = source.with_suffix(".c")
        checked([args.logoc, "--target", "c89", source.name, "-o", c_file.name], work, env)
        module, image = build(stem)
        verify(execute([interpreter, image.name], work, {}), expected, stem)
        em = module.read_text(encoding="ascii")
        text, _, procedures, _, _, global_data = struct.unpack_from("<6H", image.read_bytes(), 16)
        pools = dict((name, int(size)) for name, size in
                     re.findall(r"^(c_(?:frames|locals|globals))\n bss (\d+),", em, re.M))
        verify(pools, {"c_frames": 64, "c_locals": 384, "c_globals": 192}, "EM22 static pools")
        stack_limit = budget(interpreter, image, work, expected)
        heap_limit = heap_budget(interpreter, image, work, expected)
        verify(execute([interpreter, f"-s{stack_limit}", f"-h{heap_limit}", image.name],
                       work, {}), expected, stem + " simultaneous limits")
        if b"Trap occurred" in (work / "int.mess").read_bytes():
            raise ValueError(stem + " trapped within measured limits")
        report["cases"][stem] = {
            "sha256": {p.suffix[1:]: digest(p) for p in (source, c_file, module, image)},
            "status": expected[0], "stdout": expected[1].decode(), "stderr": expected[2].decode(),
            "image_bytes": image.stat().st_size, "text_bytes": text, "global_data_bytes": global_data,
            "procedure_count": procedures, "pool_bytes": pools,
            "procedure_local_bytes": {name: int(size) for name, size in
                                      re.findall(r"^ pro \$(\w+),(\d+)$", em, re.M)},
            "minimum_stack_limit_bytes": stack_limit, "minimum_heap_limit_without_trap_bytes": heap_limit,
            "verified_together_without_traps": True,
        }

    # Measure the same typedefs the generated program used, with the target
    # compiler and interpreter. This probe has its own image and allocation costs.
    (work / "widths.c").write_text(
        '#include <stddef.h>\n#define main compact_main\n#include "compact-console.c"\n#undef main\n'
        'int main(void) {\n  return printf("%d %d %d %d %d %d %d %d\\n", CHAR_BIT, '
        '(int)sizeof(int), (int)sizeof(long), (int)sizeof(void *), (int)sizeof(size_t), '
        '(int)sizeof(CValue), (int)sizeof(CBinding), (int)sizeof(CFrame)) < 0;\n}\n', encoding='ascii')
    _, image = build("widths")
    observed = execute([interpreter, image.name], work, {})
    verify(observed, (0, b"8 2 4 2 2 4 6 4\n", b""), "measured widths")
    report["abi"] = dict(zip(("CHAR_BIT", "int", "long", "pointer", "size_t", "CValue", "CBinding", "CFrame"),
                             map(int, observed[1].split())))
    # Compile an actual EM44 translation, verify its header, then request EM22.
    shutil.copyfile(work / "compact-console.c", work / "wrong.c")
    checked([ack, "-mem44", "-c.e", "wrong.c"], work, env)
    verify((work / "wrong.e").read_bytes().splitlines()[0].strip(), b"mes 2,4,4", "mixed control")
    status, out, err = execute(link + ["-o", "wrong.img", "wrong.e"], work, env)
    if status != 2 or out or b"4/4 but em22 requires 2/2" not in err or (work / "wrong.img").exists():
        raise ValueError(f"EM44 in EM22 negative control failed: {status} {out!r} {err!r}")
    report["mixed_model_rejection"] = {"status": status, "stderr": err.decode(), "image_created": False}
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--logoc", type=Path, required=True)
    parser.add_argument("--sdk", type=Path, required=True)
    parser.add_argument("--external-em", type=Path, required=True)
    parser.add_argument("--em-int", type=Path, help="default: SDK lib/ack/em_int")
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    for arg in ("logoc", "sdk", "external_em", "em_int"):
        if getattr(args, arg):
            setattr(args, arg, getattr(args, arg).resolve())
    with tempfile.TemporaryDirectory(prefix="logo-em22-") as directory:
        report = qualify(args, Path(directory))
    data = json.dumps(report, indent=2, sort_keys=True) + "\n"
    if args.report:
        args.report.write_text(data, encoding="ascii")
    else:
        sys.stdout.write(data)


if __name__ == "__main__":
    main()
