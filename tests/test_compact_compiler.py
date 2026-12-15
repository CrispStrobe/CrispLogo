#!/usr/bin/env python3
"""Compare compact C89 applications with the file interpreter and exercise profile limits."""

import argparse
import os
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

    def test_unary_minus_on_procedure_call(self):
        source = FIXTURE.with_name("unary-reporters.lgo").read_text(encoding="ascii")
        self.differential(source, b"-1\n-5\n12\n4\n-7\n7\n-5\n")

    def test_unary_minus_checks_reported_word_at_operator(self):
        source = ('to large.word\noutput "32768\nend\nto display.value\n'
                  'print "before\nprint -large.word\nprint "after\nend\ndisplay.value\n')
        result = self.application(source)
        self.assertEqual(result.stdout, b"before\n")
        self.positioned_failure(result, 6, 7)
        self.assertIn(b"numeric word outside compact range", result.stderr)

    def test_left_to_right_effects_and_nested_repeat(self):
        source = ('to tick\nmake "count sum :count 1\noutput :count\nend\n'
                  'to add.index\nmake "count sum :count repcount\nend\n'
                  'make "count 0\nprint difference tick tick\n'
                  'repeat 2 [repeat 3 [add.index] add.index]\nprint :count\nprint repcount\n')
        self.differential(source, b"-1\n17\n-1\n")

    def test_forever_keeps_its_counter_and_stops_the_procedure(self):
        source = """to display.index
print repcount
end
to watch
forever [
    display.index
    if repcount = 3 [stop]
    repeat 1 [display.index]
]
end
watch
print repcount
"""
        self.differential(source, b"1\n1\n2\n1\n3\n-1\n")

    def test_forever_can_return_a_reporter_value(self):
        source = """to watch
forever [if repcount = 4 [output repcount]]
end
print watch
"""
        self.differential(source, b"4\n")

    def test_forever_keeps_running_past_the_compact_counter_range(self):
        source = """to watch
localmake "remaining 32767
forever [
    if :remaining = 0 [output 7]
    make "remaining :remaining - 1
]
end
print watch
"""
        self.assertEqual(self.application(source).stdout, b"7\n")
        result = self.application(source.replace("output 7", "output repcount"))
        self.assertGreater(result.returncode, 0, result.stdout)
        self.assertIn(b"outside compact range", result.stderr)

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

    def test_exact_division_fractional_result_and_zero_divisor(self):
        self.differential('print quotient -32766 2\nprint 32767 / -1\nprint 0 / -32767\n',
                          b"-16383\n-32767\n0\n")
        for divisor, detail in (("2", b"exact integer"), ("0", b"zero")):
            with self.subTest(divisor=divisor):
                result = self.application('print "before\nprint 3 / ' + divisor + '\n')
                self.assertEqual(result.stdout, b"before\n")
                self.positioned_failure(result, 2, 9)
                self.assertIn(detail, result.stderr)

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

    def test_existing_names_can_be_updated_at_global_capacity(self):
        full = ''.join(f'make "v{i} {i}\n' for i in range(32))
        full += 'make "v31 42\nprint :v31\n'
        self.differential(full, b"42\n")
        result = self.application(full + 'make "extra 1\n')
        self.assertEqual(result.stdout, b"42\n")
        self.positioned_failure(result, 35, 1)

    def test_repeated_local_declarations_at_per_frame_capacity(self):
        procedure = ('to reserve :n\n  localmake "value 19\n'
                     '  repeat :n [local "value]\n  print :value\nend\n')
        self.differential(procedure + 'reserve 14\nreserve 14\n', b"19\n19\n")
        result = self.application(procedure + 'print "before\nreserve 15\n')
        self.assertEqual(result.stdout, b"before\n")
        self.positioned_failure(result, 3, 14)

    def test_live_local_bindings_across_calls(self):
        # One parameter plus fifteen locals fill one quarter of the shared pool.
        procedure = ('to fill.pool :n\n' + ''.join(f'  local "v{i}\n' for i in range(15)) +
                     '  if :n = 1 [output 9]\n  output 0 + fill.pool (:n - 1)\nend\n')
        self.differential(procedure + 'print fill.pool 4\nprint fill.pool 4\n', b"9\n9\n")
        result = self.application(procedure + 'print "before\nprint fill.pool 5\n')
        self.assertEqual(result.stdout, b"before\n")
        self.positioned_failure(result, 18, 14)

    def test_compact_n_notation_preserves_the_integer_profile(self):
        self.differential('print "1n2147483648\n', b"1n2147483648\n")
        result = self.application('print sum "1n2147483648 0\n')
        self.positioned_failure(result, 1, 7)
        self.assertIn(b"compact numeric word requires decimal integer spelling", result.stderr)
        previous = self.generated.read_bytes()
        for literal in ("2N1", "1n2147483648"):
            with self.subTest(literal=literal):
                result = self.generate(f'print {literal}\n')
                self.positioned_failure(result, 1, 7)
                self.assertIn(b"compact C89 requires a decimal or E-notation literal", result.stderr)
                self.assertEqual(self.generated.read_bytes(), previous)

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

    def test_explicit_c99_preserves_default_output(self):
        self.source.write_text('print [C99 literal list]\n', encoding="ascii")
        arguments = [self.source, "-o", self.generated]
        default = execute([COMPILER, *arguments], self.cwd)
        self.assertEqual(default.returncode, 0, default.stderr)
        previous = self.generated.read_bytes()
        self.generated.unlink()
        explicit = execute([COMPILER, "--target", "c99", *arguments], self.cwd)
        self.assertEqual(explicit.returncode, 0, explicit.stderr)
        self.assertEqual(self.generated.read_bytes(), previous)

    def test_legacy_source_named_target(self):
        (self.cwd / "--target").write_bytes(b"print 7\n")
        result = execute([COMPILER, "--target", "-o", self.generated], self.cwd)
        self.assertEqual((result.returncode, result.stderr), (0, b""))
        legacy = self.generated.read_bytes()
        explicit = execute([COMPILER, "--target", "c99", "--target", "-o", self.generated], self.cwd)
        self.assertEqual((explicit.returncode, explicit.stderr), (0, b""))
        self.assertEqual(self.generated.read_bytes(), legacy)

    def test_mcs51_matches_integer_control_flow(self):
        source = """to first.input
  print "first
  output -7
end
to second.input
  print "second
  output 3
end
to show.result :left :right
  localmake "value (remainder (:left - :right) 3)
  forever [
    make "value (1 + :value)
    ifelse :value = 1 [print "done stop] [print "next]
  ]
end
show.result first.input second.input
"""
        self.source.write_text(source, encoding="ascii")
        emitted = execute([COMPILER, "--target", "mcs51", self.source, "-o", self.generated], self.cwd)
        self.assertEqual(emitted.returncode, 0, emitted.stderr)
        built = execute([CC, "-std=c99", "-pedantic-errors", "-Wall", "-Wextra", "-Werror",
                         self.generated, "-o", self.executable], self.cwd)
        self.assertEqual(built.returncode, 0, built.stderr)
        for command in ([ORACLE, self.source], [self.executable]):
            run = execute(command, self.cwd)
            self.assertEqual((run.returncode, run.stdout, run.stderr),
                             (0, b"first\nsecond\nnext\ndone\n", b""))

    def test_mcs51_rejects_dynamic_variables_and_missing_outputs(self):
        cases = [
            ('to report\noutput :outer\nend\n', b"parameter or an earlier LOCALMAKE"),
            ('to report :n\nif :n = 1 [output 1]\nend\n', b"can finish without OUTPUT"),
            ('to command\nif 1 = 1 [localmake "n 2]\nend\n', b"LOCALMAKE must be at the outer level"),
        ]
        for source, diagnostic in cases:
            with self.subTest(source=source):
                self.source.write_text(source, encoding="ascii")
                self.generated.write_bytes(b"saved\n")
                result = execute([COMPILER, "--target", "mcs51", self.source, "-o", self.generated], self.cwd)
                self.assertEqual(result.returncode, 1)
                self.assertIn(diagnostic, result.stderr)
                self.assertEqual(self.generated.read_bytes(), b"saved\n")

    def test_mcs51_unused_bindings_preserve_initializer_effects(self):
        source = '''to initial.value
  print "initializer
  output 7
end
to consume :unused
  localmake "ignored initial.value
  make "ignored 9
  print "done
end
consume 1
localmake "unused 2
'''
        self.source.write_text(source, encoding="ascii")
        emitted = execute([COMPILER, "--target", "mcs51", self.source, "-o", self.generated], self.cwd)
        self.assertEqual(emitted.returncode, 0, emitted.stderr)
        built = execute([CC, "-std=c99", "-pedantic-errors", "-Wall", "-Wextra", "-Werror",
                         self.generated, "-o", self.executable], self.cwd)
        self.assertEqual(built.returncode, 0, built.stderr)
        run = execute([self.executable], self.cwd)
        self.assertEqual((run.returncode, run.stdout, run.stderr), (0, b"initializer\ndone\n", b""))

    def test_invalid_and_missing_target_arguments(self):
        self.source.write_text('print 7\n', encoding="ascii")
        self.generated.write_bytes(b"saved\n")
        for options in (["--target"], ["--target", self.source, "-o", self.generated],
                        ["--target", "bogus", self.source, "-o", self.generated]):
            with self.subTest(options=options):
                result = execute([COMPILER, *options], self.cwd)
                self.assertEqual((result.returncode, result.stdout), (2, b""))
                self.assertIn(b"--target", result.stderr)
                self.assertEqual(self.generated.read_bytes(), b"saved\n")

    def test_compact_output_cannot_alias_source(self):
        original = b"print 7\n"
        self.source.write_bytes(original)
        hardlink, symlink = self.cwd / "hard.c", self.cwd / "sym.c"
        os.link(self.source, hardlink)
        symlink.symlink_to(self.source)
        for alias in (self.source, hardlink, symlink):
            with self.subTest(alias=alias):
                result = execute([COMPILER, "--target", "c89", self.source, "-o", alias], self.cwd)
                self.assertEqual(result.returncode, 1)
                self.assertIn(b"output names the input", result.stderr)
                self.assertEqual(self.source.read_bytes(), original)
                self.assertEqual(alias.read_bytes(), original)

    def test_uncalled_procedures_must_obey_compact_profile(self):
        rejected = self.generate('to unused\n  forward 5\nend\nprint 7\n')
        self.positioned_failure(rejected, 2, 3)
        self.assertFalse(self.generated.exists())
        self.assertEqual(set(self.cwd.iterdir()), {self.source})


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
