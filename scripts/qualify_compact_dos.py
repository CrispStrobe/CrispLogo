#!/usr/bin/env python3
"""Qualify compact Logo C89 applications on ACK's 16-bit DOS target."""

import argparse
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile

from qualify_compact_ack import FIXTURES, RANGE_FAILURE, SUCCESS, checked, digest, verify
from qualify_compact_cpm import load_map


def build_case(args, work, stem):
    source = work / (stem + ".lgo")
    generated = source.with_suffix(".c")
    module = source.with_suffix(".e")
    image = source.with_suffix(".com")
    obj = source.with_suffix(".out")
    flat = work / "from-map.com"
    ack = args.sdk / "bin/ack"
    env = dict(os.environ, ACKDIR=str(args.sdk))

    shutil.copyfile(FIXTURES / source.name, source)
    checked([args.logoc, "--target", "c89", source.name, "-o", generated.name], work, env)
    checked([ack, "-mem22", "-c.e", generated.name], work, env)
    verify(module.read_bytes().splitlines()[0].strip(), b"mes 2,2,2", "EM22 module header")
    checked([sys.executable, args.ack_source / "scripts/external-em.py", "--ack", ack,
             "--model", "em22", "--runtime", "c", "--target", "msdos86",
             "-o", image.name, module.name], work, env)

    # The linked ACK object retains its map. Bind it to the DOS image before
    # using its section addresses to report the static single-segment layout.
    checked([ack, "-mmsdos86", "-.c", "-c.out", "-o", obj.name, module.name], work, env)
    checked([args.sdk / "bin/aslod", obj.name, flat.name], work, env)
    verify(digest(flat), digest(image), "DOS .COM matches independently flattened link")
    sections, symbols = load_map(args.sdk, obj, image, work, env)
    verify(symbols["begtext"], 0x100, "DOS .COM entry offset after the 256-byte PSP")
    verify(symbols["begbss"], sections[3][0], "BSS follows the loaded bytes")
    if symbols["endbss"] + 128 > 0xfffe:
        raise ValueError("image exceeds the DOS startup's 128-byte margin below initial SP")
    return image, {
        "sha256": {p.suffix[1:]: digest(p) for p in (source, generated, module, image)},
        "com_bytes": image.stat().st_size,
        "sections": {name: {"base": base, "size": size} for name, (base, size) in
                     zip(("text", "rom", "data", "bss"), sections)},
        "static_end_exclusive": symbols["endbss"],
        "segment_bytes_after_bss": 0x10000 - symbols["endbss"],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("logoc", "sdk", "ack-source"):
        parser.add_argument("--" + name, required=True, type=lambda p: Path(p).resolve())
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    report = {"target": "msdos86", "format": "DOS .COM", "cases": {}}
    with tempfile.TemporaryDirectory(prefix="logo-dos-") as directory:
        for stem in ("compact-console", "compact-range-failure"):
            work = Path(directory) / stem
            work.mkdir()
            _, report["cases"][stem] = build_case(args, work, stem)
    data = json.dumps(report, indent=2, sort_keys=True) + "\n"
    if args.report:
        args.report.write_text(data, encoding="ascii")
    else:
        sys.stdout.write(data)


if __name__ == "__main__":
    main()
