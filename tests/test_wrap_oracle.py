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
