# PicoCalc board font

The board console, editor and graphics canvas use the 128 glyphs in
[`devices/logo-font.h`](../../devices/logo-font.h). This revision replaces
the inherited Atari-derived table. The replacement drawings were authored
for this fork. Its inputs were the display ABI, printable ASCII, and a
list identifying the control symbols by meaning. The new letterforms were
drawn on a five-column grid. The frame pieces, arrows and fills were drawn
from their geometric descriptions. No font file, glyph tracing or earlier
scanline data was used to draw the table.

The header contains the MIT permission and copyright notice for the new
artwork. Include that notice when distributing it, including with a board
binary. The upstream Pico Logo notice in the root license continues to
cover the interpreter. Firmware also links SDK and toolchain components
whose notices and terms must be assessed separately.

## Character and rendering contract

Each entry has ten bytes. The most significant bit in a byte is the left
edge of its eight-pixel scanline. Bit 7 of the **character code** selects
reverse video in LCD text mode. The canvas ignores that bit. All printable
characters leave the bottom scanline free for the cursor. Slots 1–31 retain
their geometric or pictographic meaning, including the heart (16) and the
editor’s left and right scroll arrows (30 and 31). Slot 127 is a checkerboard.

The [native screen test](../../tests/test_screen_text.c) compiles the board
canvas renderer against the simulated LCD. It reads back all 10,240 pixels
for the 128 high-bit character aliases, verifies all 95 printable slots
are distinct, checks the cursor row, and exercises arrow symmetry and
frame connections. All nine screen-text cases and all 82 native CTest
targets passed with GCC 14.2 on Linux x86-64. These tests cover the
software renderer. They do not measure physical display readability.

The 1,280 bytes of `logo_font` have SHA-256
`d08f2c4a288b31946a6710476bc44493a8cf3c406912d114402a9a3d7578012f`.
The Linux host CLI and the standalone browser harness use other display
implementations and do not link this font.
