#!/usr/bin/env python3
"""Exercise the shipped Linux compiler and, with LOGOC_MUSL_REPLAY, its rebuild."""
# Copyright 2026 Pico Logo fork contributors. See LICENSE (MIT).

import gzip
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
import zipfile


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/package_logoc_linux.py"
SHIPPED = ROOT / "docs/qualification/receipts/2026-12-05-logoc-linux/logoc-linux-x86_64.zip"
SOURCES = ROOT / "docs/qualification/receipts/2026-12-04-mit-source/pico-logo-example-sources.zip"


class LinuxCompilerPackageTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="logoc-linux-package-")
        self.addCleanup(temp.cleanup)
        self.work = Path(temp.name)

    def invoke(self, *args, success=True):
        result = subprocess.run([sys.executable, SCRIPT, *args], cwd=self.work,
                                capture_output=True, text=True, timeout=30)
        if success:
            self.assertEqual(result.returncode, 0, result.stderr)
        else:
            self.assertEqual(result.returncode, 1, result.stderr)
            self.assertTrue(result.stderr.strip())
            self.assertNotIn("Traceback", result.stderr)
        return result

    def test_reviewed_archive_and_permissions(self):
        self.invoke("verify", SHIPPED)
        with zipfile.ZipFile(SHIPPED) as archive:
            self.assertCountEqual(archive.namelist(), ("logoc", "LICENSE", "NOTICES.txt", "README.txt"))
            self.assertEqual(archive.read("LICENSE"), (ROOT / "LICENSE").read_bytes())
            notices = ROOT / "examples/compiler/logoc-linux-notices/NOTICES.txt"
            self.assertEqual(archive.read("NOTICES.txt"), notices.read_bytes())
            for entry in archive.infolist():
                self.assertEqual(entry.external_attr >> 16,
                                 stat.S_IFREG | (0o755 if entry.filename == "logoc" else 0o644))

    def test_published_build_records_match_receipt(self):
        release = SHIPPED.parent
        hashes = json.loads((release / "receipt.json").read_bytes())["files"]
        for name in ("members.tsv", "link.trace", "link.json", "driver.trace", "sources.json", "compile.json"):
            with self.subTest(name=name):
                self.assertEqual(hashlib.sha256((release / name).read_bytes()).hexdigest(), hashes[name])
        link_map = gzip.decompress((release / "link.map.gz").read_bytes())
        self.assertEqual(hashlib.sha256(link_map).hexdigest(), hashes["link.map"])

    @unittest.skipUnless(sys.platform == "linux" and platform.machine() == "x86_64",
                         "the packaged compiler runs on Linux x86-64")
    def test_relocated_compiler_builds_and_runs_hello(self):
        install = self.work / "install"
        with zipfile.ZipFile(SHIPPED) as archive:
            for entry in archive.infolist():
                path = Path(archive.extract(entry, install))
                path.chmod(stat.S_IMODE(entry.external_attr >> 16))
        moved = self.work / "Werkzeuge für Logo"
        install.rename(moved)
        project = self.work / "mein Logo-Projekt"
        project.mkdir()
        with zipfile.ZipFile(SOURCES) as sources:
            (project / "hello.lgo").write_bytes(sources.read("samples/hello"))
        subprocess.run([moved / "logoc", "hello.lgo", "-o", "hello.c"], cwd=project,
                       check=True, timeout=10)
        if reference := os.environ.get("LOGOC_REFERENCE"):
            subprocess.run([Path(reference).resolve(), "hello.lgo", "-o", "reference.c"],
                           cwd=project, check=True, timeout=10)
            self.assertEqual((project / "hello.c").read_bytes(), (project / "reference.c").read_bytes())
        subprocess.run(["cc", "-std=c99", "hello.c", "-lm", "-o", "hello"], cwd=project,
                       check=True, timeout=30)
        result = subprocess.run([project / "hello"], cwd=project, capture_output=True, timeout=5)
        self.assertEqual((result.returncode, result.stdout, result.stderr), (0, b"Hello from Pico Logo\n", b""))

    def test_refuses_an_extra_member(self):
        modified = self.work / "extra.zip"
        shutil.copyfile(SHIPPED, modified)
        with zipfile.ZipFile(modified, "a") as archive:
            archive.writestr("extra.txt", b"unreviewed file")
        self.invoke("verify", modified, success=False)

    def test_refuses_modified_payload_and_mode(self):
        for change in ("payload", "permissions"):
            with self.subTest(change=change):
                modified = self.work / "changed.zip"
                with zipfile.ZipFile(SHIPPED) as original, zipfile.ZipFile(modified, "w") as archive:
                    for entry in original.infolist():
                        data = original.read(entry)
                        if entry.filename == "logoc":
                            if change == "payload":
                                data = data[:-1] + bytes([data[-1] ^ 1])
                            else:
                                entry.external_attr = (stat.S_IFREG | 0o644) << 16
                        archive.writestr(entry, data)
                self.invoke("verify", modified, success=False)

    @unittest.skipUnless(os.environ.get("LOGOC_MUSL_REPLAY"), "set LOGOC_MUSL_REPLAY for a fresh build")
    def test_build_reproduces_zip_and_failed_rebuild_preserves_it(self):
        replay = Path(os.environ["LOGOC_MUSL_REPLAY"]).resolve(strict=True)
        output = self.work / "rebuilt.zip"
        self.invoke("build", "--replay", replay, "--output", output)
        self.assertEqual(output.read_bytes(), SHIPPED.read_bytes())
        self.invoke("verify", output)
        # The receipt authenticates readelf's raw bytes. The published copy
        # removes trailing whitespace from each line for Git.
        raw = (replay / "first/elf.txt").read_bytes()
        published = b"\n".join(line.rstrip(b" \t") for line in raw.split(b"\n"))
        self.assertEqual((SHIPPED.parent / "elf.txt").read_bytes(), published)
        changed = self.work / "changed replay"
        changed.mkdir()
        for item in replay.iterdir():
            if item.name != "receipt.json":
                (changed / item.name).symlink_to(item, target_is_directory=item.is_dir())
        (changed / "receipt.json").write_text("{}\n")
        self.invoke("build", "--replay", changed, "--output", output, success=False)
        self.assertEqual(output.read_bytes(), SHIPPED.read_bytes())

        # Even a correct receipt must not vouch for a changed second binary.
        shutil.copyfile(replay / "receipt.json", changed / "receipt.json")
        second = changed / "second"
        second.unlink()
        second.mkdir()
        for item in (replay / "second").iterdir():
            if item.name != "logoc":
                (second / item.name).symlink_to(item, target_is_directory=item.is_dir())
        (second / "logoc").write_bytes(b"substituted executable")
        failure = self.invoke("build", "--replay", changed, "--output", output, success=False)
        self.assertIn("second/logoc", failure.stderr)
        self.assertEqual(output.read_bytes(), SHIPPED.read_bytes())


if __name__ == "__main__":
    unittest.main()
