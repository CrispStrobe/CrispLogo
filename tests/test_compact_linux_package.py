#!/usr/bin/env python3
"""Check the shipped ZIP. Set COMPACT_MUSL_REPLAY to also test a fresh qualification build."""
# Copyright 2026 Pico Logo fork contributors. See LICENSE (MIT).

import hashlib
import json
import os
import platform
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
import zipfile


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/package_compact_linux.py"
SHIPPED = ROOT / "docs/qualification/receipts/2026-12-05-compact-linux/compact-console-linux-x86_64.zip"
NOTICES = ROOT / "examples/compiler/compact-linux-notices"
MEMBERS = {"compact-console", "LICENSE", "MUSL-COPYRIGHT", "README.txt"}
CONSOLE_OUTPUT = b"5\n40\n007\n9\ndone\n"


class PackageTestCase(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="compact-logo-package-")
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name)
        self.archive = self.directory / "console.zip"

    def invoke(self, *args, succeeds=True):
        result = subprocess.run([sys.executable, SCRIPT, *args], cwd=self.directory,
                                capture_output=True, text=True, timeout=30)
        if succeeds:
            self.assertEqual(result.returncode, 0, result.stderr)
        else:
            self.assertNotEqual(result.returncode, 0, result.stdout)
            self.assertNotIn("Traceback", result.stderr)
            self.assertIn("compact-console:", result.stderr)
        return result


class ShippedArchiveTests(PackageTestCase):
    def setUp(self):
        super().setUp()
        shutil.copyfile(SHIPPED, self.archive)

    def test_reviewed_members_and_modes(self):
        self.invoke("verify", self.archive)
        with zipfile.ZipFile(self.archive) as package:
            self.assertCountEqual(package.namelist(), MEMBERS)
            self.assertEqual(package.read("LICENSE"), (NOTICES / "CrispLogo-MIT.txt").read_bytes())
            self.assertEqual(package.read("MUSL-COPYRIGHT"), (NOTICES / "musl-COPYRIGHT").read_bytes())
            for entry in package.infolist():
                expected_mode = 0o755 if entry.filename == "compact-console" else 0o644
                self.assertEqual(stat.S_IMODE(entry.external_attr >> 16), expected_mode)

    @unittest.skipUnless(sys.platform == "linux" and platform.machine() == "x86_64",
                         "the application targets Linux x86-64")
    def test_shipped_application_runs_after_relocation(self):
        install = self.directory / "install"
        with zipfile.ZipFile(self.archive) as package:
            for entry in package.infolist():
                path = Path(package.extract(entry, install))
                path.chmod(stat.S_IMODE(entry.external_attr >> 16))
        moved = self.directory / "relocated Größe"
        install.rename(moved)
        result = subprocess.run([moved / "compact-console"], cwd=self.directory,
                                capture_output=True, timeout=5)
        self.assertEqual((result.returncode, result.stdout, result.stderr), (0, CONSOLE_OUTPUT, b""))

    def test_archive_refuses_an_extra_file(self):
        with zipfile.ZipFile(self.archive, "a") as package:
            package.writestr("extra.txt", b"unreviewed file")
        self.invoke("verify", self.archive, succeeds=False)

    def test_archive_refuses_changed_members_and_non_executable_mode(self):
        changes = [(member, "contents") for member in sorted(MEMBERS)]
        changes.append(("compact-console", "mode"))
        for name, change in changes:
            with self.subTest(member=name, change=change):
                modified = self.directory / "modified.zip"
                with zipfile.ZipFile(self.archive) as original, zipfile.ZipFile(modified, "w") as output:
                    for entry in original.infolist():
                        data = original.read(entry)
                        if entry.filename == name:
                            if change == "contents":
                                data = data[:-1] + bytes([data[-1] ^ 1])
                            else:
                                entry.external_attr = (stat.S_IFREG | 0o644) << 16
                        output.writestr(entry, data)
                self.invoke("verify", modified, succeeds=False)


@unittest.skipUnless(os.environ.get("COMPACT_MUSL_REPLAY"), "set COMPACT_MUSL_REPLAY to test a fresh build")
class FreshBuildTests(PackageTestCase):
    def setUp(self):
        super().setUp()
        self.replay = Path(os.environ["COMPACT_MUSL_REPLAY"]).resolve(strict=True)

    def test_fresh_build_reproduces_the_shipped_archive(self):
        self.invoke("build", "--replay", self.replay, "--output", self.archive)
        self.assertEqual(self.archive.read_bytes(), SHIPPED.read_bytes())
        self.invoke("verify", self.archive)
        with zipfile.ZipFile(self.archive) as package:
            self.assertEqual(package.read("compact-console"),
                             (self.replay / "second/relocated Größe/application").read_bytes())

    def copy_accepted_replay(self):
        replay = shutil.copytree(self.replay, self.directory / "private replay", symlinks=True)
        control = self.directory / "control.zip"
        self.invoke("build", "--replay", replay, "--output", control)
        self.assertEqual(control.read_bytes(), SHIPPED.read_bytes())
        return replay

    def test_substituted_runtime_cannot_be_approved_by_the_replay(self):
        replay = self.copy_accepted_replay()
        # Both builds and the replay's own digest agree on the replacement.
        # The release must still check the independent, reviewed input.
        gcc = shutil.which("gcc")
        if gcc:
            libgcc = subprocess.check_output([gcc, "-print-libgcc-file-name"], text=True).strip()
            replacement = Path(libgcc).read_bytes()
        else:
            replacement = (replay / "first/libc.a").read_bytes()
        for build in ("first", "second"):
            archive = replay / build / "builtins.a"
            archive.unlink()
            archive.write_bytes(replacement)
        # First keep the original receipt: the archive on disk must be read.
        failure = self.invoke("build", "--replay", replay, "--output", self.archive, succeeds=False)
        self.assertIn("builtins.a", failure.stderr)
        receipt_path = replay / "receipt.json"
        receipt = json.loads(receipt_path.read_bytes())
        receipt["inputs"]["builtins.a"] = hashlib.sha256(replacement).hexdigest()
        receipt_path.write_text(json.dumps(receipt))
        self.invoke("build", "--replay", replay, "--output", self.archive, succeeds=False)
        self.assertFalse(self.archive.exists())

    def test_rejected_rebuild_preserves_output_and_reports_bad_metadata(self):
        replay = self.copy_accepted_replay()
        receipt_path = replay / "receipt.json"
        original = receipt_path.read_bytes()
        shutil.copyfile(SHIPPED, self.archive)
        for field in ("link", "tools", "extractedMembers", "invalid JSON"):
            with self.subTest(field=field):
                receipt = json.loads(original)
                if field == "link":
                    receipt[field].append("foreign.o")
                elif field == "tools":
                    receipt[field]["lld"] = "0" * 64
                elif field == "extractedMembers":
                    receipt[field].append("unreviewed.a(foreign.o)")
                receipt_path.write_text(json.dumps(receipt) if field != "invalid JSON" else "{")
                self.invoke("build", "--replay", replay, "--output", self.archive, succeeds=False)
                self.assertEqual(self.archive.read_bytes(), SHIPPED.read_bytes())

    def test_changed_driver_trace_in_second_build_is_refused(self):
        replay = self.copy_accepted_replay()
        with (replay / "second/driver.trace").open("ab") as trace:
            trace.write(b"unreviewed compiler option\n")
        result = self.invoke("build", "--replay", replay, "--output", self.archive, succeeds=False)
        self.assertIn("driver.trace", result.stderr)
        self.assertFalse(self.archive.exists())

    def test_one_changed_second_build_is_refused(self):
        replay = self.copy_accepted_replay()
        elf = replay / "second/relocated Größe/application"
        data = elf.read_bytes()
        elf.unlink()
        elf.write_bytes(data + b"different second build")
        self.invoke("build", "--replay", replay, "--output", self.archive, succeeds=False)
        self.assertFalse(self.archive.exists())


if __name__ == "__main__":
    unittest.main()
