//
//  Pico Logo
//  Copyright 2026 Blair Leduc. See LICENSE for details.
//
//  What `write` puts on the canvas.  Compiles devices/picocalc/screen.c on
//  the host against tests/fake_lcd.c, the same way test_screen_pen.c does,
//  and reads the canvas back with screen_gfx_get_point -- and the PANEL back
//  with fake_lcd_panel_point, which is the only way to see whether the dirty
//  rectangle was right.
//
//  WHY THIS FILE EXISTS.  `write` had exactly one behaviour: light the pixels
//  a glyph is made of and leave the rest of the cell alone.  That made it
//  impossible to draw a filled text cell, and therefore impossible to draw a
//  bar of text in inverse video -- Dungeons of Daggorath's status row is the
//  complement of the view above it (`STATUS.ASM:STATUX`), and nothing in the
//  language could paint the cell.  There was no eraser for text in a picture
//  either: `pe write :old` does not erase, and writing spaces over text
//  erases nothing, because a space lights no pixels at all.
//
//  P18 M1 added the background.  The three claims that matter are pixel
//  claims, so they are made here rather than against the mock: transparent is
//  BYTE-FOR-BYTE what it was, opaque stores every pixel of the cell, and the
//  cells tile with no seam -- the advance is GLYPH_WIDTH and the fill is
//  GLYPH_HEIGHT rows, so a run of them is a solid bar.
//

#include <stdio.h>
#include <string.h>

#include "unity.h"
#include "fake_lcd.h"
#include "screen.h"

#define FG (12)      // A palette index nothing else in these tests uses
#define BG (9)       // The cell fill
#define UNDER (5)    // What was on the canvas before the write

// Where the writes land. Clear of every edge, so nothing is clipped.
#define AT_X (40)
#define AT_Y (60)

void setUp(void)
{
    screen_gfx_set_refresh_auto(true);
    screen_set_mode(SCREEN_MODE_TXT);
    screen_gfx_clear();
    screen_set_mode(SCREEN_MODE_GFX);
    screen_gfx_set_boundary_mode(SCREEN_BOUNDARY_WINDOW);
    fake_lcd_reset();
}

void tearDown(void)
{
    screen_gfx_set_refresh_auto(true);
    screen_set_mode(SCREEN_MODE_TXT);
}

static uint8_t at(int x, int y)
{
    return screen_gfx_get_point((float)x, (float)y);
}

// Paint the region a write is about to land on, so "untouched" is a colour a
// test can name rather than the absence of one.
static void undercoat(int cells)
{
    for (int y = AT_Y - 2; y < AT_Y + GLYPH_HEIGHT + 2; y++)
        for (int x = AT_X - 2; x < AT_X + cells * GLYPH_WIDTH + 2; x++)
            screen_gfx_set_point((float)x, (float)y, UNDER);
}

// Count the pixels of one cell that hold `colour`.
static int cell_count(int cell, uint8_t colour)
{
    int n = 0;
    for (int y = AT_Y; y < AT_Y + GLYPH_HEIGHT; y++)
        for (int x = AT_X + cell * GLYPH_WIDTH; x < AT_X + (cell + 1) * GLYPH_WIDTH; x++)
            if (at(x, y) == colour)
                n++;
    return n;
}

//==========================================================================

// TRANSPARENT IS UNCHANGED, and this is the half of M1 that had to not move.
// Every existing program calls the bare form, and an opaque default would
// punch a rectangle through all of them.
void test_a_transparent_write_leaves_the_rest_of_the_cell_alone(void)
{
    undercoat(1);
    screen_gfx_text(AT_X, AT_Y, "A", FG, -1);

    int lit = cell_count(0, FG);
    TEST_ASSERT_TRUE_MESSAGE(lit > 0, "the glyph lit no pixels at all");
    TEST_ASSERT_EQUAL_INT_MESSAGE(GLYPH_WIDTH * GLYPH_HEIGHT - lit,
        cell_count(0, UNDER),
        "a transparent write disturbed pixels the glyph does not light");
}

// A SPACE IS THE PROOF, because it lights nothing: transparently written it
// is a no-op, which is exactly why writing spaces over text never erased it.
void test_a_transparent_space_erases_nothing(void)
{
    undercoat(1);
    screen_gfx_text(AT_X, AT_Y, " ", FG, -1);

    TEST_ASSERT_EQUAL_INT_MESSAGE(GLYPH_WIDTH * GLYPH_HEIGHT, cell_count(0, UNDER),
        "a transparent space changed the canvas");
}

// OPAQUE STORES THE WHOLE CELL: the glyph in fg, everything else in bg, and
// nothing of what was underneath left anywhere in it.
void test_an_opaque_write_fills_the_whole_cell(void)
{
    undercoat(1);
    screen_gfx_text(AT_X, AT_Y, "A", FG, BG);

    int lit = cell_count(0, FG);
    int filled = cell_count(0, BG);
    TEST_ASSERT_TRUE_MESSAGE(lit > 0, "the glyph lit no pixels at all");
    TEST_ASSERT_TRUE_MESSAGE(filled > 0, "the cell fill painted nothing");
    TEST_ASSERT_EQUAL_INT_MESSAGE(GLYPH_WIDTH * GLYPH_HEIGHT, lit + filled,
        "the cell is not wholly fg or bg -- something underneath showed through");
    TEST_ASSERT_EQUAL_INT_MESSAGE(0, cell_count(0, UNDER),
        "an opaque write left a pixel of what was underneath");
}

// AND THAT IS THE ERASER.  `(write :old 255 255)` is fg == bg, which stores a
// solid block: the one thing that could remove text from a picture short of
// `clean`.
void test_an_opaque_write_with_matching_colours_is_a_solid_block(void)
{
    undercoat(1);
    screen_gfx_text(AT_X, AT_Y, "A", BG, BG);

    TEST_ASSERT_EQUAL_INT_MESSAGE(GLYPH_WIDTH * GLYPH_HEIGHT, cell_count(0, BG),
        "fg == bg did not paint a solid cell");
}

// CELLS TILE WITH NO SEAM.  The advance is GLYPH_WIDTH and the fill is
// GLYPH_HEIGHT rows, so a run of opaque cells is one solid bar -- a column of
// undercoat surviving between two cells would be a one-pixel stripe through
// every status line ever drawn with this.
void test_a_run_of_opaque_cells_is_a_solid_bar(void)
{
    const int cells = 4;
    undercoat(cells);
    screen_gfx_text(AT_X, AT_Y, "    ", FG, BG);   // spaces: the bar alone

    for (int y = AT_Y; y < AT_Y + GLYPH_HEIGHT; y++)
    {
        for (int x = AT_X; x < AT_X + cells * GLYPH_WIDTH; x++)
        {
            char msg[96];
            snprintf(msg, sizeof(msg), "the bar has a hole at %d,%d", x - AT_X, y - AT_Y);
            TEST_ASSERT_EQUAL_UINT8_MESSAGE(BG, at(x, y), msg);
        }
    }

    // And not one pixel more: the bar is its own cells and nothing beside them.
    TEST_ASSERT_EQUAL_UINT8_MESSAGE(UNDER, at(AT_X - 1, AT_Y),
        "the bar spilled left of the first cell");
    TEST_ASSERT_EQUAL_UINT8_MESSAGE(UNDER, at(AT_X + cells * GLYPH_WIDTH, AT_Y),
        "the bar spilled right of the last cell");
    TEST_ASSERT_EQUAL_UINT8_MESSAGE(UNDER, at(AT_X, AT_Y - 1),
        "the bar spilled above the cell");
    TEST_ASSERT_EQUAL_UINT8_MESSAGE(UNDER, at(AT_X, AT_Y + GLYPH_HEIGHT),
        "the bar spilled below the cell");
}

// THE DIRTY RECTANGLE COVERS THE FILLED CELL, not merely the lit pixels.
// screen_gfx_text always marked the whole cell extent, which was more than
// the transparent path needed and is exactly right for the opaque one -- but
// "exactly right" is a claim about what reaches the LCD, so it is read off
// the panel rather than off the canvas.  An opaque space is the sharpest form
// of it: not one pixel of the cell is lit by a glyph, so a dirty rectangle
// derived from lit pixels would present nothing at all.
void test_an_opaque_cell_reaches_the_panel_whole(void)
{
    screen_gfx_present();          // Start from a panel that matches the canvas
    fake_lcd_reset();

    screen_gfx_text(AT_X, AT_Y, " ", FG, BG);
    screen_gfx_present();

    for (int y = AT_Y; y < AT_Y + GLYPH_HEIGHT; y++)
    {
        for (int x = AT_X; x < AT_X + GLYPH_WIDTH; x++)
        {
            char msg[96];
            snprintf(msg, sizeof(msg), "%d,%d of the cell never reached the panel",
                     x - AT_X, y - AT_Y);
            TEST_ASSERT_EQUAL_UINT8_MESSAGE(BG, fake_lcd_panel_point(x, y), msg);
        }
    }
}

// The board uses seven-bit glyph IDs. The high bit selects reverse video on
// the text LCD; the canvas masks it off. Use that alias to exercise slot zero
// through the real canvas writer without putting a NUL in the middle of text.
void test_board_font_renders_every_slot_in_its_cell(void)
{
    for (unsigned code = 0; code < 128; code++)
    {
        const char text[] = {(char)(code | 0x80), 0};
        const uint8_t *rows = &logo_font.glyphs[code * GLYPH_HEIGHT];
        screen_gfx_text(AT_X, AT_Y, text, FG, BG);
        for (int y = 0; y < GLYPH_HEIGHT; y++)
            for (int x = 0; x < GLYPH_WIDTH; x++)
                TEST_ASSERT_EQUAL_UINT8((rows[y] & (0x80u >> x)) ? FG : BG,
                                        at(AT_X + x, AT_Y + y));
    }
}

void test_printable_font_slots_are_distinct_and_clear_the_cursor_row(void)
{
    const uint8_t blank[GLYPH_HEIGHT] = {0};
    TEST_ASSERT_EQUAL_MEMORY(blank, &logo_font.glyphs[' ' * GLYPH_HEIGHT], sizeof(blank));
    for (unsigned code = '!'; code <= '~'; code++)
    {
        const uint8_t *rows = &logo_font.glyphs[code * GLYPH_HEIGHT];
        TEST_ASSERT_EQUAL_UINT8(0, rows[GLYPH_HEIGHT - 1]);
        for (unsigned previous = ' '; previous < code; previous++)
            TEST_ASSERT_TRUE(memcmp(rows, &logo_font.glyphs[previous * GLYPH_HEIGHT],
                                    GLYPH_HEIGHT) != 0);
    }
}

void test_editor_arrows_and_frame_lines_remain_usable(void)
{
    // The editor emits these left/right scroll indicators by numeric code.
    screen_gfx_text(AT_X, AT_Y, "\036\037", FG, BG);
    int lit = 0;
    int asymmetric = 0;
    for (int y = 0; y < GLYPH_HEIGHT; y++)
        for (int x = 0; x < GLYPH_WIDTH; x++)
        {
            uint8_t left = at(AT_X + x, AT_Y + y);
            TEST_ASSERT_EQUAL_UINT8(left, at(AT_X + 2 * GLYPH_WIDTH - 1 - x, AT_Y + y));
            lit += left == FG;
            asymmetric += left != at(AT_X + GLYPH_WIDTH + x, AT_Y + y);
        }
    TEST_ASSERT_TRUE(lit > 0);
    TEST_ASSERT_TRUE(asymmetric > 0);

    // A top-left corner, a horizontal rule and a top-right corner make the
    // same unbroken line. Their downward strokes must reach the next row.
    screen_gfx_text(AT_X, AT_Y, "\021\022\005", FG, BG);
    int y = AT_Y;
    while (y < AT_Y + GLYPH_HEIGHT && at(AT_X + GLYPH_WIDTH, y) != FG)
        y++;
    TEST_ASSERT_TRUE(y < AT_Y + GLYPH_HEIGHT);
    for (int x = AT_X + GLYPH_WIDTH - 1; x <= AT_X + 2 * GLYPH_WIDTH; x++)
        TEST_ASSERT_EQUAL_UINT8(FG, at(x, y));
    for (int cell = 0; cell <= 2; cell += 2)
    {
        int stroke = 0;
        for (int x = 0; x < GLYPH_WIDTH; x++)
            stroke += at(AT_X + cell * GLYPH_WIDTH + x, AT_Y + GLYPH_HEIGHT - 1) == FG;
        TEST_ASSERT_TRUE(stroke > 0);
    }
}

int main(void)
{
    UNITY_BEGIN();

    RUN_TEST(test_a_transparent_write_leaves_the_rest_of_the_cell_alone);
    RUN_TEST(test_a_transparent_space_erases_nothing);
    RUN_TEST(test_an_opaque_write_fills_the_whole_cell);
    RUN_TEST(test_an_opaque_write_with_matching_colours_is_a_solid_block);
    RUN_TEST(test_a_run_of_opaque_cells_is_a_solid_bar);
    RUN_TEST(test_an_opaque_cell_reaches_the_panel_whole);

    RUN_TEST(test_board_font_renders_every_slot_in_its_cell);
    RUN_TEST(test_printable_font_slots_are_distinct_and_clear_the_cursor_row);
    RUN_TEST(test_editor_arrows_and_frame_lines_remain_usable);

    return UNITY_END();
}
