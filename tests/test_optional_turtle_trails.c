// SPDX-License-Identifier: MIT
// Runtime checks for the optional upstream Turtle Trails port.
#include "test_mock_fs.h"
#include <stdio.h>

static void run(const char *source)
{
    Result result = run_string(source);
    TEST_ASSERT_EQUAL_MESSAGE(RESULT_NONE, result.status,
                              result.status == RESULT_ERROR ? error_format(result) : source);
}

static void check_true(const char *source)
{
    Result result = eval_string(source);
    TEST_ASSERT_EQUAL_MESSAGE(RESULT_OK, result.status, source);
    TEST_ASSERT_EQUAL_STRING_MESSAGE("true", value_to_string(result.value), source);
}

void setUp(void)
{
    test_scaffold_setUp_with_device_and_hardware();
    mock_fs_reset();
    logo_storage_init(&mock_storage, &mock_storage_ops);
    mock_io.storage = &mock_storage;

    MockFile *fixture = mock_fs_get_file("trails", true);
    TEST_ASSERT_NOT_NULL(fixture);
    FILE *fp = fopen(TRAILS_SOURCE, "rb");
    TEST_ASSERT_NOT_NULL_MESSAGE(fp, TRAILS_SOURCE);
    fixture->size = fread(fixture->data, 1, sizeof fixture->data, fp);
    const bool complete = !ferror(fp) && fgetc(fp) == EOF;
    fclose(fp);
    TEST_ASSERT_TRUE_MESSAGE(complete, "Turtle Trails exceeded the fixture capacity");
    run("load \"trails");
}

void tearDown(void)
{
    mock_fs_tearDown();
}

static void test_title_quits_to_the_prompt(void)
{
    set_mock_input("Q");
    run("trails");
    TEST_ASSERT_NOT_NULL(strstr(mock_device_get_output(), "TURTLE TRAILS"));
    check_true(":tt.quit");
    TEST_ASSERT_EQUAL_INT(MOCK_SCREEN_TEXT, mock_device_get_state()->screen_mode);
}

static void test_space_starts_a_game_and_q_exits(void)
{
    set_mock_input(" q");
    run("trails");
    check_true(":tt.quit");
    check_true(":tt.frame = 1");
    TEST_ASSERT_GREATER_THAN_INT(0, mock_device_get_state()->graphics.line_count);
    TEST_ASSERT_EQUAL_INT(MOCK_SCREEN_TEXT, mock_device_get_state()->screen_mode);
}

static void test_costume_pixels_movement_paint_and_level_completion(void)
{
    run("setup.palette setup.shapes setup.turtles setup.sound");
    run("init.game setup.level");

    // Pixels for the original turtle's first frame. Its original 8 bits
    // per row occupied two pixels each on the PicoCalc display.
    static const unsigned char rows[] = {
        24, 24, 60, 126, 255, 126, 126, 126, 126, 126, 255, 126, 60, 24, 0, 0
    };
    uint8_t width, height;
    const uint8_t *pixels = mock_device_get_shape(1, &width, &height);
    TEST_ASSERT_NOT_NULL(pixels);
    TEST_ASSERT_EQUAL_UINT8(16, width);
    TEST_ASSERT_EQUAL_UINT8(16, height);
    for (int y = 0; y < height; ++y)
        for (int x = 0; x < width; ++x) {
            const bool ink = (rows[y] & (128u >> (x / 2))) != 0;
            TEST_ASSERT_EQUAL_UINT8(ink ? 254 : 255, pixels[y * width + x]);
        }

    TEST_ASSERT_TRUE(mock_device_get_turtle(0)->visible);
    TEST_ASSERT_GREATER_THAN_INT(0, mock_device_get_state()->graphics.dot_count);
    run("make \"initial.left :tt.left");
    set_mock_input("\264"); // left arrow on the board
    run("repeat 200 [play.frame]");
    check_true(":tt.left < :initial.left");
    check_true(":tt.score > 0");
    check_true(":tt.frame = 200");

    run("handle.level.clear");
    check_true("level.over?");
    check_true(":tt.level = 2");
}

int main(void)
{
    UNITY_BEGIN();
    RUN_TEST(test_title_quits_to_the_prompt);
    RUN_TEST(test_space_starts_a_game_and_q_exits);
    RUN_TEST(test_costume_pixels_movement_paint_and_level_completion);
    return UNITY_END();
}
