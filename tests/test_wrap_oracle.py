#!/usr/bin/env python3
"""Replay the reference viewport on the file interpreter with PicoCalc graphics."""

from pathlib import Path
import difflib
import subprocess
import sys

fixture = Path(__file__).parent / "fixtures" / "compiler" / "wrap-viewport.lgo"
with fixture.open("rb") as source:
    result = subprocess.run([sys.argv[1]], stdin=source, capture_output=True,
                            text=True, check=True, timeout=15)

expected = fixture.with_suffix(".trace").read_text()
if result.stderr or result.stdout != expected:
    sys.stderr.write(result.stderr)
    sys.stderr.writelines(difflib.unified_diff(expected.splitlines(True),
                                              result.stdout.splitlines(True),
                                              "expected", "PicoCalc canvas"))
    sys.exit(1)

# The replay path draws the supplied continuous vector through the board's own
# rasteriser. WINDOW clips its overhang, WRAP paints it on the opposite edge.
for mode, wanted in [("window", "ink 160 319 319 8\n"),
                     ("wrap", "ink 160 0 2 8\nink 160 319 319 8\n")]:
    replay = subprocess.run([sys.argv[1], "--raster"], text=True, capture_output=True,
                            input=f"line 0 0 1 0 4\r\nclear\n{mode}\nline 159 0 162 0 8",
                            check=True, timeout=15)
    if replay.stderr or replay.stdout != wanted:
        sys.exit(f"{mode} replay: {replay!r}")

for bad in ("line 0 0 162 0", "line 0 0 1 nan 7", "line 0 0 1 2 256",
            "line 0 0 1000000000 0 7", "wrap extra", "bogus", "wrap\0bad"):
    replay = subprocess.run([sys.argv[1], "--raster"], text=True, capture_output=True,
                            input=f"window\n{bad}\n", timeout=15)
    if replay.returncode != 1 or replay.stdout or "line 2" not in replay.stderr:
        sys.exit(f"invalid record accepted or misreported: {bad!r}: {replay!r}")
