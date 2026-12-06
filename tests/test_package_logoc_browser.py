#!/usr/bin/env python3
"""Check that the logoc browser package verifier refuses altered packages.

Usage: tests/test_package_logoc_browser.py --package dist/logoc-browser.tar.gz
"""

import argparse
import json
import os
from pathlib import Path
import shutil
import sys
import tarfile
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import package_logoc_browser as package  # noqa: E402

ARCHIVE = None


class LogocPackageTest(unittest.TestCase):
    def setUp(self):
        self.work = Path(tempfile.mkdtemp())
        self.tree = self.work / "package"
        self.tree.mkdir()
        with tarfile.open(ARCHIVE) as archive:
            for item in archive:
                target = self.tree / item.name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(archive.extractfile(item).read())
                os.chmod(target, 0o644)

    def tearDown(self):
        shutil.rmtree(self.work)

    def test_archive_and_unpacked_tree_verify(self):
        self.assertEqual(package.verify(ARCHIVE)["product"], "logoc-browser")
        self.assertEqual(package.verify(self.tree)["product"], "logoc-browser")

    def test_changed_wasm_is_refused(self):
        wasm = self.tree / "compiler/logoc.wasm"
        data = bytearray(wasm.read_bytes())
        data[-1] ^= 1
        wasm.write_bytes(data)
        with self.assertRaisesRegex(ValueError, "build output identity"):
            package.verify(self.tree)

    def test_extra_or_missing_members_are_refused(self):
        (self.tree / "compiler/extra.mjs").write_text("export {};\n")
        with self.assertRaisesRegex(ValueError, "unexpected package member"):
            package.verify(self.tree)
        (self.tree / "compiler/extra.mjs").unlink()
        (self.tree / "licenses/musl-MIT.txt").unlink()
        with self.assertRaisesRegex(ValueError, "allowlist"):
            package.verify(self.tree)

    def test_rewritten_receipt_without_manifest_is_refused(self):
        receipt_path = self.tree / "compiler/build.json"
        receipt = json.loads(receipt_path.read_text())
        receipt["linkFlags"].append("-sALLOW_MEMORY_GROWTH=1")
        receipt_path.write_text(json.dumps(receipt))
        with self.assertRaisesRegex(ValueError, "build receipt"):
            package.verify(self.tree)

    def test_manifest_and_build_must_name_the_same_source(self):
        manifest_path = self.tree / "manifest.json"
        manifest = json.loads(manifest_path.read_text())
        revision = manifest["source"]["revision"]
        manifest["source"]["revision"] = ("1" if revision[0] == "0" else "0") + revision[1:]
        manifest_path.write_text(json.dumps(manifest))
        with self.assertRaisesRegex(ValueError, "source differs from the build receipt"):
            package.verify(self.tree)

    def test_worker_entry_point_edits_are_refused(self):
        worker = self.tree / "compiler/compiler-worker.mjs"
        worker.write_bytes(worker.read_bytes() + b"\n")
        with self.assertRaisesRegex(ValueError, "digest, size or mode"):
            package.verify(self.tree)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--package", type=Path, required=True)
    args, rest = parser.parse_known_args()
    ARCHIVE = args.package.resolve()
    unittest.main(argv=[sys.argv[0], *rest])
