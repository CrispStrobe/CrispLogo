"""Verify the PicoCalc assets in an RP2350 build and write a JSON receipt to stdout."""

import argparse
import ctypes
import hashlib
import json
import re
import struct
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FLASH = 0x10000000
FONT_SHA256 = "d08f2c4a288b31946a6710476bc44493a8cf3c406912d114402a9a3d7578012f"
RETIRED_FONT_SHA256 = "8afc41e48f0f26484ee2f40c7e6b8087cafa41349e1a95036c29f2db278090be"
BOARDS = {"pico2": "pico2", "pico2w": "pico2_w", "pico+2w": "pimoroni_pico_plus2_w_rp2350"}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def check_uf2(uf2, binary):
    # picotool can add blocks for other chip families. Check every RP2350
    # ARM Secure (E48BFF59) block and require complete, nonduplicated coverage.
    require(uf2 and len(uf2) % 512 == 0, "incomplete UF2")
    seen = set()
    for offset in range(0, len(uf2), 512):
        block = uf2[offset:offset + 512]
        m1, m2, flags, address, size, _, _, family = struct.unpack_from("<8I", block)
        require((m1, m2) == (0x0a324655, 0x9e5d5157) and
                struct.unpack_from("<I", block, 508)[0] == 0x0ab16f30, "bad UF2 block")
        if family != 0xe48bff59:
            continue
        pos = address - FLASH
        require(flags & 0x2000 and size == 256 and pos % 256 == 0 and
                0 <= pos < len(binary) and pos not in seen, "unexpected firmware block")
        chunk = binary[pos:pos + size]
        require(block[32:32 + len(chunk)] == chunk, "UF2 differs from linked binary")
        seen.add(pos)
    require(len(seen) == (len(binary) + 255) // 256, "UF2 misses firmware blocks")


class HostHelp(ctypes.Structure):
    _fields_ = [("name", ctypes.c_char_p), ("text", ctypes.c_char_p),
                ("category", ctypes.c_ubyte)]


def reference_entries(reference):
    # Build a host copy independently from the reviewed manual, then compare
    # its resolved strings rather than machine-dependent pointers or padding.
    with tempfile.TemporaryDirectory() as tmp:
        generated, lib = (Path(tmp) / name for name in ("help.c", "help.so"))
        subprocess.run([ROOT / "scripts/generate_help.sh", reference, generated], check=True)
        subprocess.run(["cc", "-shared", "-fPIC", "-I", ROOT, generated, "-o", lib], check=True)
        data = ctypes.CDLL(str(lib))
        count = ctypes.c_int.in_dll(data, "help_entry_count").value
        entries = (HostHelp * count).in_dll(data, "help_entries")
        categories = (ctypes.c_char_p * ctypes.c_int.in_dll(data, "help_category_count").value
                      ).in_dll(data, "help_categories")
        return [(row.name, row.text, categories[row.category]) for row in entries]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("preset", choices=BOARDS)
    parser.add_argument("build", type=Path)
    args = parser.parse_args()
    board = BOARDS[args.preset]
    elf, raw, uf2 = (args.build / ("pico-logo." + ext) for ext in ("elf", "bin", "uf2"))
    binary, blocks = raw.read_bytes(), uf2.read_bytes()
    check_uf2(blocks, binary)
    cache = (args.build / "CMakeCache.txt").read_text().splitlines()
    require("PICO_BOARD:STRING=" + board in cache and board.encode() + b"\0" in binary,
            "board metadata mismatch")
    nm = subprocess.check_output(["arm-none-eabi-nm", "-S", "--defined-only", elf], text=True)
    symbols = {n: (int(a, 16) - FLASH, int(s, 16)) for a, s, n in
               re.findall(r"^([0-9a-f]+) ([0-9a-f]+) \w (\S+)$", nm, re.M)}

    require("ca_certs_pem" not in symbols and b"-----BEGIN CERTIFICATE-----" not in binary,
            "default firmware contains a PEM trust bundle")

    pos, size = symbols["logo_font"]
    font = binary[pos:pos + size]
    require(pos >= 0 and size == 1280 and digest(font) == FONT_SHA256, "wrong board font")

    # The retired 128-slot table starts with a blank character. Scan only
    # candidate locations; keep its digest here without embedding any artwork.
    candidate = binary.find(bytes(10))
    while candidate >= 0:
        require(digest(binary[candidate:candidate + 1280]) != RETIRED_FONT_SHA256,
                "retired board font still present")
        candidate = binary.find(bytes(10), candidate + 1)

    def string_at(address):
        start = address - FLASH
        require(0 <= start < len(binary), "help string outside flash")
        return binary[start:binary.index(b"\0", start)]

    manual = ROOT / "reference/Pico_Logo_Reference.md"
    require(b"SPDX-License-Identifier: MIT" in manual.read_bytes().splitlines()[0],
            "expected the fork-authored reference")
    expected = reference_entries(manual)
    pos, size = symbols["help_entries"]
    cats, cats_size = symbols["help_categories"]
    require(expected and pos >= 0 and cats >= 0 and size == len(expected) * 12 and
            struct.unpack_from("<I", binary, symbols["help_entry_count"][0])[0] == len(expected),
            "help table size mismatch")
    for i, entry in enumerate(expected):
        name, text, category = struct.unpack_from("<IIB", binary, pos + i * 12)
        require(category * 4 < cats_size, "bad category index")
        cat, = struct.unpack_from("<I", binary, cats + category * 4)
        require((string_at(name), string_at(text), string_at(cat)) == entry,
                "wrong firmware help for " + entry[0].decode())

    print(json.dumps({"source": subprocess.check_output(["git", "-C", ROOT, "rev-parse", "HEAD"],
                                                        text=True).strip(),
                      "board": board, "preset": args.preset, "elf_sha256": digest(elf.read_bytes()),
                      "uf2_sha256": digest(blocks), "uf2_bytes": len(blocks),
                      "binary_sha256": digest(binary), "font_sha256": digest(font),
                      "retired_font_occurrences": 0, "embedded_pem_roots": False, "reference_sha256": digest(manual.read_bytes()),
                      "verified_help_entries": len(expected)}, indent=2))


if __name__ == "__main__":
    main()
