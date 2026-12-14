#!/usr/bin/env python3
"""Verify retained desktop receipts without changing any original evidence.

Run this file after adding another platform's original ZIP and extracted folder.
Only the derivative desktop-verification.json is written. --require-all rejects
an incomplete six-platform collection; --artifacts accepts the GitHub REST
artifact-list JSON to additionally check the service's archive sizes/digests.
This verifies the recorded executions and binary inspections, not a local rerun
of other operating systems or a rehash of binaries absent from the archives.
"""

import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET
import zipfile


SOURCE_SHA = "776033a4dc3819e582b6a195d8eb2c4d3ed1b055"
HERE = Path(__file__).resolve().parent
ROOT = next(parent for parent in HERE.parents if (parent / "AGENTS.md").is_file())
FLAGS = ["-std=c99", "-pedantic-errors", "-Wall", "-Wextra", "-Werror", "-O2"]
TARGETS = {
    "desktop-linux-receipts": ("linux-x86_64", "Linux", "x86_64", "linux"),
    "desktop-linux-arm64-receipts": ("linux-arm64", "Linux", "aarch64", "linux-arm64"),
    "desktop-macos-x86_64-receipts": ("macos-x86_64", "Darwin", "x86_64", "macos-x86_64"),
    "desktop-macos-arm64-receipts": ("macos-arm64", "Darwin", "arm64", "macos"),
    "desktop-windows-x64-receipts": ("windows-x64", "Windows", "AMD64", "windows-x64"),
    "desktop-windows-arm64-receipts": ("windows-arm64", "Windows", "ARM64", "windows-arm64"),
}
INPUTS = (
    "docs/qualification/receipts/2026-12-04-mit-source/pico-logo-example-sources.zip",
    "examples/compiler/squares.lgo", "examples/compiler/svg_host.c",
    "tests/fixtures/compiler/parcel-transcripts.json", "tests/fixtures/compiler/squares-trace.json",
)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def valid_digest(value):
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value) is not None


def read_json(path):
    return json.loads(path.read_bytes())


def slash(path):
    return path.replace("\\", "/")


def archive_inventory(name, service_artifacts):
    archive_path, extracted = HERE / (name + ".zip"), HERE / name
    require(archive_path.is_file() and extracted.is_dir(), name + ": archive/extraction missing")
    if name == "desktop-generated-c99":
        expected = {"manifest.json", "hello.c", "parcel.c", "runtime-error.c", "squares.c"}
    else:
        expected = {"abi.json", "source.txt", "driver/report.json"}
        if name == "desktop-linux-receipts":
            expected.add("applications/report.json")
        else:
            expected.update(mode + "/" + file for mode in ("native", "transferred")
                            for file in ("manifest.json", "report.json"))
    files = [path for path in extracted.rglob("*") if path.is_file() or path.is_symlink()]
    require({path.relative_to(extracted).as_posix() for path in files} == expected,
            name + ": extracted file inventory differs")
    require(not any(path.is_symlink() for path in files), name + ": unexpected linked receipt")
    raw = archive_path.read_bytes()
    result = {"bytes": len(raw), "sha256": digest(raw), "members": {}}
    with zipfile.ZipFile(archive_path) as archive:
        entries = [entry for entry in archive.infolist() if not entry.is_dir()]
        require(len(entries) == len(expected) and {entry.filename for entry in entries} == expected,
                name + ": ZIP file inventory differs")
        require(archive.testzip() is None, name + ": ZIP CRC check failed")
        for entry in sorted(entries, key=lambda item: item.filename):
            payload = archive.read(entry)
            require(payload == (extracted / entry.filename).read_bytes(),
                    name + "/" + entry.filename + ": extracted bytes differ from original ZIP")
            result["members"][entry.filename] = {
                "bytes": len(payload), "sha256": digest(payload), "crc32": f"{entry.CRC:08x}",
                "crlf_pairs": payload.count(b"\r\n"), "matches_extracted_bytes": True,
            }
    if service_artifacts is not None:
        matches = [item for item in service_artifacts if item.get("name") == name]
        require(len(matches) == 1, name + ": expected one service artifact record")
        artifact = matches[0]
        require(artifact["size_in_bytes"] == len(raw), name + ": service artifact size differs")
        require(artifact.get("digest") == "sha256:" + result["sha256"],
                name + ": service artifact SHA-256 differs")
        head = artifact.get("workflow_run", {}).get("head_sha")
        require(head in (None, SOURCE_SHA), name + ": service source differs")
        result["service_artifact_id"] = artifact["id"]
        result["matches_service_size_and_digest"] = True
    return result


def fixture_sources():
    with zipfile.ZipFile(ROOT / INPUTS[0]) as archive:
        return {"hello": archive.read("samples/hello"), "parcel": archive.read("games/parcel"),
                "squares": (ROOT / "examples/compiler/squares.lgo").read_bytes(),
                "runtime-error": b'print "before\nprint 1 / 0\nprint "after\n'}


def check_drawing(svg, expected):
    ns = "{http://www.w3.org/2000/svg}"
    root = ET.fromstring(svg)
    require(root.tag == ns + "svg" and root.get("viewBox") == "0 0 640 480"
            and len(root) == 1, "unexpected squares SVG root")
    group = root[0]
    require(group.tag == ns + "g" and group.get("transform") == "translate(320 240) scale(1 -1)"
            and group.get("stroke") == "black" and group.get("fill") == "none"
            and len(group) == len(expected), "unexpected squares SVG group/segment count")
    for index, (line, ideal) in enumerate(zip(group, expected)):
        coordinates = [float(line.attrib[key]) for key in ("x1", "y1", "x2", "y2")]
        require(line.tag == ns + "line" and all(math.isfinite(value) for value in coordinates)
                and all(abs(actual - wanted) <= 0.0001 for actual, wanted in zip(coordinates, ideal)),
                f"squares SVG segment {index} differs")


def expected_observations():
    cases = read_json(ROOT / "tests/fixtures/compiler/parcel-transcripts.json")
    expected = {
        "hello": {"stdin": "", "status": 0, "stdout": "Hello from Pico Logo\n", "stderr": ""},
        "runtime-error": {"stdin": "", "status": 1, "stdout": "before\n",
                          "stderr": "runtime-error.lgo:2:9: Can't divide by zero\n"},
        "squares": {"stdin": "", "status": 0, "stderr": ""},
    }
    for case in cases:
        expected["parcel-" + case["name"]] = {
            "stdin": case["stdin"], "status": 0, "stdout": case["stdout"], "stderr": ""}
        if case["name"] == "balanced":
            prompts = [line for line in case["stdout"].splitlines(keepends=True)
                       if line.startswith("Parcel weight ")]
            replies = [word + "\r\n" for word in case["stdin"].splitlines()]
            require(len(prompts) == len(replies) == 4, "unexpected live Parcel fixture")
            expected["parcel-live-crlf"] = {
                "status": 0, "stdout": case["stdout"], "stderr": "",
                "exchanges": [dict(prompt=prompt, reply=reply) for prompt, reply in zip(prompts, replies)],
            }
        if case["name"] == "invalid":
            expected["parcel-control-z"] = {
                "stdin": "\x1a\n", "status": 0, "stdout": case["stdout"], "stderr": ""}
    return expected


def check_applications(path, manifest_path, manifest, host, abi_by_path,
                       abi_prefix, expected, segments):
    report = read_json(path)
    require(report["manifest_sha256"] == digest(manifest_path.read_bytes()), str(path) + ": manifest hash")
    require(report["compiler_sha256"] == manifest["compiler_sha256"], str(path) + ": compiler hash")
    require("clang" in report["cc_version"].lower(), str(path) + ": missing Clang identity")
    flags = FLAGS + (["-isysroot", host["sdk_path"]] if host["system"] == "Darwin" else [])
    require(report["cflags"] == flags, str(path) + ": compiler flags differ")
    svg_bytes = (ROOT / "examples/compiler/svg_host.c").read_bytes().replace(b"\r\n", b"\n")
    if host["system"] == "Windows":
        svg_bytes = svg_bytes.replace(b"\n", b"\r\n")
    require(report["svg_host_sha256"] == digest(svg_bytes), str(path) + ": SVG host bytes differ")
    observations = report["observations"]
    require(len(observations) == len(expected) and [item["case"] for item in observations] == list(expected),
            str(path) + ": observations missing, duplicated or out of order")
    for observation in observations:
        wanted = expected[observation["case"]]
        require(all(observation.get(key) == value for key, value in wanted.items()),
                str(path) + ": outcome differs for " + observation["case"])
        require(set(observation) == set(wanted) | {"case"} | ({"stdout"} if observation["case"] == "squares" else set()),
                str(path) + ": observation schema differs")
        if observation["case"] == "squares":
            check_drawing(observation["stdout"], segments)
    require(set(report["programs"]) == set(manifest["programs"]), str(path) + ": program set differs")
    for name, program in report["programs"].items():
        require({key: program[key] for key in ("source", "source_sha256", "c_sha256")}
                == manifest["programs"][name], str(path) + ": C/source identity differs for " + name)
        binary = abi_by_path[abi_prefix + "/" + slash(program["binary"])]
        require(binary["sha256"] == program["binary_sha256"], str(path) + ": binary ABI hash differs for " + name)
    return {"observations": len(observations), "cases": list(expected),
            "manifest_sha256": report["manifest_sha256"], "compiler_sha256": report["compiler_sha256"],
            "svg_segments": len(segments), "recorded_binary_hashes_match_abi": True}


def check_driver(path, system, machine, compiler_sha):
    report = read_json(path)
    require(report["passed"] is True and "error" not in report, str(path) + ": failed driver receipt")
    require((report["os"], report["machine"], report["compiler_sha256"])
            == (system, machine, compiler_sha), str(path) + ": driver source/host identity differs")
    names = ["compile", "positioned-error", "same-file", "hard-link", "symbolic-link"]
    names += (["case-only-alias", "locked-replacement"] if system == "Windows" else ["failed-write"])
    names.append("successful-replacement")
    runs = report["runs"]
    require([run["case"] for run in runs] == names, str(path) + ": missing/extra driver cases")
    initial = runs[0]["destination_sha256"]
    require(valid_digest(initial), str(path) + ": invalid initial output hash")
    aliases = {"same-file", "hard-link", "symbolic-link", "case-only-alias"}
    for run in runs:
        name, args = run["case"], run["argv"]
        require(len(args) == 4 and args[2] == "-o", str(path) + ": unexpected driver arguments")
        require(slash(args[0]) == "relocated compiler 🐢/logoc" + (".exe" if system == "Windows" else ""),
                str(path) + ": relocated compiler path differs")
        require(run["status"] == (0 if name in ("compile", "successful-replacement") else 1)
                and run["stdout"] == "" and run["temporary_files"] == [], str(path) + ": driver outcome differs")
        source = b'print "first\n  run :body\n' if name == "positioned-error" else (
            b"print 43\n" if name in ("failed-write", "locked-replacement", "successful-replacement") else b"print 42\n")
        require(run["source_sha256"] == digest(source), str(path) + ": driver input hash differs")
        error = run["stderr"].replace("\r\n", "\n")
        if name in ("compile", "successful-replacement"):
            require(error == "", str(path) + ": successful driver case has an error")
        elif name == "positioned-error":
            require(error == args[1] + ":2:3: unsupported or unknown procedure (run)\n",
                    str(path) + ": authored error path/position differs")
        elif name in aliases:
            require(error == args[3] + ": output names the input file\n", str(path) + ": alias diagnostic differs")
        elif name == "failed-write":
            require(error == args[3] + ": unable to write generated program\n"
                    and run["file_size_limit_bytes"] == 1024, str(path) + ": failed-write evidence differs")
        else:
            require(re.fullmatch(re.escape(args[3]) + r": cannot replace output \(Windows error \d+\)\n", error),
                    str(path) + ": locked replacement diagnostic differs")
        wanted = digest(source) if name in aliases else initial
        if name == "successful-replacement":
            require(valid_digest(run["destination_sha256"]) and run["destination_sha256"] != initial,
                    str(path) + ": successful replacement did not change the output")
        else:
            require(run["destination_sha256"] == wanted, str(path) + ": protected file changed")
    return {"cases": names, "count": len(names), "protected_files_preserved": True,
            "temporary_output_files": 0, "compiler_sha256": compiler_sha}


def check_abi(path, target, system, machine):
    report = read_json(path)
    host = report["host"]
    require(report["target"] == target and (host["system"], host["machine"]) == (system, machine),
            str(path) + ": native host does not match target")
    require("clang" in host["compiler"]["version"].lower(), str(path) + ": missing native Clang identity")
    if system == "Darwin":
        require(host["proc_translated"] in ("0", "unavailable"), str(path) + ": translated macOS execution")
        require(host["hardware_arm64"] == "1" if machine == "arm64" else
                host["hardware_arm64"] in ("0", "unavailable") and host["cpu_vendor"] == "GenuineIntel",
                str(path) + ": macOS hardware evidence differs")
    if system == "Windows":
        require(host["process_machine"] == 0 and int(host["native_machine"], 16)
                == (0x8664 if machine == "AMD64" else 0xaa64), str(path) + ": translated Windows execution")
    binaries = report["binaries"]
    by_path = {slash(binary["path"]): binary for binary in binaries}
    require(len(by_path) == len(binaries) == (5 if target == "linux-x86_64" else 9),
            str(path) + ": ABI executable inventory differs")
    for binary in binaries:
        require(binary["architectures"] == [machine] and valid_digest(binary["sha256"])
                and binary["bytes"] > 0 and binary["dependencies"], str(path) + ": incomplete binary evidence")
        header = binary["header"]
        if system == "Linux":
            fields = dict(re.findall(r"^\s*([^:\n]+?):\s+(.+)$", header, re.MULTILINE))
            require(binary["format"] == "ELF64" and fields.get("Class") == "ELF64"
                    and fields.get("Machine") == ("AArch64" if machine == "aarch64" else "Advanced Micro Devices X86-64")
                    and fields.get("Data") == "2's complement, little endian"
                    and fields.get("Type", "").split()[:1] in (["EXEC"], ["DYN"])
                    and int(fields.get("Entry point address", "0"), 16) != 0,
                    str(path) + ": ELF executable header differs")
        elif system == "Darwin":
            require(binary["format"] == "Mach-O" and re.search(r"\bEXECUTE\b", header),
                    str(path) + ": Mach-O executable header differs")
        else:
            entry = re.search(r"AddressOfEntryPoint: (0x[0-9A-Fa-f]+)", header)
            code = 0x8664 if machine == "AMD64" else 0xaa64
            actual = re.search(r"Machine: IMAGE_FILE_MACHINE_(\w+) \((0x[0-9A-Fa-f]+)\)", header)
            require(binary["format"] == "PE32+" and actual and actual[1] == machine
                    and int(actual[2], 16) == code and "Magic: 0x20B" in header
                    and "IMAGE_FILE_EXECUTABLE_IMAGE" in header and "IMAGE_FILE_DLL " not in header
                    and "IMAGE_SUBSYSTEM_WINDOWS_CUI" in header and entry and int(entry[1], 16) != 0,
                    str(path) + ": PE console executable header differs")
            pointers = re.findall(r"CHPEMetadataPointer: (0x[0-9A-Fa-f]+)", binary["load_config"])
            require(all(int(pointer, 16) == 0 for pointer in pointers), str(path) + ": hybrid PE image")
    return host, by_path


def verify(service_artifacts):
    available = [name for name in TARGETS if (HERE / (name + ".zip")).exists() or (HERE / name).exists()]
    missing = [TARGETS[name][0] for name in TARGETS if name not in available]
    inventories = {name: archive_inventory(name, service_artifacts)
                   for name in ["desktop-generated-c99", *available]}
    generated = HERE / "desktop-generated-c99"
    manifest_path = generated / "manifest.json"
    reference = read_json(manifest_path)
    sources = fixture_sources()
    require(set(reference["programs"]) == set(sources), "reference program inventory differs")
    for name, source in sources.items():
        expected = {"source": name + ".lgo", "source_sha256": digest(source),
                    "c_sha256": digest((generated / (name + ".c")).read_bytes())}
        require(reference["programs"][name] == expected, name + ": reference fixture bytes differ")
    observations = expected_observations()
    segments = read_json(ROOT / "tests/fixtures/compiler/squares-trace.json")["segments"]
    platforms = {}
    for name in available:
        folder = HERE / name
        target, system, machine, prefix = TARGETS[name]
        require((folder / "source.txt").read_bytes() == SOURCE_SHA.encode() + b"\n",
                name + ": recorded source revision differs")
        host, binaries = check_abi(folder / "abi.json", target, system, machine)
        compiler_path = "build-host/logoc" + (".exe" if system == "Windows" else "")
        compiler = binaries[compiler_path]["sha256"]
        driver = check_driver(folder / "driver/report.json", system, machine, compiler)
        reports = {}
        modes = ("applications",) if target == "linux-x86_64" else ("transferred", "native")
        for mode in modes:
            mode_manifest_path = manifest_path if mode == "applications" else folder / mode / "manifest.json"
            manifest = read_json(mode_manifest_path)
            require(manifest["programs"] == reference["programs"], name + ": regenerated C/source hashes differ")
            require(manifest["compiler_sha256"] == (compiler if mode == "native" else reference["compiler_sha256"]),
                    name + ": native/producer compiler identity differs")
            if mode == "transferred":
                require(mode_manifest_path.read_bytes() == manifest_path.read_bytes(), name + ": transferred manifest bytes differ")
            reports[mode] = check_applications(folder / mode / "report.json", mode_manifest_path, manifest,
                                              host, binaries, prefix + "/" + mode,
                                              observations, segments)
        require(target != "linux-x86_64" or compiler == reference["compiler_sha256"], "producer compiler hash differs")
        platforms[target] = {
            "source_sha": SOURCE_SHA, "system": system, "machine": machine,
            "native_compiler_sha256": compiler, "abi_inspections": len(binaries),
            "driver": driver, "applications": reports,
            "regenerated_c_matches": 0 if target == "linux-x86_64" else len(sources),
        }
    return {
        "expected_source_sha": SOURCE_SHA, "verified_available_receipts": True,
        "six_platform_complete": not missing, "missing_platforms": missing,
        "scope": "Original ZIP/extraction bytes, source and manifest identities, recorded outcomes and ABI evidence; application binaries are not retained in these ZIPs.",
        "service_artifact_comparison": "passed" if service_artifacts is not None else "not supplied; local archive hashes recorded",
        "totals": {
            "platforms": len(platforms), "original_zip_archives": len(inventories),
            "verified_extracted_files": sum(len(item["members"]) for item in inventories.values()),
            "reference_c_files": len(sources),
            "regenerated_c_matches": sum(item["regenerated_c_matches"] for item in platforms.values()),
            "application_observations": sum(sum(mode["observations"] for mode in item["applications"].values()) for item in platforms.values()),
            "driver_cases": sum(item["driver"]["count"] for item in platforms.values()),
            "abi_inspections": sum(item["abi_inspections"] for item in platforms.values()),
        },
        "reference_manifest_sha256": digest(manifest_path.read_bytes()),
        "reference_programs": reference["programs"], "platforms": platforms, "archives": inventories,
        "repository_fixture_inputs": {path: {"bytes": (ROOT / path).stat().st_size,
                                             "sha256": digest((ROOT / path).read_bytes())} for path in INPUTS},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--require-all", action="store_true")
    parser.add_argument("--artifacts", type=Path, help="GitHub REST artifact-list JSON with names, sizes and digests")
    args = parser.parse_args()
    artifacts = None
    if args.artifacts:
        metadata = read_json(args.artifacts)
        artifacts = metadata if isinstance(metadata, list) else metadata["artifacts"]
    result = verify(artifacts)
    (HERE / "desktop-verification.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"totals": result["totals"], "missing_platforms": result["missing_platforms"],
                      "six_platform_complete": result["six_platform_complete"]}, sort_keys=True))
    return 2 if args.require_all and not result["six_platform_complete"] else 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, KeyError, OSError, zipfile.BadZipFile) as error:
        sys.exit("desktop receipt verification failed: " + str(error))
