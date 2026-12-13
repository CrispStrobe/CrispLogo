#!/usr/bin/env python3
"""Keep ACK qualification independent of the linker's temporary objects."""

from pathlib import Path
from types import SimpleNamespace
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import qualify_compact_ack as qualification


class ReachedMeasurement(Exception):
    pass


class CompactAckQualificationTests(unittest.TestCase):
    def test_missing_startup_records_specific_link_rejection(self):
        rejection = (1, b"", b"Unresolved references\n  Procedures:\n    _m_a_i_n\n  Data:\n")
        with tempfile.TemporaryDirectory() as directory, \
             patch.object(qualification, "execute", return_value=rejection) as execute:
            observed = qualification.missing_startup("ack", "em_int", Path(directory), {})
        self.assertEqual(observed, {"link_status": 1, "stderr": rejection[2].decode(),
                                    "image_created": False})
        self.assertEqual(execute.call_count, 1)

    def test_missing_startup_retains_legacy_runtime_control(self):
        with tempfile.TemporaryDirectory() as directory, \
             patch.object(qualification, "execute", return_value=(0, b"", b"")) as execute:
            observed = qualification.missing_startup("ack", "em_int", Path(directory), {})
        self.assertEqual(observed, {"link_status": 0, "runtime_status": 0,
                                    "image_created": True})
        self.assertEqual(execute.call_args.args[0], ["em_int", "bare.img"])

    def test_missing_startup_does_not_accept_unrelated_link_failures(self):
        for rejection in ((1, b"", b"compiler unavailable\n"),
                          (1, b"", b"Unresolved references\n  Procedures:\n    unexpected\n  Data:\n")):
            with self.subTest(rejection=rejection), tempfile.TemporaryDirectory() as directory, \
                 patch.object(qualification, "execute", return_value=rejection):
                with self.assertRaisesRegex(ValueError, "unexpected missing-startup"):
                    qualification.missing_startup("ack", "em_int", Path(directory), {})

    def test_measurement_builds_its_object_when_linker_keeps_intermediates_private(self):
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            args = SimpleNamespace(sdk=work / "sdk", logoc=work / "logoc",
                                   external_em=work / "external-em.py", em_int=None,
                                   qemu=None)
            module = work / "compact-console.e"
            readable_em = " mes 2,4,4\n pro $main,0\n"

            def checked(argv, cwd, env):
                tool = Path(argv[0]).name
                if tool == "ack" and "-c.e" in argv:
                    module.write_text(readable_em, encoding="ascii")
                elif tool == "ack" and "-c.o" in argv:
                    self.assertIn("-mlinux386", argv)
                    self.assertIn(module.name, argv)
                    output = work / argv[argv.index("-o") + 1]
                    output.write_bytes(b"object built explicitly for measurement")
                elif len(argv) > 1 and argv[1] == args.external_em:
                    output = work / argv[argv.index("-o") + 1]
                    output.write_bytes(bytes(40))
                elif tool == "anm":
                    # Modern external-em.py removes its own intermediates. An
                    # object must be requested before the size/symbol tools run.
                    self.assertTrue((work / argv[-1]).is_file(),
                                    "qualification relied on an object leaked by the linker")
                    self.assertEqual(module.read_text(encoding="ascii"), readable_em)
                    raise ReachedMeasurement
                return b""

            with patch.object(qualification, "checked", side_effect=checked), \
                 patch.object(qualification, "digest", return_value="source-digest"), \
                 patch.object(qualification, "execute", return_value=qualification.SUCCESS):
                with self.assertRaises(ReachedMeasurement):
                    qualification.qualify(args, work)


if __name__ == "__main__":
    unittest.main(verbosity=2)
