"""Inventory the generated Pico application's actual LLD inputs and extracted members."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import re
import shlex
import tarfile


def inventory(build, sdk, toolchain):
    roots = {"build": build, "sdk": sdk, "toolchain": toolchain,
             "project": Path(__file__).resolve().parents[1]}

    def label(path):
        path = path.resolve()
        for prefix, root in roots.items():
            if path.is_relative_to(root):
                relative = path.relative_to(root).as_posix()
                # CMake encodes an out-of-tree SDK's absolute path in object names.
                if prefix == "build":
                    object_dir = "CMakeFiles/logo_pico.dir/"
                    absolute_sdk = sdk.as_posix().lstrip("/") + "/"
                    if relative.startswith(object_dir + absolute_sdk):
                        relative = object_dir + "sdk/" + relative[len(object_dir + absolute_sdk):]
                return f"{prefix}/{relative}"
        raise ValueError(f"input outside the build, SDK, toolchain and project: {path}")

    def identity(name):
        # LLD names archive members as path/to/lib.a(member.o).
        archive, sep, tail = name.partition(".a(")
        if sep:
            if not tail.endswith(")"):
                raise ValueError(f"invalid archive member: {name}")
            return label(build / (archive + ".a")), tail[:-1]
        return label(build / name), None

    sources = {}
    for entry in json.loads((build / "compile_commands.json").read_text()):
        directory = Path(entry["directory"])
        if "output" in entry:
            output = entry["output"]
        else:
            argv = entry.get("arguments") or shlex.split(entry["command"])
            output = argv[argv.index("-o") + 1]
        sources[label(directory / output)] = label(directory / entry["file"])

    # LLD copies files it actually opened here, including unused archives and
    # the SDK linker scripts. Hash these copies, independently of the map.
    inputs = {}
    with tarfile.open(build / "logo_pico.link.tar") as repro:
        for file in repro:
            _, entry = file.name.split("/", 1)
            if entry in ("response.txt", "version.txt") or not file.isfile():
                continue
            path = label(Path("/") / entry)
            row = {"sha256": hashlib.sha256(repro.extractfile(file).read()).hexdigest()}
            if path in sources:
                row["source"] = sources[path]
            inputs[path] = row

    extracted = {}
    referrer_members = set()
    with (build / "logo_pico.extract.tsv").open(newline="") as trace:
        rows = csv.DictReader(trace, delimiter="\t")
        if rows.fieldnames != ["reference", "extracted", "symbol"]:
            raise ValueError("unexpected LLD --why-extract format")
        for row in rows:
            path, member = identity(row["extracted"])
            if path not in inputs or not member:
                raise ValueError(f"unrecorded extraction: {row['extracted']}")
            reference = row["reference"]
            if reference != "<internal>":
                origin, origin_member = identity(reference)
                if origin not in inputs:
                    raise ValueError(f"unrecorded archive referrer: {reference}")
                if origin_member:
                    referrer_members.add((origin, origin_member))
                    reference = f"{origin}({origin_member})"
                else:
                    reference = origin
            extracted[path, member] = {"member": member, "symbol": row["symbol"],
                                       "reference": reference}

    # The trace may list a dependent member before the member that requested it.
    for path, member in sorted(referrer_members - extracted.keys()):
        raise ValueError(f"archive referrer was not extracted: {path}({member})")

    # Input-section rows in an LLD map carry the object's name before ':(...)'.
    # DWARF sections also have nonzero offsets in the map, but are outside
    # these Pico 2 flash and SRAM regions and do not enter the device image.
    mapped = {}
    pattern = re.compile(r"^\s*([0-9a-f]+)\s+[0-9a-f]+\s+([0-9a-f]+)\s+\d+\s+(.+):\(.*\)$")
    for line in (build / "logo_pico.elf.map").read_text().splitlines():
        row = pattern.match(line)
        if not row or not int(row[2], 16) or row[3] == "<internal>":
            continue
        address = int(row[1], 16)
        if not (0x10000000 <= address < 0x10400000 or 0x20000000 <= address < 0x20082000):
            continue
        key = identity(row[3])
        path, member = key
        if path not in inputs or (member and key not in extracted):
            raise ValueError(f"map entry absent from recorded linker inputs: {row[3]}")
        mapped[key] = mapped.get(key, 0) + int(row[2], 16)
    if not mapped:
        raise ValueError("empty LLD map or no mapped input sections")
    for path, row in sorted(inputs.items()):
        if path.endswith(".a"):
            row["extracted"] = []
        elif path.endswith((".o", ".obj")):
            row["mapped_section_bytes"] = mapped.get((path, None), 0)
    for key, row in sorted(extracted.items()):
        row["mapped_section_bytes"] = mapped.get(key, 0)
        inputs[key[0]]["extracted"].append(row)
    return dict(sorted(inputs.items()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("build", type=Path)
    parser.add_argument("--sdk", required=True, type=Path)
    parser.add_argument("--toolchain", required=True, type=Path)
    args = parser.parse_args()
    print(json.dumps(inventory(args.build.resolve(), args.sdk.resolve(),
                               args.toolchain.resolve()), indent=2))
