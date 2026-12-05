#!/usr/bin/env python3
"""Test the interpreted Parcel package on Linux x86-64 with its qualified host archive."""

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tarfile
import tempfile
import unittest
import zipfile


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from qualify_desktop_applications import replay_live_parcel


SCRIPT = ROOT / "scripts/package_parcel.py"
SOURCES = ROOT / "docs/qualification/receipts/2026-12-04-mit-source/pico-logo-example-sources.zip"
TRANSCRIPTS = ROOT / "tests/fixtures/compiler/parcel-transcripts.json"


class ParcelPackageTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="parcel-package-")
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name)
        self.cwd = self.directory / "unrelated working directory"
        self.cwd.mkdir()
        self.archive = self.directory / "parcel.zip"
        self.invoke("build", "--runtime", RUNTIME, "--output", self.archive)

    def invoke(self, *args, succeeds=True):
        result = subprocess.run([sys.executable, SCRIPT, *args], cwd=self.cwd,
                                capture_output=True, timeout=30)
        if succeeds:
            self.assertEqual(result.returncode, 0, result.stderr)
        else:
            self.assertNotEqual(result.returncode, 0, result.stdout)
            self.assertNotIn(b"Traceback", result.stderr)

    def relocated_launcher(self):
        self.invoke("verify", self.archive)
        extracted = self.directory / "extracted"
        subprocess.run(["unzip", "-q", self.archive, "-d", extracted],
                       cwd=self.cwd, check=True, timeout=15)
        moved = self.directory / "relocated Parcel λ"
        extracted.rename(moved)
        return moved / "play"

    def test_build_twice_from_relocated_runtime_and_preserve_reviewed_inputs(self):
        moved = self.cwd / "runtime λ.tar.gz"
        shutil.copyfile(RUNTIME, moved)
        other = self.cwd / "second build.zip"
        self.invoke("build", "--runtime", moved, "--output", other)
        self.assertEqual(self.archive.read_bytes(), other.read_bytes())
        self.invoke("verify", other)
        with tarfile.open(moved, "r:gz") as host, zipfile.ZipFile(other) as bundle:
            self.assertEqual(len(host.getmembers()), 8)
            expected = {"play", "parcel.lgo", "README.md", "manifest.json"}
            for item in host:
                name = "runtime/" + item.name
                expected.add(name)
                self.assertEqual(bundle.read(name), host.extractfile(item).read(), name)
                self.assertEqual(stat.S_IMODE(bundle.getinfo(name).external_attr >> 16),
                                 item.mode, name)
            self.assertCountEqual(bundle.namelist(), expected)
            with zipfile.ZipFile(SOURCES) as reviewed:
                self.assertEqual(bundle.read("parcel.lgo"), reviewed.read("games/parcel"))
            files = json.loads(bundle.read("manifest.json"))["files"]
            self.assertEqual(set(files), expected - {"manifest.json"})
            for name, record in files.items():
                data = bundle.read(name)
                mode = stat.S_IMODE(bundle.getinfo(name).external_attr >> 16)
                self.assertEqual(record["mode"], format(mode, "04o"), name)
                self.assertEqual(record["size"], len(data), name)
                self.assertEqual(record["sha256"], hashlib.sha256(data).hexdigest(), name)

    def test_all_four_transcripts_from_relocated_unix_extraction(self):
        play = self.relocated_launcher()
        cases = json.loads(TRANSCRIPTS.read_bytes())
        self.assertCountEqual([case["name"] for case in cases],
                              ["balanced", "uneven", "invalid", "eof"])
        for case in cases:
            with self.subTest(case=case["name"]):
                result = subprocess.run([play], cwd=self.cwd, input=case["stdin"].encode(),
                                        capture_output=True, timeout=10)
                self.assertEqual((result.returncode, result.stdout, result.stderr),
                                 (0, case["stdout"].encode(), b""))

    def test_launcher_interprets_edited_bundled_source_on_next_run(self):
        play = self.relocated_launcher()
        source = play.parent / "parcel.lgo"
        source.write_bytes(b'print 6 * 7\n')
        result = subprocess.run([play], cwd=self.cwd, input=b"", capture_output=True, timeout=10)
        self.assertEqual((result.returncode, result.stdout, result.stderr), (0, b"42\n", b""))

    def test_terminal_displays_prompt_before_reading_reply(self):
        play = self.relocated_launcher()
        case = next(c for c in json.loads(TRANSCRIPTS.read_bytes()) if c["name"] == "balanced")
        # Replay the same timed prompt/reply dialogue as the compiled driver.
        # That replay withholds each CRLF answer until the next prompt arrives.
        result = replay_live_parcel(play, case)
        self.assertEqual(len(result["exchanges"]), 4)

    def test_rejects_changed_source_runtime_mode_and_extra_member(self):
        for mutation in ("parcel.lgo", "runtime/bin/logo", "play mode", "extra"):
            with self.subTest(mutation=mutation):
                changed = self.directory / "changed.zip"
                with zipfile.ZipFile(self.archive) as src, zipfile.ZipFile(changed, "w") as dst:
                    for info in src.infolist():
                        data = src.read(info)
                        if info.filename == mutation:
                            data += b"!"
                        if mutation == "play mode" and info.filename == "play":
                            info.external_attr = (stat.S_IFREG | 0o644) << 16
                        dst.writestr(info, data)
                    if mutation == "extra":
                        dst.writestr("unlisted.lgo", b"print 42\n")
                self.invoke("verify", changed, succeeds=False)

    def test_valid_build_preserves_existing_output_including_its_runtime(self):
        runtime = self.directory / "qualified-host.tar.gz"
        copy = RUNTIME.read_bytes()
        runtime.write_bytes(copy)
        existing = self.directory / "notes.zip"
        existing.write_bytes(b"keep this file")
        for output in (existing, runtime):
            with self.subTest(output=output.name):
                original = output.read_bytes()
                self.invoke("build", "--runtime", runtime, "--output", output, succeeds=False)
                self.assertEqual(output.read_bytes(), original)
                self.assertEqual(runtime.read_bytes(), copy)

    def test_rejects_tampered_runtime_and_preserves_existing_output(self):
        changed = self.directory / "modified-runtime.tar.gz"
        # Changing the qualified archive's gzip timestamp preserves its tar
        # payload and ELF. The admission check must bind the supplied bytes.
        runtime = bytearray(RUNTIME.read_bytes())
        runtime[4] ^= 1
        changed.write_bytes(runtime)
        fresh = self.directory / "failed.zip"
        self.invoke("build", "--runtime", changed, "--output", fresh, succeeds=False)
        self.assertFalse(fresh.exists())
        original = self.archive.read_bytes()
        self.invoke("build", "--runtime", changed, "--output", self.archive, succeeds=False)
        self.assertEqual(self.archive.read_bytes(), original)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--runtime", required=True, type=Path)
    options, remaining = parser.parse_known_args()
    RUNTIME = options.runtime.resolve()
    unittest.main(argv=[sys.argv[0], *remaining])
