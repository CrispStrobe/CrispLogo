#!/usr/bin/env python3
"""Execute the native CLI contract against a real built interpreter.

Usage: python3 tests/test_host_cli.py [path/to/logo]
These original regression inputs are covered by the repository MIT license.
"""

import os
import re
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
BINARY = Path(sys.argv.pop(1)).resolve() if len(sys.argv) > 1 else ROOT / "build-host/logo"


class HostCliTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory(prefix="pico-logo-cli-")
        self.addCleanup(self.directory.cleanup)
        self.cwd = Path(self.directory.name)

    def run_logo(self, *args, source=b""):
        if isinstance(source, str):
            source = source.encode()
        return subprocess.run(
            [str(BINARY), *map(str, args)], input=source, cwd=self.cwd,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=10,
            check=False,
        )

    def success(self, result, stdout):
        self.assertEqual(result.returncode, 0, result.stderr.decode(errors="replace"))
        self.assertEqual(result.stdout, stdout.encode())
        self.assertEqual(result.stderr, b"")

    def failure(self, result, *, stdout=b"", status=1):
        self.assertEqual(result.returncode, status, (result.stdout, result.stderr))
        self.assertEqual(result.stdout, stdout)
        self.assertTrue(result.stderr.strip(), "a failure must explain itself on stderr")

    def write_source(self, text, name="program.logo"):
        path = self.cwd / name
        path.write_bytes(text.encode() if isinstance(text, str) else text)
        return path

    def test_compiler_design_semantics_on_native_interpreter(self):
        source = ROOT / "tests/fixtures/compiler/semantics.lgo"
        self.success(self.run_logo(source), "5\n90\n0\n-1\n120\n9\n3\ndone\n")

    def test_curated_startup_loads_alongside_builtin_sort(self):
        self.write_source((ROOT / "logo/startup").read_bytes(), "startup")
        source = (
            'setprefix ".\nload "startup\n'
            'print divisor? 4 20\n'
            'print divisor? 4 22\n'
            'show insert "b [a c]\n'
            'show sort.into [red blue] [green]\n'
            'show sort [9 1 2]\n'
        )
        self.success(self.run_logo("--eval", source),
                     "true\nfalse\n[a b c]\n[blue green red]\n[1 2 9]\n")

    def test_load_physical_line_limit(self):
        for ending in (b"\n", b"\r\n", b""):
            with self.subTest(ending=ending):
                line = b"print" + b" " * 246 + b"2345"
                self.assertEqual(len(line), 255)
                self.write_source(line + ending, "limit.lgo")
                self.success(self.run_logo("--eval", 'load "limit.lgo'), "2345\n")

                self.write_source(b" " + line + ending, "limit.lgo")
                result = self.run_logo("--eval", 'load "limit.lgo')
                self.failure(result)
                self.assertIn(b"Source line too long", result.stderr)

    def test_parcel_example(self):
        game = ROOT / "logo/games/parcel"
        for choices, ending in [
            ("Blue\ngold\ngold\nblue\n", "Blue 7 Gold 7\nBalanced delivery!\n"),
            ("blue\nblue\nblue\nblue\n", "Blue 14 Gold 0\nUneven delivery.\n"),
            ("violet\n", "Delivery ended. Enter parcel to start again.\n"),
            ("", "Delivery ended.\n"),
        ]:
            with self.subTest(choices=choices):
                result = self.run_logo(game, source=choices)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stderr, b"")
                self.assertTrue(result.stdout.decode().endswith(ending), result.stdout)

    def test_help(self):
        result = self.run_logo("--help")
        self.assertEqual(result.returncode, 0)
        self.assertIn(b"--eval", result.stdout)
        self.assertIn(b"--batch", result.stdout)
        self.assertEqual(result.stderr, b"")

    def test_original_reference_examples(self):
        manual = (ROOT / "reference/Pico_Logo_Reference.md").read_text(encoding="utf-8")
        programs = re.findall(r"^```logo\n(.*?)^```$", manual, re.MULTILINE | re.DOTALL)
        expected = ["14\n7\n14\n21\n", "[washers 17]\n"]
        self.assertEqual(len(programs), len(expected))
        for program, output in zip(programs, expected):
            with self.subTest(program=program):
                self.success(self.run_logo("--batch", source=program), output)

    def test_embedded_reference_explains_forward_and_its_alias(self):
        for name in ("forward", "FD"):
            with self.subTest(name=name):
                result = self.run_logo("--eval", 'help "' + name)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stderr, b"")
                self.assertEqual(b" ".join(result.stdout.split()),
                                 b"forward :length Travel the given distance along the "
                                 b"turtle's heading. A lowered pen draws along the path.")

    def test_usage_errors_do_not_execute(self):
        for args in [("--unknown",), ("--eval",), ("--batch", "extra"),
                     ("one.logo", "two.logo"), ("--",),
                     ("--eval", "print 99", "extra")]:
            with self.subTest(args=args):
                self.failure(self.run_logo(*args), status=2)

    def test_expression(self):
        self.success(self.run_logo("--eval", "print sum 2 3"), "5\n")

    def test_empty_expression_and_source(self):
        self.success(self.run_logo("--eval", ""), "")
        self.success(self.run_logo("--batch"), "")
        self.success(self.run_logo(self.write_source("")), "")

    def test_file_name_with_spaces(self):
        path = self.write_source("print 42\n", "a source file.logo")
        self.success(self.run_logo(path), "42\n")

    def test_dash_leading_file_name(self):
        self.write_source("print 31\n", "-source.logo")
        self.success(self.run_logo("--", "-source.logo"), "31\n")

    def test_stdin_source(self):
        self.success(self.run_logo("--batch", source="print product 6 7\n"), "42\n")

    def test_no_final_newline(self):
        self.success(self.run_logo("--batch", source="print 17"), "17\n")

    def test_crlf_source(self):
        source = b"to twice :x\r\noutput :x * 2\r\nend\r\nprint twice 12\r\n"
        self.success(self.run_logo(self.write_source(source)), "24\n")

    def test_recursive_procedure(self):
        source = """to factorial :n
if :n = 0 [output 1]
output :n * factorial :n - 1
end
print factorial 6
"""
        self.success(self.run_logo("--eval", source), "720\n")

    def test_dynamic_scope_and_global_restoration(self):
        source = """make "x 1
to showx
print :x
end
to caller :x
showx
end
caller 42
print :x
"""
        self.success(self.run_logo(self.write_source(source)), "42\n1\n")

    def test_list_processing_and_runtime_evaluation(self):
        source = "print first [alpha beta]\nprint count [alpha beta]\nrun [print 23]\n"
        self.success(self.run_logo("--batch", source=source), "alpha\n2\n23\n")

    def test_multiline_comments_keep_line_boundaries(self):
        source = "repeat 2 [\nprint 7 ; ] ) are a comment\nprint 9\n]\n"
        self.success(self.run_logo("--eval", source), "7\n9\n7\n9\n")

    def test_parentheses_inside_lists_are_data(self):
        self.success(self.run_logo("--eval", "print [)]\nprint [(]\n"), ")\n(\n")

    def test_multiline_parenthesized_expression(self):
        self.success(self.run_logo("--eval", "print (sum 2\n3)\n"), "5\n")

    def test_file_source_preserves_program_stdin(self):
        path = self.write_source("print readword\nprint readlist\nprint 17\n")
        self.success(self.run_logo(path, source="hello\none two\n"), "hello\none two\n17\n")

    def test_expression_source_preserves_program_stdin(self):
        self.success(self.run_logo("--eval", "print readword", source="separate\n"), "separate\n")

    def run_with_reader(self, source, data, file_input):
        if file_input:
            self.write_source(data, "input.txt")
            source = 'open "input.txt\nsetread "input.txt\n' + source
            data = b""
        return self.run_logo(self.write_source(source), source=data)

    def test_readword_byte_limit_and_line_endings(self):
        # 85 three-byte code points exactly fill a Logo word.
        exact = "\u2603" * 85
        for file_input in (False, True):
            for ending in (b"\n", b"\r\n", b""):
                with self.subTest(file_input=file_input, ending=ending):
                    source = 'print rw\nprint list? rw\n'
                    self.success(self.run_with_reader(source, exact.encode() + ending, file_input),
                                 exact + "\ntrue\n")
            with self.subTest(file_input=file_input, blank=True):
                self.success(self.run_with_reader('print word? rw\nprint list? rw\n', b"\r\n", file_input),
                             "true\ntrue\n")

    def test_oversize_readword_reports_a_logo_error(self):
        source = self.write_source('print "ready\nprint readword\nprint "unexpected\n')
        for count, ending in ((256, b"\n"), (257, b"\r\n"), (256, b"")):
            with self.subTest(count=count, ending=ending):
                result = self.run_logo(source, source=b"x" * count + ending)
                self.failure(result, stdout=b"ready\n")
                self.assertIn(b":2: READWORD input exceeds 255 bytes", result.stderr)

    def test_caught_readword_error_consumes_one_physical_line(self):
        source = 'catch "error [print rw]\nprint readword\nprint list? rw\n'
        for file_input in (False, True):
            for count in (256, 1022, 1023, 1024, 3075):
                for ending in (b"\n", b"\r\n"):
                    with self.subTest(file_input=file_input, count=count, ending=ending):
                        data = b"x" * count + ending + b"following\n"
                        self.success(self.run_with_reader(source, data, file_input), "following\ntrue\n")
            with self.subTest(file_input=file_input, unterminated=True):
                source_eof = 'catch "error [print rw]\nprint list? readword\n'
                self.success(self.run_with_reader(source_eof, b"x" * 2046, file_input), "true\n")

    def test_nul_in_text_input_fails_at_the_read_without_printing_a_prefix(self):
        for reader in ("readword", "readlist"):
            for file_input in (False, True):
                with self.subTest(reader=reader, file_input=file_input):
                    source = f'print "ready\nprint {reader}\nprint "unexpected\n'
                    result = self.run_with_reader(source, b"x\x00y\nnext\n", file_input)
                    self.failure(result, stdout=b"ready\n")
                    line = 4 if file_input else 2
                    self.assertIn(f"program.logo:{line}: NUL byte in text input".encode(), result.stderr)

    def test_caught_nul_consumes_one_line_and_preserves_the_following_input(self):
        for reader in ("rw", "rl"):
            for file_input in (False, True):
                for bad_line in (b"x\x00y\n", b"\x00" + b"a" * 3075 + b"\r\n", b"tail\x00"):
                    with self.subTest(reader=reader, file_input=file_input, line_bytes=len(bad_line)):
                        source = f'catch "error [print {reader}]\nprint first error\n'
                        expected = "75\n"
                        if file_input:
                            source += 'print readpos\n'
                            expected += f"{len(bad_line)}\n"
                        data = bad_line
                        if bad_line.endswith(b"\n"):
                            data += b"next\n\r\n"
                            source += 'print readword\nprint word? readword\n'
                            expected += "next\ntrue\n"
                        source += 'print list? readword\n'
                        self.success(self.run_with_reader(source, data, file_input), expected + "true\n")

    def test_readlist_limit_counts_payload_and_consumes_the_whole_line(self):
        exact = b" ".join([b"example"] * 127 + [b"lastone"])
        self.assertEqual(len(exact), 1023)
        for file_input in (False, True):
            for ending in (b"\n", b"\r\n", b""):
                with self.subTest(file_input=file_input, ending=ending):
                    source = 'make "fields rl\nprint count :fields\nprint last :fields\nprint word? rl\n'
                    self.success(self.run_with_reader(source, exact + ending, file_input), "128\nlastone\ntrue\n")
            for tail, code in ((b"x", 76), (b"\x00suffix", 75)):
                with self.subTest(file_input=file_input, code=code):
                    source = 'catch "error [print readlist]\nprint first error\nprint rw\nprint word? rl\n'
                    data = exact + tail + b"\r\nnext\n"
                    self.success(self.run_with_reader(source, data, file_input), f"{code}\nnext\ntrue\n")

    def test_character_readers_can_consume_nul_at_the_file_cursor(self):
        source = 'print count readchar\nprint readpos\nprint count readchars 2\nprint readpos\nprint readword\n'
        self.success(self.run_with_reader(source, b"\x00a\x00next\n", True), "1\n1\n2\n3\nnext\n")

    def test_load_and_pofile_reject_nul_and_close_the_file(self):
        data = b'print 21\nprint 42\x00 ignored\nprint 99\n'
        self.write_source(data, "bad.logo")
        for command, first_line in (("load", "21"), ("pofile", "print 21")):
            with self.subTest(command=command):
                source = (f'catch "error [{command} "bad.logo]\n'
                          'print first error\nopen "bad.logo\nclose "bad.logo\nprint 7\n')
                self.success(self.run_logo("--eval", source), f"{first_line}\n75\n7\n")

    def test_nul_in_loaded_definition_keeps_old_procedure_and_skips_startup(self):
        self.write_source(b'make "startup [print 99]\nto p\nprint 42\nend\x00ignored\n', "bad.logo")
        self.write_source("print 7\n", "good.logo")
        source = ('to p\nprint 21\nend\ncatch "error [load "bad.logo]\n'
                  'print first error\np\nload "good.logo\n')
        self.success(self.run_logo("--eval", source), "75\n21\n7\n")

    def test_repl_nul_abandons_the_current_input_and_resumes(self):
        for start, bad_line in ((b"", b"print 99"), (b"to p\n", b"print 99"),
                                (b"repeat 1 [\n", b"print 99]")):
            with self.subTest(start=start):
                # A partially read replacement must leave the old procedure callable.
                data = (b"to p\nprint 21\nend\n" + start + bad_line
                        + b"\x00ignored\n" + b"p\nprint 7\n")
                result = self.run_logo(source=data)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stderr, b"")
                self.assertTrue(result.stdout.endswith(b"p defined\nNUL byte in text input\n21\n7\n"),
                                result.stdout)

    def test_repl_line_limit_applies_before_evaluation(self):
        exact = b"print 42".ljust(255, b" ")
        for ending in (b"\n", b"\r\n", b""):
            with self.subTest(ending=ending):
                self.success(self.run_logo(source=exact + ending), "42\n")
        for tail, diagnostic in ((b" ", "Source line too long"), (b" " * 256 + b"\x00", "NUL byte in text input")):
            with self.subTest(diagnostic=diagnostic):
                self.success(self.run_logo(source=exact + tail + b"\r\nprint 7\n"), diagnostic + "\n7\n")

    def test_stdin_batch_never_uses_source_as_program_input(self):
        result = self.run_logo("--batch", source="print readword\nprint 17\n")
        # READWORD at EOF returns an empty list. It must not read the next
        # source instruction as input or prevent that instruction executing.
        self.success(result, "\n17\n")

    def test_batch_does_not_load_ambient_startup(self):
        (self.cwd / "startup").write_text("print 999\n")
        (self.cwd / "Logo").mkdir()
        (self.cwd / "Logo/startup").write_text("print 998\n")
        for args, source in [(("--eval", "print 7"), ""),
                             (("--batch",), "print 7\n"),
                             ((self.write_source("print 7\n"),), "")]:
            with self.subTest(args=args):
                self.success(self.run_logo(*args, source=source), "7\n")

    def test_file_operations_use_working_directory(self):
        self.write_source("print 73\n", "child.logo")
        self.success(self.run_logo("--eval", 'load "child.logo'), "73\n")

    def test_missing_source_file(self):
        result = self.run_logo("missing.logo")
        self.failure(result)
        self.assertIn(b"missing.logo", result.stderr)

    def test_source_read_error(self):
        self.failure(self.run_logo(self.cwd))

    def test_unknown_procedure_stops_following_lines(self):
        result = self.run_logo("--batch", source="unknown_cli_command\nprint 99\n")
        self.failure(result)
        self.assertIn(b"unknown_cli_command", result.stderr)

    def test_first_error_stops_same_line(self):
        self.failure(self.run_logo("--eval", "unknown_cli_command print 99"))

    def test_divide_by_zero_preserves_prior_program_output(self):
        result = self.run_logo("--eval", "print 17\nprint quotient 1 0\nprint 99\n")
        self.failure(result, stdout=b"17\n")

    def test_file_error_identifies_source(self):
        path = self.write_source("print 7\nunknown_cli_command\nprint 99\n", "bad.logo")
        result = self.run_logo(path)
        self.failure(result, stdout=b"7\n")
        self.assertIn(b"bad.logo", result.stderr)
        self.assertIn(b":2:", result.stderr)

    def test_incomplete_input_is_a_failure(self):
        for source in ["to unfinished\nprint 1\n", "repeat 2 [\nprint 7\n",
                       "print (sum 2 3", "print [unfinished"]:
            with self.subTest(source=source):
                self.failure(self.run_logo("--batch", source=source))

    def test_missing_procedure_name_fails_on_its_own_line(self):
        for header, tail in [("to", 'end\npo "end\n'),
                             ("  To \t; missing name", "nextline\nend\n"),
                             ("TO; name omitted", "nextline\nend\n"),
                             ("TO\t", ""),
                             ("to", "x" * 256 + "\n")]:
            with self.subTest(header=header, tail=tail[:12]):
                source = "print 7\r\n" + header + "\r\n" + tail
                result = self.run_logo(self.write_source(source, "bad-title.logo"))
                self.failure(result, stdout=b"7\n")
                self.assertIn(b"bad-title.logo:2: Not enough inputs to to", result.stderr)

    def test_repl_recovers_immediately_after_missing_procedure_name(self):
        source = 'to\nto twice :x\noutput :x * 2\nend\nprint twice 21\nprint defined? "end\n'
        result = self.run_logo(source=source)
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stderr, b"")
        self.assertIn(b"Not enough inputs to to\n", result.stdout)
        self.assertTrue(result.stdout.endswith(b"twice defined\n42\nfalse\n"), result.stdout)

    def test_explicit_procedure_name_end_is_still_a_word(self):
        self.success(self.run_logo("--eval", "to end print 13 end\nend\n"), "13\n")

    def test_multiline_procedure_named_end_waits_for_its_terminator(self):
        source = 'to end\nprint "inside\nend\nprint "outside\nend\n'
        self.success(self.run_logo("--eval", source), "outside\ninside\n")

    def test_repl_to_inside_multiline_list_is_data(self):
        for middle in ["to", "to; comment containing a ]"]:
            with self.subTest(middle=middle):
                source = f'show [alpha\n{middle}\nomega]\nprint "after\n'
                result = self.run_logo(source=source)
                self.assertEqual(result.returncode, 0)
                self.assertEqual(result.stderr, b"")
                self.assertTrue(result.stdout.endswith(b"[alpha to omega]\nafter\n"), result.stdout)

    def test_unmatched_delimiters_fail(self):
        for source in ["print ]", "print )", "print [one]]"]:
            with self.subTest(source=source):
                result = self.run_logo("--eval", source)
                self.assertEqual(result.returncode, 1, (result.stdout, result.stderr))
                self.assertTrue(result.stderr)

    def test_top_level_reporter_is_not_silently_discarded(self):
        self.failure(self.run_logo("--eval", "sum 2 3\nprint 99"))

    def test_uncaught_throw_is_a_batch_failure(self):
        self.failure(self.run_logo("--eval", 'throw "unhandled\nprint 99'))
        self.failure(self.run_logo("--eval", 'throw "toplevel\nprint 99'))

    def test_caught_error_remains_a_successful_language_operation(self):
        self.success(self.run_logo("--eval", 'catch "error [print quotient 1 0]\nprint 17'), "17\n")

    def test_pause_fails_before_interactive_input(self):
        source = "to p\npause\nprint 99\nend\np\n"
        self.failure(self.run_logo("--eval", source, source="co\n"))

    def test_step_fails_before_interactive_input(self):
        source = 'to p\nprint 99\nend\nstep "p\np\n'
        self.failure(self.run_logo("--eval", source, source="\n\n"))

    def test_stop_and_output_keep_top_level_errors(self):
        for source in ["stop\nprint 99", "output 7\nprint 99"]:
            with self.subTest(source=source):
                self.failure(self.run_logo("--eval", source))

    def test_line_length_boundary(self):
        for ending in [b"", b"\n", b"\r\n"]:
            with self.subTest(ending=ending):
                line = b"print 7" + b" " * (255 - len(b"print 7")) + ending
                self.success(self.run_logo("--batch", source=line), "7\n")
        source = b"print 7" + b" " * (256 - len(b"print 7")) + b"\nprint 99\n"
        self.failure(self.run_logo("--batch", source=source))

    def test_embedded_nul_never_executes_a_truncated_line(self):
        source = b"print 7\x00print 99\n"
        self.failure(self.run_logo("--batch", source=source))
        self.failure(self.run_logo(self.write_source(source)))

    def test_oversized_procedure_and_expression_fail(self):
        padding = (";" + "x" * 180 + "\n") * 25
        for source in ["to too_big\n" + padding + "end\nprint 99\n",
                       "repeat 1 [\n" + padding + "]\nprint 99\n"]:
            with self.subTest(kind=source.splitlines()[0]):
                self.failure(self.run_logo("--batch", source=source))

    def test_no_argument_repl_still_recovers_after_errors(self):
        result = self.run_logo(source="unknown_cli_command\nprint 17\n")
        self.assertEqual(result.returncode, 0)
        self.assertIn(b"unknown_cli_command", result.stdout)
        self.assertTrue(result.stdout.endswith(b"17\n"))
        self.assertEqual(result.stderr, b"")

    @unittest.skipUnless(Path("/dev/full").exists(), "requires the Linux full-device output sink")
    def test_output_failure_is_not_reported_as_success(self):
        with open("/dev/full", "wb") as sink:
            result = subprocess.run(
                [str(BINARY), "--eval", "print 17"], input=b"", cwd=self.cwd,
                stdout=sink, stderr=subprocess.PIPE, timeout=10, check=False,
            )
        self.assertEqual(result.returncode, 1)
        self.assertIn(b"output", result.stderr)


if __name__ == "__main__":
    if not BINARY.is_file() or not os.access(BINARY, os.X_OK):
        raise SystemExit(f"Build the host interpreter first: {BINARY}")
    unittest.main(verbosity=2)
