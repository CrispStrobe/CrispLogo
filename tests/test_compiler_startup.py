#!/usr/bin/env python3
"""Replay the archived startup helpers on the native interpreter and generated C99."""

import argparse
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
RECEIPTS = ROOT / "docs/qualification/receipts"
ARCHIVE = RECEIPTS / "2026-12-04-mit-source/pico-logo-example-sources.zip"
TRACE_HOST = ROOT / "tests/fixtures/compiler/stars-trace-host.c"


class StartupTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory(prefix="Logo startup ")
        self.addCleanup(directory.cleanup)
        self.cwd = Path(directory.name)
        with zipfile.ZipFile(ARCHIVE) as reviewed:
            self.startup = reviewed.read("startup")
        self.assertEqual(self.startup, (ROOT / "logo/startup").read_bytes())

    def execute(self, *args, data=None):
        return subprocess.run(args, cwd=self.cwd, input=data, capture_output=True, timeout=20)

    def build(self, source):
        (self.cwd / "startup.lgo").write_bytes(source)
        generated = self.execute(COMPILER, "--target", "c99", "startup.lgo", "-o", "startup.c")
        self.assertEqual(generated.returncode, 0, generated.stderr)
        linked = self.execute(CC, "-std=c99", "-pedantic-errors", "-Wall", "-Wextra", "-Werror",
                              "-O2", "-DLOGO_NO_MAIN", "-include", "startup.c",
                              TRACE_HOST, "-lm", "-o", "startup")
        self.assertEqual(linked.returncode, 0, linked.stderr)
        return self.cwd / "startup"

    def test_archived_source_alone_defines_helpers_without_printing_or_drawing(self):
        reference = self.execute(ORACLE, data=self.startup)
        compiled = self.execute(self.build(self.startup))
        for run in (reference, compiled):
            self.assertEqual((run.returncode, run.stdout, run.stderr), (0, b"", b""))

    def test_divisors_and_insertion_sort(self):
        source = self.startup + b"""
print :startup
print divisor? 4 20
print divisor? 4 22
print divisor? -4 -20
print insert "b [a c]
print insert "z [a b]
print sort.into [red blue] [green]
print sort.into [apple Apple 2 Zebra 10 2] []
print sort.into [] [a b]
print sort.into [] []
"""
        expected = b"buryall\ntrue\nfalse\ntrue\na b c\na b z\nblue green red\n10 2 2 Apple Zebra apple\na b\n\n"
        for run in (self.execute(ORACLE, data=source), self.execute(self.build(source))):
            self.assertEqual((run.returncode, run.stdout, run.stderr), (0, b"", expected))

    def test_signed_arcs_and_circles_match_each_interpreter_stroke(self):
        # One invocation per cleared canvas. WRAP records the final pose including heading.
        drawings = [
            ("arcr 12 90", 12, 12, 12, 90),
            ("arcl 12 90", 12, -12, 12, 270),
            ("arcr 12 -90", 12, -12, 12, 270),
            ("arcl 12 -90", 12, 12, 12, 90),
            ("circler 12", 46, 0, 0, 0),
            ("circlel 12", 46, 0, 0, 0),
            ("arc.walk 12 0", 0, 0, 0, 0),
        ]
        source = self.startup + b"\nsetbg 0\n" + "".join(
            f"cs window\n{command}\nwrap\n" for command, *_ in drawings).encode("ascii")
        reference = self.execute(ORACLE, data=source)
        compiled = self.execute(self.build(source))
        for run in (reference, compiled):
            self.assertEqual((run.returncode, run.stderr), (0, b""))

        device = reference.stdout.decode("ascii").splitlines()
        native = compiled.stdout.decode("ascii").splitlines()
        self.assertEqual(len(native), len(device))
        self.assertEqual((native[0], device[0]), ("background 0", "background 0"))
        at = 1
        for command, edges, x, y, heading in drawings:
            with self.subTest(command=command):
                for trace in (native, device):
                    self.assertEqual(trace[at:at + 2], ["clear", "window"])
                at += 2
                for line, reference_line in zip(native[at:at + edges], device[at:at + edges]):
                    drawn = line.split()
                    wanted = reference_line.split()
                    self.assertEqual((drawn[0], wanted[0]), ("line", "line"))
                    self.assertEqual((len(drawn), len(wanted)), (6, 6))
                    self.assertEqual((drawn[-1], wanted[-1]), ("254", "254"))
                    for actual, expected in zip(drawn[1:5], wanted[1:5]):
                        self.assertAlmostEqual(float(actual), float(expected), delta=0.0002)
                at += edges
                for trace in (native, device):
                    mode, end_x, end_y, end_heading, *state = trace[at].split()
                    self.assertEqual((mode, state), ("wrap", ["254", "0", "1", "1"]))
                    self.assertAlmostEqual(float(end_x), x, delta=0.0002)
                    self.assertAlmostEqual(float(end_y), y, delta=0.0002)
                    self.assertAlmostEqual(math.remainder(float(end_heading) - heading, 360),
                                           0, delta=0.001)
                at += 1
        self.assertEqual(at, len(native))

    def test_first_archived_failure_reduced_to_numeric_fixture(self):
        source = b'print 1 + int ((abs -19.9) / 8)\nprint int -2.75\n'
        for run in (self.execute(ORACLE, data=source), self.execute(self.build(source))):
            self.assertEqual((run.returncode, run.stdout, run.stderr), (0, b"", b"3\n-2\n"))

    def test_while_rechecks_side_effects_preserves_repcount_and_unwinds_stop(self):
        source = b'''to more?
make "n :n + 1
output :n < 3
end
to probe :run
while [:run] [print "entered stop]
print "skipped
end
make "n 0
repeat 4 [while [more?] [print repcount]]
print :n
probe false
probe true
print "finished
'''
        expected = b"1\n1\n6\nskipped\nentered\nfinished\n"
        for run in (self.execute(ORACLE, data=source), self.execute(self.build(source))):
            self.assertEqual((run.returncode, run.stdout, run.stderr), (0, b"", expected))

    def test_nonboolean_while_condition_reports_error_before_body(self):
        source = b'print "before\nwhile ["notbool] [print "body]\nprint "after\n'
        for run in (self.execute(ORACLE, data=source), self.execute(self.build(source))):
            self.assertEqual((run.returncode, run.stdout), (1, b""))
            before, diagnostic = run.stderr.splitlines()
            self.assertEqual(before, b"before")
            self.assertIn(b":2:", diagnostic)
            self.assertIn(b"while is not true or false", diagnostic.lower())

    def test_archive_audit(self):
        original = json.loads((RECEIPTS / "2026-12-05-stars/execution.json").read_text())["archive_audit"]
        report = self.execute(sys.executable, ROOT / "scripts/audit_compiler_examples.py",
                              "--compiler", COMPILER, "--archive", ARCHIVE)
        self.assertEqual(report.returncode, 0, report.stderr)
        rows = json.loads(report.stdout)
        self.assertLessEqual({row["source"] for row in original}, {row["source"] for row in rows})
        already_working = {row["source"] for row in original if row["admitted"]}
        self.assertLessEqual(already_working | {"startup"},
                             {row["source"] for row in rows if row["admitted"]})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compiler", required=True, type=Path)
    parser.add_argument("--oracle", required=True, type=Path, help="native stars_oracle recording device")
    parser.add_argument("--cc", default=os.environ.get("CC", "cc"))
    args, extra = parser.parse_known_args()
    COMPILER, ORACLE, CC = args.compiler.resolve(), args.oracle.resolve(), args.cc
    unittest.main(argv=[__file__, *extra], verbosity=2)
