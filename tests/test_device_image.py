#!/usr/bin/env python3
"""Check the exact input handed to the device restore-image builder."""

from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import package_device_image as package


class DeviceImageTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / "source copy"
        for _, source, _ in package.FILES:
            path = self.root / source
            path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(package.ROOT / source, path)
        self.output = Path(self.tmp.name) / "release" / "logo.img"

    def test_only_reviewed_bytes_reach_builder(self):
        intruder = self.root / "logo/games/unreviewed"
        intruder.parent.mkdir(parents=True, exist_ok=True)
        intruder.write_text("arbitrary additional program")
        expected = {name: (package.ROOT / src).read_bytes().replace(b"\r\n", b"\n")
                    for name, src, _ in package.FILES}
        self.assertEqual(set(expected), {
            "LICENSE", "demos/graphics", "demos/sound", "games/parcel", "network/ping",
            "pfs", "samples/hello", "samples/square", "samples/stars", "samples/webturtle",
            "tools/migrate",
        })

        def inspect(command, check):
            tool, stage, image = command
            self.assertTrue(check)
            self.assertEqual(tool, "mklfsimg")
            actual = {p.relative_to(stage).as_posix(): p.read_bytes()
                      for p in stage.rglob("*") if p.is_file()}
            self.assertEqual(actual, expected)
            image.write_bytes(b"image produced by verified invocation")

        license_path = self.root / "LICENSE"
        license_path.write_bytes(expected["LICENSE"].replace(b"\n", b"\r\n"))
        with patch.object(subprocess, "run", side_effect=inspect) as builder:
            package.build(self.root, "mklfsimg", self.output)
            builder.assert_called_once()
        self.assertEqual(self.output.read_bytes(), b"image produced by verified invocation")

    def test_changed_or_missing_input_preserves_previous_image(self):
        self.output.parent.mkdir()
        self.output.write_bytes(b"previous")
        source = self.root / "examples/portable/hello.lgo"
        for case in ("changed", "missing"):
            with self.subTest(case=case):
                if case == "changed":
                    source.write_text("replacement")
                else:
                    source.unlink()
                with self.assertRaisesRegex(ValueError, "hello.lgo"):
                    package.build(self.root, "must not execute", self.output)
                self.assertEqual(self.output.read_bytes(), b"previous")

    def test_partial_builder_failure_preserves_output(self):
        self.output.parent.mkdir()
        self.output.write_bytes(b"previous")

        def fail(command, check):
            command[-1].write_bytes(b"partial")
            raise subprocess.CalledProcessError(1, command)

        with patch.object(subprocess, "run", side_effect=fail):
            with self.assertRaises(subprocess.CalledProcessError):
                package.build(self.root, "mklfsimg", self.output)
        self.assertEqual(list(self.output.parent.iterdir()), [self.output])
        self.assertEqual(self.output.read_bytes(), b"previous")


if __name__ == "__main__":
    unittest.main()
