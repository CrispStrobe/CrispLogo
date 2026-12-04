#!/usr/bin/env python3
"""Build a drawing outside the checkout and verify its Logo-coordinate geometry."""
import argparse
import json
import os
from pathlib import Path
from subprocess import run
import tempfile
import unittest
import xml.etree.ElementTree as ET
import zipfile

ROOT = Path(__file__).resolve().parents[1]
SQUARES = ROOT / "examples/compiler/squares.lgo"
GEOMETRY = json.loads((ROOT / "tests/fixtures/compiler/squares-trace.json").read_text())

RESET = json.loads((ROOT / "tests/fixtures/compiler/turtle-reset.json").read_text())
ARCHIVE = ROOT / "docs/qualification/receipts/2026-12-04-mit-source/pico-logo-example-sources.zip"


class DrawingTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory(prefix="Logo drawing ")
        self.addCleanup(work.cleanup)
        self.cwd = Path(work.name)

    def execute(self, *args):
        return run(args, cwd=self.cwd, capture_output=True, timeout=10)

    def generate(self, source):
        program = self.cwd / "draw.lgo"
        program.write_text(source)
        result = self.execute(COMPILER, program, "-o", "draw.c")
        self.assertEqual(result.returncode, 0, result.stderr)
        program.unlink()

    def application(self, host=None):
        args = ("draw.c",) if host is None else ("-DLOGO_NO_MAIN", "-include", "draw.c", host)
        exe = self.cwd / "draw"
        result = self.execute(CC, "-std=c99", "-pedantic-errors", "-O2", *args, "-lm", "-o", exe)
        self.assertEqual(result.returncode, 0, result.stderr)
        return self.execute(exe)

    def assert_svg(self, expected_segments, console=b""):
        run_svg = self.application(ROOT / "examples/compiler/svg_host.c")
        self.assertEqual((run_svg.returncode, run_svg.stderr), (0, console))
        svg = ET.fromstring(run_svg.stdout)
        group = svg.find("{http://www.w3.org/2000/svg}g")
        self.assertEqual(group.attrib["transform"], "translate(320 240) scale(1 -1)")
        self.assertEqual(len(group), len(expected_segments))
        for line, expected in zip(group, expected_segments):
            self.assertEqual(line.tag, "{http://www.w3.org/2000/svg}line")
            for attr, coordinate in zip(("x1", "y1", "x2", "y2"), expected):
                self.assertAlmostEqual(float(line.attrib[attr]), coordinate, delta=0.0001)

    def test_relocated_svg_and_observable_pose(self):
        self.generate(SQUARES.read_text())
        self.assert_svg(GEOMETRY["segments"])
        adapter = self.cwd / "pose.c"
        adapter.write_text("""
static LogoTurtleEvent last;
static bool observe(void *ctx, const LogoTurtleEvent *e) {
    (void)ctx;
    last = *e;
    return true;
}
int main(void) {
    LogoHost host = {.turtle = observe};
    int status = logo_run(&host);
    printf("%d %.9g %.9g %.9g %d\\n", last.kind == LOGO_POSE,
           last.x2, last.y2, last.heading, last.pen_down);
    return status;
}
""")
        pose_run = self.application(adapter)
        self.assertEqual((pose_run.returncode, pose_run.stderr), (0, b""))
        last_is_pose, x, y, heading, down = map(float, pose_run.stdout.split())
        self.assertEqual((last_is_pose, down), (1, GEOMETRY["pen_down"]))
        for actual, expected in zip((x, y, heading), GEOMETRY["pose"]):
            self.assertAlmostEqual(actual, expected, delta=0.0001)

    def test_unchanged_shipped_square(self):
        with zipfile.ZipFile(ARCHIVE) as reviewed:
            source = reviewed.read("samples/square").decode("ascii")
        self.generate(source)
        self.assert_svg([[0, 0, 0, 80], [0, 80, 80, 80], [80, 80, 80, 0], [80, 0, 0, 0]],
                        b"Square complete\n")

    def test_clear_visibility_and_pen_state(self):
        self.generate("\n".join(RESET["instructions"]) + "\n")
        self.assert_svg(RESET["visible_segments"])
        adapter = self.cwd / "trace.c"
        adapter.write_text(r"""
static bool trace(void *ctx, const LogoTurtleEvent *e) {
    (void)ctx;
    switch (e->kind) {
    case LOGO_CLEAR:
        puts("[\"clear\"]");
        break;
    case LOGO_LINE:
        printf("[\"line\",%.9g,%.9g,%.9g,%.9g]\n", e->x1, e->y1, e->x2, e->y2);
        break;
    case LOGO_POSE:
        printf("[\"pose\",%.9g,%.9g,%.9g,%s]\n", e->x2, e->y2, e->heading,
               e->visible ? "true" : "false");
        break;
    default:
        return false;
    }
    return true;
}
int main(void) {
    LogoHost host = {.turtle = trace};
    return logo_run(&host);
}
""")
        traced = self.application(adapter)
        self.assertEqual((traced.returncode, traced.stderr), (0, b""))
        self.assertEqual([json.loads(event) for event in traced.stdout.splitlines()],
                         RESET["events"])

    def test_turtle_capability_and_rejection(self):
        adapter = self.cwd / "refuse.c"
        adapter.write_text("""
static bool write_out(void *ctx, const char *s, size_t size) {
    (void)ctx; return fwrite(s, 1, size, stdout) == size;
}
static bool refuse(void *ctx, const LogoTurtleEvent *e) {
    (void)ctx; (void)e; return false;
}
static void error(void *ctx, const char *file, unsigned line, unsigned column,
                  const char *msg) {
    (void)ctx; fprintf(stderr, "%s:%u:%u: %s", file, line, column, msg);
}
int main(void) {
    LogoHost host = {.write = write_out, .diagnostic = error, .turtle = refuse};
    return logo_run(&host);
}
""")
        for instruction in ("back -2", "cs", "ht", "st"):
            with self.subTest(instruction=instruction):
                self.generate(f'print "before\n{instruction}\nprint "after\n')
                absent = self.application()
                self.assertEqual((absent.returncode, absent.stdout), (1, b"before\n"))
                self.assertIn(b"draw.lgo:2:1: Turtle host unavailable", absent.stderr)
                rejected = self.application(adapter)
                self.assertEqual((rejected.returncode, rejected.stdout), (1, b"before\n"))
                self.assertIn(b"draw.lgo:2:1: Turtle host rejected event", rejected.stderr)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compiler", type=Path, required=True)
    parser.add_argument("--cc", default=os.environ.get("CC", "cc"))
    args = parser.parse_args()
    COMPILER = args.compiler.resolve()
    CC = args.cc
    unittest.main(argv=[__file__], verbosity=2)
