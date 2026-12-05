"""Regression checks for the generated Pico 2 firmware qualification."""

import struct
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from qualify_pico2_hello import ARM_S, ABSOLUTE, FLASH, RAM, SCRATCH_X, SCRATCH_Y, RAM_END
from qualify_pico2_hello import link_memory, verify_image_blocks


def page(address, index, count, family, flags, payload):
    header = struct.pack("<8I", 0x0a324655, 0x9e5d5157, flags, address, 256, index, count, family)
    return header + payload.ljust(476, b"\0") + struct.pack("<I", 0x0ab16f30)


class ImageChecks(unittest.TestCase):
    def setUp(self):
        self.binary = bytes(range(256)) + b"Logo"
        self.first = page(FLASH, 0, 2, ARM_S, 0x2000, self.binary[:256])
        self.last = page(FLASH + 256, 1, 2, ARM_S, 0x2000, self.binary[256:])
        self.workaround = page(0x10ffff00, 0, 2, ABSOLUTE, 0xa000,
                               bytes([0xef]) * 256 + struct.pack("<I", 0x9957e304))

    def test_complete_image_with_optional_workaround(self):
        for prefix, count in ((b"", 0), (self.workaround, 1)):
            self.assertEqual(verify_image_blocks(prefix + self.first + self.last, self.binary),
                             {"arm_secure_blocks": 2, "rp2350_e10_blocks": count})

    def test_incomplete_or_repeated_page(self):
        for blocks in (self.first, self.first + self.last * 2):
            with self.assertRaises(ValueError):
                verify_image_blocks(blocks, self.binary)

    def test_substituted_payload_at_final_byte(self):
        with self.assertRaisesRegex(ValueError, "differs"):
            verify_image_blocks(self.first + self.last, self.binary[:-1] + b"!")

    def test_final_page_padding(self):
        modified = bytearray(self.last)
        modified[36] = 128
        with self.assertRaisesRegex(ValueError, "padding"):
            verify_image_blocks(self.first + modified, self.binary)

    def test_page_fields_consumed_by_bootloader(self):
        for pos, value in ((8, 0x2001), (20, 0), (24, 3), (28, 0xe48bff5a)):
            modified = bytearray(self.last)
            struct.pack_into("<I", modified, pos, value)
            with self.assertRaises(ValueError):
                verify_image_blocks(self.first + modified, self.binary)

    def test_malformed_or_unexpected_extra_family_page(self):
        for pos in (12, 28, 32, 288):
            modified = bytearray(self.workaround)
            modified[pos] ^= 1
            with self.assertRaisesRegex(ValueError, "malformed"):
                verify_image_blocks(modified + self.first + self.last, self.binary)

    def test_sram_accounting_includes_scratch_allocation_and_reserved_stack(self):
        symbols = {"__end__": RAM + 512, "__HeapLimit": SCRATCH_X,
                   "__scratch_x_start__": SCRATCH_X, "__scratch_x_end__": SCRATCH_X + 48,
                   "__scratch_y_start__": SCRATCH_Y, "__scratch_y_end__": SCRATCH_Y,
                   "__StackOneBottom": SCRATCH_Y - 256, "__StackOneTop": SCRATCH_Y,
                   "__StackBottom": SCRATCH_Y, "__StackTop": RAM_END}
        memory = link_memory(symbols)
        self.assertEqual(memory["static_ram_bytes_including_alignment"], 560)
        self.assertEqual(memory["heap_capacity_bytes"], 512 * 1024 - 512)
        self.assertEqual(memory["scratch_unreserved_bytes"], 4096 - 256 - 48)
        self.assertEqual(memory["remaining_ram_including_heap_capacity_bytes"] + 560 + 256 + 4096,
                         RAM_END - RAM)
        with self.assertRaisesRegex(ValueError, "scratch Y"):
            link_memory({**symbols, "__scratch_y_end__": SCRATCH_Y + 16})


if __name__ == "__main__":
    unittest.main()
