#!/usr/bin/env python3
"""Compare compact C89 applications with the file interpreter and exercise profile limits."""

import argparse
from pathlib import Path
import shutil
import tempfile
import unittest

from test_compiler import execute


FIXTURE = Path(__file__).parent / "fixtures/compiler/compact-console.lgo"


class CompactCompilerTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory(prefix="compact logo ")
        self.addCleanup(directory.cleanup)
        self.cwd = Path(directory.name)
        self.source = self.cwd / "lesson.lgo"
        self.generated = self.cwd / "lesson.c"
        self.executable = self.cwd / "lesson"

    def generate(self, source):
        self.source.write_bytes(source.encode("ascii"))
        return execute([COMPILER, "--target", "c89", self.source, "-o", self.generated], self.cwd)

    def application(self, source):
        emitted = self.generate(source)
        self.assertEqual(emitted.returncode, 0, emitted.stderr)
        built = execute([CC, "-std=c89", "-pedantic-errors", "-Wall", "-Wextra", "-Werror",
                         "-O2", self.generated, "-o", self.executable], self.cwd)
        self.assertEqual(built.returncode, 0, built.stderr)
        return execute([self.executable], self.cwd)

    def differential(self, source, expected):
        actual = self.application(source)
        oracle = execute([ORACLE, self.source], self.cwd)
        self.assertEqual((oracle.returncode, oracle.stdout, oracle.stderr), (0, expected, b""))
        self.assertEqual((actual.returncode, actual.stdout, actual.stderr), (0, expected, b""))

    def positioned_failure(self, result, line, column):
        self.assertGreater(result.returncode, 0, (result.stdout, result.stderr))
        self.assertIn(f"{self.source}:{line}:{column}: ".encode(), result.stderr)

    def test_original_console_program(self):
        self.differential(FIXTURE.read_text(encoding="ascii"), b"5\n40\n007\n9\ndone\n")

    def test_left_to_right_effects_and_nested_repeat(self):
        source = ('to tick\nmake "count sum :count 1\noutput :count\nend\n'
                  'to add.index\nmake "count sum :count repcount\nend\n'
                  'make "count 0\nprint difference tick tick\n'
                  'repeat 2 [repeat 3 [add.index] add.index]\nprint :count\nprint repcount\n')
        self.differential(source, b"-1\n17\n-1\n")

    def test_argument_shadowing_and_caller_local(self):
        source = ('to store :value\nmake "answer :value\nend\n'
                  'to inner :value\nlocal "answer\nstore :value\nprint :answer\nend\n'
                  'make "answer "outside\ninner "007\nprint :answer\n')
        self.differential(source, b"007\noutside\n")

    def test_numeric_bounds_and_word_comparisons(self):
        source = ('print product 151 217\nprint difference 0 32767\n'
                  'print sum "-32767 "32767\nprint "007 = "7\nprint "007 = 7\n'
                  'print "Left = "lEFT\nprint "x = 1\nprint "03 < "06\n')
        self.differential(source, b"32767\n-32767\n0\nfalse\ntrue\ntrue\nfalse\ntrue\n")

    def test_range_failures_precede_later_operations(self):
        # Even when the whole expression is in range, each operand conversion and
        # intermediate result must itself belong to the exact-integer profile.
        for setup, expression, column in (
            ('make "x 32767', 'difference sum :x 1 1', 18),
            ('make "x -32767', 'sum difference :x 1 1', 11),
            ('make "x 182', 'product :x 182', 7),
            ('make "x "32768', 'difference :x 1', 7),
            ('make "x "-32768', 'sum :x 1', 7),
            ('make "x "999999999999999999999999', 'sum :x 0', 7),
        ):
            with self.subTest(expression=expression, setup=setup):
                result = self.application(setup + '\nprint "before\nprint ' + expression +
                                          '\nprint "after\n')
                self.assertEqual(result.stdout, b"before\n")
                self.positioned_failure(result, 3, column)

    def test_sixteen_live_procedure_frames(self):
        procedure = ('to descend :n\n  if :n = 0 [output 7]\n'
                     '  output 0 + descend (:n - 1)\nend\n')
        self.differential(procedure + 'print descend 15\n', b"7\n")
        result = self.application(procedure + 'print "before\nprint descend 16\nprint "after\n')
        self.assertEqual(result.stdout, b"before\n")
        self.positioned_failure(result, 3, 14)

    def test_compact_refusal_preserves_previous_application(self):
        self.assertEqual(self.application('print "previous\n').stdout, b"previous\n")
        previous = self.generated.read_bytes()
        files = set(self.cwd.iterdir())
        for instruction, column in (('  forward 5', 3), ('print [label]', 7),
                                    ('print 32768', 7), ('print 1.5', 7)):
            with self.subTest(instruction=instruction):
                rejected = self.generate('print "before\n' + instruction + '\n')
                self.positioned_failure(rejected, 2, column)
                self.assertEqual(self.generated.read_bytes(), previous)
                self.assertEqual(set(self.cwd.iterdir()), files)
        rerun = execute([self.executable], self.cwd)
        self.assertEqual((rerun.returncode, rerun.stdout, rerun.stderr), (0, b"previous\n", b""))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compiler", type=Path, required=True)
    parser.add_argument("--oracle", type=Path, required=True)
    parser.add_argument("--cc", default="clang")
    args = parser.parse_args()
    COMPILER = args.compiler.resolve()
    ORACLE = args.oracle.resolve()
    CC = shutil.which(args.cc)
    if not CC:
        parser.error("C compiler unavailable: " + args.cc)
    unittest.main(argv=[__file__], verbosity=2)
