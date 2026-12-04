#!/usr/bin/env python3
"""Exercise the fixed host package through its actual command-line entry point.

Usage: python3 tests/test_package_host.py --binary build-host/logo
"""

import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import tempfile
import unittest


ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts/package_host.py"
BINARY = ROOT / "build-host/logo"
EXPECTED = {"bin/logo", "licenses/pico-logo-MIT.txt",
            "licenses/littlefs-BSD-3-Clause.txt", "licenses/tailwindcss-MIT.txt",
            "licenses/pcg-MIT.txt", "examples/hello.lgo",
            "README.md", "manifest.json"}


class PackageTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="logo-package-")
        self.addCleanup(self.temporary.cleanup)
        self.directory = Path(self.temporary.name)
        self.archive = self.directory / "host.tar.gz"
        self.invoke("build", "--binary", BINARY, "--output", self.archive)

    def invoke(self, *args, succeeds=True):
        result = subprocess.run([sys.executable, str(SCRIPT), *map(str, args)],
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                text=True, timeout=15)
        if succeeds:
            self.assertEqual(result.returncode, 0, result.stderr)
            return json.loads(result.stdout)
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertIn("package_host:", result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        return result

    def extract(self):
        self.invoke("verify", self.archive)
        output = self.directory / "extracted package"
        output.mkdir()
        with tarfile.open(self.archive, "r:gz") as archive:
            for item in archive:
                target = output / item.name
                target.parent.mkdir(parents=True, exist_ok=True)
                with archive.extractfile(item) as source:
                    target.write_bytes(source.read())
                target.chmod(item.mode)
        return output

    def mutated_archive(self, transform):
        changed = self.directory / "changed.tar.gz"
        with tarfile.open(self.archive, "r:gz") as source, tarfile.open(changed, "w:gz") as target:
            members = [(item, source.extractfile(item).read()) for item in source]
            for item, data in transform(members):
                target.addfile(item, io.BytesIO(data) if item.isfile() else None)
        return changed

    def test_exact_members_notices_hashes_and_deterministic_archive(self):
        manifest = self.invoke("verify", self.archive)
        with tarfile.open(self.archive, "r:gz") as archive:
            self.assertEqual(set(archive.getnames()), EXPECTED)
            for path, source in (("licenses/pico-logo-MIT.txt", ROOT / "LICENSE"),
                                 ("licenses/tailwindcss-MIT.txt", ROOT / "third_party/tailwindcss/LICENSE"),
                                 ("licenses/pcg-MIT.txt", ROOT / "third_party/pcg/LICENSE-MIT.txt"),
                                 ("licenses/littlefs-BSD-3-Clause.txt", ROOT / "third_party/littlefs/LICENSE.md")):
                self.assertEqual(archive.extractfile(path).read(), source.read_bytes())
            for path, expected in manifest["files"].items():
                data = archive.extractfile(path).read()
                self.assertEqual(hashlib.sha256(data).hexdigest(), expected["sha256"])
                self.assertEqual(len(data), expected["size"])
        self.assertEqual(manifest["target"]["platform"], "linux-x86_64")
        self.assertFalse(manifest["target"]["systemLibrariesBundled"])
        self.assertFalse(manifest["source"]["suppliedBinaryBuildAttested"])
        second = self.directory / "second.tar.gz"
        result = self.invoke("build", "--binary", BINARY, "--output", second)
        self.assertEqual(self.archive.read_bytes(), second.read_bytes())
        self.assertEqual(result["sha256"], hashlib.sha256(second.read_bytes()).hexdigest())

    def test_extracted_relocated_package_runs_from_an_unrelated_directory(self):
        extracted = self.extract()
        relocated = self.directory / "relocated \u03bb package"
        shutil.move(extracted, relocated)
        self.invoke("verify", relocated)
        result = subprocess.run([str(relocated / "bin/logo"),
                                 str(relocated / "examples/hello.lgo")],
                                cwd=self.directory, input="", text=True,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=10)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "Hello from Pico Logo\n")
        self.assertEqual(result.stderr, "")

    def test_archive_rejects_unapproved_member(self):
        def inject(members):
            extra = tarfile.TarInfo("logo/unreviewed-game.lgo")
            extra.size, extra.mode = 4, 0o644
            return members + [(extra, b"game")]
        self.invoke("verify", self.mutated_archive(inject), succeeds=False)

    def test_archive_rejects_modified_payload(self):
        def change(members):
            return [(item, b"X" + data[1:] if item.name == "examples/hello.lgo" else data)
                    for item, data in members]
        self.invoke("verify", self.mutated_archive(change), succeeds=False)

    def test_archive_rejects_missing_duplicate_and_symlink_members(self):
        for mutation in ("missing", "duplicate", "symlink"):
            with self.subTest(mutation=mutation):
                def change(members):
                    if mutation == "missing":
                        return members[:-1]
                    if mutation == "duplicate":
                        return members + [members[0]]
                    item, _ = members[0]
                    item.type, item.linkname, item.size = tarfile.SYMTYPE, "../../outside", 0
                    return [(item, b"")] + members[1:]
                self.invoke("verify", self.mutated_archive(change), succeeds=False)

    def test_archive_rejects_path_traversal_and_executable_mode_change(self):
        for mutation in ("traversal", "mode"):
            with self.subTest(mutation=mutation):
                def change(members):
                    for item, _ in members:
                        if item.name == "bin/logo":
                            if mutation == "traversal":
                                item.name = "../" + self.directory.name + "-outside"
                            else:
                                item.mode = 0o644
                    return members
                self.invoke("verify", self.mutated_archive(change), succeeds=False)
        self.assertFalse((self.directory.parent / (self.directory.name + "-outside")).exists())

    def test_directory_rejects_extra_file_and_empty_directory(self):
        package = self.extract()
        extra = package / "unreviewed.img"
        extra.write_bytes(b"not admitted")
        self.invoke("verify", package, succeeds=False)
        extra.unlink()
        (package / "logo").mkdir()
        self.invoke("verify", package, succeeds=False)

    def test_directory_rejects_changed_file_and_symlink(self):
        package = self.extract()
        example = package / "examples/hello.lgo"
        original = example.read_bytes()
        example.write_bytes(b"; changed\n" + original)
        self.invoke("verify", package, succeeds=False)
        example.unlink()
        example.symlink_to(ROOT / "examples/portable/hello.lgo")
        self.invoke("verify", package, succeeds=False)

    def test_manifest_cannot_authorize_extra_members_or_rewrite_notices(self):
        package = self.extract()
        notice = package / "licenses/pico-logo-MIT.txt"
        notice.write_bytes(b"Unreviewed replacement license\n")
        manifest_file = package / "manifest.json"
        manifest = json.loads(manifest_file.read_text())
        manifest["files"]["licenses/pico-logo-MIT.txt"].update(
            sha256=hashlib.sha256(notice.read_bytes()).hexdigest(), size=notice.stat().st_size)
        manifest_file.write_text(json.dumps(manifest))
        self.invoke("verify", package, succeeds=False)
        manifest["files"]["extra"] = {"sha256": "0" * 64, "size": 0, "mode": "0644"}
        manifest_file.write_text(json.dumps(manifest))
        self.invoke("verify", package, succeeds=False)

    def test_existing_output_is_preserved_and_failed_build_leaves_no_archive(self):
        before = self.archive.read_bytes()
        self.invoke("build", "--binary", BINARY, "--output", self.archive, succeeds=False)
        self.assertEqual(self.archive.read_bytes(), before)
        fake = self.directory / "not-logo"
        fake.write_bytes(b"not an ELF executable")
        failed = self.directory / "failed.tar.gz"
        self.invoke("build", "--binary", fake, "--output", failed, succeeds=False)
        self.assertFalse(failed.exists())
        self.assertEqual(sorted(p.name for p in self.directory.iterdir()), ["host.tar.gz", "not-logo"])

    def test_bad_manifest_and_nonregular_archive_return_useful_errors(self):
        package = self.extract()
        (package / "manifest.json").write_text("[]")
        self.invoke("verify", package, succeeds=False)
        fifo = self.directory / "fifo.tar.gz"
        os.mkfifo(fifo)
        self.invoke("verify", fifo, succeeds=False)


if __name__ == "__main__":
    arguments = argparse.ArgumentParser(add_help=False)
    arguments.add_argument("--binary", type=Path, default=BINARY)
    options, remaining = arguments.parse_known_args()
    BINARY = options.binary.resolve()
    unittest.main(argv=[sys.argv[0], *remaining])
