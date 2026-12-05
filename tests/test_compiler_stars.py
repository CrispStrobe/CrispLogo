#!/usr/bin/env python3
"""Compare the shipped stars program's compiled drawing with the file interpreter."""

import argparse
import json
import math
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests/fixtures/compiler"
ARCHIVE = ROOT / "docs/qualification/receipts/2026-12-04-mit-source/pico-logo-example-sources.zip"


def star_edges(placements):
    """Ideal Logo-coordinate edges with their palette indices, in drawing order."""
    origin = (0, 0, 254)
    for placement in placements:
        x, y, pen = origin
        for edge in range(5):
            radians = math.radians(144 * edge)
            next_x = x + 20 * math.sin(radians)
            next_y = y + 20 * math.cos(radians)
            yield [x, y, next_x, next_y, pen]
            x, y = next_x, next_y
        origin = placement


def events(observed):
    return [(fields[0], [float(v) for v in fields[1:]])
            for line in observed.decode("ascii").splitlines()
            if (fields := line.split())]


class StarsTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory(prefix="Logo stars ")
        self.addCleanup(work.cleanup)
        self.cwd = Path(work.name)
        with zipfile.ZipFile(ARCHIVE) as reviewed:
            self.stars = reviewed.read("samples/stars")
        self.assertEqual(self.stars, (ROOT / "logo/samples/stars").read_bytes())

    def execute(self, *args, data=None):
        return subprocess.run(args, cwd=self.cwd, input=data, capture_output=True, timeout=15)

    def build(self, source):
        (self.cwd / "stars.lgo").write_bytes(source)
        result = self.execute(COMPILER, "stars.lgo", "-o", "stars.c")
        self.assertEqual(result.returncode, 0, result.stderr)
        result = self.execute(CC, "-std=c99", "-pedantic-errors", "-Wall", "-Wextra", "-Werror",
                              "-O2", "-DLOGO_NO_MAIN", "-include", "stars.c",
                              FIXTURES / "stars-trace-host.c", "-lm", "-o", "stars")
        self.assertEqual(result.returncode, 0, result.stderr)
        return self.cwd / "stars"

    def success(self, result, console=b""):
        self.assertEqual((result.returncode, result.stderr), (0, console))
        return events(result.stdout)

    def compare_trace(self, observed, expected):
        self.assertEqual(len(observed), len(expected))
        for index, ((kind, values), (expected_kind, wanted)) in enumerate(zip(observed, expected)):
            self.assertEqual(kind, expected_kind, index)
            self.assertEqual(len(values), len(wanted), index)
            if kind == "wrap":
                # The public C99 pose retains turns; compare its compass bearing.
                values = [*values[:2], values[2] % 360, *values[3:]]
            for actual, value in zip(values, wanted):
                self.assertAlmostEqual(actual, value, delta=0.0001, msg=(index, kind, values, wanted))

    def test_archived_definition_needs_explicit_invocation(self):
        self.assertEqual(self.success(self.execute(ORACLE, data=self.stars)), [])
        self.assertEqual(self.success(self.execute(self.build(self.stars))), [])

    def test_seeded_stars_match_interpreter_and_geometry(self):
        recorded = json.loads((FIXTURES / "stars-seed42.json").read_text())
        for seed, seed_instruction in ((recorded["seed"], b"(rerandom 42)"), (0, b"rerandom")):
            with self.subTest(seed=seed):
                source = self.stars + b"\n" + seed_instruction + b"\nstars\n"
                reference = self.success(self.execute(ORACLE, data=source))
                native = self.success(self.execute(self.build(source), "twice"))
                self.compare_trace(native, reference * 2)
                self.assertEqual([kind for kind, _ in reference],
                                 ["clear", "fullscreen", "window", "background"] +
                                 (["line"] * 5 + ["up", "pen"]) * 50 + ["wrap"])
                positions = [values for kind, values in reference if kind == "up"]
                pens = [values[0] for kind, values in reference if kind == "pen"]
                placements = [[*xy, pc] for xy, pc in zip(positions, pens)]
                if seed == recorded["seed"]:
                    self.assertEqual(placements, recorded["placements"])
                else:
                    self.assertNotEqual(placements, recorded["placements"])
                lines = [(kind, values) for kind, values in reference if kind == "line"]
                self.compare_trace(lines, [("line", line) for line in star_edges(placements)])
                self.assertEqual(reference[-1][1], [*positions[-1], 0, pens[-1], 0, 1, 1])

    def test_absolute_lines_palette_aliases_and_window_restore(self):
        source = (b"fullscreen window setbackground 17.9 setpencolor 255\n"
                  b"setpos [1.5 2] setpc 256 setpos [0 0]\n"
                  b"wrap window pu setpos [-3 7] pd setpc 65535 wrap\n")
        expected = [
            ("fullscreen", []), ("window", []), ("background", [17]), ("pen", [255]),
            ("line", [0, 0, 1.5, 2, 255]), ("pen", [0]), ("line", [1.5, 2, 0, 0, 0]),
            ("wrap", [0, 0, 0, 0, 17, 1, 1]), ("window", []), ("up", [-3, 7]),
            ("pen", [255]), ("wrap", [-3, 7, 0, 255, 17, 1, 1]),
        ]
        self.compare_trace(self.success(self.execute(ORACLE, data=source)), expected)
        self.compare_trace(self.success(self.execute(self.build(source))), expected)

    def test_host_random_and_explicit_seed(self):
        source = (b'print random 99\n(rerandom -1)\nprint random 1000\n'
                  b'rerandom\nprint random "0100\n')
        expected = (f"{0x89abcdef % 99}\n{0x64c7a822 % 1000}\n"
                    f"{0xe823a24e % 100}\n").encode("ascii")
        self.success(self.execute(ORACLE, data=source), expected)
        app = self.build(source)
        self.success(self.execute(app, "twice"), expected * 2)
        absent = self.execute(app, "no-random")
        self.assertEqual(absent.returncode, 1)
        self.assertIn(b"stars.lgo:1:7:", absent.stderr)

    def test_setpos_orders_dynamic_arguments_and_accepts_a_list_tail(self):
        source = (b'to point :bound\nprint :bound\noutput random :bound\nend\n'
                  b'(rerandom 42)\nwindow pu setpos (se point 7 point 13)\nsetpos [1 2 ignored]\n')
        expected = [("window", []), ("up", [4, 7]), ("up", [1, 2])]
        for result in (self.execute(ORACLE, data=source), self.execute(self.build(source))):
            self.compare_trace(self.success(result, b"7\n13\n"), expected)

    def test_movement_after_wrap_reports_its_source_position(self):
        source = b'setbg 0 wrap\n  fd 1\nprint "after\n'
        result = self.execute(self.build(source))
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stderr,
                         b"stars.lgo:2:3: Movement in WRAP mode is outside the compiled turtle profile\n")
        self.compare_trace(events(result.stdout), [
            ("background", [0]), ("wrap", [0, 0, 0, 254, 0, 1, 1])])

    def test_host_rejection_unwinds_and_restores_seeded_state(self):
        source = b'window\n(rerandom 42)\nsetpc random 100\nfd 1\nprint "done\n'
        result = self.execute(self.build(source), "reject-pen")
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stderr, b"stars.lgo:3:1: Turtle host rejected event\ndone\n")
        pc = 0xc2f57bd6 % 100
        self.compare_trace(events(result.stdout),
                           [("window", []), ("window", []), ("pen", [pc]),
                            ("line", [0, 0, 0, 1, pc])])

    def test_seeded_code_and_license_travel_together(self):
        license_bytes = (ROOT / "third_party/pcg/LICENSE-MIT.txt").read_bytes()
        for source, seeded in ((b"rerandom\nprint random 10\n", True),
                               (b"print random 10\n", False)):
            (self.cwd / "stars.lgo").write_bytes(source)
            result = self.execute(COMPILER, "stars.lgo", "-o", "stars.c")
            self.assertEqual(result.returncode, 0, result.stderr)
            generated = (self.cwd / "stars.c").read_bytes()
            self.assertEqual(license_bytes in generated, seeded)
            self.assertEqual(b"PCG Random Number Generation for C." in generated, seeded)

    def test_malformed_inputs_and_missing_device(self):
        for instruction, option, column in [
                ("setpos [10]", "", 1), ("setpos [2 bad]", "", 1),
                ("setpc -1", "", 1), ("setpc 65536", "", 1),
                ("setbg 255", "", 1), ("print random 0", "", 7),
                ("print random 0.5", "", 7), ("(rerandom \"blue)", "", 0),
                ("fullscreen", "no-turtle", 1), ("setpc 7", "no-turtle", 1)]:
            with self.subTest(instruction=instruction):
                source = f'print "before\n{instruction}\nprint "after\n'.encode("ascii")
                result = self.execute(self.build(source), *([option] if option else []))
                self.assertEqual(result.returncode, 1)
                self.assertEqual(result.stdout, b"")
                self.assertTrue(result.stderr.startswith(b"before\nstars.lgo:2:"))
                if column:
                    self.assertIn(f"stars.lgo:2:{column}:".encode(), result.stderr)
                self.assertNotIn(b"after", result.stderr)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compiler", required=True, type=Path)
    parser.add_argument("--oracle", required=True, type=Path, help="the native stars_oracle")
    parser.add_argument("--cc", default=os.environ.get("CC", "cc"))
    args = parser.parse_args()
    COMPILER, ORACLE, CC = args.compiler.resolve(), args.oracle.resolve(), args.cc
    unittest.main(argv=[__file__], verbosity=2)
