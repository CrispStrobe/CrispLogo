"""Check a generated Pico 2 Arm Clang Hello build and write its link-time bounds as JSON."""

import argparse
import json
from pathlib import Path
import re
import shlex
import struct
import subprocess
import tempfile

from verify_firmware_assets import FLASH, ROOT, check_uf2, digest, require

FLASH_BYTES = 4 * 1024 * 1024
RAM = 0x20000000
SCRATCH_X = 0x20080000
SCRATCH_Y = 0x20081000
RAM_END = 0x20082000
ARM_S = 0xE48BFF59
ABSOLUTE = 0xE48BFF57
HELLO_SHA256 = "41f6d76d095c9356e13188c4ce887915c12e4956cf5939e87f75a31221ae3883"


def verify_image_blocks(uf2, binary):
    require(0 < len(binary) <= FLASH_BYTES, "BIN outside Pico 2 flash capacity")
    check_uf2(uf2, binary)
    pages = (len(binary) + 255) // 256
    abs_blocks = 0
    for offset in range(0, len(uf2), 512):
        block = uf2[offset:offset + 512]
        flags, address, size, number, count, family = struct.unpack_from("<6I", block, 8)
        if family == ARM_S:
            require(flags == 0x2000 and number == (address - FLASH) // 256 and count == pages,
                    "incorrect Arm Secure UF2 flags or block numbering")
            tail = len(binary) - (address - FLASH)
            if tail < size:
                require(block[32 + tail:32 + size] == bytes(size - tail),
                        "nonzero UF2 padding beyond linked bytes")
        else:
            # picotool --abs-block emits one ignored page for the RP2350-E10 workaround.
            require(offset == 0 and (family, flags, address, size, number, count) ==
                    (ABSOLUTE, 0xa000, 0x10ffff00, 256, 0, 2) and
                    block[32:288] == bytes([0xef]) * 256 and
                    struct.unpack_from("<I", block, 288)[0] == 0x9957e304,
                    "unexpected UF2 family or malformed RP2350-E10 block")
            abs_blocks += 1
    return {"arm_secure_blocks": pages, "rp2350_e10_blocks": abs_blocks}


def link_memory(symbols):
    heap_start = symbols["__end__"]
    heap_end = symbols["__HeapLimit"]
    require(RAM <= heap_start <= heap_end == SCRATCH_X, "invalid main SRAM or heap bounds")
    scratch_x_end = symbols["__scratch_x_end__"]
    scratch_y_end = symbols["__scratch_y_end__"]
    stack1 = symbols["__StackOneBottom"]
    stack0 = symbols["__StackBottom"]
    require(symbols["__scratch_x_start__"] == SCRATCH_X <= scratch_x_end <=
            stack1 <= symbols["__StackOneTop"] == SCRATCH_Y, "invalid scratch X bounds")
    require(symbols["__scratch_y_start__"] == SCRATCH_Y <= scratch_y_end <=
            stack0 < symbols["__StackTop"] == RAM_END, "invalid scratch Y bounds")
    require(RAM_END - stack0 == 4096, "wrong core 0 stack reservation")
    static = heap_start - RAM + scratch_x_end - SCRATCH_X + scratch_y_end - SCRATCH_Y
    scratch_free = stack1 - scratch_x_end + stack0 - scratch_y_end
    return {"static_ram_bytes_including_alignment": static,
            "core0_stack_reserved_bytes": RAM_END - stack0,
            "core1_stack_reserved_bytes": SCRATCH_Y - stack1,
            "heap_start": hex(heap_start), "heap_ceiling": hex(heap_end),
            "heap_capacity_bytes": heap_end - heap_start,
            "scratch_unreserved_bytes": scratch_free,
            "remaining_ram_including_heap_capacity_bytes": heap_end - heap_start + scratch_free}


def configured_inputs(build):
    cache = dict(re.findall(r"^(\w+):[^=\n]+=(.*)$", (build / "CMakeCache.txt").read_text(), re.M))
    require((cache["PICO_BOARD"], cache["PICO_PLATFORM"]) == ("pico2", "rp2350-arm-s"),
            "expected a Pico 2 Arm Secure CMake build")
    require(Path(cache["CMAKE_TOOLCHAIN_FILE"]).name == "pico_arm_cortex_m33_clang.cmake",
            "expected Pico SDK Cortex-M33 Clang toolchain")
    commands = json.loads((build / "compile_commands.json").read_text())
    board_host = ROOT / "examples/compiler/pico_uart/main.c"
    rows = [row for row in commands if (Path(row["directory"]) / row["file"]).resolve() ==
            board_host.resolve()]
    require(len(rows) == 1, "expected one UART host compilation")
    row = rows[0]
    argv = row["arguments"] if "arguments" in row else shlex.split(row["command"])
    require(Path(argv[0]).resolve() == Path(cache["PICO_COMPILER_CC"]).resolve() and
            any(re.fullmatch(r"-mcpu=cortex-m33(?:\+[^ ]+)?", arg) for arg in argv) and
            re.search(r"\bclang(?:-[0-9]+)?(?:\.exe)?$", argv[0]),
            "UART host was not built with Arm Clang for Cortex-M33")
    return Path(cache["LOGO_SOURCE"]), Path(cache["LOGOC"])


def verify_load_regions(elf, image_size, entry):
    phoff, = struct.unpack_from("<I", elf, 28)
    entsize, count = struct.unpack_from("<HH", elf, 42)
    require(entsize == 32 and phoff + entsize * count <= len(elf), "invalid ELF program headers")
    has_entry = False
    for i in range(count):
        kind, offset, vma, lma, filesz, memsz, flags, _ = struct.unpack_from("<8I", elf, phoff + entsize * i)
        if kind != 1:
            continue
        require(filesz <= memsz and offset + filesz <= len(elf), "invalid ELF LOAD size")
        in_flash = FLASH <= vma and vma + memsz <= FLASH + image_size
        in_sram = any(begin <= vma and vma + memsz <= end for begin, end in
                      ((RAM, SCRATCH_X), (SCRATCH_X, SCRATCH_Y), (SCRATCH_Y, RAM_END)))
        require(in_flash or in_sram, "ELF LOAD outside Pico 2 memory regions")
        if filesz:
            require(FLASH <= lma and lma + filesz <= FLASH + image_size, "LOAD data outside flash")
            if flags & 1 and vma <= (entry & ~1) < vma + filesz:
                has_entry = True
    require(has_entry, "entry is outside executable flash data")


def inspect(build, llvm_bin):
    elf = build / "logo_pico.elf"
    elf_bytes = elf.read_bytes()
    binary = (build / "logo_pico.bin").read_bytes()
    require(elf_bytes[:7] == b"\x7fELF\x01\x01\x01" and
            struct.unpack_from("<HH", elf_bytes, 16) == (2, 40), "expected ELF32 little-endian ARM executable")
    entry, = struct.unpack_from("<I", elf_bytes, 24)
    require(entry & 1 and FLASH <= entry - 1 < FLASH + len(binary), "invalid Thumb entry point")
    verify_load_regions(elf_bytes, len(binary), entry)
    comment = subprocess.check_output([llvm_bin / "llvm-readelf", "-p", ".comment", elf], text=True)
    compiler = re.search(r"clang version [^\n]+", comment)
    linker = re.search(r"Linker: (LLD [^\n]+)", comment)
    require(compiler and linker, "linked ELF lacks Clang and LLD producer records")
    attributes = subprocess.check_output([llvm_bin / "llvm-readelf", "-A", elf], text=True)
    require(re.search(r"cortex-m33|(?:v?8[-_.]?m.*main)", attributes, re.I),
            "missing Armv8-M Mainline ELF attributes")
    nm = subprocess.check_output([llvm_bin / "llvm-nm", "--defined-only", elf], text=True)
    symbols = {name: int(value, 16) for value, name in
               re.findall(r"^([0-9a-fA-F]+) \S (\S+)$", nm, re.M)}
    require(entry == (symbols["_entry_point"] | 1) and symbols["__flash_binary_start"] == FLASH,
            "ELF startup or flash base mismatch")
    memory = link_memory(symbols)
    source, logoc = configured_inputs(build)
    require(digest(source.read_bytes()) == HELLO_SHA256, "source differs from archived Hello")
    for literal in (b"pico2", b"Hello", b"from", b"Pico", b"Logo", source.name.encode()):
        require(literal + b"\0" in binary, "linked Hello image lacks " + repr(literal))
    generated = (build / "logo_program.c").read_bytes()
    with tempfile.TemporaryDirectory() as directory:
        fresh = Path(directory)
        subprocess.run([logoc, "--target", "c99", source.name, "-o", fresh / "hello.c"],
                       cwd=source.parent, check=True)
        require((fresh / "hello.c").read_bytes() == generated, "generated C differs from fresh Hello compile")
        subprocess.run([llvm_bin / "llvm-objcopy", "-O", "binary", elf, fresh / "image.bin"], check=True)
        require((fresh / "image.bin").read_bytes() == binary, "BIN differs from ELF load image")
    uf2 = (build / "logo_pico.uf2").read_bytes()
    blocks = verify_image_blocks(uf2, binary)
    link_map = (build / "logo_pico.elf.map").read_bytes()
    for name in ("_entry_point", "main"):
        row = re.search(rb"^[ \t]*([0-9a-fA-F]+)[ \t]+[^\n]*[ \t]" + name.encode() + rb"$", link_map, re.M)
        require(row and (int(row[1], 16) | 1) == (symbols[name] | 1), "map/ELF mismatch for " + name)
    return {"board": "pico2", "target": "RP2350 Cortex-M33 Arm Secure", "entry_point": hex(entry),
            "elf_compiler": compiler[0], "elf_linker": linker[1],
            "source_sha256": HELLO_SHA256, "generated_c_sha256": digest(generated),
            "elf_sha256": digest(elf_bytes), "map_sha256": digest(link_map),
            "binary_sha256": digest(binary), "flash_image_bytes": len(binary),
            "uf2_sha256": digest(uf2), "uf2_bytes": len(uf2), "uf2": blocks, "memory": memory}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("build", type=Path)
    parser.add_argument("--llvm-bin", type=Path, required=True)
    args = parser.parse_args()
    try:
        print(json.dumps(inspect(args.build.resolve(), args.llvm_bin.resolve()), indent=2))
    except (ValueError, KeyError, OSError, struct.error, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"Pico 2 qualification failed: {exc}\n")
