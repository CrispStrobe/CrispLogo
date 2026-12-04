#!/usr/bin/env python3
# Copyright 2026 CrispStrobe contributors. SPDX-License-Identifier: MIT
"""Exercise the PEM-to-C generator used by the Pico Plus 2 W build."""

import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

GENERATOR = Path(__file__).resolve().parents[1] / "devices/picocalc/tools/gen_ca_certs.py"


class BuilderTrustRoots(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.directory = Path(tmp.name)
        self.pem = self.directory / "explicit roots.pem"
        self.output = self.directory / "ca_certs.c"

    def embed(self, data):
        self.pem.write_bytes(data)
        return subprocess.run([sys.executable, str(GENERATOR), self.pem, self.output],
                              capture_output=True, text=True)

    def certificate(self, subject, ca=True):
        if not shutil.which("openssl"):
            self.skipTest("needs openssl to generate a temporary test certificate")
        return subprocess.run(
            ["openssl", "req", "-x509", "-newkey", "ec", "-pkeyopt",
             "ec_paramgen_curve:P-256", "-nodes", "-days", "1", "-subj",
             f"/CN={subject}", "-addext", "basicConstraints=critical,CA:" +
             ("TRUE" if ca else "FALSE"), "-keyout", str(self.directory / "key")],
            check=True, capture_output=True).stdout

    def test_two_arbitrary_ca_subjects_survive_with_original_der(self):
        certs = self.certificate("Private research root") + self.certificate("Lab root")
        result = self.embed(certs.replace(b"\n", b"\r\n"))
        self.assertEqual(result.returncode, 0, result.stderr)
        lines = self.output.read_text().splitlines()
        literals = [json.loads(line.strip().rstrip(";")) for line in lines if line.startswith('    "')]
        self.assertEqual("".join(literals), certs.decode())

    def test_reject_missing_malformed_certificates_and_keys(self):
        for data in (b"", b"-----BEGIN CERTIFICATE-----\nYWJj\n-----END CERTIFICATE-----",
                     b"-----BEGIN PRIVATE KEY-----\nYWJj\n-----END PRIVATE KEY-----"):
            with self.subTest(data=data):
                self.assertNotEqual(self.embed(data).returncode, 0)
                self.assertFalse(self.output.exists())

    def test_mixed_bundle_and_leaf_refused(self):
        ca = self.certificate("Explicit trust anchor")
        for extra in (b"private data\n", self.certificate("Service endpoint", ca=False)):
            with self.subTest(extra=extra[:20]):
                self.assertNotEqual(self.embed(ca + extra).returncode, 0)
                self.assertFalse(self.output.exists())


if __name__ == "__main__":
    unittest.main()
