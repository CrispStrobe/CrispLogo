#!/usr/bin/env python3
"""Build the fork's PicoCalc restore image from the reviewed text files below."""

import argparse
import hashlib
from pathlib import Path
import subprocess
import tempfile
import zipfile


ROOT = Path(__file__).resolve().parents[1]

# Device path, repository source, SHA-256 of the reviewed LF text.
# Packaging never enumerates logo/ or the checkout to select content.
FILES = (
    ("LICENSE", "LICENSE", "56797e8f6e7dc62df3b6478ec470142b00fe3e20ace88c51f7ecbef77845a28e"),
    ("demos/graphics", "logo/demos/graphics", "70e0b9681a642895fcc12fd6fac495e065c1ab34d3a43dff361bed911875635b"),
    ("demos/sound", "logo/demos/sound", "4aa8f6784b8cc71ac3589b8c13a3aafdb2d27f07cc79956faefe6adb4f0f9c4c"),
    ("games/parcel", "logo/games/parcel", "243910342533ee7cc2f1bddab50938f620d29e9d22e475fc7792a68630183c1f"),
    ("network/ping", "logo/network/ping", "b79a8ec615b73895335dc59140e79c622d3fa72ad4b1a3232f37ed518b2099ac"),
    ("pfs", "logo/pfs", "0367a02178d1c1c0b7b9b5950aeede8bdf73c6c606426a572df6e1a5e899f75b"),
    ("samples/hello", "examples/portable/hello.lgo", "41f6d76d095c9356e13188c4ce887915c12e4956cf5939e87f75a31221ae3883"),
    ("samples/square", "web/examples/square.lgo", "d33fc5b67c544b4b3ac78432968b34addc821949f8fa4e799c941f4e7f392c79"),
    ("samples/stars", "logo/samples/stars", "bccfe825fe66a53b8c037feb55eddc50d1a4592287be2d8ba2113bd5b306671e"),
    ("samples/webturtle", "logo/samples/webturtle", "7216f22eab05a89e4bffc4c8d73c8cbde36c2835cd9c4ee43a08158fef1ca5c5"),
    ("startup", "logo/startup", "97019a7bcac0f2d469ce3223b5c9de85443573639693ce3bf695a7bb54f344ff"),
    ("tools/migrate", "logo/tools/migrate", "68529da0a9f06d10e8552514d70e0b5dface5d00b2057e9844a80fdbd4d84ea4"),
)


def stage_files(root, stage):
    root = root.resolve()
    stage.mkdir()
    for name, source, digest in FILES:
        path = root / source
        if path.resolve() != path or not path.is_file():
            raise ValueError(f"missing regular source file: {source}")
        # Git's autocrlf may have expanded the admitted text in this checkout.
        data = path.read_bytes().replace(b"\r\n", b"\n")
        if hashlib.sha256(data).hexdigest() != digest:
            raise ValueError(f"source differs from reviewed file: {source}")
        target = stage / name
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("xb") as out:
            out.write(data)


def build(root, tool, output):
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as temporary:
        stage = Path(temporary) / "contents"
        image = Path(temporary) / "logo.img"
        stage_files(root, stage)
        subprocess.run([tool, stage, image], check=True)
        image.replace(output)


def build_source_zip(root, output):
    """Archive the same reviewed text as the restore image, without a build tool."""
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as temporary:
        stage = Path(temporary) / "contents"
        artifact = Path(temporary) / "sources.zip"
        stage_files(root, stage)
        with zipfile.ZipFile(artifact, "x") as archive:
            for name, _, _ in FILES:
                # Fixed DOS epoch and stored members make the ZIP reproducible.
                entry = zipfile.ZipInfo(name)
                entry.create_system = 3
                entry.external_attr = 0o100644 << 16
                archive.writestr(entry, (stage / name).read_bytes())
        artifact.replace(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    formats = parser.add_mutually_exclusive_group(required=True)
    formats.add_argument("--source-zip", action="store_true", help="package reviewed MIT Logo sources")
    formats.add_argument("--mklfsimg", type=Path, help="built mklfsimg executable")
    parser.add_argument("output", type=Path, help="destination archive or image")
    args = parser.parse_args()
    try:
        if args.source_zip:
            build_source_zip(ROOT, args.output)
        else:
            build(ROOT, args.mklfsimg.resolve(), args.output)
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"device image: {exc}\n")
    print(f"{args.output}: {len(FILES)} reviewed files")


if __name__ == "__main__":
    main()
