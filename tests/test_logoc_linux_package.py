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
QUALIFY = ROOT / "scripts/qualify_logoc_linux_package.py"
SHIPPED = ROOT / "docs/qualification/receipts/2026-12-14-logoc-linux/logoc-linux-x86_64.zip"
HISTORICAL = ROOT / "docs/qualification/receipts/2026-12-05-logoc-linux/logoc-linux-x86_64.zip"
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

    def test_historical_archive_requires_its_explicit_release(self):
        self.invoke("verify", HISTORICAL, "--release", "2026-12-05")
        self.invoke("verify", HISTORICAL, success=False)
        self.invoke("verify", SHIPPED, "--release", "2026-12-05", success=False)

    def relocated_compiler(self):
        install = self.work / "install"
        with zipfile.ZipFile(SHIPPED) as archive:
            for entry in archive.infolist():
                path = Path(archive.extract(entry, install))
                path.chmod(stat.S_IMODE(entry.external_attr >> 16))
        moved = self.work / "Werkzeuge für Logo"
        install.rename(moved)
        self.assertFalse(install.exists())
        return moved / "logoc"

    @unittest.skipUnless(sys.platform == "linux" and platform.machine() == "x86_64",
                         "the packaged compiler runs on Linux x86-64")
    def test_relocated_compiler_builds_and_runs_hello(self):
        compiler = self.relocated_compiler()
        project = self.work / "mein Logo-Projekt"
        project.mkdir()
        with zipfile.ZipFile(SOURCES) as sources:
            (project / "hello.lgo").write_bytes(sources.read("samples/hello"))
        subprocess.run([compiler, "hello.lgo", "-o", "hello.c"], cwd=project,
                       check=True, timeout=10)
        if reference := os.environ.get("LOGOC_REFERENCE"):
            subprocess.run([Path(reference).resolve(), "hello.lgo", "-o", "reference.c"],
                           cwd=project, check=True, timeout=10)
            self.assertEqual((project / "hello.c").read_bytes(), (project / "reference.c").read_bytes())
        subprocess.run(["cc", "-std=c99", "hello.c", "-lm", "-o", "hello"], cwd=project,
                       check=True, timeout=30)
        result = subprocess.run([project / "hello"], cwd=project, capture_output=True, timeout=5)
        self.assertEqual((result.returncode, result.stdout, result.stderr), (0, b"Hello from Pico Logo\n", b""))

    @unittest.skipUnless(sys.platform == "linux" and platform.machine() == "x86_64",
                         "the packaged compiler runs on Linux x86-64")
    def test_relocated_compiler_emits_and_runs_mcs51(self):
        compiler = self.relocated_compiler()
        project = self.work / "MCS-51 project"
        project.mkdir()
        source = project / "program.lgo"
        source.write_bytes(b'to check :value\n'
                           b'  ifelse :value = 7 [print "mcs51-ok stop] [print "bad]\n'
                           b'end\ncheck 7\n')
        subprocess.run([compiler, "--target", "mcs51", source.name, "-o", "program.c"],
                       cwd=project, check=True, timeout=10)
        previous = (project / "program.c").read_bytes()
        if reference := os.environ.get("LOGOC_REFERENCE"):
            subprocess.run([Path(reference).resolve(), "--target", "mcs51", source.name,
                            "-o", "reference.c"], cwd=project, check=True, timeout=10)
            self.assertEqual(previous, (project / "reference.c").read_bytes())
        subprocess.run(["cc", "-std=c99", "-pedantic-errors", "-Wall", "-Wextra", "-Werror",
                        "program.c", "-o", "program"], cwd=project, check=True, timeout=30)
        result = subprocess.run([project / "program"], cwd=project, capture_output=True, timeout=5)
        self.assertEqual((result.returncode, result.stdout, result.stderr), (0, b"mcs51-ok\n", b""))
        source.write_bytes(b"print 7\n")
        result = subprocess.run([compiler, "--target", "mcs51", source.name, "-o", "program.c"],
                                cwd=project, capture_output=True, timeout=10)
        self.assertEqual((result.returncode, result.stdout, result.stderr),
                         (1, b"", b"program.lgo:1:1: MCS-51 PRINT requires a literal word\n"))
        self.assertEqual((project / "program.c").read_bytes(), previous)

    @unittest.skipUnless(sys.platform == "linux" and platform.machine() == "x86_64",
                         "the packaged compiler runs on Linux x86-64")
    @unittest.skipUnless(os.environ.get("LOGOC_REFERENCE") and os.environ.get("LOGO_ORACLE"),
                         "set LOGOC_REFERENCE and LOGO_ORACLE for independent package acceptance")
    def test_current_source_corpus_and_native_profiles(self):
        output = Path(os.environ.get("LOGOC_PACKAGE_REPORT", self.work / "acceptance.json")).resolve()
        result = subprocess.run([sys.executable, QUALIFY, "--archive", SHIPPED,
                                 "--reference", Path(os.environ["LOGOC_REFERENCE"]).resolve(),
                                 "--oracle", Path(os.environ["LOGO_ORACLE"]).resolve(), "--output", output],
                                cwd=self.work, capture_output=True, text=True, timeout=120)
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(output.read_text())
        self.assertTrue(report["passed"])
        self.assertEqual(len(report["matrix"]), 33)
        self.assertEqual(report["admitted"], {"c89": 0, "c99": 5, "js": 4})
        self.assertEqual({row["target"] for row in report["applications"]}, {"c89", "c99", "mcs51"})

    def test_failed_qualification_preserves_existing_receipt(self):
        output = self.work / "acceptance.json"
        output.write_bytes(b"previous receipt\n")
        result = subprocess.run([sys.executable, QUALIFY, "--archive", self.work / "missing.zip",
                                 "--reference", self.work / "missing-reference",
                                 "--oracle", self.work / "missing-oracle", "--output", output],
                                cwd=self.work, capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("logoc package qualification:", result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        self.assertEqual(output.read_bytes(), b"previous receipt\n")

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
