#!/usr/bin/env python3
"""Inspect native compiler and application binaries for the desktop receipt."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import subprocess


NATIVE_HOSTS = {
    "windows-x64": ("Windows", "AMD64"),
    "windows-arm64": ("Windows", "ARM64"),
    "macos-arm64": ("Darwin", "arm64"),
    "macos-x86_64": ("Darwin", "x86_64"),
    "linux-x86_64": ("Linux", "x86_64"),
    "linux-arm64": ("Linux", "aarch64"),
}
ELF_MACHINES = {"x86_64": "Advanced Micro Devices X86-64", "aarch64": "AArch64"}
PE_MACHINES = {"AMD64": 0x8664, "ARM64": 0xAA64}


def query(*args):
    return subprocess.check_output(args, text=True, env={**os.environ, "LC_ALL": "C"}).strip()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def inspect_host(target, cc):
    expected = NATIVE_HOSTS[target]
    actual = (platform.system(), platform.machine())
    require(actual == expected, f"expected {expected}, running on {actual}")
    system, architecture = actual
    version = query(cc, "--version")
    require("clang" in version.lower(), f"expected Clang, got {version}")
    host = {
        "system": actual[0], "machine": actual[1], "kernel_release": platform.release(),
        "compiler": {"command": cc, "version": version, "default_target": query(cc, "-dumpmachine"),
                     "resource_dir": query(cc, "-print-resource-dir")},
    }
    if system == "Darwin":
        # Intel systems can omit both the optional arm64 and Rosetta keys.
        arm64 = query("sysctl", "-in", "hw.optional.arm64")
        translated = query("sysctl", "-in", "sysctl.proc_translated")
        require(translated in ("0", ""), "cannot qualify a translated macOS process")
        if architecture == "arm64":
            require(arm64 == "1", "expected Apple Silicon hardware")
        else:
            vendor = query("sysctl", "-n", "machdep.cpu.vendor")
            require(arm64 in ("0", "") and vendor == "GenuineIntel", "expected Intel hardware")
            host["cpu_vendor"] = vendor
        host.update({
            "macos_version": query("sw_vers", "-productVersion"),
            "macos_build": query("sw_vers", "-buildVersion"),
            "hardware_arm64": arm64 or "unavailable", "proc_translated": translated or "unavailable",
            "sdk_version": query("xcrun", "--sdk", "macosx", "--show-sdk-version"),
            "sdk_path": query("xcrun", "--sdk", "macosx", "--show-sdk-path"),
        })
    elif system == "Windows":
        import ctypes
        from ctypes import wintypes
        # IsWow64Process2 reports a zero process machine for native execution.
        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        probe = kernel.IsWow64Process2
        probe.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.WORD), ctypes.POINTER(wintypes.WORD)]
        probe.restype = wintypes.BOOL
        process, native = wintypes.WORD(), wintypes.WORD()
        if not probe(wintypes.HANDLE(-1), ctypes.byref(process), ctypes.byref(native)):
            raise ctypes.WinError(ctypes.get_last_error())
        require(process.value == 0 and native.value == PE_MACHINES[architecture],
                f"expected native Windows {architecture}")
        host.update({"windows_version": platform.version(), "process_machine": process.value,
                     "native_machine": hex(native.value)})
    else:
        host["distribution"] = platform.freedesktop_os_release()["PRETTY_NAME"]
    return host


def inspect_binary(path, target, cc):
    system, architecture = NATIVE_HOSTS[target]
    require(path.is_file() and os.access(path, os.X_OK), f"expected executable file: {path}")
    data = path.read_bytes()
    item = {"path": str(path), "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}
    path = path.resolve()
    if system == "Darwin":
        archs = query("lipo", "-archs", path)
        header = query("otool", "-hv", path)
        require(data.startswith(b"\xcf\xfa\xed\xfe") and archs == architecture and
                re.search(r"\bEXECUTE\b", header), f"expected thin executable Mach-O {architecture}: {path}")
        dependencies = [line.strip() for line in query("otool", "-L", path).splitlines()[1:]]
        item.update({"format": "Mach-O", "architectures": [archs], "header": header,
                     "dependencies": dependencies})
    elif system == "Windows":
        import shutil
        # Use the same LLVM-MinGW installation that produced the executables.
        readobj = Path(shutil.which(cc)).with_name("llvm-readobj.exe")
        header = query(readobj, "--file-headers", path)
        entry = re.search(r"AddressOfEntryPoint: (0x[0-9A-Fa-f]+)", header)
        machine = re.search(r"^\s*Machine: IMAGE_FILE_MACHINE_(\w+) \((0x[0-9A-Fa-f]+)\)$",
                            header, re.MULTILINE)
        require(machine and machine[1] == architecture and int(machine[2], 16) == PE_MACHINES[architecture]
                and "Magic: 0x20B" in header
                and "IMAGE_FILE_EXECUTABLE_IMAGE" in header and "IMAGE_FILE_DLL " not in header
                and "IMAGE_SUBSYSTEM_WINDOWS_CUI" in header and entry and int(entry[1], 16) != 0,
                f"expected {architecture} PE32+ console executable: {path}")
        # Linked Arm64X and Arm64EC images can carry ordinary ARM64/AMD64 machine IDs.
        load_config = query(readobj, "--coff-load-config", path)
        chpe = re.findall(r"^\s*CHPEMetadataPointer: (0x[0-9A-Fa-f]+)$", load_config, re.MULTILINE)
        require(all(int(pointer, 16) == 0 for pointer in chpe), f"unexpected hybrid PE image: {path}")
        imports = re.findall(r"^  Name: (.+)$", query(readobj, "--coff-imports", path), re.MULTILINE)
        require(imports, f"expected imported DLLs: {path}")
        item.update({"format": "PE32+", "architectures": [architecture], "header": header,
                     "load_config": load_config,
                     "dependencies": imports})
    else:
        header = query("readelf", "-hW", path)
        fields = dict(re.findall(r"^\s*([^:\n]+?):\s+(.+)$", header, re.MULTILINE))
        require(fields.get("Class") == "ELF64" and fields.get("Machine") == ELF_MACHINES[architecture]
                and fields.get("Data") == "2's complement, little endian"
                and fields.get("Type", "").split()[:1] in (["EXEC"], ["DYN"])
                and int(fields.get("Entry point address", "0"), 16) != 0,
                f"expected executable little-endian ELF64 {architecture}: {path}")
        segments = query("readelf", "-lW", path)
        interpreter = re.search(r"Requesting program interpreter: (.+?)\]", segments)
        needed = re.findall(r"\(NEEDED\).*?\[(.+?)\]", query("readelf", "-dW", path))
        item.update({"format": "ELF64", "architectures": [architecture], "header": header,
                     "interpreter": interpreter.group(1) if interpreter else None,
                     "dependencies": needed})
    return item


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", choices=tuple(NATIVE_HOSTS), required=True)
    parser.add_argument("--cc", required=True)
    parser.add_argument("--binary", type=Path, action="append", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = {"target": args.target, "host": inspect_host(args.target, args.cc),
              "binaries": [inspect_binary(binary, args.target, args.cc) for binary in args.binary]}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
