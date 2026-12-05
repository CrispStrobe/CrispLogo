"""Check the audit's distinction between compiler input, extraction and device bytes."""
import io
import json
from pathlib import Path
import sys
import tarfile
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from pico_link_inputs import inventory


class LinkInputs(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="logo link ")
        self.addCleanup(tmp.cleanup)
        self.build = Path(tmp.name)
        self.sdk = self.build.parent / (self.build.name + "-sdk")
        self.tools = self.build.parent / (self.build.name + "-tools")
        self.archive = self.tools / "libc.a"
        self.obj = self.build / "hello.o"
        self.map = self.build / "logo_pico.elf.map"
        (self.build / "compile_commands.json").write_text(json.dumps([{
            "directory": str(self.build), "output": "hello.o", "file": str(self.sdk / "hello.c")}]))
        with tarfile.open(self.build / "logo_pico.link.tar", "w") as tar:
            for path in (self.obj, self.archive):
                file = tarfile.TarInfo("repro/" + path.as_posix().lstrip("/"))
                file.size = 1
                tar.addfile(file, io.BytesIO(b"x"))
        (self.build / "logo_pico.extract.tsv").write_text(
            "reference\textracted\tsymbol\n" +
            "".join(f"hello.o\t{self.archive}({s}.o)\t{s}\n" for s in ("used", "discarded")))
        self.map.write_text("10000000 10000000 8 4 hello.o:(.text)\n"
                            f"10000008 10000008 4 4 {self.archive}(used.o):(.text)\n"
                            f"25 25 f 1 {self.archive}(discarded.o):(.debug_info)\n")

    def test_debug_offsets_excluded_and_archive_reference_preserved(self):
        rows = inventory(self.build, self.sdk, self.tools)
        self.assertEqual(rows["build/hello.o"]["source"], "sdk/hello.c")
        self.assertEqual(rows["build/hello.o"]["mapped_section_bytes"], 8)
        members = rows["toolchain/libc.a"]["extracted"]
        self.assertEqual([r["mapped_section_bytes"] for r in members], [0, 4])
        self.assertEqual(members[1]["reference"], "build/hello.o")

    def test_archive_member_referrer_can_appear_later_but_must_be_extracted(self):
        trace = self.build / "logo_pico.extract.tsv"
        original = trace.read_text()
        forward = original.replace("hello.o\t", f"{self.archive}(discarded.o)\t", 1)
        trace.write_text(forward)
        members = inventory(self.build, self.sdk, self.tools)["toolchain/libc.a"]["extracted"]
        self.assertEqual(members[1]["reference"], "toolchain/libc.a(discarded.o)")
        trace.write_text(forward.replace("discarded.o)\t", "unknown.o)\t", 1))
        with self.assertRaisesRegex(ValueError, "archive referrer was not extracted"):
            inventory(self.build, self.sdk, self.tools)

    def test_map_and_extraction_trace_must_agree(self):
        with self.map.open("a") as stream:
            stream.write(f"1000000c 1000000c 4 4 {self.archive}(extra.o):(.text)\n")
        with self.assertRaisesRegex(ValueError, "absent from recorded"):
            inventory(self.build, self.sdk, self.tools)

    def test_unclassified_input_rejected(self):
        with self.map.open("a") as stream:
            stream.write("20000000 10000010 4 4 /unknown/source.o:(.data)\n")
        with self.assertRaisesRegex(ValueError, "input outside"):
            inventory(self.build, self.sdk, self.tools)


if __name__ == "__main__":
    unittest.main()
