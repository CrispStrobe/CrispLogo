"""Check the board palette generator and the reviewed Tailwind colour selection."""

import hashlib
from pathlib import Path
import re
import subprocess
import sys
import unittest


ROOT = Path(__file__).resolve().parents[1]


def colour_values(text, width):
    return [int(value, 16) for value in re.findall(rf"0x([0-9a-fA-F]{{{width}}})\b", text)]


class BoardPaletteTests(unittest.TestCase):
    def test_generated_rgb888_and_rgb565_match_the_deployed_tables(self):
        header = (ROOT / "devices/palette.h").read_text()
        generated = subprocess.check_output([sys.executable, ROOT / "scripts/gen_palette.py"], text=True)
        for width in (6, 4):
            deployed = colour_values(header, width)
            self.assertEqual(len(deployed), 256)
            self.assertEqual(colour_values(generated, width), deployed)

    def test_tailwind_v3_source_colours_in_board_order(self):
        # Expected digest computed from pinned upstream colors.js, 20 named
        # hues in board order, shade 900 to 200, three RGB bytes per entry.
        values = colour_values((ROOT / "devices/palette.h").read_text(), 6)[16:176]
        rgb = b"".join(value.to_bytes(3, "big") for value in values)
        self.assertEqual(hashlib.sha256(rgb).hexdigest(),
                         "93e84a8cddc3f750c6ef1eb51c4a1dfebc0890178ffa00c3cf09ee22a0aa888a")


if __name__ == "__main__":
    unittest.main()
