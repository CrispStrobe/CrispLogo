#!/usr/bin/env python3
"""Report the first compiler diagnostic for every reviewed source in the example ZIP."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
from zipfile import ZipFile

from package_device_image import FILES, ROOT

DEFAULT_ARCHIVE = ROOT / "docs/qualification/receipts/2026-12-04-mit-source/pico-logo-example-sources.zip"


def audit(compiler, archive, target="c99"):
    rows = []
    with ZipFile(archive) as bundle, tempfile.TemporaryDirectory() as name:
        directory = Path(name)
        for device_path, _, expected_digest in FILES:
            if device_path == "LICENSE":
                continue
            source = bundle.read(device_path)
            if hashlib.sha256(source).hexdigest() != expected_digest:
                raise ValueError(f"{device_path}: example ZIP differs from the reviewed source")
            path = directory / device_path
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(source)
            output = directory / ("generated.mjs" if target == "js" else "generated.c")
            result = subprocess.run([compiler, "--target", target, device_path, "-o", output], cwd=directory,
                                    capture_output=True, text=True, timeout=15)
            if result.returncode == 0 and output.is_file():
                rows.append({"source": device_path, "admitted": True})
                output.unlink()
            elif result.returncode == 1 and result.stderr.startswith(device_path + ":") and not output.exists():
                rows.append({"source": device_path, "admitted": False,
                             "diagnostic": result.stderr.strip()})
            else:
                raise RuntimeError(f"{device_path}: unexpected compiler result {result.returncode} {result.stderr}")
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compiler", type=Path, default=ROOT / "build-host/logoc")
    parser.add_argument("--archive", type=Path, default=DEFAULT_ARCHIVE)
    parser.add_argument("--target", choices=("c99", "c89", "js"), default="c99")
    args = parser.parse_args()
    print(json.dumps(audit(args.compiler.resolve(), args.archive, args.target), indent=2))
