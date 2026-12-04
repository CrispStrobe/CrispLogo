#!/usr/bin/env python3
"""Check the exact input handed to the device restore-image builder."""

from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zipfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import package_device_image as package


# This device layout is independent of the builder's admission table.
EXPECTED = {
    "LICENSE": "LICENSE",
    "demos/graphics": "logo/demos/graphics",
    "demos/sound": "logo/demos/sound",
    "games/parcel": "logo/games/parcel",
    "network/ping": "logo/network/ping",
    "pfs": "logo/pfs",
    "samples/hello": "examples/portable/hello.lgo",
    "samples/square": "web/examples/square.lgo",
    "samples/stars": "logo/samples/stars",
    "samples/webturtle": "logo/samples/webturtle",
    "startup": "logo/startup",
    "tools/migrate": "logo/tools/migrate",
}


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
        expected = {name: (package.ROOT / source).read_bytes().replace(b"\r\n", b"\n")
                    for name, source in EXPECTED.items()}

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

    def test_source_zip_matches_reviewed_device_files(self):
        output = self.output.with_suffix(".zip")
        (self.root / "logo/games/unreviewed").write_text("unreviewed")
        package.build_source_zip(self.root, output)
        first = output.read_bytes()
        with zipfile.ZipFile(output) as archive:
            self.assertCountEqual(archive.namelist(), EXPECTED)
            for name, source in EXPECTED.items():
                self.assertEqual(archive.read(name), (self.root / source).read_bytes()
                                 .replace(b"\r\n", b"\n"))
        package.build_source_zip(self.root, output)
        self.assertEqual(first, output.read_bytes())
        (self.root / "logo/demos/sound").write_text("unreviewed")
        with self.assertRaisesRegex(ValueError, "demos/sound"):
            package.build_source_zip(self.root, output)
        self.assertEqual(first, output.read_bytes())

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


def compare_restored_image(builder, reader):
    with tempfile.TemporaryDirectory() as temporary:
        work = Path(temporary)
        image = work / "device image.img"
        subprocess.run([sys.executable, package.__file__, "--mklfsimg", builder, image], check=True)

        expected = work / "expected"
        for name, source in EXPECTED.items():
            path = expected / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes((package.ROOT / source).read_bytes().replace(b"\r\n", b"\n"))

        for path in [expected, *sorted(expected.rglob("*"))]:
            device = "/" if path == expected else "/" + path.relative_to(expected).as_posix()
            if path.is_dir():
                entries = [(b"d" if p.is_dir() else b"f") + p.name.encode() for p in path.iterdir()]
                actual = subprocess.check_output([reader, "--list", image, device])
                wanted = sorted(entries)
                found = sorted(actual.split(b"\0")[:-1])
                if found != wanted or not actual.endswith(b"\0"):
                    raise AssertionError(f"restored directory {device}: {found!r}, expected {wanted!r}")
            elif subprocess.check_output([reader, "--read", image, device]) != path.read_bytes():
                raise AssertionError(f"restored bytes differ at {device}")
        print(f"Verified all {len(EXPECTED)} files and complete restored directory listings.")


if __name__ == "__main__":
    if len(sys.argv) == 4 and sys.argv[1] == "--round-trip":
        compare_restored_image(sys.argv[2], sys.argv[3])
    else:
        unittest.main()
