#!/usr/bin/env python3
"""Exercise the generated C99 viewport contract through an external host."""

import argparse
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests/fixtures/compiler"


def position_changes(trace):
    # The board exposes movement primitives. The compiled host also receives
    # poses for turns and visibility. Compare changes of position and every
    # explicit WRAP transition, preserving the heading at those observations.
    previous = (0, 0)
    for row in trace.splitlines():
        op, *values = row.split()
        if op not in ("pose", "move", "wrap"):
            continue
        x, y, heading = map(float, values)
        if op == "wrap" or (x, y) != previous:
            yield ("wrap" if op == "wrap" else "move", x, y, heading % 360)
        previous = (x, y)


class WrapTests(unittest.TestCase):
    def app(self, source):
        work = tempfile.TemporaryDirectory(prefix="Logo wrap ")
        self.addCleanup(work.cleanup)
        cwd = Path(work.name)
        (cwd / "wrap.lgo").write_text(source)
        subprocess.run([COMPILER, "wrap.lgo", "-o", "wrap.c"], cwd=cwd, check=True)
        subprocess.run([CC, "-std=c99", "-pedantic-errors", "-Wall", "-Wextra", "-Werror",
                        "-O2", "-DLOGO_NO_MAIN", "-include", "wrap.c",
                        FIXTURES / "wrap-trace-host.c", "-lm", "-o", "wrap"], cwd=cwd, check=True)
        return cwd / "wrap"

    def run_host(self, app, width, height):
        return subprocess.run([app, str(width), str(height)], capture_output=True,
                              timeout=5, text=True)

    def test_raw_line_precedes_folded_pose_and_pen_up_does_not_draw(self):
        app = self.app("wrap\nsetpos [11 -5]\npu setpos [-32.5 22.25]\npd bk 2\n")
        run = self.run_host(app, 20, 8)
        self.assertEqual((run.returncode, run.stderr), (0, ""))
        self.assertEqual(run.stdout.splitlines(), [
            "wrap 0 0 0", "line 0 0 11 -5 254", "pose -9 3 0", "pose 7.5 -1.75 0",
            "line 7.5 -1.75 7.5 -3.75 254", "pose 7.5 -3.75 0"])

    def test_mode_transition_uses_asymmetric_screen_edges_and_integer_center(self):
        app = self.app("pu window rt 30 setpos [-2 1] wrap\n"
                       "window setpos [3 0] wrap\n"
                       "rt 45 window setpos [0 -2] wrap\n"
                       "setpos [3 -2]\n")
        run = self.run_host(app, 5, 3)
        self.assertEqual((run.returncode, run.stderr), (0, ""))
        self.assertEqual(run.stdout.splitlines(), [
            "window", "pose 0 0 30", "pose -2 1 30", "wrap -2 1 30",
            "window", "pose 3 0 30", "wrap 0 0 0", "pose 0 0 0", "pose 0 0 45",
            "window", "pose 0 -2 45", "wrap 0 0 0", "pose 0 0 0", "pose -2 1 0"])

    def test_large_pen_up_moves_preserve_the_center_of_an_odd_viewport(self):
        app = self.app("wrap pu setpos [1000000000 -1000000000]\n"
                       "setpos [-1000000000 1000000000]\n")
        run = self.run_host(app, 13, 7)
        self.assertEqual((run.returncode, run.stderr), (0, ""))
        poses = [list(map(float, row.split()[1:])) for row in run.stdout.splitlines()
                 if row.startswith("pose ")]
        self.assertEqual(poses, [[-1, 1, 0], [1, -1, 0]])

    def test_viewport_fixture_matches_device_positions_and_complete_canvas(self):
        source = (FIXTURES / "wrap-viewport.lgo").read_text()
        device = subprocess.run([ORACLE], input=source, text=True, capture_output=True,
                                check=True, timeout=10)
        run = self.run_host(self.app(source), 320, 320)
        self.assertEqual((run.returncode, run.stderr, device.stderr), (0, "", ""))
        reference = list(position_changes(device.stdout))
        compiled = list(position_changes(run.stdout))
        self.assertEqual(len(compiled), len(reference))
        for actual, wanted in zip(compiled, reference):
            self.assertEqual(actual[0], wanted[0])
            for number, expected in zip(actual[1:], wanted[1:]):
                self.assertAlmostEqual(number, expected, delta=0.0001)

        strokes = [row for row in run.stdout.splitlines()
                   if row.startswith("line ") or row == "window" or row.startswith("wrap ")]
        records = ["wrap" if row.startswith("wrap ") else row for row in strokes]
        raster = subprocess.run([ORACLE, "--raster"], input="\n".join(records),
                                text=True, capture_output=True, check=True, timeout=10)
        self.assertEqual(raster.stderr, "")
        self.assertEqual(raster.stdout.splitlines(),
                         [r for r in device.stdout.splitlines() if r.startswith("ink ")])
        self.assertIn("ink 212 0 319 23", raster.stdout.splitlines())

    def test_unknown_viewport_fails_at_move_before_drawing(self):
        app = self.app('wrap window fd 2 wrap\n  fd 10\nprint "after\n')
        for width, height in [(0, 0), (5, 0), (0, 3)]:
            with self.subTest(width=width, height=height):
                run = self.run_host(app, width, height)
                self.assertEqual(run.returncode, 1)
                self.assertEqual(run.stdout.splitlines(), [
                    "wrap 0 0 0", "window", "line 0 0 0 2 254", "pose 0 2 0", "wrap 0 2 0"])
                self.assertEqual(run.stderr, "wrap.lgo:2:3: WRAP movement requires a turtle viewport\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--compiler", required=True, type=Path)
    parser.add_argument("--cc", default="clang")
    parser.add_argument("--oracle", required=True, type=Path)
    args, extra = parser.parse_known_args()
    COMPILER, CC, ORACLE = args.compiler.resolve(), args.cc, args.oracle.resolve()
    unittest.main(argv=[__file__, *extra])
