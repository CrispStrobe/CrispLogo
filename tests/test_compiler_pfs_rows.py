#!/usr/bin/env python3
"""Qualify the unchanged PFS row helpers against the interpreter and native C99."""

import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
import zipfile


ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests/fixtures/compiler"
ARCHIVE = ROOT / "docs/qualification/receipts/2026-12-04-mit-source/pico-logo-example-sources.zip"
VECTORS = b"\n; Qualification vectors\n"


def row_helpers():
    return (FIXTURES / "pfs-rows.lgo").read_bytes().split(VECTORS, 1)[0]


def row_boundaries():
    return json.loads((FIXTURES / "pfs-rows-boundaries.json").read_text(encoding="ascii"))


def joined(directory, name):
    return (b"" if directory == b"/" else directory) + b"/" + name


def row(directory, name, *, folder):
    # Independent byte specification of the public row format, including its
    # intentionally raw attributes and the directory's displayed final slash.
    target = joined(directory, name)
    if folder:
        return (b'<li class="entry dir"><span class=badge>DIR</span><a href=' +
                target + b"/>" + name + b"/</a></li>")
    return (b"<li class=entry><span class=badge>FILE</span><a href=" + target +
            b">" + name + b"</a><button class=delete data-f=" + name +
            b" type=button>Delete</button></li>")


class PfsRowTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory(prefix="Logo PFS rows ")
        self.addCleanup(directory.cleanup)
        self.cwd = Path(directory.name)
        self.moved = self.cwd / "relocated"
        self.moved.mkdir()
        self.binaries = {}

    def execute(self, args, *, data=None, cwd=None, env=None):
        return subprocess.run(args, cwd=cwd or self.cwd, capture_output=True,
                              input=data, stdin=subprocess.DEVNULL if data is None else None,
                              env=env, check=False, timeout=15)

    def build(self, source):
        if source in self.binaries:
            return self.binaries[source]
        index = len(self.binaries)
        c_path = self.moved / f"rows-{index}.c"
        generated = self.execute([COMPILER, "rows.lgo", "-o", c_path])
        self.assertEqual(generated.returncode, 0, generated.stderr)
        app = self.moved / f"rows-{index}"
        linked = self.execute([CC, "-std=c99", "-pedantic-errors", "-Wall", "-Wextra", "-Werror",
                               "-O2", "-DLOGO_LIST_HEAP_BYTES=4096", c_path, "-lm", "-o", app])
        self.assertEqual(linked.returncode, 0, linked.stderr)
        c_path.unlink()
        self.binaries[source] = app
        return app

    def differential(self, source, expected, *, data=None, status=0, diagnostic=None):
        (self.cwd / "rows.lgo").write_bytes(source)
        oracle = self.execute([ORACLE, "rows.lgo"], data=data)
        app = self.build(source)
        (self.cwd / "rows.lgo").unlink()
        compiled = self.execute([app], cwd=self.moved, data=data, env={**os.environ, "PATH": ""})
        for result in (oracle, compiled):
            self.assertEqual((result.returncode, result.stdout), (status, expected), result.stderr)
        if diagnostic:
            cause = diagnostic["cause"].encode("ascii") + b"\n"
            # The interpreter reports the top-level invocation; generated C99
            # identifies the original reporter inside the unchanged helper.
            self.assertEqual(oracle.stderr, f"rows.lgo:{len(source.splitlines())}: ".encode() + cause)
            position = f"rows.lgo:{diagnostic['line']}:{diagnostic['column']}: ".encode()
            self.assertEqual(compiled.stderr, position + cause)
        else:
            self.assertEqual((oracle.stderr, compiled.stderr), (b"", b""))
        return compiled, oracle

    def test_archived_helpers_and_retained_rows_under_a_four_kib_heap(self):
        with zipfile.ZipFile(ARCHIVE) as archive:
            original = archive.read("pfs")
        self.assertEqual(original, (ROOT / "logo/pfs").read_bytes())
        source = (FIXTURES / "pfs-rows.lgo").read_bytes()
        for name in (b"pfs.join", b"pfs.direntry", b"pfs.fileentry"):
            start = original.index(b"to " + name + b" ")
            helper, end, _ = original[start:].partition(b"\nend\n")
            self.assertTrue(end)
            self.assertIn(helper + end, source)
        expected = (FIXTURES / "pfs-rows.stdout").read_bytes()
        self.assertEqual(len(expected.splitlines()), 25)
        # The fixture retains rows after changing their source variables,
        # dropping their container, 200 later row calls and nested-call GC.
        # Their cumulative allocation is far larger than the fixed 4 KiB heap.
        self.differential(source, expected)

    def test_readword_inputs_preserve_empty_numeric_and_raw_bytes(self):
        source = row_helpers() + b'''\nmake "dir readword
make "name readword
print pfs.join :dir :name
print pfs.direntry :dir :name
print pfs.fileentry :dir :name
'''
        for directory, name in (
                (b"/", b"file"), (b"/sd", b"file"), (b"/007", b"001"),
                (b"", b""), (b"/", b""), (b"/sd/", b""),
                (b"/a b&c", b'q"u<o>t&e'), (b"/raw", b"\x81\t\xff")):
            with self.subTest(directory=directory, name=name):
                expected = b"\n".join((joined(directory, name), row(directory, name, folder=True),
                                        row(directory, name, folder=False))) + b"\n"
                self.differential(source, expected, data=directory + b"\r\n" + name + b"\r\n")

    def test_separate_row_word_and_link_element_boundaries(self):
        cases = row_boundaries()
        self.assertEqual(len(cases), 12)
        for case in cases:
            with self.subTest(case=case["name"]):
                source = row_helpers() + b"\n" + case["tail"].encode("ascii")
                self.differential(source, case["stdout"].encode("ascii"),
                                  data=case["stdin"].encode("ascii"), status=case["status"],
                                  diagnostic=case.get("diagnostic"))

    def test_recorded_row_bounds_follow_the_independent_byte_formula(self):
        # N is the name length. At root directory/file rows use 71+2N and
        # 120+3N bytes. A non-root directory adds its own byte length D.
        # These limits are distinct from the 255-byte inner HTTP.ELEMENT.
        for case in row_boundaries():
            directory, name = case["stdin"].encode("ascii").splitlines()
            folder = case["name"].startswith("pfs-dir-")
            overhead, multiplicity = (71, 2) if folder else (120, 3)
            length = overhead + multiplicity * len(name) + (0 if directory == b"/" else len(directory))
            expected = row(directory, name, folder=folder)
            self.assertEqual(len(expected), length)
            if case["name"].endswith(("root-limit", "word-limit")):
                self.assertEqual(length, 255)
                self.assertEqual(case["stdout"].encode("ascii"), expected + b"\n")
            elif case["name"].endswith("word-overflow"):
                self.assertEqual(length, 256)
            elif case["name"].endswith("root-overflow"):
                self.assertEqual(length, 255 + multiplicity)
            elif case["name"].endswith("link-limit"):
                self.assertEqual(len(case["stdout"].encode("ascii")), 256)

    def test_join_and_directory_suffix_word_bounds_precede_markup(self):
        setup = row_helpers() + b'\nmake "dir readword\nmake "name readword\n'
        join_source = setup + b"print pfs.join :dir :name\n"
        row_source = setup + b"print pfs.direntry :dir :name\n"
        for directory, name, column in ((b"/", b"n" * 254, 29), (b"/ab", b"n" * 251, 49)):
            with self.subTest(directory=directory):
                path = joined(directory, name)
                self.assertEqual(len(path), 255)
                data = directory + b"\n" + name + b"\n"
                self.differential(join_source, path + b"\n", data=data)
                # The path fits, but the folder's extra '/' fails in the
                # first WORD, before any HTTP.ELEMENT is evaluated.
                self.differential(row_source, b"", data=data, status=1,
                                  diagnostic={"line": 7, "column": 21,
                                              "cause": "Out of space in pfs.direntry"})
                overflow = directory + b"\n" + name + b"n\n"
                for source in (join_source, row_source):
                    self.differential(source, b"", data=overflow, status=1,
                                      diagnostic={"line": 3, "column": column,
                                                  "cause": "Out of space in pfs.join"})

    def test_delete_button_has_its_own_element_boundary(self):
        # The raw button is 56+N bytes. In the complete file helper, the link
        # reaches its limit before this button can; test the reporter directly.
        source = b'print (http.element "button "Delete "class "delete "data-f readword "type "button)\n'
        name = b"n" * 199
        expected = b"<button class=delete data-f=" + name + b" type=button>Delete</button>"
        self.assertEqual(len(expected), 255)
        self.differential(source, expected + b"\n", data=name + b"\n")
        self.differential(source, b"", data=name + b"n\n", status=1,
                          diagnostic={"line": 1, "column": 8, "cause": "File http.element is too big"})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compiler", type=Path, required=True)
    parser.add_argument("--oracle", type=Path, required=True)
    parser.add_argument("--cc", default=os.environ.get("CC", "cc"))
    args, extra = parser.parse_known_args()
    COMPILER, ORACLE = args.compiler.resolve(), args.oracle.resolve()
    CC = shutil.which(args.cc)
    if not CC:
        parser.error("C compiler unavailable: " + args.cc)
    unittest.main(argv=[__file__, *extra], verbosity=2)
