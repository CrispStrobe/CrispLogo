#!/usr/bin/env python3
"""Process-level qualification for the native C99 Logo compiler pilot."""

import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest
import zipfile


ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests/fixtures/compiler/semantics.lgo"


def execute(args, cwd, *, stdin=None, **kwargs):
    return subprocess.run(args, cwd=cwd, capture_output=True, input=stdin,
                          stdin=subprocess.DEVNULL if stdin is None else None,
                          check=False, timeout=10, **kwargs)


class CompilerTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory(prefix="logo compiler ")
        self.addCleanup(directory.cleanup)
        self.cwd = Path(directory.name)
        self.source = self.cwd / "example.lgo"
        self.generated = self.cwd / "example.c"
        self.moved = self.cwd / "relocated C99"
        self.moved.mkdir()

    def test_binary32_literal_spelling_is_independent_of_host_stdio(self):
        numbers = ["0", "-0", "1", "-13.25", "0.1", "1.00000011920928955078125",
                   "1.40129846e-45", "1.17549435e-38", "3.40282347e38"]
        self.source.write_bytes("".join(f"print {n}\n" for n in numbers).encode("ascii"))
        generated = self.generate().read_bytes()
        literals = re.findall(rb"LgValue value[0-9]+ = lg_num\(([^)]*)\)", generated)
        self.assertEqual(literals, [b"0x0p+0f", b"-0x0p+0f", b"0x1p+0f", b"-0x1.a8p+3f",
                                    b"0x1.99999ap-4f", b"0x1.000002p+0f", b"0x1p-149f",
                                    b"0x1p-126f", b"0x1.fffffep+127f"])

    def test_archived_migrate_pathcat(self):
        archive = ROOT / "docs/qualification/receipts/2026-12-04-mit-source/pico-logo-example-sources.zip"
        with zipfile.ZipFile(archive) as reviewed:
            original = reviewed.read("tools/migrate")
        self.assertEqual(original.decode("ascii"), (ROOT / "logo/tools/migrate").read_text(encoding="ascii"))
        helper, end, _ = original.partition(b"\nend\n")
        self.assertTrue(helper.startswith(b"to pathcat ") and end)
        self.differential(helper + end + b'print pathcat "/ "hello\nprint pathcat "/sd "hello\n',
                          b'/hello\n/sd/hello\n')

    def test_archived_pfs_trim(self):
        archive = ROOT / "docs/qualification/receipts/2026-12-04-mit-source/pico-logo-example-sources.zip"
        with zipfile.ZipFile(archive) as reviewed:
            original = reviewed.read("pfs")
        self.assertEqual(original, (ROOT / "logo/pfs").read_bytes())
        start = original.index(b"to pfs.trim ")
        helper, end, _ = original[start:].partition(b"\nend\n")
        self.assertTrue(end)
        self.differential(helper + end +
                          b'print pfs.trim "/\nprint pfs.trim "/sd/\nprint pfs.trim "/sd\n'
                          b'print pfs.trim "\nprint pfs.trim "x\nprint pfs.trim "//\n'
                          b'print pfs.trim "/sd//\n', b'/\n/sd\n/sd\n/\nx\n/\n/sd/\n')

    def test_archived_pfs_parent(self):
        archive = ROOT / "docs/qualification/receipts/2026-12-04-mit-source/pico-logo-example-sources.zip"
        with zipfile.ZipFile(archive) as reviewed:
            original = reviewed.read("pfs")
        self.assertEqual(original, (ROOT / "logo/pfs").read_bytes())
        fixture = FIXTURE.parent / "pfs-parent.lgo"
        source = fixture.read_bytes()
        for name in (b"pfs.trim", b"pfs.parent"):
            start = original.index(b"to " + name + b" ")
            helper, end, _ = original[start:].partition(b"\nend\n")
            self.assertTrue(end)
            self.assertIn(helper + end, source)
        self.differential(source, fixture.with_suffix(".stdout").read_bytes())

    def test_archived_pfs_ext(self):
        archive = ROOT / "docs/qualification/receipts/2026-12-04-mit-source/pico-logo-example-sources.zip"
        with zipfile.ZipFile(archive) as reviewed:
            original = reviewed.read("pfs")
        self.assertEqual(original, (ROOT / "logo/pfs").read_bytes())
        start = original.index(b"to pfs.ext ")
        helper, end, _ = original[start:].partition(b"\nend\n")
        self.assertTrue(end)
        fixture = FIXTURE.parent / "pfs-ext.lgo"
        for name in ("pfs-ext", "pfs-ext-depth", "pfs-ext-cancel"):
            self.assertIn(helper + end, (FIXTURE.parent / (name + ".lgo")).read_bytes())
        self.differential(fixture.read_bytes(), fixture.with_suffix(".stdout").read_bytes())

    def test_archived_pfs_mime(self):
        archive = ROOT / "docs/qualification/receipts/2026-12-04-mit-source/pico-logo-example-sources.zip"
        with zipfile.ZipFile(archive) as reviewed:
            original = reviewed.read("pfs")
        self.assertEqual(original, (ROOT / "logo/pfs").read_bytes())
        fixture = FIXTURE.parent / "pfs-mime.lgo"
        source = fixture.read_bytes()
        for name in (b"pfs.ext", b"pfs.mime"):
            start = original.index(b"to " + name + b" ")
            helper, end, _ = original[start:].partition(b"\nend\n")
            self.assertTrue(end)
            self.assertIn(helper + end, source)
        self.differential(source, fixture.with_suffix(".stdout").read_bytes())

    def test_archived_pfs_first_page_expression(self):
        archive = ROOT / "docs/qualification/receipts/2026-12-04-mit-source/pico-logo-example-sources.zip"
        with zipfile.ZipFile(archive) as reviewed:
            original = reviewed.read("pfs")
        self.assertEqual(original, (ROOT / "logo/pfs").read_bytes())
        start = original.index(b"to pfs.head\n")
        first_expression = b"".join(original[start:].splitlines(keepends=True)[:2])
        fixture = FIXTURE.parent / "pfs-page.lgo"
        self.assertIn(first_expression, fixture.read_bytes())
        self.differential(fixture.read_bytes(), fixture.with_suffix(".stdout").read_bytes(),
                          flags=("-DLOGO_LIST_HEAP_BYTES=4096",))

    def test_archived_pfs_complete_head_pieces(self):
        archive = ROOT / "docs/qualification/receipts/2026-12-04-mit-source/pico-logo-example-sources.zip"
        with zipfile.ZipFile(archive) as reviewed:
            original = reviewed.read("pfs")
        self.assertEqual(original, (ROOT / "logo/pfs").read_bytes())
        start = original.index(b"to pfs.head\n")
        helper, end, _ = original[start:].partition(b"\nend\n")
        self.assertTrue(end)
        fixture = FIXTURE.parent / "pfs-head.lgo"
        self.assertIn(helper + end, fixture.read_bytes())
        # The checked-in transcript independently specifies each of the ten
        # pieces, in order, followed by retention checks after heap collection.
        expected = fixture.with_suffix(".stdout").read_bytes()
        self.assertEqual(len(expected.splitlines()), 13)
        self.assertEqual(expected.splitlines()[0], b"10")
        self.differential(fixture.read_bytes(), expected,
                          flags=("-DLOGO_LIST_HEAP_BYTES=4096",))

    def test_archived_pfs_complete_script_pieces(self):
        archive = ROOT / "docs/qualification/receipts/2026-12-04-mit-source/pico-logo-example-sources.zip"
        with zipfile.ZipFile(archive) as reviewed:
            original = reviewed.read("pfs")
        self.assertEqual(original, (ROOT / "logo/pfs").read_bytes())
        start = original.index(b"to pfs.script\n")
        helper, end, _ = original[start:].partition(b"\nend\n")
        self.assertTrue(end)
        fixture = FIXTURE.parent / "pfs-script.lgo"
        self.assertIn(helper + end, fixture.read_bytes())
        # This fixed transcript preserves all seven raw script pieces, including
        # the three UTF-8 ellipses, followed by retention checks after collection.
        expected = fixture.with_suffix(".stdout").read_bytes()
        self.assertEqual(len(expected.splitlines()), 10)
        self.assertEqual(expected.splitlines()[0], b"7")
        self.differential(fixture.read_bytes(), expected,
                          flags=("-DLOGO_LIST_HEAP_BYTES=4096",))

    def test_archived_pfs_parentlink_owns_the_unchanged_navigation_list(self):
        archive = ROOT / "docs/qualification/receipts/2026-12-04-mit-source/pico-logo-example-sources.zip"
        with zipfile.ZipFile(archive) as reviewed:
            original = reviewed.read("pfs")
        self.assertEqual(original, (ROOT / "logo/pfs").read_bytes())
        fixture = FIXTURE.parent / "pfs-parentlink.lgo"
        for name in (b"pfs.trim", b"pfs.parent", b"pfs.parentlink"):
            start = original.index(b"to " + name + b" ")
            helper, end, _ = original[start:].partition(b"\nend\n")
            self.assertTrue(end)
            self.assertIn(helper + end, fixture.read_bytes())
        self.differential(fixture.read_bytes(), fixture.with_suffix(".stdout").read_bytes(),
                          flags=("-DLOGO_LIST_HEAP_BYTES=4096",))

    def test_http_element_formats_raw_markup_and_preserves_owned_values(self):
        fixture = FIXTURE.parent / "http-element.lgo"
        expected = fixture.with_suffix(".stdout").read_bytes()
        self.differential(fixture.read_bytes(), expected, flags=("-DLOGO_LIST_HEAP_BYTES=4096",))
        self.differential(fixture.read_bytes().replace(b"\n", b"\r\n").rstrip(b"\r\n"), expected)

    def test_http_element_boundary_fixture_and_same_run_restart(self):
        fixture = FIXTURE.parent / "http-element-boundary.lgo"
        self.differential(fixture.read_bytes(), fixture.with_suffix(".stdout").read_bytes(),
                          flags=("-DLOGO_LIST_HEAP_BYTES=4096",))
        source = (FIXTURE.parent / "http-element-cancel.lgo").read_bytes()
        self.differential(source, 'start\ndone\n', flags=("-DLOGO_LIST_HEAP_BYTES=4096",))
        self.source.write_bytes(source)
        self.generate()
        adapter = self.moved / "restart.c"
        adapter.write_bytes((FIXTURE.parent / "crispllvm-cancel-host.c").read_bytes())
        app = self.moved / "restart"
        self.build(adapter, app, "-DLOGO_LIST_HEAP_BYTES=4096")
        result = execute([app], self.moved)
        self.assertEqual((result.returncode, result.stdout, result.stderr),
                         (0, b'cancelled\nrestarted\n', b''))

    def test_http_element_default_host_word_boundary_and_runtime_bytes(self):
        # The default host has no auxiliary word storage: although the
        # interpreter builds up to 1024 bytes, mem_word retains only 255.
        # A one-byte overflow is an error, never a successful truncated word.
        cases = (
            ('Http.Element "p readword', b'<p>', b'</p>', 248),
            ('(Http.Element "p [] "x readword)', b'<p x=', b'></p>', 245),
            ('Http.Element "p (list readword (list "x))', b'<p>', b' [x]</p>', 244),
        )
        for expression, prefix, suffix, length in cases:
            with self.subTest(expression=expression):
                word = b'\x81\t' + b'x' * (length - 3) + b'\xff'
                expected = prefix + word + suffix
                self.assertEqual(len(expected), 255)
                source = f'  print {expression}\n'
                self.differential(source, expected + b'\n', stdin=word + b'\r\n')
                result, oracle = self.differential(source, '', status=1, stdin=word + b'x\n')
                cause = b'File Http.Element is too big\n'
                self.assertEqual(oracle.stderr, f'{self.source}:1: '.encode() + cause)
                column = source.index('Http.Element') + 1
                self.assertEqual(result.stderr, f'{self.source}:1:{column}: '.encode() + cause)
        # A tag is copied twice; exactly 125 bytes and empty content fit.
        tag = 'x' * 125
        source = 'print Http.Element readword "\n'
        self.differential(source, f'<{tag}></{tag}>\n', stdin=tag.encode() + b'\n')
        self.differential('print Http.Element readword "x\n', '', status=1,
                          stdin=tag.encode() + b'\n')
        self.differential('print Http.Element "p readword\nprint Http.Element "p readword\n',
                          '<p></p>\n<p></p>\n', stdin=b'\n')
        result, oracle = self.differential('print (Http.Element "p readword "x 7)\n', '',
                                           status=1, stdin=b'x' * 255 + b'\n')
        cause = b"Http.Element doesn't like 7 as input\n"
        self.assertTrue(oracle.stderr.endswith(cause), oracle.stderr)
        self.assertTrue(result.stderr.endswith(cause), result.stderr)

    def test_pfs_parentlink_word_limit_is_separate_from_element_limit(self):
        source = (FIXTURE.parent / "pfs-parentlink.lgo").read_bytes().split(b'\nprint count', 1)[0] + b'\n'
        # Navigation is 54 + P bytes for the parent-path length P. In each
        # case HTTP.ELEMENT fits; the enclosing WORD reaches its own bound.
        for length in (200, 201, 202):
            with self.subTest(length=length):
                parent = b'/' + b'a' * (length - 1)
                expected = b'<nav class=toolbar><a href=' + parent + b'>Parent directory</a></nav>'
                self.assertEqual(len(expected), 54 + length)
                if length <= 201:
                    self.differential(source + b'print pfs.parentlink readword\n', expected + b'\n',
                                      stdin=parent + b'/child\n', flags=("-DLOGO_LIST_HEAP_BYTES=4096",))
                else:
                    result, oracle = self.differential(source + b'print pfs.parentlink readword\n', '',
                                                       status=1, stdin=parent + b'/child\n')
                    cause = b'Out of space in pfs.parentlink\n'
                    self.assertTrue(oracle.stderr.endswith(cause), oracle.stderr)
                    self.assertEqual(result.stderr, f'{self.source}:16:13: '.encode() + cause)
                    # The exact same path remains a valid direct element.
                    self.differential('print (http.element "a [Parent directory] "href readword)\n',
                                      b'<a href=' + parent + b'>Parent directory</a>\n',
                                      stdin=parent + b'\n')

    def test_http_element_validates_types_and_arity_in_interpreter_order(self):
        cases = (
            ('(HtTp.ElEmEnT)', 'Not enough inputs to HtTp.ElEmEnT'),
            ('(HtTp.ElEmEnT "a)', 'Not enough inputs to HtTp.ElEmEnT'),
            ('HtTp.ElEmEnT 7 "x', "HtTp.ElEmEnT doesn't like 7 as input"),
            ('HtTp.ElEmEnT [a] "x', "HtTp.ElEmEnT doesn't like [a] as input"),
            ('HtTp.ElEmEnT "p 7', "HtTp.ElEmEnT doesn't like 7 as input"),
            ('(HtTp.ElEmEnT "a "x "href)', 'Not enough inputs to HtTp.ElEmEnT'),
            ('(HtTp.ElEmEnT "a "x [] "v)', "HtTp.ElEmEnT doesn't like [] as input"),
            ('(HtTp.ElEmEnT "a "x "href 9)', "HtTp.ElEmEnT doesn't like 9 as input"),
            ('(HtTp.ElEmEnT [] 9 "bad)', "HtTp.ElEmEnT doesn't like [] as input"),
            ('(HtTp.ElEmEnT "a [] 9)', 'Not enough inputs to HtTp.ElEmEnT'),
            ('(HtTp.ElEmEnT "a 9 "bad)', "HtTp.ElEmEnT doesn't like 9 as input"),
            ('HtTp.ElEmEnT :unset "x', "HtTp.ElEmEnT doesn't like  as input"),
            ('HtTp.ElEmEnT "p :unset', "HtTp.ElEmEnT doesn't like  as input"),
            ('(HtTp.ElEmEnT "a "x "href :unset)', "HtTp.ElEmEnT doesn't like  as input"),
        )
        for expression, message in cases:
            with self.subTest(expression=expression):
                source = f'to probe\nlocal "unset\n  print {expression}\nend\nprobe\n'
                result, oracle = self.differential(source, '', status=1)
                cause = (message + ' in probe\n').encode()
                self.assertEqual(oracle.stderr, f'{self.source}:5: '.encode() + cause)
                column = source.splitlines()[2].index('HtTp.ElEmEnT') + 1
                self.assertEqual(result.stderr, f'{self.source}:3:{column}: '.encode() + cause)

    def test_http_element_evaluates_all_inputs_once_before_validation(self):
        definitions = 'to seen :tag :value\n  print :tag\n  output :value\nend\n'
        for args, output, message in (
            ('(seen "A 7) (seen "B "x) (seen "C "href) (seen "D "url)',
             'A\nB\nC\nD\n', "HtTp.ElEmEnT doesn't like 7 as input"),
            ('(seen "A "p) (seen "B "x) (seen "C "href)',
             'A\nB\nC\n', 'Not enough inputs to HtTp.ElEmEnT'),
        ):
            source = definitions + f'  print (HtTp.ElEmEnT {args})\n'
            result, oracle = self.differential(source, output, status=1)
            cause = (message + '\n').encode()
            self.assertEqual(oracle.stderr, f'{self.source}:5: '.encode() + cause)
            self.assertEqual(result.stderr, f'{self.source}:5:10: '.encode() + cause)
        source = definitions + 'print (HtTp.ElEmEnT (word [] "x) (seen "later "x))\n'
        result, oracle = self.differential(source, '', status=1)
        cause = b"word doesn't like [] as input\n"
        self.assertEqual(oracle.stderr, f'{self.source}:5: '.encode() + cause)
        self.assertEqual(result.stderr, f'{self.source}:5:22: '.encode() + cause)

    def test_http_element_uses_the_existing_shared_staging_budget(self):
        def nested(count, leaf='"x'):
            return '(HtTp.ElEmEnT "p ' * count + leaf + ')' * count

        self.differential('to probe\n  output ' + nested(8) + '\nend\nprint probe\n'
                          + 'print ' + nested(10) + '\n',
                          '<p>' * 8 + 'x' + '</p>' * 8 + '\n' + '<p>' * 10 + 'x' + '</p>' * 10 + '\n')
        source = 'to probe\n  output ' + nested(9) + '\nend\nprint probe\n'
        result, oracle = self.differential(source, '', status=1)
        cause = b'Too many nested operations in probe\n'
        self.assertTrue(oracle.stderr.endswith(cause), oracle.stderr)
        column = source.splitlines()[1].rfind('HtTp.ElEmEnT') + 1
        self.assertEqual(result.stderr, f'{self.source}:2:{column}: '.encode() + cause)
        source = ('to relay\n  output (http.element "p "x)\nend\n'
                  'to probe\n  output ' + nested(8, 'relay') + '\nend\nprint probe\n')
        result, oracle = self.differential(source, '', status=1)
        cause = b'Too many nested operations in relay\n'
        self.assertTrue(oracle.stderr.endswith(cause), oracle.stderr)
        self.assertEqual(result.stderr, f'{self.source}:2:11: '.encode() + cause)

    def test_http_element_refuses_other_profiles_without_replacing_output(self):
        for target, reason in (
            ('js', 'HtTp.ElEmEnT is outside the JavaScript profile'),
            ('c89', 'HtTp.ElEmEnT is outside the compact C89 profile'),
            ('mcs51', 'MCS-51 expects an integer expression in this position'),
        ):
            source = 'to unused\n  localmake "value (HtTp.ElEmEnT "p "x)\nend\n'
            self.source.write_text(source, encoding='ascii')
            expected = f'{self.source}:2:21: {reason}\n'.encode()
            for previous in (b'previous successful output\x00\xff\n', None):
                with self.subTest(target=target, previous=previous):
                    if previous is None:
                        self.generated.unlink()
                    else:
                        self.generated.write_bytes(previous)
                    result = execute([COMPILER, '--target', target, self.source,
                                      '-o', self.generated], self.cwd)
                    self.assertEqual(result.returncode, 1, result.stdout)
                    self.assertEqual(result.stderr, expected)
                    if previous is None:
                        self.assertFalse(self.generated.exists())
                    else:
                        self.assertEqual(self.generated.read_bytes(), previous)
                    self.assertFalse(list(self.cwd.glob('example.c.tmp*')))
        source = 'print (Http.Element "x "y "a "0 "b "1 "c "2 "d "3 "e "4 "f "5 "g "6 "extra)\n'
        self.refusal(source, 1, source.index('"extra') + 1)
        self.assertIn(b'too many inputs to HTTP.ELEMENT', self.compile_logo().stderr)

    def test_page_literal_boundaries_preserve_exact_words_and_lifetime(self):
        fixture = FIXTURE.parent / "page-literal-boundary.lgo"
        expected = fixture.with_suffix(".stdout").read_bytes()
        self.differential(fixture.read_bytes(), expected, flags=("-DLOGO_LIST_HEAP_BYTES=4096",))
        self.differential(fixture.read_bytes().replace(b"\n", b"\r\n").rstrip(b"\r\n"), expected)

    def test_quoted_bar_words_preserve_spelling_and_token_boundaries(self):
        fixture = FIXTURE.parent / "bar-word.lgo"
        expected = fixture.with_suffix(".stdout").read_bytes()
        self.differential(fixture.read_bytes(), expected)
        # CRLF and a missing final newline must not change token positions or
        # the data protected by a complete pair of bars.
        self.differential(fixture.read_bytes().replace(b"\n", b"\r\n").rstrip(b"\r\n"), expected)

    def test_quoted_bar_words_survive_ordered_calls_and_collection(self):
        self.differential(
            'to seen :value\nprint :value\noutput :value\nend\n'
            'to churn :value\nrepeat 100 [make "trash word "unused repcount]\n'
            'output :value\nend\n'
            'print word seen "|left [word]| seen "| right;word|\n'
            'make "saved list "|a b| list "|007| "|c[d]|\n'
            'print churn reverse :saved\nprint :saved\n',
            'left [word]\n right;word\nleft [word] right;word\n'
            '[007 c[d]] a b\na b [007 c[d]]\n', flags=("-DLOGO_LIST_HEAP_BYTES=4096",))

    def test_utf8_quoted_bar_words_preserve_bytes_and_owned_results(self):
        fixture = FIXTURE.parent / "utf8-word.lgo"
        expected = fixture.with_suffix(".stdout").read_bytes()
        self.differential(fixture.read_bytes(), expected,
                          flags=("-DLOGO_LIST_HEAP_BYTES=4096",))
        self.differential(fixture.read_bytes().replace(b"\n", b"\r\n").rstrip(b"\r\n"), expected)
        self.source.write_bytes(fixture.read_bytes())
        emitted = self.generate().read_bytes()
        self.assertNotIn('ä中🙂7'.encode(), emitted)
        # Three-digit octal escapes preserve the bytes independently of the
        # downstream compiler's character set, even before an ASCII digit.
        self.assertIn(b'\\303\\244\\344\\270\\255\\360\\237\\231\\2027', emitted)

    def test_utf8_quoted_bar_words_cover_scalar_encoding_boundaries(self):
        values = [b'\xc2\x80', b'\xdf\xbf', b'\xe0\xa0\x80', b'\xed\x9f\xbf',
                  b'\xee\x80\x80', b'\xef\xbf\xbf', b'\xf0\x90\x80\x80', b'\xf4\x8f\xbf\xbf']
        self.differential(b''.join(b'print "|' + value + b'|\n' for value in values),
                          b''.join(value + b'\n' for value in values))

    def test_utf8_quoted_bar_words_keep_byte_indexing_and_reversal(self):
        value = b'\xc3\xa4\xe4\xb8\xad\xf0\x9f\x99\x82'
        source = (b'make "s "|' + value + b'|\n'
                  b'print first :s\nprint butfirst :s\nprint last :s\n'
                  b'print butlast :s\nprint item 2 :s\nprint reverse :s\n')
        # Byte-oriented reporters can intentionally return partial UTF-8. Only
        # source-literal admission requires a well-formed encoding.
        results = [value[:1], value[1:], value[-1:], value[:-1], value[1:2], value[::-1]]
        self.differential(source, b''.join(result + b'\n' for result in results))

    def test_utf8_first_and_item_own_selected_bytes_without_readword(self):
        for expression in ('first', 'item 1'):
            with self.subTest(expression=expression):
                self.differential(f'print {expression} "|ä|\n', b'\xc3\n')
                self.differential(
                    f'make "saved {expression} "|ä|\n'
                    f'repeat 100 [make "trash {expression} "|中|]\nprint :saved\n',
                    b'\xc3\n', flags=("-DLOGO_LIST_HEAP_BYTES=4096",))

    def test_utf8_quoted_bar_word_capacity_counts_bytes(self):
        values = [b'\xc3\xa9' * 63 + b'x', b'\xc3\xa9' * 64,
                  b'\xc3\xa9' * 119 + b'x', b'\xc3\xa9' * 120]
        self.assertEqual([len(value) for value in values], [127, 128, 239, 240])
        self.differential(b''.join(b'print "|' + value + b'|\n' for value in values),
                          b''.join(value + b'\n' for value in values))
        self.refusal(b'print "before\n  print "|' + values[-1] + b'x|\n', 2, 9)
        self.assertIn(b'quoted bar word exceeds compiler literal capacity', self.compile_logo().stderr)

    def test_utf8_long_literal_arena_accepts_4096_bytes_and_refuses_4097(self):
        full = b'\xc3\xa9' * 120
        values = [full] * 16 + [b'\xc3\xa9' * 119 + b'x']
        self.assertEqual(sum(len(value) + 1 for value in values), 4096)
        # The 127-byte final word still stays inline when the arena is full.
        source = b''.join(b'print "|' + value + b'|\n' for value in values)
        short = b'\xc3\xa9' * 63 + b'x'
        self.differential(source + b'print "|' + short + b'|\n',
                          b''.join(value + b'\n' for value in values + [short]))
        overflow = b''.join(b'print "|' + value + b'|\n' for value in [full] * 17)
        self.refusal(overflow, 17, 7)
        self.assertIn(b'compiler quoted bar word storage exhausted', self.compile_logo().stderr)
        self.differential(b'print "|' + full + b'|\n', full + b'\n')

    def test_utf8_literals_keep_physical_line_and_authored_byte_positions(self):
        value = b'\xc3\xa9' * 120
        line = b'      print "|' + value + b'|'
        self.assertEqual(len(line), 255)
        self.differential(line + b'\r\n', value + b'\n')
        self.refusal(b'print "before\n ' + line + b'\n', 2, 256)
        self.assertIn(b'source line exceeds native file limit', self.compile_logo().stderr)
        source = ('to probe\n  print "|ä| print ReMaInDeR "|not…numeric| 1\nend\nprobe\n').encode()
        result, oracle = self.differential(source, 'ä\n', status=1)
        cause = "ReMaInDeR doesn't like not…numeric as input in probe\n".encode()
        column = source.splitlines()[1].index(b'ReMaInDeR') + 1
        self.assertEqual(oracle.stderr, f'{self.source}:4: '.encode() + cause)
        self.assertEqual(result.stderr, f'{self.source}:2:{column}: '.encode() + cause)

    def test_utf8_quoted_bar_words_refuse_malformed_sequences_atomically(self):
        invalid = [b'\x80', b'\xbf', b'\xc0\x80', b'\xc1\xbf', b'\xc2', b'\xc2A',
                   b'\xe0\x9f\xbf', b'\xe1\x80', b'\xe1\x80A', b'\xed\xa0\x80', b'\xed\xbf\xbf',
                   b'\xf0\x8f\xbf\xbf', b'\xf1\x80\x80', b'\xf1\x80A\x80',
                   b'\xf4\x90\x80\x80', b'\xf5\x80\x80\x80', b'\xf8\x88\x80\x80\x80', b'\xff']
        for value in invalid:
            with self.subTest(value=value):
                # The invalid sequence follows a valid multibyte word and is
                # inside a continued instruction list in a stored procedure.
                source = (b'to unused\n  repeat 1 [\n  print "|\xc3\xa9' + value +
                          b'|\n  ]\nend\nprint "previous\n')
                self.refusal(source, 3, 9)
                self.assertIn(b'quoted bar word requires valid UTF-8', self.compile_logo().stderr)
                self.assertFalse(list(self.cwd.glob('example.c.tmp*')))
        # The interpreter accepts arbitrary non-NUL word bytes. This compiler
        # profile deliberately restricts source literals to valid UTF-8.
        self.source.write_bytes(b'print "|a\xffb|\n')
        oracle = execute([ORACLE, self.source], self.cwd)
        self.assertEqual((oracle.returncode, oracle.stdout, oracle.stderr), (0, b'a\xffb\n', b''))

    def test_utf8_literals_do_not_admit_unicode_names_or_ordinary_words(self):
        for source, column in (
            ('make "ä 1\n', 6), ('print :ä\n', 7), ('to ä\nend\n', 4),
            ('print "ä\n', 7), ('print [ä]\n', 8), ('print ["|ä|]\n', 8),
        ):
            with self.subTest(source=source):
                self.refusal(source, 1, column)

    def test_quoted_bar_word_capacity_counts_decoded_bytes(self):
        values = [b"", b"a", b"x" * 125, b"y" * 126, b"z" * 127,
                  b"A" * 128, b"B" * 239, b"C" * 240]
        source = b"".join(b'print "|' + value + b'|\n' for value in values)
        self.differential(source, b"".join(value + b"\n" for value in values))
        self.refusal(b'print "before\n  print "|' + b"x" * 241 + b'|\n', 2, 9)
        result = self.compile_logo()
        self.assertIn(b"quoted bar word exceeds compiler literal capacity", result.stderr)

    def test_long_literal_arena_fills_exactly_and_keeps_short_words_inline(self):
        values = [bytes([ord('A') + index]) * 240 for index in range(16)] + [b"z" * 239]
        self.assertEqual(sum(len(value) + 1 for value in values), 4096)
        # An already full arena must not reduce the admission budget of old
        # short bar words. Every long occurrence, including repeats, owns space.
        values += [b"short", b"y" * 127]
        source = b"".join(b'print "|' + value + b'|\n' for value in values)
        self.differential(source, b"".join(value + b"\n" for value in values))
        self.refusal(source + b'  print "|' + b"x" * 128 + b'|\n', 20, 9)
        self.assertIn(b"compiler quoted bar word storage exhausted", self.compile_logo().stderr)
        self.differential(b'print "|' + b"x" * 240 + b'|\n', b"x" * 240 + b"\n")

    def test_page_literals_do_not_enlarge_names_ordinary_words_or_list_atoms(self):
        name = b"a" * 127
        self.differential(b'make "' + name + b' 42\nprint :' + name + b'\n', b"42\n")
        for source, column in (
            (b'make "' + name + b'a 42\n', 6),
            (b'print :' + name + b'a\n', 7),
            (b'to ' + name + b'a\nend\n', 4),
            (b'to p :' + name + b'a\nend\n', 6),
            (b'print "' + b"x" * 128 + b'\n', 7),
            (b'print [' + b"x" * 128 + b']\n', 8),
        ):
            with self.subTest(source=source):
                self.refusal(source, 1, column)
                self.assertIn(b"word exceeds compiler capacity", self.compile_logo().stderr)

    def test_long_literals_keep_physical_line_limits_and_multiline_positions(self):
        line = b'      print "|' + b"x" * 240 + b'|'
        self.assertEqual(len(line), 255)
        self.differential(line + b'\r\n', b"x" * 240 + b"\n")
        self.refusal(b'print "before\n ' + line + b'\n', 2, 256)
        self.assertIn(b"source line exceeds native file limit", self.compile_logo().stderr)
        source = (b'to probe\n  repeat 1 [\n  print "|' + b"x" * 241 +
                  b'|\n  ]\nend\nprobe\n')
        self.refusal(source, 3, 9)
        self.assertIn(b"quoted bar word exceeds compiler literal capacity", self.compile_logo().stderr)

    def test_long_literal_runtime_diagnostic_keeps_spelling_and_authored_position(self):
        value = 'not numeric ' * 12
        result, oracle = self.differential(
            'to probe\n  print ReMaInDeR "|' + value + '| 1\nend\nprobe\n', '', status=1)
        cause = f"ReMaInDeR doesn't like {value} as input in probe\n"
        self.assertEqual(oracle.stderr, f'{self.source}:4: {cause}'.encode())
        self.assertEqual(result.stderr, f'{self.source}:2:9: {cause}'.encode())

    def test_quoted_bar_words_refuse_other_escape_forms_atomically(self):
        for spelling, reason in (
            (b'"|', b"one complete"),
            (b'"|unclosed', b"one complete"),
            (b'"|x|tail', b"one complete"),
            (b'"|x||y|', b"one complete"),
            (b'"pre|x|', b"escaped or non-ASCII"),
            (b'"|a\\b|', b"escaped or control bytes"),
            (b'"|a\\|b|', b"escaped or control bytes"),
            (b'"a\\ b', b"escaped or non-ASCII"),
            (b'"|a\tb|', b"escaped or control bytes"),
            (b'"|a\x7fb|', b"escaped or control bytes"),
            (b'"|\xc3\xa4\\b|', b"escaped or control bytes"),
            (b'"|\xc3\xa4|tail', b"one complete"),
            (b'"|\xc3\xa4||x|', b"one complete"),
        ):
            with self.subTest(spelling=spelling):
                self.refusal(b'print "before\n  print ' + spelling + b'\n', 2, 9)
                self.assertIn(reason, self.compile_logo().stderr)
        # A physical line cannot extend a bar literal into the next record.
        self.refusal('print "before\n  print "|first\nsecond|\n', 2, 9)
        # The interpreter accepts unmatched bars. The compiler deliberately
        # refuses that broader syntax; this is a profile boundary, not a
        # claim that the interpreter reports a syntax error.
        self.source.write_text('print "|unclosed\n')
        interpreted = execute([ORACLE, self.source], self.cwd)
        # The file interpreter also retains the physical newline in that word.
        self.assertEqual((interpreted.returncode, interpreted.stdout, interpreted.stderr),
                         (0, b'unclosed\n\n', b''))

    def test_quoted_bar_words_do_not_admit_escaped_bindings_or_data_list_atoms(self):
        for source, line, column in (
            ('make "|name| 1\n', 1, 6),
            ('print :|name|\n', 1, 7),
            ('to |name|\nend\n', 1, 4),
            ('print ["|a b|]\n', 1, 8),
            ('print [|a b|]\n', 1, 8),
            ('to unused\nprint ["|a b|]\nend\n', 2, 8),
        ):
            with self.subTest(source=source):
                self.refusal(source, line, column)

    def test_quoted_bar_word_runtime_error_preserves_authored_location(self):
        result, oracle = self.differential(
            'to probe\n  print ReMaInDeR "|not a number| 1\nend\nprobe\n', '', status=1)
        cause = "ReMaInDeR doesn't like not a number as input in probe\n"
        self.assertEqual(oracle.stderr, f'{self.source}:4: {cause}'.encode())
        self.assertEqual(result.stderr, f'{self.source}:2:9: {cause}'.encode())

    def test_quoted_bar_words_are_explicitly_refused_by_other_profiles(self):
        for target, profile in (("c89", "compact C89"), ("mcs51", "MCS-51"), ("js", "JavaScript")):
            for source, line, column in (
                ('print "before\n  print "|007|\n', 2, 9),
                ('to unused\n  print "|a b|\nend\nprint "previous\n', 2, 9),
                ('print "before\n  print "|' + 'x' * 240 + '|\n', 2, 9),
                ('to unused\n  print "|' + 'x' * 240 + '|\nend\nprint "previous\n', 2, 9),
                ('print "before\n  print "|ä中🙂|\n', 2, 9),
                ('to unused\n  print "|' + 'é' * 120 + '|\nend\nprint "previous\n', 2, 9),
            ):
                with self.subTest(target=target, source=source):
                    self.source.write_text(source, encoding="utf-8")
                    sentinel = b"previous successful build\n"
                    self.generated.write_bytes(sentinel)
                    result = execute([COMPILER, "--target", target, self.source,
                                      "-o", self.generated], self.cwd)
                    self.assertEqual(result.returncode, 1)
                    self.assertEqual(result.stderr,
                        f"{self.source}:{line}:{column}: quoted bar word is outside the {profile} profile\n".encode())
                    self.assertEqual(self.generated.read_bytes(), sentinel)
                    self.generated.unlink()
                    result = execute([COMPILER, "--target", target, self.source,
                                      "-o", self.generated], self.cwd)
                    self.assertEqual(result.returncode, 1)
                    self.assertFalse(self.generated.exists())

    def test_pfs_ext_results_own_bytes_across_calls_and_collection(self):
        helper = (FIXTURE.parent / "pfs-ext.lgo").read_text().split("\n\n", 1)[0] + "\n"
        filename = b"P" * 240 + b".Some.\x81LONGEXT\xff"
        self.assertEqual(len(filename), 255)
        self.differential(
            helper + 'to churn :value\nrepeat 100 [make "trash word "unused repcount]\n'
            'output :value\nend\n'
            'make "saved pfs.ext readword\n'
            'print word pfs.ext "A.B.Left churn pfs.ext "C.D.Right\n'
            'repeat 100 [make "trash word "unused repcount]\nprint :saved\n',
            b'leftright\n\x81longext\xff\n', stdin=filename + b'\r\n',
            flags=("-DLOGO_LIST_HEAP_BYTES=4096",))

    def test_pfs_ext_retains_the_existing_32_call_budget(self):
        helper = (FIXTURE.parent / "pfs-ext.lgo").read_text().split("\n\n", 1)[0] + "\n"
        self.differential(helper + 'print pfs.ext "' + '.' * 32 + 'TXT\n', 'txt\n')
        self.source.write_bytes((FIXTURE.parent / "pfs-ext-depth.lgo").read_bytes())
        oracle = execute([ORACLE, self.source], self.cwd)
        self.assertEqual((oracle.returncode, oracle.stdout, oracle.stderr),
                         (0, b"start\ntxt\nunreachable\n", b""))
        app = self.moved / "bounded"
        self.build(self.generate(), app)
        result = execute([app], self.moved)
        self.assertEqual((result.returncode, result.stdout), (1, b"start\n"))
        self.assertEqual(result.stderr,
                         f"{self.source}:6:6: Too many nested operations in pfs.ext\n".encode())

    def test_output_self_call_discards_locals_and_keeps_real_outer_bindings(self):
        helper = ('to inspect.p :n :saved\n'
                  'if :n < 1 [make "created :saved output :x]\n'
                  'localmake "x "inner\noutput inspect.p 0 :x\nend\n')
        program = ('make "x "outer\nprint inspect.p 1 "unused\n'
                   'print :created\nprint :x\n')
        self.differential(helper + program, 'outer\ninner\nouter\n')
        # A parenthesized call is ordinary recursion and retains its caller's
        # local x, so the two source forms must remain observably different.
        grouped = helper.replace('output inspect.p 0 :x', 'output (inspect.p 0 :x)')
        self.differential(grouped + program, 'inner\ninner\nouter\n')
        self.differential(
            helper + 'to enclosing\nlocalmake "x "enclosing\n'
            'output inspect.p 1 "unused\nend\n'
            'make "x "outer\nprint enclosing\nprint :created\nprint :x\n',
            'enclosing\ninner\nouter\n')

    def test_output_self_call_evaluates_inputs_once_in_order(self):
        self.differential(
            'to seen :value\nmake "calls :calls + 1\nprint :value\noutput :value\nend\n'
            'to swap.p :n :a :b\nif :n < 1 [output word :a :b]\n'
            'output swap.p (:n - 1) seen :b seen :a\nend\n'
            'to next.p :n :value\nif :n < 1 [output :value]\n'
            'output next.p (:n - 1) readword\nend\n'
            'make "calls 0\nprint swap.p 2 "left "right\nprint :calls\n'
            'print next.p 2 "start\nprint readword\n',
            'right\nleft\nleft\nright\nleftright\n4\nTwo\nunused\n',
            stdin=b'one\nTwo\nunused\n')

    def test_output_self_call_unwinds_loops_and_restores_entry_repcount(self):
        for body in ('repeat 2 [output loop.p 0 repcount]',
                     'forever [output loop.p 0 repcount]',
                     'repeat 2 [while [true] [output loop.p 0 repcount]]'):
            with self.subTest(body=body):
                self.differential(
                    'to loop.p :n :mark\nif :n < 1 [output list :mark repcount]\n'
                    + body + '\nend\nrepeat 3 [print loop.p 1 "unused]\n'
                    'print loop.p 1 "unused\n',
                    '1 1\n1 2\n1 3\n1 -1\n')

    def test_output_self_call_propagates_stop_and_missing_output_to_outer_call(self):
        for body in ('if :n < 1 [stop]\noutput quiet.p 0\n',
                     'if :n > 0 [output quiet.p 0]\n'):
            with self.subTest(body=body):
                helper = 'to quiet.p :n\n' + body + 'end\n'
                self.differential(helper + 'quiet.p 1\nprint "after\n', 'after\n')
                result, _ = self.differential(helper + 'print quiet.p 1\n', '', status=1)
                line = len(helper.splitlines()) + 1
                self.assertEqual(result.stderr,
                    f"{self.source}:{line}:7: quiet.p didn't output\n".encode())

    def test_output_self_call_preserves_authored_failure_location(self):
        source = ('to fail.p :n :value\n'
                  'if :n < 1 [output LaSt :value]\n'
                  'output fail.p 0 "\nend\nprint fail.p 1 "unused\n')
        result, oracle = self.differential(source, '', status=1)
        cause = 'Too few items in  in fail.p\n'
        self.assertEqual(oracle.stderr, f'{self.source}:5: {cause}'.encode())
        self.assertEqual(result.stderr, f'{self.source}:2:19: {cause}'.encode())

    def test_output_self_call_refuses_infix_suffix_and_other_profiles_atomically(self):
        helper = ('to count.p\nif :n = 0 [output 10]\nmake "n :n - 1\n'
                  'output count.p + 1\nend\n')
        main = 'make "n 2\nprint count.p\n'
        self.source.write_text(helper + main)
        oracle = execute([ORACLE, self.source], self.cwd)
        self.assertEqual((oracle.returncode, oracle.stdout, oracle.stderr), (0, b'10\n', b''))
        self.refusal(helper + main, 4, 8)
        self.differential(helper.replace('output count.p + 1', 'output (count.p) + 1') + main,
                          '12\n')
        for target in ('c89', 'mcs51', 'js'):
            with self.subTest(target=target):
                self.source.write_text('to quiet.p :n\nif :n < 1 [stop]\n'
                                       'output quiet.p (:n - 1)\nend\n')
                sentinel = b'previous successful build\n'
                self.generated.write_bytes(sentinel)
                result = execute([COMPILER, '--target', target, self.source,
                                  '-o', self.generated], self.cwd)
                self.assertEqual(result.returncode, 1)
                self.assertIn(b':3:1: direct OUTPUT self-call is outside the ', result.stderr)
                self.assertEqual(self.generated.read_bytes(), sentinel)

    def test_word_member_returns_first_matching_suffix_with_original_spelling(self):
        fixture = FIXTURE.parent / "word-member.lgo"
        self.differential(fixture.read_bytes(), fixture.with_suffix(".stdout").read_bytes())

    def test_word_member_preserves_input_order_and_nonword_needle_semantics(self):
        self.differential(
            'to seen :value\nprint :value\noutput :value\nend\n'
            'to probe\nlocal "unset\nprint member :unset "abc\nend\n'
            'print member seen "B seen "abC\n'
            'print (MeMbEr seen "b seen "ABc)\n'
            'print member seen [b] seen "abc\n'
            'print member [] "abc\nprint member list "a "b "abc\nprobe\n'
            'print word member "b readword member "d readword\nprint readword\n',
            'B\nabC\nbC\nb\nABc\nBc\nb\nabc\n\n\n\n\nbcddEf\nunused\n',
            stdin=b'abcd\nCdEf\nunused\n')

    def test_word_member_results_own_bytes_after_input_and_procedure_collection(self):
        word = b'\x81\t' + b'x' * 122 + b'Ab' + b'y' * 128 + b'\xff'
        self.assertEqual(len(word), 255)
        self.differential(
            'to churn :value\nrepeat 100 [make "trash word "unused repcount]\n'
            'output :value\nend\n'
            'make "word readword\nmake "left member "a :word\nmake "right member "B :word\n'
            'make "digits member 12 31234\n'
            'print :word\nmake "word "\n'
            'print word member "b "abc churn member "d "def\n'
            'print :left\nprint :right\nprint :digits\n',
            word + b'\nbcdef\n' + word[124:] + b'\n' + word[125:] + b'\n1234\n',
            stdin=word + b'\r\n', flags=("-DLOGO_LIST_HEAP_BYTES=2048",))

    def test_word_member_type_errors_preserve_effects_authored_spelling_and_location(self):
        for expression, output in (
            ('MeMbEr "a :unset', ''),
            ('MeMbEr :unset :unset', ''),
            ('MeMbEr seen "a seen :unset', 'a\n\n'),
            ('MeMbEr seen [a] seen :unset', 'a\n\n'),
        ):
            with self.subTest(expression=expression):
                source = ('to seen :value\nprint :value\noutput :value\nend\n'
                          f'to probe\nlocal "unset\n  print {expression}\nend\nprobe\n')
                result, oracle = self.differential(source, output, status=1)
                cause = "MeMbEr doesn't like  as input in probe\n"
                self.assertEqual(oracle.stderr, f"{self.source}:9: {cause}".encode())
                self.assertEqual(result.stderr, f"{self.source}:7:9: {cause}".encode())

    def test_word_member_refuses_list_containers_after_evaluating_both_inputs(self):
        for group in ("[]", "[a b]", "list 1 2"):
            with self.subTest(group=group):
                self.source.write_text('to seen :value\nprint "seen\noutput :value\nend\n'
                                       f'  print MeMbEr seen [a] seen {group}\n')
                exe = self.moved / "program"
                self.build(self.generate(), exe)
                result = execute([exe], self.moved)
                self.assertEqual((result.returncode, result.stdout), (1, b"seen\nseen\n"))
                self.assertEqual(result.stderr,
                    f"{self.source}:5:9: MeMbEr on lists is outside the compiled word profile\n".encode())

    def test_word_member_parenthesized_staging_and_other_profile_refusals(self):
        def nested(count):
            return '(member "a ' * count + '"abc' + ')' * count

        self.differential('to p\noutput ' + nested(8) + '\nend\nprint p\n'
                          + 'print ' + nested(10) + '\nprint p\n', 'abc\nabc\nabc\n')
        result, oracle = self.differential(
            'to p\noutput ' + nested(9) + '\nend\nprint p\n', '', status=1)
        self.assertIn(b"Too many nested operations in p", result.stderr)
        self.assertIn(b"Too many nested operations in p", oracle.stderr)
        for expression in ('(member)', '(member "a)', '(member "a "b "c)'):
            with self.subTest(expression=expression):
                self.refusal('print ' + expression + '\n', 1)
        for target in ("c89", "mcs51", "js"):
            with self.subTest(target=target):
                self.source.write_text('to probe :x\noutput MeMbEr "a :x\nend\n')
                sentinel = b"previous successful build\n"
                self.generated.write_bytes(sentinel)
                result = execute([COMPILER, "--target", target, self.source,
                                  "-o", self.generated], self.cwd)
                self.assertEqual(result.returncode, 1)
                self.assertIn(b":2:8:", result.stderr)
                self.assertEqual(self.generated.read_bytes(), sentinel)

    def test_word_end_reporters_preserve_spelling_and_input_effects(self):
        self.differential(
            'to seen :x\nprint :x\noutput :x\nend\n'
            'print last "abc\nprint butlast "abc\nprint (LaSt "/)\n'
            'print (BL "x)\nprint last 120\nprint butlast -123\n'
            'print last "003\nprint butlast "003\n'
            'print word last seen "left butlast seen "right\n'
            'print word butlast seen "left last seen "right\n'
            'print last butlast "xyz\nprint butlast last "xyz\n'
            'print butlast 1e10\nprint last 1e-10\n',
            'c\nab\n/\n\n0\n-12\n3\n00\nleft\nright\ntrigh\n'
            'left\nright\nleft\ny\n\n1e1\n0\n')

    def test_word_end_results_survive_collection_and_preserve_input_bytes(self):
        word = b'\x81\t' + b'x' * 252 + b'\xff'
        self.differential(
            'make "word readword\nmake "end last :word\nmake "prefix butlast :word\n'
            'print :word\nmake "word "\n'
            'repeat 100 [make "trash word "unused repcount]\n'
            'print :end\nprint :prefix\n',
            word + b'\n\xff\n' + word[:-1] + b'\n', stdin=word + b'\r\n',
            flags=("-DLOGO_LIST_HEAP_BYTES=2048",))

    def test_word_end_errors_keep_authored_spelling_location_and_input_effects(self):
        for expression, cause, output in (
            ('LaSt "', 'Too few items in ', ''),
            ('ButLast "', "ButLast doesn't like  as input", ''),
            ('BL "', "BL doesn't like  as input", ''),
            ('last :unset', "last doesn't like  as input", ''),
            ('butlast :unset', "butlast doesn't like  as input", ''),
            ('LaSt seen "', 'Too few items in ', '\n'),
            ('BL seen "', "BL doesn't like  as input", '\n'),
        ):
            with self.subTest(expression=expression):
                source = ('to seen :x\nprint :x\noutput :x\nend\n'
                          f'to probe\nlocal "unset\n  print {expression}\nend\nprobe\n')
                result, oracle = self.differential(source, output, status=1)
                self.assertEqual(oracle.stderr, f"{self.source}:9: {cause} in probe\n".encode())
                self.assertEqual(result.stderr, f"{self.source}:7:9: {cause} in probe\n".encode())

    def test_word_end_reporters_explicitly_refuse_lists(self):
        for reporter in ("LaSt", "BuTLaSt", "BL"):
            for value in ("[]", "[a b]", "list 1 2"):
                with self.subTest(reporter=reporter, value=value):
                    self.source.write_text(f'print 42\n  print {reporter} {value}\n')
                    moved_c = self.generate()
                    exe = self.moved / "program"
                    self.build(moved_c, exe)
                    result = execute([exe], self.moved)
                    self.assertEqual(result.returncode, 1)
                    self.assertEqual(result.stdout, b"42\n")
                    self.assertEqual(result.stderr,
                        f"{self.source}:2:9: {reporter} on lists is outside the compiled word profile\n".encode())

    def test_word_end_reporter_arities_and_other_profile_refusals(self):
        for expression in ('(last)', '(butlast)', '(bl)', '(last "a "b)', '(butlast "a "b)'):
            with self.subTest(expression=expression):
                self.refusal('print ' + expression + '\n', 1)
        for target in ("c89", "mcs51", "js"):
            for reporter in ("last", "butlast", "bl"):
                with self.subTest(target=target, reporter=reporter):
                    # MCS-51 PRINT itself only admits literal words. A reporter
                    # procedure reaches the unsupported operation on every profile.
                    self.source.write_text(f'to probe :x\noutput {reporter} :x\nend\n')
                    sentinel = b"previous successful build\n"
                    self.generated.write_bytes(sentinel)
                    result = execute([COMPILER, "--target", target, self.source,
                                      "-o", self.generated], self.cwd)
                    self.assertEqual(result.returncode, 1)
                    self.assertIn(b":2:8:", result.stderr)
                    self.assertEqual(self.generated.read_bytes(), sentinel)

    def test_word_arities_numeric_spelling_and_order(self):
        self.differential(
            'to seen :x\nprint :x\noutput :x\nend\n'
            'print (word)\nprint (word "003)\nprint word 1.25 -2\n'
            'print (word seen "a seen "b seen "c)\n'
            'print (word 0 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15)\n'
            'print (word 1e10 1e-10 "003 true)\n',
            '\n003\n1.25-2\na\nb\nc\nabc\n0123456789101112131415\n1e101n10003true\n')

    def test_word_result_size_and_type_errors(self):
        # The native host stores words up to the 255-byte atom limit.
        source = ('make "piece "' + 'x' * 51 + '\n'
                  'make "full (word :piece :piece :piece :piece :piece)\n'
                  'print count :full\n')
        for expression, message in (
            ('word :full "x', 'Out of space'),
            ('(WoRd :full "x [later])', "WoRd doesn't like [later] as input"),
        ):
            with self.subTest(expression=expression):
                result, oracle = self.differential(source + 'print ' + expression + '\n', '255\n', status=1)
                self.assertIn(message.encode(), oracle.stderr)
                self.assertIn(message.encode(), result.stderr)

    def test_startup_numeric_reporters(self):
        self.differential(
            'print int -3.75\nprint abs "-7.25\nprint sin 30\nprint (SiN -90)\n'
            'print (int (abs -4.875))\nprint remainder -17.9 -5.1\n'
            'print remainder 17.9 -5.1\nprint (remainder "-6 3)\n'
            'print remainder 2147483648 3\nprint remainder -2147483648 -1\n'
            'print remainder 9 4294967296\n',
            '-3\n7.25\n0.5\n-1\n4\n-2\n2\n0\n2\n0\n9\n')

    def test_startup_numeric_reporters_preserve_type_and_zero_errors(self):
        for expression, message in (
                ('InT "hello', "InT doesn't like hello as input"),
                ('AbS [a b]', "AbS doesn't like [a b] as input"),
                ('SiN "nan', "SiN doesn't like nan as input"),
                ('ReMaInDeR 3 "x', "ReMaInDeR doesn't like x as input"),
                ('ReMaInDeR "1e999 2', "ReMaInDeR doesn't like 1e999 as input"),
                ('ReMaInDeR 2 "1e999', "ReMaInDeR doesn't like 1e999 as input"),
                ('ReMaInDeR 3 -0.75', "Can't divide by zero")):
            with self.subTest(expression=expression):
                result, oracle = self.differential(f'print 42\n  print {expression}\n', '42\n', status=1)
                self.assertEqual(oracle.stderr, f"{self.source}:2: {message}\n".encode())
                self.assertEqual(result.stderr, f"{self.source}:2:9: {message}\n".encode())

    def test_unused_crisplib_does_not_add_sdk_headers(self):
        self.source.write_text('print 42\n')
        for target in ("c89", "c99"):
            with self.subTest(target=target):
                result = execute([COMPILER, "--target", target, self.source, "-o", self.generated], self.cwd)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertNotIn("bindings/logo/", self.generated.read_text())

    def test_search_reporters_follow_interpreter_configuration(self):
        self.source.write_text("print clsearchmid 0 7\nprint clsearchstep 0 7 -128 0 0 1\n")
        oracle = execute([ORACLE, self.source], self.cwd)
        if oracle.returncode == 0:
            self.assertEqual(oracle.stdout, b"3\n-4\n")
        else:
            self.assertIn(b"clsearchmid", oracle.stderr.lower())
        for target, header in (("c99", "rich"), ("c89", "compact")):
            result = execute([COMPILER, "--target", target, self.source, "-o", self.generated], self.cwd)
            with self.subTest(target=target):
                if oracle.returncode:
                    self.assertNotEqual(result.returncode, 0)
                else:
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertIn(f'bindings/logo/search-{header}.h', self.generated.read_text())

    def test_sort_reporters_follow_interpreter_configuration(self):
        self.source.write_text("print clsortindex 2\nprint clsortafter 127 255 -128 0\n")
        oracle = execute([ORACLE, self.source], self.cwd)
        if oracle.returncode == 0:
            self.assertEqual(oracle.stdout, b"2\n1\n")
        else:
            self.assertIn(b"clsortindex", oracle.stderr.lower())
        for target, header in (("c99", "rich"), ("c89", "compact")):
            result = execute([COMPILER, "--target", target, self.source, "-o", self.generated], self.cwd)
            with self.subTest(target=target):
                if oracle.returncode:
                    self.assertNotEqual(result.returncode, 0)
                else:
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertIn(f'bindings/logo/sort-{header}.h', self.generated.read_text())

    def test_crisplib_json_token_count(self):
        self.source.write_text("print cljsonput 0 91\nprint cljsonput 1 93\nprint cljsontokens 2 1\n")
        oracle = execute([ORACLE, self.source], self.cwd)
        if oracle.returncode == 0:
            self.assertEqual(oracle.stdout, b"0\n0\n1\n")
        for target in ("c99", "c89"):
            result = execute([COMPILER, "--target", target, self.source, "-o", self.generated], self.cwd)
            with self.subTest(target=target):
                if oracle.returncode:
                    self.assertNotEqual(result.returncode, 0)
                else:
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertIn("cl_front_json_tokens", self.generated.read_text())

    def test_hex_pair(self):
        self.source.write_text("print clhexpair 70 102\n")
        oracle = execute([ORACLE, self.source], self.cwd)
        if oracle.returncode == 0:
            self.assertEqual(oracle.stdout, b"255\n")
        else:
            self.assertIn(b"clhexpair", oracle.stderr.lower())
        for target, profile in (("c99", "number"), ("c89", "compact")):
            result = execute([COMPILER, "--target", target, self.source, "-o", self.generated], self.cwd)
            with self.subTest(target=target):
                if oracle.returncode:
                    self.assertNotEqual(result.returncode, 0)
                else:
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertIn(f"bindings/logo/hex-{profile}.h", self.generated.read_text())

    def test_explicit_prng_state(self):
        self.source.write_text("print clprngnext (clprngnext 1)\n")
        oracle = execute([ORACLE, self.source], self.cwd)
        if oracle.returncode == 0:
            self.assertEqual(oracle.stdout, b"29241\n")
        else:
            self.assertIn(b"clprngnext", oracle.stderr.lower())
        for target, header in (("c99", "bindings/logo/prng-number.h"), ("c89", "crisp/prng.h")):
            result = execute([COMPILER, "--target", target, self.source, "-o", self.generated], self.cwd)
            with self.subTest(target=target):
                if oracle.returncode:
                    self.assertNotEqual(result.returncode, 0)
                else:
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertIn(header, self.generated.read_text())

    def compile_logo(self):
        return execute([COMPILER, self.source, "-o", self.generated], self.cwd)

    def build(self, c_source, executable, *flags):
        result = execute([CC, "-std=c99", "-pedantic-errors", "-Wall", "-Wextra", "-Werror",
                          "-O2", *flags, c_source,
                          "-lm", "-o", executable], self.moved)
        self.assertEqual(result.returncode, 0, result.stderr.decode(errors="replace"))

    def generate(self):
        result = self.compile_logo()
        self.assertEqual(result.returncode, 0, result.stderr.decode(errors="replace"))
        self.assertTrue(self.generated.is_file())
        moved_c = self.moved / "program.c"
        self.generated.replace(moved_c)
        self.source.unlink()
        return moved_c

    def differential(self, source, expected_stdout, status=0, *, flags=(), stdin=None):
        self.source.write_bytes(source.encode() if isinstance(source, str) else source)
        oracle = execute([ORACLE, self.source], self.cwd, stdin=stdin)
        self.assertEqual(oracle.returncode, status, (oracle.stdout, oracle.stderr))
        expected = expected_stdout.encode() if isinstance(expected_stdout, str) else expected_stdout
        self.assertEqual(oracle.stdout, expected)
        moved_c = self.generate()
        exe = self.moved / "program"
        self.build(moved_c, exe, *flags)
        moved_c.unlink()
        result = execute([exe], self.moved, stdin=stdin, env={**os.environ, "PATH": ""})
        self.assertEqual(result.stdout, oracle.stdout)
        self.assertEqual(result.returncode, oracle.returncode, (result.stdout, result.stderr))
        if status:
            self.assertTrue(oracle.stderr.strip())
            self.assertRegex(result.stderr, rb"example\.lgo:\d+:\d+: [^\n]+")
        else:
            self.assertEqual(result.stderr, oracle.stderr)
            self.assertEqual(result.stderr, b"")
        return result, oracle

    def refusal(self, source, line, column=None):
        self.source.write_bytes(source.encode() if isinstance(source, str) else source)
        sentinel = b"previous successful build\n"
        self.generated.write_bytes(sentinel)
        result = self.compile_logo()
        self.assertNotEqual(result.returncode, 0, result.stdout)
        position = rb":%d:" % line + (str(column).encode() if column else rb"[1-9]\d*")
        self.assertRegex(result.stderr, re.escape(os.fsencode(self.source.name)) + position + rb":")
        self.assertEqual(self.generated.read_bytes(), sentinel)
        self.generated.unlink()
        result = self.compile_logo()
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(self.generated.exists())

    def test_existing_semantics_fixture(self):
        self.differential(FIXTURE.read_bytes(), "5\n90\n0\n-1\n120\n9\n3\ndone\n")

    def test_unchanged_packaged_hello(self):
        archive = ROOT / "docs/qualification/receipts/2026-12-04-mit-source/pico-logo-example-sources.zip"
        with zipfile.ZipFile(archive) as reviewed:
            shipped = reviewed.read("samples/hello")
        self.assertEqual(shipped, (ROOT / "examples/portable/hello.lgo").read_bytes())
        self.differential(shipped, "Hello from Pico Logo\n")

    def test_print_literal_and_nested_lists(self):
        self.differential(
            'print []\nprint [a   [b [c]]  [ ] ]\n'
            'make "n 99\nprint [002 "007 :n []]\n'
            'repeat 2 [print [print [hi]]]\n',
            '\na [b [c]] []\n002 "007 :n []\nprint [hi]\nprint [hi]\n')

    def test_lists_in_dynamic_bindings_and_procedure_results(self):
        self.differential(
            'to swap.p\nmake "saved :payload\nmake "payload [local [replacement]]\nend\n'
            'to relay.p :payload\nlocal "saved\nswap.p\nprint :payload\noutput :saved\nend\n'
            'make "payload [outside]\nprint relay.p [Red [007 :x] []]\nprint :payload\n',
            "local [replacement]\nRed [007 :x] []\noutside\n")

    def test_list_equality_observes_boundaries_and_word_spelling(self):
        self.differential(
            'print [Red [01 :x]] = [red [01 :X]]\nprint [01] = [1]\n'
            'print [a b] = [ab]\nprint [a [b]] = [[a] b]\nprint ["007] = [007]\n'
            'print [] = []\nprint [[]] = []\nprint [] = "x\nprint [a] = "a\n'
            'print [] = 0\nprint [] = "\n',
            "true\nfalse\nfalse\nfalse\nfalse\ntrue\nfalse\nfalse\nfalse\nfalse\nfalse\n")

    def test_computed_list_construction_and_splicing(self):
        source = (FIXTURE.parent / "computed-lists.lgo").read_bytes()
        expected = (FIXTURE.parent / "computed-lists.stdout").read_text()
        self.differential(source, expected)

    def test_computed_list_word_formatting_and_empty_locals(self):
        self.differential(
            'to values.p\nlocal "blank\nprint (LiSt "before :blank "after)\n'
            'print (Se "before :blank "after)\nprint count (list " :blank)\nend\n'
            'values.p\nprint item 1 list 1.234567 9\nprint equal? list 7 "008 [7 008]\n'
            'print equal? item 1 list 7 "008 "007\n',
            "before after\nbefore after\n1\n1.23456\ntrue\nfalse\n")

    def test_sequence_reporters_match_word_and_list_semantics(self):
        self.differential(
            'print first 120\nprint bf -123\nprint reverse 123\n'
            'print empty? butfirst "x\nprint reverse "\nprint list reverse [] []\n'
            'print first [[a b] c]\nprint butfirst [[a b] c [d e]]\n'
            'print reverse [[a b] c [d e]]\nprint fput [a b] [c d]\n'
            'print equal? (first (fput 7 [])) "007\n'
            'print before? "Z "a\nprint beforep 10 2\nprint before? "a "a\n',
            '1\n123\n321\ntrue\n\n[] []\na b\nc [d e]\n[d e] c [a b]\n'
            '[a b] c d\nfalse\ntrue\ntrue\nfalse\n')

    def test_sequence_results_survive_collection_and_preserve_their_inputs(self):
        self.differential(
            'make "x (list 9 (list 1 2) 3)\nmake "tail bf :x\n'
            'make "flipped reverse :tail\nprint :x\nmake "x []\nmake "tail []\n'
            'repeat 100 [make "trash fput repcount (list 4 5)]\n'
            'print :flipped\nprint first bf :flipped\n',
            '9 [1 2] 3\n3 [1 2]\n1 2\n', flags=("-DLOGO_LIST_HEAP_BYTES=2048",))

    def test_lput_appends_one_owned_value_without_flattening(self):
        fixture = FIXTURE.parent / "list-lput.lgo"
        self.differential(fixture.read_bytes(), fixture.with_suffix(".stdout").read_bytes(),
                          flags=("-DLOGO_LIST_HEAP_BYTES=4096",))

    def test_lput_preserves_runtime_byte_words_and_blank_vs_eof(self):
        word = b'\x81\t' + b'x' * 252 + b'\xff'
        self.differential(
            'make "saved lput readword [head]\n'
            'repeat 100 [make "trash lput repcount [unused]]\n'
            'print item 2 :saved\n'
            'make "blank lput readword []\nmake "eof lput readword []\n'
            'print count :blank\nprint word? first :blank\nprint empty? first :blank\n'
            'print count :eof\nprint list? first :eof\nprint empty? first :eof\n',
            word + b'\n1\ntrue\ntrue\n1\ntrue\ntrue\n',
            stdin=word + b'\r\n\n', flags=("-DLOGO_LIST_HEAP_BYTES=4096",))

    def test_lput_validates_the_container_before_the_element(self):
        for expression, cause in (
            ('LpUt :unset 42', "LpUt doesn't like 42 as input"),
            ('LPUT :unset "word', "LPUT doesn't like word as input"),
            ('lput 1 :unset', "lput doesn't like  as input"),
            ('lPuT :unset []', "lPuT doesn't like  as input"),
        ):
            with self.subTest(expression=expression):
                source = f'to probe\nlocal "unset\n  print {expression}\nend\nprobe\n'
                result, oracle = self.differential(source, "", status=1)
                self.assertEqual(oracle.stderr, f"{self.source}:5: {cause} in probe\n".encode())
                self.assertEqual(result.stderr, f"{self.source}:3:9: {cause} in probe\n".encode())

    def test_lput_evaluates_both_inputs_once_before_validation(self):
        source = ('to seen :tag :value\n  print :tag\n  output :value\nend\n'
                  '  print LpUt seen "left "element seen "right 9\n')
        result, oracle = self.differential(source, 'left\nright\n', status=1)
        cause = b"LpUt doesn't like 9 as input\n"
        self.assertEqual(oracle.stderr, f"{self.source}:5: ".encode() + cause)
        self.assertEqual(result.stderr, f"{self.source}:5:9: ".encode() + cause)

    def test_parenthesized_lput_uses_the_shared_staging_budget(self):
        def nested(count, leaf='"end'):
            return '(LpUt ' * count + leaf + ' [])' * count

        source = 'to probe\n  output ' + nested(8) + '\nend\nprint probe\n'
        self.differential(source + 'print ' + nested(10) + '\n',
                          '[' * 7 + 'end' + ']' * 7 + '\n' +
                          '[' * 9 + 'end' + ']' * 9 + '\n')
        source = 'to probe\n  output ' + nested(9) + '\nend\nprint probe\n'
        result, oracle = self.differential(source, '', status=1)
        cause = b'Too many nested operations in probe\n'
        column = source.splitlines()[1].rfind('LpUt') + 1
        self.assertTrue(oracle.stderr.endswith(cause), oracle.stderr)
        self.assertEqual(result.stderr, f'{self.source}:2:{column}: '.encode() + cause)
        # A callee must see the slots occupied by its caller's pending inputs.
        source = ('to relay\n  output (lput "end [])\nend\n'
                  'to probe\n  output ' + nested(8, 'relay') + '\nend\nprint probe\n')
        result, oracle = self.differential(source, '', status=1)
        cause = b'Too many nested operations in relay\n'
        self.assertTrue(oracle.stderr.endswith(cause), oracle.stderr)
        self.assertEqual(result.stderr, f'{self.source}:2:11: '.encode() + cause)

    def test_lput_respects_the_existing_list_depth_boundary(self):
        self.differential(
            'make "value []\nrepeat 63 [make "value lput :value []]\n'
            'repeat 63 [make "value first :value]\nprint empty? :value\n',
            'true\n', flags=("-DLOGO_LIST_HEAP_BYTES=8192",))

    def test_lput_refuses_unadmitted_profiles_without_replacing_output(self):
        for target, reason in (
            ('js', 'LpUt is outside the JavaScript profile'),
            ('c89', 'LpUt is outside the compact C89 profile'),
            ('mcs51', 'MCS-51 expects an integer expression in this position'),
        ):
            for source, line in (
                ('print "before\n  localmake "value LpUt 2 []\n', 2),
                ('to unused\n  localmake "value LpUt 2 []\nend\n', 2),
            ):
                with self.subTest(target=target, source=source):
                    self.source.write_text(source, encoding='ascii')
                    expected = f'{self.source}:{line}:20: {reason}\n'.encode()
                    for previous in (b'previous successful output\x00\xff\n', None):
                        if previous is None:
                            self.generated.unlink()
                        else:
                            self.generated.write_bytes(previous)
                        result = execute([COMPILER, '--target', target, self.source,
                                          '-o', self.generated], self.cwd)
                        self.assertEqual(result.returncode, 1, result.stdout)
                        self.assertEqual(result.stderr, expected)
                        if previous is None:
                            self.assertFalse(self.generated.exists())
                        else:
                            self.assertEqual(self.generated.read_bytes(), previous)
                        self.assertFalse(list(self.cwd.glob('example.c.tmp*')))

    def test_lput_requires_exactly_two_inputs(self):
        for source, count in (
            ('print (lput 1)\n', 'few'),
            ('print (lput 1 [] 2)\n', 'many'),
        ):
            with self.subTest(source=source):
                # Like the other fixed-arity reporters, the diagnostic belongs
                # to the reporter token, rather than its surplus input or ')'.
                self.refusal(source, 1, 8)
                self.assertIn(f'too {count} inputs to parenthesized reporter (lput)\n'.encode(),
                              self.compile_logo().stderr)

    def test_sequence_reporters_preserve_readword_bytes_at_the_input_limit(self):
        word = b'\x81\t' + b'x' * 252 + b'\xff'
        self.differential(
            'make "w readword\nprint first :w\nprint bf :w\nprint reverse :w\n'
            'print first fput :w []\nprint empty? first fput readword []\n',
            b'\x81\n' + word[1:] + b'\n' + word[::-1] + b'\n' + word + b'\ntrue\n',
            stdin=word + b'\r\n\n')
        result, oracle = self.differential('print reverse readword\n', '', status=1, stdin=b'x' * 256 + b'\n')
        self.assertIn(b'READWORD input exceeds 255 bytes', oracle.stderr)
        self.assertEqual(result.stderr, f'{self.source}:1:15: READWORD input exceeds 255 bytes\n'.encode())

    def test_sequence_errors_keep_authored_spelling_and_location(self):
        for expression, cause in (
            ('FiRsT []', 'Too few items in []'),
            ('first "', 'Too few items in '),
            ('BF "', "BF doesn't like  as input"),
            ('ButFirst []', "ButFirst doesn't like [] as input"),
            ('ReVerSe :unset', "ReVerSe doesn't like  as input"),
            ('FPUT :unset 42', "FPUT doesn't like 42 as input"),
            ('fput :unset []', "fput doesn't like  as input"),
            ('BeFoReP [x] [y]', "BeFoReP doesn't like [x] as input"),
            ('Before? 1 [y]', "Before? doesn't like [y] as input"),
        ):
            with self.subTest(expression=expression):
                source = f'to probe\nlocal "unset\n  print {expression}\nend\nprobe\n'
                result, oracle = self.differential(source, "", status=1)
                self.assertEqual(oracle.stderr, f"{self.source}:5: {cause} in probe\n".encode())
                self.assertEqual(result.stderr, f"{self.source}:3:9: {cause} in probe\n".encode())

    def test_list_reporter_arities_and_malformed_group_locations(self):
        numbers = " ".join(str(i) for i in range(1, 17))
        self.differential(f"print (sEntence {numbers})\n", numbers + "\n")
        too_many = f"print (list {numbers} 17)\n"
        self.refusal(too_many, 1, too_many.index("17") + 1)
        self.refusal('to draw\nrepeat 1 [\n  print (se [a] [b]\n]\nend\n', 4, 1)
        self.refusal('print list [one]\n', 1)

    def test_explicit_list_calls_share_staging_only_in_procedures(self):
        def nested(count):
            return "(se " * count + '"end' + ")" * count

        self.differential('to p\noutput ' + nested(8) + '\nend\nprint (list p)\n'
                          + 'print ' + nested(10) + '\n', "[end]\nend\n")
        source = 'to p\noutput ' + nested(9) + '\nend\nprint p\n'
        result, oracle = self.differential(source, "", status=1)
        self.assertIn(b"Too many nested operations in p", result.stderr)
        self.assertIn(b"Too many nested operations in p", oracle.stderr)

    def test_no_output_procedure_as_an_explicit_list_operand(self):
        self.source.write_text('to silence\nstop\nend\nprint (list "left silence)\n')
        oracle = execute([ORACLE, self.source], self.cwd)
        self.assertEqual((oracle.returncode, oracle.stdout, oracle.stderr), (0, b"left\n", b""))
        exe = self.moved / "app"
        self.build(self.generate(), exe)
        result = execute([exe], self.moved)
        self.assertEqual((result.returncode, result.stdout), (1, b""))
        self.assertEqual(result.stderr, f"{self.source}:4:19: silence didn't output\n".encode())

    def test_compiled_list_bounds_and_cleanup(self):
        # Byte and nesting limits produce distinct errors. Calling the same
        # application again must begin with zero retained allocations.
        extension = (FIXTURE.parent / "pfs-ext.lgo").read_text().split("\n\n", 1)[0] + "\n"
        for setup, body, cause in (
            ('make "value [a]\n', 'repeat 20 [make "value se :value :value]\n', "Out of space"),
            ('make "value []\n', 'repeat 64 [make "value (list :value)]\n',
             "Compiled list nesting limit exceeded"),
            ('make "value []\n', 'repeat 2000 [make "value lput repcount :value]\n',
             "Out of space"),
            ('make "value []\n', 'repeat 64 [make "value lput :value []]\n',
             "Compiled list nesting limit exceeded"),
            ('', 'print LpUt (word "a "b) 2\n', "LpUt doesn't like 2 as input"),
            ('make "saved http.element "p "ok\n',
             'print HtTp.ElEmEnT :saved 7\n', "HtTp.ElEmEnT doesn't like 7 as input"),
            ('make "body "\nrepeat 31 [make "body word :body "abcdefgh]\n',
             'print HtTp.ElEmEnT "p word :body "x\n', 'File HtTp.ElEmEnT is too big'),
            ('make "value []\n',
             'repeat 2000 [make "value lput http.element "p "x :value]\n', 'Out of space'),
            (extension, 'make "value pfs.ext "' + '.' * 33 + 'TXT\n',
             "Too many nested operations"),
        ):
            self.source.write_text(setup + body)
            self.generate()
            adapter = self.moved / "bounded.c"
            adapter.write_text('''#include <stdlib.h>
#include <string.h>
static size_t live;
static void *allocate(size_t bytes) {
    void *p = malloc(bytes);
    if (p) ++live;
    return p;
}
static void release(void *p) {
    if (p) --live;
    free(p);
}
#define malloc allocate
#define free release
#define LOGO_LIST_HEAP_BYTES 8192
#define LOGO_NO_MAIN
#include "program.c"

static bool stop(void *ctx) { return *(bool *)ctx; }
static void diagnose(void *ctx, const char *file, unsigned line, unsigned col, const char *msg) {
    (void)ctx; (void)file;
    fprintf(stderr, "%u:%u %s\\n", line, col, msg);
}
int main(void) {
    bool interrupted = false;
    LogoHost host = { .context = &interrupted, .diagnostic = diagnose, .cancelled = stop };
    for (int i = 0; i < 3; ++i) {
        interrupted = (i == 1);
        if (logo_run(&host) != (interrupted ? 2 : 1) || live != 0) return 1;
    }
    return 0;
}
''', encoding="ascii")
            app = self.moved / "bounded"
            self.build(adapter, app)
            result = execute([app], self.moved)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stderr.decode().count(cause), 2)
            self.assertEqual(result.stderr.decode().count("Stopped!"), 1)

    def test_lists_and_selected_words_survive_collection_in_nested_calls(self):
        # A later input runs enough statements to collect before the caller
        # has had a chance to bind its first input. Then keep only two ITEMs.
        self.differential(
            'to churn :n\nrepeat :n [make "trash (list repcount (se [r] repcount))]\n'
            'output (list 5 6)\nend\nto collect.p\nlocal "trash\n'
            'output (list (sentence 1 2) churn 400)\nend\nmake "held collect.p\n'
            'make "firstword item 1 item 1 :held\nmake "sublist item 2 :held\n'
            'make "held []\nmake "again churn 400\nprint :firstword\nprint :sublist\n',
            "1\n5 6\n", flags=("-DLOGO_LIST_HEAP_BYTES=8192",))

    def test_list_mutation_and_computed_run_still_refused(self):
        # Each program is meaningful in the full interpreter. The immutable
        # literal-data profile diagnoses the unavailable operation before output.
        cases = (
            ('make "items [2]\n.setfirst :items 1\nprint :items\n', "1\n"),
            ('make "commands [print 7]\nrun :commands\n', "7\n"),
        )
        for source, output in cases:
            with self.subTest(source=source):
                self.source.write_text(source, encoding="ascii")
                result = execute([ORACLE, self.source], self.cwd)
                self.assertEqual((result.returncode, result.stdout, result.stderr),
                                 (0, output.encode(), b""))
                self.refusal(source, 2, 1)

    def test_prefix_infix_and_grouped_procedure_calls(self):
        self.differential(
            'to counter\noutput 29\nend\n'
            'print 1 + 2 * 3\nprint (1 + 2) * 3\nprint difference 9 2 + 1\n'
            'repeat 2 [print (repcount + counter * 2)]\n',
            "7\n9\n6\n59\n60\n")

    def test_case_folding_forward_procedures_crlf_and_no_final_newline(self):
        self.differential(
            b'TO later.p :Mixed\r\nOUTPUT double.it :mIXED\r\nEND\r\n'
            b'to double.it :x\r\noutput :x * 2\r\nend\r\nPRINT LATER.P 7 ; call',
            "14\n")

    def test_localmake_evaluates_initializer_before_shadowing(self):
        self.differential(
            'to adjust :n\nmake "balance sum :balance :n\noutput :balance\nend\n'
            'to charge\nlocalmake "balance adjust 3\nprint :balance\n'
            'localmake "balance sum :balance 10\nprint :balance\nend\n'
            'localmake "balance 4\ncharge\nprint :balance\n',
            "7\n17\n7\n")

    def test_predicates_and_counts_preserve_logo_types(self):
        self.differential(
            (FIXTURE.parent / "predicates.lgo").read_bytes(),
            "3\ntrue\n9\nfalse\ntrue\nfalse\ntrue\nfalse\ntrue\nfalse\ntrue\nfalse\n"
            "3\n4\ntrue\nfalse\ntrue\nfalse\n")

    def test_empty_local_diagnostics_keep_the_authored_reporter_spelling(self):
        for name in ("EmPtY?", "EMPTYp", "CoUnT"):
            with self.subTest(name=name):
                source = f'to probe?\nlocal "blank\nprint {name} :blank\nend\nprobe?\n'
                result, oracle = self.differential(source, "", status=1)
                cause = f"{name} doesn't like  as input in probe?\n"
                self.assertEqual(oracle.stderr, f"{self.source}:5: {cause}".encode())
                self.assertEqual(result.stderr, f"{self.source}:3:7: {cause}".encode())

    def test_predicate_names_still_obey_binding_and_reserved_name_rules(self):
        self.refusal('to bad?name\nend\n', 1, 4)
        self.refusal('to empty? :x\noutput :x\nend\n', 1, 4)
        self.refusal('localmake [computed] 1\n', 1, 11)

    def test_dynamic_locals(self):
        self.differential(
            'to alter.p\nmake "x sum :x 1\nend\n'
            'to outer.p :n\nlocal "x\nprint :x\nmake "x :n\nalter.p\nprint :x\nend\n'
            'make "x 9\nouter.p 4\nprint :x\n',
            "\n5\n9\n")

    def test_repeated_local_declaration_budget(self):
        # Arguments already occupy slots. A repeated LOCAL preserves the
        # first binding's value while each execution consumes its budget.
        proc = ('to bounded :name\nrepeat :name [local "name]\nprint :name\nend\n')
        self.differential(proc + 'bounded 127\n', "127\n")
        self.source.write_text(proc + 'print "before\nbounded 128\n', encoding="ascii")
        app = self.moved / "bounded"
        self.build(self.generate(), app)
        result = execute([app], self.moved)
        self.assertEqual((result.returncode, result.stdout), (1, b"before\n"))
        self.assertIn(b":2:15: Local declaration limit exceeded in bounded", result.stderr)

    def test_make_global_from_uninitialized_local(self):
        self.differential(
            'to copy.blank\nlocal "temporary\nmake "saved :temporary\nend\n'
            'copy.blank\nprint :saved\nprint "continued\n',
            "\ncontinued\n")

    def test_nested_repeat_scope_and_return(self):
        self.differential(
            'to relay\noutput repcount\nend\n'
            'to first.p\nrepeat 3 [output repcount]\nend\n'
            'print repcount\nrepeat 2 [print repcount repeat 3 [print relay] print repcount]\n'
            'print first.p\nprint repcount\nrepeat 2.5 [print repcount]\n'
            'repeat -1 [print 99]\n',
            "-1\n1\n1\n2\n3\n1\n2\n1\n2\n3\n2\n1\n-1\n1\n2\n")

    def test_parcel_style_procedure_block(self):
        source = (FIXTURE.parent / "parcel-block.lgo").read_bytes()
        self.differential(source.replace(b"\n", b"\r\n").rstrip(b"\r\n"),
                          "1\n2\n3\n4\n7\nDelivery ended.\n")

    def test_unchanged_packaged_parcel_with_four_input_streams(self):
        archive = ROOT / "docs/qualification/receipts/2026-12-04-mit-source/pico-logo-example-sources.zip"
        with zipfile.ZipFile(archive) as reviewed:
            shipped = reviewed.read("games/parcel")
        transcripts = json.loads((FIXTURE.parent / "parcel-transcripts.json").read_text())
        self.source.write_bytes(shipped)
        for case in transcripts:
            with self.subTest(runtime="interpreter", case=case["name"]):
                result = execute([ORACLE, self.source], self.cwd, stdin=case["stdin"].encode())
                self.assertEqual((result.returncode, result.stdout, result.stderr),
                                 (0, case["stdout"].encode(), b""))
        exe = self.moved / "parcel"
        c_source = self.generate()
        self.build(c_source, exe)
        c_source.unlink()
        for case in transcripts:
            with self.subTest(runtime="compiled", case=case["name"]):
                result = execute([exe], self.moved, stdin=case["stdin"].encode(), env={"PATH": ""})
                self.assertEqual((result.returncode, result.stdout, result.stderr),
                                 (0, case["stdout"].encode(), b""))

    def test_ifelse_evaluates_only_the_selected_arm(self):
        self.differential(
            'to choose :value\nIFELSE :value [\n  print "left output "A\n] [\n'
            '  localmake "picked "B\n  ifelse true [output :picked] [print :absent]\n'
            ']\nprint :unreachable\nend\nprint choose true\nprint choose false\n',
            "left\nA\nB\n")
        self.refusal('ifelse true [print 1]\n', 1)
        self.refusal('to p\nifelse true [print 1] [\n  run :unknown\n]\nend\n', 3, 3)
        self.refusal('to p :x\nifelse false [stop] [p :x]\nend\n', 2, 22)

    def test_member_case_folding_and_boolean_diagnostics(self):
        self.differential(
            'print member? "BLu "blue\nprint memberp " "blue\nprint member? [b] "blue\n'
            'print member? [a [b]] [[A [B]] c]\nprint member? "001 [1 2]\n'
            'print member? 1 [001 2]\nprint lowercase "AbC.123\n'
            'print lowercase 1.25\nprint not "FaLsE\n', "true\nfalse\nfalse\ntrue\nfalse\ntrue\nabc.123\n1.25\ntrue\n")
        for expression in ('iFeLsE 9 [] []', 'print NoT []', 'print LoWeRcAsE [a]'):
            with self.subTest(expression=expression):
                result, oracle = self.differential(expression + "\n", "", status=1)
                self.assertEqual(result.stderr.split(b": ", 1)[1], oracle.stderr.split(b": ", 1)[1])

    def test_packaged_parcel_weight_loop_excerpt(self):
        archive = ROOT / "docs/qualification/receipts/2026-12-04-mit-source/pico-logo-example-sources.zip"
        with zipfile.ZipFile(archive) as reviewed:
            lines = reviewed.read("games/parcel").splitlines(keepends=True)
        # First nine lines of the shipped game initialize the shelves and
        # select each parcel with ITEM. Replace its interactive body with
        # one PRINT, then keep its closing bracket, END and actual call.
        source = b"".join([*lines[:9], b"    print :weight\n", lines[23], *lines[25:]])
        self.differential(source,
                          "Four parcels weigh 2 3 4 5. Balance the two shelves.\n2\n3\n4\n5\n")

    def test_line_breaks_inside_instruction_list_are_whitespace(self):
        self.differential(
            'to unpack\n  repeat 1 [\n'
            '    print sum 4 ; the second input follows the comment\n      -2\n'
            '    print 3\n      - 2\n'
            '    print (repcount\n      + 3)\n'
            '    if true\n      [print [parcel [blue gold]]]\n'
            '  ]\nend\nunpack\n',
            "2\n1\n4\nparcel [blue gold]\n")

    def test_multiline_literal_list_in_procedure_keeps_structure_and_keywords(self):
        self.differential(
            'to labels\n  localmake "tags [alpha\n    [\n      END\n      to\n'
            '    ]\n    [\n\n    ]\n    :tag "007\n  ]\n'
            '  print count :tags\n  print :tags\n'
            '  print count [\n  ]\nend\nlabels\n',
            '5\nalpha [END to] [] :tag "007\n0\n')

    def test_comments_in_procedure_data_lists_are_words(self):
        body = ('localmake "labels [alpha ; lIne ] preserved\n'
                '    [ ; nested [ x\n      tag\n    ]\n  ]\n'
                '  print count :labels\n  print :labels\n')
        source = 'to labels\n  ' + body + '  repeat 1 [ ; ignore this ]\n  ' + body
        source += '  ]\nend\nlabels\n'
        self.differential(source, "3\nalpha ; lIne ] preserved [; nested [ x tag]\n" * 2)

    def test_runtime_error_inside_a_multiline_procedure_block(self):
        source = ('to unpack\n  repeat 2 [\n    print repcount\n'
                  '    if repcount = 2 [\n      print quotient 8 0\n'
                  '    ]\n  ]\nend\nunpack\n')
        result, oracle = self.differential(source, "1\n2\n", status=1)
        cause = "Can't divide by zero in unpack\n"
        self.assertEqual(result.stderr, f"{self.source}:5:13: {cause}".encode())
        self.assertEqual(oracle.stderr, f"{self.source}:9: {cause}".encode())

    def test_bad_multiline_blocks_preserve_source_locations_and_output(self):
        cases = (
            ('to visit\n  repeat 2 [\n    if true [\n      run :script\n'
             '    ]\n  ]\nend\n', 4, 7),
            ('to visit\n  repeat 1 [\n    print 1\nend\n'
             'to another\nprint 2\nend\n', 2, 12),
            ('to visit\n  repeat 1 [\n    print 1\n  ] ]\nend\n', 4, 5),
            ('to visit\n  repeat 1 [\n' + ' ' * 256 + '\n  ]\nend\n', 3, 256),
            # A complete statement still ends at its physical line. A missing
            # input outside the block cannot be taken from the following line.
            ('to visit\n  repeat 1 [\n    print 1\n  ] print\n42\nend\n',
             4, None),
            ('repeat 1 [\n  print 1\n]\n', 1, None),
        )
        for source, line, column in cases:
            with self.subTest(source=source):
                self.refusal(source, line, column)

    def test_word_spelling_coercion_and_number_format(self):
        self.differential(
            'print "MiXeD\nprint "007\nprint sum "007 2\nprint 1 = 2\n'
            'print 1 / 8\nprint 1.234567\nprint -0\nprint sum "1n3 0\n',
            "MiXeD\n007\n9\nfalse\n0.125\n1.23456\n0\n0.001\n")

    def test_comparison_distinguishes_numbers_from_numeric_words(self):
        self.differential(
            'print "a = "A\nprint "007 = "7\nprint "007 = 7\n'
            'print 7 = "007\nprint "1x = 1\nprint "03 < "06\n'
            'if true [print "yes]\nif false [print "no]\n',
            "true\nfalse\ntrue\ntrue\nfalse\ntrue\nyes\n")

    def test_recursion_budget(self):
        procedure = ('to depth.p :n\nif :n < 1 [output 0]\n'
                     'output 1 + depth.p (:n - 1)\nend\n')
        self.differential(procedure + "print depth.p 31\n", "31\n")
        # At n=32 the interpreter uses 33 live calls successfully. The
        # compiler explicitly bounds its native application profile at 32.
        self.source.write_text(procedure + "print depth.p 32\n", encoding="ascii")
        oracle = execute([ORACLE, self.source], self.cwd)
        self.assertEqual((oracle.returncode, oracle.stdout, oracle.stderr), (0, b"32\n", b""))
        moved_c = self.generate()
        exe = self.moved / "bounded"
        self.build(moved_c, exe)
        result = execute([exe], self.moved)
        self.assertEqual((result.returncode, result.stdout), (1, b""))
        self.assertEqual(result.stderr,
                         f"{self.source}:3:12: Too many nested operations in depth.p\n".encode())

    def test_stored_procedure_capacity_at_closing_end(self):
        # The file host reserves five bytes at END. Empty lines outside the
        # REPEAT do not occupy procedure storage, while one inside costs a byte.
        body = "to bounded\nrepeat 1 [\nprint 7\n]\n"
        lines, remainder = divmod(4091 - len(body), 255)
        body += (";" + "x" * 253 + "\n") * lines + ";" + "x" * (remainder - 2) + "\n"
        self.assertEqual(len(body), 4091)
        for outside in ("", "\n\n\n"):
            with self.subTest(outside=len(outside)):
                valid = body.replace("to bounded\n", "to bounded\n" + outside) + "end\nbounded\n"
                self.source.write_text(valid)
                oracle = execute([ORACLE, self.source], self.cwd)
                self.assertEqual((oracle.returncode, oracle.stdout, oracle.stderr), (0, b"7\n", b""))
                compiled = self.compile_logo()
                self.assertEqual(compiled.returncode, 0, compiled.stderr)
                saved = self.generated.read_bytes()
                executable = self.moved / "capacity"
                self.build(self.generated, executable)

                invalid = valid.replace("repeat 1 [\n", "repeat 1 [\n\n")
                self.source.write_text(invalid)
                oracle = execute([ORACLE, self.source], self.cwd)
                end_line = invalid.splitlines().index("end") + 1
                self.assertEqual((oracle.returncode, oracle.stdout), (1, b""))
                self.assertEqual(oracle.stderr, f"{self.source}:{end_line}: Procedure too long\n".encode())
                refused = self.compile_logo()
                self.assertNotEqual(refused.returncode, 0)
                self.assertIn(f"{self.source}:{end_line}:".encode(), refused.stderr)
                self.assertEqual(self.generated.read_bytes(), saved)
                prior = execute([executable], self.moved)
                self.assertEqual((prior.returncode, prior.stdout, prior.stderr), (0, b"7\n", b""))

    def test_legal_255_byte_source_line(self):
        source = b"print" + b" " * 248 + b"42"
        self.assertEqual(len(source), 255)
        self.differential(source + b"\r\n", "42\n")

    def test_runtime_failures_preserve_prior_output_and_cause(self):
        # The batch oracle names the active top-level instruction. The generated
        # program can additionally name the procedure body and operator column.
        divide = "Can't divide by zero"
        cases = (
            ("to inspect.p :x\nprint :x\nend\n", "inspect.p -[red]", "before\n", 5, 5, 11,
             "I don't know what to do with [red]", "I don't know what to do with [red]"),
            ("", "print 1 / 0", "before\n", 2, 2, 9, divide, divide),
            ("", "print sum [red [blue]] 1", "before\n", 2, 2, 7,
             "sum doesn't like [red [blue]] as input", "sum doesn't like [red [blue]] as input"),
            ("", "if [] [print 7]", "before\n", 2, 2, 1,
             "if is not true or false", "if is not true or false"),
            ("", "repeat [] [print 7]", "before\n", 2, 2, 1,
             "repeat doesn't like [] as input", "repeat doesn't like [] as input"),
            ("to words.p\noutput [one two]\nend\n", "words.p", "before\n", 5, 5, 1,
             "I don't know what to do with [one two]", "I don't know what to do with [one two]"),
            ("", "print :missing", "before\n", 2, 2, 7,
             "missing has no value", "missing has no value"),
            ("", 'print sum "x 1', "before\n", 2, 2, 7,
             "sum doesn't like x as input", "sum doesn't like x as input"),
            ("to silent.p\nstop\nend\n", "print silent.p", "before\n", 5, 5, 7,
             "Not enough inputs to print", "silent.p didn't output"),
            ("to report.p\noutput 8\nend\n", "report.p", "before\n", 5, 5, 1,
             "I don't know what to do with 8", "I don't know what to do with 8"),
            ('to outer.p\nprint "entered\n  print quotient 3 0\nend\n', 'outer.p',
             "before\nentered\n", 6, 3, 9, divide + " in outer.p", divide + " in outer.p"),
        )
        for definition, bad, prefix, batch_line, line, col, batch_cause, cause in cases:
            with self.subTest(bad=bad):
                source = definition + 'print "before\n' + bad + '\nprint "after\n'
                result, oracle = self.differential(source, prefix, status=1)
                self.assertEqual(result.stderr, f"{self.source}:{line}:{col}: {cause}\n".encode())
                self.assertEqual(oracle.stderr, f"{self.source}:{batch_line}: {batch_cause}\n".encode())

    def test_readword_preserves_bytes_and_distinguishes_blank_from_eof(self):
        source = ('to inspect.reply\nmake "x rw\nprint list? :x\nprint count :x\n'
                  'if word? :x [print lowercase :x if 0 < count :x [print item 1 :x]]\n'
                  'end\nrepeat 6 [inspect.reply]\n')
        data = b'\r\n\xc3\x84 B\tA\r\n\tX\n' + b'Q' * 255 + b'\r\nFinal'
        expected = (b'false\n0\n\nfalse\n6\n\xc3\x84 b\ta\n\xc3\nfalse\n2\n\tx\n\t\nfalse\n255\n'
                    + b'q' * 255 + b'\nQ\nfalse\n5\nfinal\nF\ntrue\n0\n')
        self.differential(source, expected, stdin=data)

    def test_readword_reports_oversize_input_in_interpreted_and_generated_programs(self):
        source = 'print "ready\nprint rw\n'
        result, oracle = self.differential(source, b"ready\n", status=1, stdin=b'a' * 256)
        cause = "READWORD input exceeds 255 bytes"
        self.assertEqual(result.stderr, f"{self.source}:2:7: {cause}\n".encode())
        self.assertEqual(oracle.stderr, f"{self.source}:2: {cause}\n".encode())

    def test_compiled_readword_refuses_nul_at_the_reporter(self):
        self.source.write_text('print "ready\nprint rw\n')
        app = self.moved / "read"
        self.build(self.generate(), app)
        result = execute([app], self.moved, stdin=b'a\x00b\n')
        self.assertEqual((result.returncode, result.stdout), (1, b"ready\n"))
        self.assertEqual(result.stderr, f"{self.source}:2:7: READWORD input contains a NUL byte\n".encode())

    def test_readword_prompt_is_visible_before_sending_reply(self):
        import asyncio

        self.source.write_text('print "Choose\nprint readword\n')
        app = self.moved / "prompt"
        self.build(self.generate(), app)

        async def conversation():
            proc = await asyncio.create_subprocess_exec(app, stdin=asyncio.subprocess.PIPE,
                                                        stdout=asyncio.subprocess.PIPE,
                                                        stderr=asyncio.subprocess.PIPE)
            try:
                self.assertEqual(await asyncio.wait_for(proc.stdout.readline(), 5), b'Choose\n')
                stdout, stderr = await asyncio.wait_for(proc.communicate(b'blue\n'), 5)
                self.assertEqual((proc.returncode, stdout, stderr), (0, b'blue\n', b''))
            finally:
                if proc.returncode is None:
                    proc.kill()
                    await proc.wait()

        asyncio.run(conversation())

    def test_readword_callback_outcomes_release_prior_input_and_allow_restart(self):
        self.source.write_text('make "kept rw\nmake "next rw\n')
        self.generate()
        adapter = self.moved / "reader.c"
        adapter.write_text(r'''#include <stdlib.h>
static unsigned live;
static void *allocate(size_t bytes) {
    void *p = malloc(bytes);
    if (p) ++live;
    return p;
}
static void release(void *p) { if (p) --live; free(p); }
#define malloc allocate
#define free release
#define LOGO_NO_MAIN
#include "program.c"

typedef struct { int calls, outcome; bool stop_on_return; } Probe;

static int read_byte(void *ctx) {
    Probe *p = ctx;
    ++p->calls;
    if (p->calls == 1) return 'A';
    if (p->calls == 2) return '\n';
    return p->outcome;
}
static bool cancelled(void *ctx) {
    Probe *p = ctx;
    return p->calls == 3 && p->stop_on_return;
}
int main(void) {
    const int outcomes[] = { LOGO_INPUT_STOP, LOGO_INPUT_ERROR, 256, -4, LOGO_INPUT_EOF };
    for (size_t i = 0; i < sizeof outcomes / sizeof outcomes[0]; ++i) {
        for (int stop = 0; stop <= 1; ++stop) {
            Probe p = { 0, outcomes[i], stop != 0 };
            LogoHost host = { .context = &p, .read_byte = read_byte, .cancelled = cancelled };
            int expected = stop || p.outcome == LOGO_INPUT_STOP ? 2 :
                           (p.outcome == LOGO_INPUT_EOF ? 0 : 1);
            if (logo_run(&host) != expected || p.calls != 3 || live) return 1;
        }
    }
    return 0;
}
''')
        app = self.moved / "reader"
        self.build(adapter, app)
        result = execute([app], self.moved)
        self.assertEqual((result.returncode, result.stdout, result.stderr), (0, b"", b""))

    def test_unary_minus_on_procedure_call(self):
        source = FIXTURE.with_name("unary-reporters.lgo").read_bytes()
        self.differential(source, "-1\n-5\n12\n4\n-7\n7\n-5\n")

    def test_unary_minus_rejects_word_reported_by_procedure(self):
        source = ('to label.p\noutput "blue\nend\nto display.value\n'
                  'print "before\nprint -label.p\nprint "after\nend\ndisplay.value\n')
        result, oracle = self.differential(source, "before\n", status=1)
        self.assertIn(b"I don't know what to do with blue", oracle.stderr)
        self.assertIn(b":6:7: I don't know what to do with blue", result.stderr)

    def test_dynamic_run_and_unsupported_syntax_refused_atomically(self):
        cases = (
            ('print "first\n  run :body\n', 2, 3),
            ('to p\n  if 1 [run :body]\nend\n', 2, 9),
            ('print sum 1\n', 1, None),
            ('print ' + '1n' + '0' * 62 + '\n', 1, 7),
            ('print ' + '9' * 40 + 'N3\n', 1, 7),
            ('print -1n2e3\n', 1, 7),
            ('repeat 3 [print 1\n', 1, None),
            ('to forward\nend\n', 1, None),
            ('print 1\n' + ' ' * 256 + '\n', 2, None),
            (b'print 1\nprint "ok\x00print 2\n', 2, None),
        )
        for source, line, column in cases:
            with self.subTest(source=source):
                self.refusal(source, line, column)

    def test_self_tail_call_with_caller_local(self):
        # The interpreter can reuse the activation. An ordinary C call would
        # instead expose the caller's x to the recursive invocation.
        source = ('to inspect.p :n\nif :n < 1 [print :x stop]\n'
                  'local "x\nmake "x 77\ninspect.p 0\nend\n'
                  'make "x 8\ninspect.p 1\n')
        self.source.write_text(source, encoding="ascii")
        result = execute([ORACLE, self.source], self.cwd)
        self.assertEqual((result.returncode, result.stdout, result.stderr), (0, b"8\n", b""))
        self.refusal(source, 5, 1)
        final_if = source.replace("inspect.p 0\nend", "if true [inspect.p 0]\nend")
        self.refusal(final_if, 5, 10)
        followed = source.replace("inspect.p 0\nend", "inspect.p 0\nprint :n\nend")
        self.differential(followed, "77\n1\n")
        in_repeat = source.replace("inspect.p 0\nend", "repeat 1 [inspect.p 0]\nend")
        self.differential(in_repeat, "77\n")

    def test_output_cannot_alias_input(self):
        original = b'print 42\n'
        for alias_type in ("same", "hardlink", "symlink"):
            self.source.write_bytes(original)
            target = self.source
            if alias_type == "hardlink":
                target = self.cwd / "hardlink.lgo"
                os.link(self.source, target)
            if alias_type == "symlink":
                target = self.cwd / "symlink.lgo"
                target.symlink_to(self.source)
            with self.subTest(alias_type=alias_type):
                result = execute([COMPILER, self.source, "-o", target], self.cwd)
                self.assertNotEqual(result.returncode, 0)
                self.assertTrue(result.stderr.strip())
                self.assertEqual(self.source.read_bytes(), original)
                self.assertEqual(target.read_bytes(), original)

    def test_refuses_invalid_startup_reporter_calls_and_while_blocks(self):
        for command, column in (
            ('print (abs)', 8), ('print (first [a] [b])', 8),
            ('print (remainder 4)', 8), ('while :condition []', 7),
            ('while [] []', 8), ('while [true false] []', 13),
            ('while [true] :body', 14),
        ):
            with self.subTest(command=command):
                self.refusal(command + '\n', 1, column)

    def test_while_direct_predicate_without_output_is_a_boolean_error(self):
        for exit_statement in ([], ['  stop']):
            with self.subTest(exit_statement=exit_statement):
                definition = ['to condition', '  print "checked', *exit_statement, 'end']
                lines = definition + ['to probe',
                    '  WhIlE [condition] [print "unreachable]', 'end', 'probe']
                result, oracle = self.differential('\n'.join(lines) + '\n', 'checked\n', status=1)
                cause = 'while is not true or false in probe\n'
                self.assertEqual(oracle.stderr, f'{self.source}:{len(lines)}: {cause}'.encode())
                self.assertEqual(result.stderr,
                                 f'{self.source}:{len(definition) + 2}:3: {cause}'.encode())

    def test_while_nested_predicate_operand_still_requires_an_output(self):
        # A direct predicate result may be absent; inputs consumed by another
        # reporter retain the compiled profile's required-value diagnostic.
        source = ('to condition\n  print "checked\n  stop\nend\n'
                  'to probe\n  while [not condition] [print "unreachable]\nend\nprobe\n')
        result, oracle = self.differential(source, 'checked\n', status=1)
        self.assertEqual(oracle.stderr,
                         f'{self.source}:8: while is not true or false in probe\n'.encode())
        self.assertEqual(result.stderr,
                         f"{self.source}:6:14: condition didn't output in probe\n".encode())

    def test_while_direct_predicate_rechecks_returned_boolean_words(self):
        source = ('to condition\n  make "checks :checks + 1\n  print :checks\n'
                  '  if :checks < 3 [output "TrUe]\n  output "FaLsE\nend\n'
                  'make "checks 0\nwhile [condition] [print "body]\nprint :checks\n')
        self.differential(source, '1\nbody\n2\nbody\n3\n3\n')

    def test_host_cancellation_and_same_process_restart(self):
        # Empty loop iterations must poll even when there are no turtle or
        # console callbacks in the body. A cancelled run may be restarted.
        adapter = self.moved / "adapter.c"
        adapter.write_text(r'''#include <stdbool.h>
#include <stddef.h>
#include <stdio.h>
#include <string.h>
#define LOGO_NO_MAIN
#include "program.c"

typedef struct {
    unsigned polls;
    bool interrupt;
    bool fail_write;
    char diagnostic[64];
    char output[32];
    size_t used;
} Probe;

static bool capture(void *ctx, const char *data, size_t length) {
    Probe *p = ctx;
    if (p->fail_write || length >= sizeof(p->output) - p->used) return false;
    memcpy(p->output + p->used, data, length);
    p->used += length;
    p->output[p->used] = '\0';
    return true;
}

static bool poll_stop(void *ctx) {
    Probe *p = ctx;
    p->polls++;
    return p->interrupt && p->polls >= 8;
}

static void diagnose(void *ctx, const char *file, unsigned line, unsigned column,
                     const char *message) {
    Probe *p = ctx;
    if (file && line && column) snprintf(p->diagnostic, sizeof p->diagnostic, "%s", message);
}

int main(void) {
    Probe p = { .interrupt = true };
    LogoHost host = { .context = &p, .write = capture, .cancelled = poll_stop,
                      .diagnostic = diagnose };
    int stopped = logo_run(&host);
    if (stopped != 2 || strcmp(p.output, "start\n")) {
        fprintf(stderr, "Stop: status %d, polls %u, output %s", stopped, p.polls, p.output);
        return 1;
    }
    memset(&p, 0, sizeof p);
    int completed = logo_run(&host);
    if (completed != 0 || strcmp(p.output, "start\ndone\n")) {
        fprintf(stderr, "Restart: status %d, output %s", completed, p.output);
        return 1;
    }
    memset(&p, 0, sizeof p);
    p.fail_write = true;
    int failed = logo_run(&host);
    if (failed != 1 || strcmp(p.diagnostic, "Output failed")) {
        fprintf(stderr, "Write failure: status %d, diagnostic %s", failed, p.diagnostic);
        return 1;
    }
    return 0;
}
''', encoding="ascii")
        recursion = ('to count.p :n\nif :n < 1 [output 0]\n'
                     'output 1 + count.p (:n - 1)\nend\n')
        programs = {
            "loop": 'print "start\nrepeat 300 []\nprint "done\n',
            "while": ('print "start\nmake "i 0\n'
                      'while [:i < 300] [make "i :i + 1]\nprint "done\n'),
            "forever": ('to spin\nforever [if repcount = 20 [stop]]\nend\n'
                        'print "start\nspin\nprint "done\n'),
            "recursion": recursion + 'print "start\nmake "result count.p 12\nprint "done\n',
            "output-self": (FIXTURE.parent / "pfs-ext-cancel.lgo").read_text(),
        }
        for name, program in programs.items():
            with self.subTest(program=name):
                self.source.write_text(program, encoding="ascii")
                self.generate()
                exe = self.moved / "host"
                self.build(adapter, exe)
                result = execute([exe], self.moved)
                self.assertEqual(result.returncode, 0, result.stderr.decode(errors="replace"))

    def test_item_accepts_list_word_and_numeric_inputs(self):
        self.differential((FIXTURE.parent / "item.lgo").read_bytes(),
                          "2\n003\nblue [gold]\n\nO\n2\n6\ngold\ntrue\ntrue\nfalse\ntrue\n6\n")

    def test_forever_preserves_nested_and_caller_repeat_counts(self):
        source = ('to show.count\nprint repcount\nend\n'
                  'to count.twice\nforever [\n  show.count\n  repeat 2 [show.count]\n'
                  '  if repcount = 2 [stop]\n]\nend\n'
                  'repeat 2 [count.twice show.count]\nprint repcount\n')
        self.differential(source, "1\n1\n2\n2\n1\n2\n1\n1\n1\n2\n2\n1\n2\n2\n-1\n")
        self.refusal('forever "body\n', 1, 9)

    def test_forever_reports_an_exhausted_counter_only_when_read(self):
        # Exercise the generated C's target-int check after three iterations.
        # The small REPEAT counts and the Logo arithmetic are in range throughout.
        limits = self.moved / "small-count-limit.h"
        limits.write_text('#include <limits.h>\n#undef INT_MAX\n#define INT_MAX 3\n')
        for reporter in ('print repcount', 'show.count'):
            with self.subTest(reporter=reporter):
                self.source.write_text('to show.count\n  print repcount\nend\n'
                                       'to spin\nforever [\n  make "steps :steps + 1\n'
                                       '  if :steps < 4 [show.count]\n'
                                       '  if :steps = 5 [repeat 2 [show.count]]\n'
                                       f'  if :steps = 6 [{reporter}]\n'
                                       '  if :steps = 7 [stop]\n]\nend\nmake "steps 0\nspin\n')
                program = self.generate()
                exe = self.moved / "spin"
                self.build(program, exe, "-include", limits)
                result = execute([exe], self.moved)
                self.assertEqual((result.returncode, result.stdout), (1, b"1\n2\n3\n1\n2\n"))
                where = "9:24" if reporter == "print repcount" else "2:9"
                proc = "spin" if reporter == "print repcount" else "show.count"
                self.assertEqual(result.stderr, f"{self.source}:{where}: REPCOUNT outside "
                                 f"compiled integer range in {proc}\n".encode())

    def test_item_input_and_boundary_errors(self):
        cases = (
            ('"zero "blue', "ItEm doesn't like zero as input"),
            ('[] [a b]', "ItEm doesn't like [] as input"),
            ('0.9 [a]', "ItEm doesn't like 0.9 as input"),
            ('-1 "blue', "ItEm doesn't like -1 as input"),
            ('1 []', "Too few items in []"),
            ('3 [a b]', "Too few items in []"),
            ('3 "AB', "Too few items in AB"),
            ('3 12', "Too few items in 12"),
            ('1 "', "Too few items in "),
            ('1 :unset', "ItEm doesn't like  as input"),
        )
        for inputs, cause in cases:
            with self.subTest(inputs=inputs):
                source = f'to probe\nlocal "unset\n  print ItEm {inputs}\nend\nprobe\n'
                result, oracle = self.differential(source, "", status=1)
                self.assertEqual(oracle.stderr, f"{self.source}:5: {cause} in probe\n".encode())
                self.assertEqual(result.stderr, f"{self.source}:3:9: {cause} in probe\n".encode())

    def test_n_notation_literals_and_numeric_words(self):
        large = "1" + "0" * 38
        padded = "4N" + "0" * 76 + "1"
        # The old word converter stopped dividing at 45 even for a large mantissa.
        # Use relational checks so the result cannot disappear in display rounding.
        self.differential(
            f'print 1N3\nprint -5.5n1\nprint 1n2147483648\n'
            f'print sum "1n2147483648 0\nprint sum "{padded} 0\n'
            f'print {large}n46 > 0\n'
            f'print {large}n46 < {large}n45\n'
            f'print {large}n46 = "{large}n46\n'
            f'print {large}n2147483648 = 0\n'
            f'print number? readword\n',
            "0.001\n-0.55\n0\n0\n0.4\ntrue\ntrue\ntrue\ntrue\nfalse\n", stdin=b"1n+2\n")

    def test_item_preserves_n_word_spelling_and_allows_numeric_conversion(self):
        self.differential(
            'make "label item 1 [1n2147483648]\n'
            'print :label\nprint equal? :label [x]\n'
            'print number? :label\nprint equal? :label 0\nprint sum :label 2\n',
            "1n2147483648\nfalse\ntrue\ntrue\n2\n")

    def test_item_refuses_unrepresentable_and_nonfinite_indices(self):
        for index in ('"2147483648', '"-2147483904', 'product 1e35 1e35',
                      'difference :huge :huge'):
            with self.subTest(index=index):
                source = 'make "huge product 1e35 1e35\n' + f'  print ItEm {index} "blue\n'
                result, oracle = self.differential(source, "", status=1)
                prefix = f"{self.source}:2: ".encode()
                self.assertTrue(oracle.stderr.startswith(prefix), oracle.stderr)
                cause = oracle.stderr[len(prefix):]
                self.assertTrue(cause.startswith(b"ItEm doesn't like "), cause)
                self.assertTrue(cause.endswith(b" as input\n"), cause)
                if index.startswith('"'):
                    self.assertIn(index[1:].encode(), cause)
                self.assertEqual(result.stderr, f"{self.source}:2:9: ".encode() + cause)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compiler", type=Path, required=True)
    parser.add_argument("--oracle", type=Path, required=True)
    parser.add_argument("--cc", default="cc")
    args = parser.parse_args()
    COMPILER = args.compiler.resolve()
    ORACLE = args.oracle.resolve()
    CC = shutil.which(args.cc)
    if not CC:
        parser.error("C compiler unavailable: " + args.cc)
    CC = Path(CC).resolve()
    unittest.main(argv=[__file__], verbosity=2)
