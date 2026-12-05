#!/usr/bin/env python3
"""Qualify compact Logo C89 applications on ACK's 16-bit DOS target."""

import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from qualify_compact_ack import FIXTURES, RANGE_FAILURE, SUCCESS, checked, digest, execute, verify
from qualify_compact_cpm import load_map


def build_case(args, work, stem, env):
    source = work / (stem + ".lgo")
    generated = source.with_suffix(".c")
    module = source.with_suffix(".e")
    image = source.with_suffix(".com")
    obj = source.with_suffix(".out")
    flat = work / "from-map.com"
    ack = args.sdk / "bin/ack"

    shutil.copyfile(FIXTURES / source.name, source)
    checked([args.logoc, "--target", "c89", source.name, "-o", generated.name], work, env)
    checked([ack, "-mem22", "-c.e", generated.name], work, env)
    verify(module.read_bytes().splitlines()[0].strip(), b"mes 2,2,2", "EM22 module header")
    checked([sys.executable, args.ack_source / "scripts/external-em.py", "--ack", ack,
             "--model", "em22", "--runtime", "c", "--target", "msdos86",
             "-o", image.name, module.name], work, env)
    direct = work / "direct.com"
    checked([ack, "-mmsdos86", "-o", direct.name, generated.name], work, env)
    verify(digest(direct), digest(image), "direct C89 build matches the explicit EM22 link")

    # The linked ACK object retains its map. Bind it to the DOS image before
    # using its section addresses to report the static single-segment layout.
    checked([ack, "-mmsdos86", "-.c", "-c.out", "-o", obj.name, module.name], work, env)
    checked([args.sdk / "bin/aslod", obj.name, flat.name], work, env)
    verify(digest(flat), digest(image), "DOS .COM matches independently flattened link")
    sections, symbols = load_map(args.sdk, obj, image, work, env)
    verify(symbols["begtext"], 0x100, "DOS .COM entry offset after the 256-byte PSP")
    verify(symbols["begbss"], sections[3][0], "BSS follows the loaded bytes")
    if symbols["endbss"] + 128 > 0xfffe:
        raise ValueError("image exceeds the DOS startup's 128-byte margin below initial SP")
    return image, {
        "sha256": {p.suffix[1:]: digest(p) for p in (source, generated, module, image)},
        "direct_c89_com_sha256": digest(direct),
        "com_bytes": image.stat().st_size,
        "sections": {name: {"base": base, "size": size} for name, (base, size) in
                     zip(("text", "rom", "data", "bss"), sections)},
        "static_end_exclusive": symbols["endbss"],
        "segment_bytes_after_bss": 0x10000 - symbols["endbss"],
    }


def run_case(dosbox, launcher, image, cpu, expected, env):
    # Each mount starts empty. In particular, RESULT.BIN must be created by
    # this execution of the launcher's INT 21h AH=4Dh, including on errors.
    guest = image.parent / cpu
    guest.mkdir()
    shutil.copyfile(image, guest / "TEST.COM")
    shutil.copyfile(launcher, guest / "RUNNER.COM")
    config = guest / "dosbox.conf"
    config.write_text(f"[sdl]\nfullscreen=false\noutput=surface\n"
                      f"[cpu]\ncore=normal\ncputype={cpu}\ncycles=max\n"
                      "[mixer]\nnosound=true\n[midi]\nmididevice=none\n", encoding="ascii")
    command = [dosbox, "-fastlaunch", "-conf", config, "-c", "mount c .", "-c", "c:",
               "-c", "config -get cpu cputype > CPU.TXT", "-c", "config -get cpu core > CORE.TXT",
               "-c", "RUNNER.COM", "-c", "exit"]
    subprocess.run(command, cwd=guest, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                   stderr=subprocess.DEVNULL, timeout=30, check=True)
    verify((guest / "CPU.TXT").read_bytes(), cpu.encode("ascii") + b"\r\n", "DOSBox-X CPU model")
    verify((guest / "CORE.TXT").read_bytes(), b"normal\r\n", "DOSBox-X CPU core")
    status, out, err = expected
    result = (guest / "RESULT.BIN").read_bytes()
    stdout = (guest / "STDOUT.TXT").read_bytes()
    stderr = (guest / "STDERR.TXT").read_bytes()
    verify(result, bytes((status, 0)), "guest exit code and termination type")
    verify(stdout, out.replace(b"\n", b"\r\n"), "DOS stdout")
    verify(stderr, err.replace(b"\n", b"\r\n"), "DOS stderr")
    verify(digest(guest / "TEST.COM"), digest(image), "relocated DOS image")
    return {"core": "normal", "cputype": cpu, "termination_word_hex": result.hex(),
            "stdout": stdout.decode("ascii"), "stderr": stderr.decode("ascii")}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("logoc", "sdk", "ack-source", "dosbox"):
        parser.add_argument("--" + name, required=True, type=lambda p: Path(p).resolve())
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    report = {"target": "msdos86", "format": "DOS .COM", "cases": {}}
    with tempfile.TemporaryDirectory(prefix="logo-dos-") as directory:
        root = Path(directory)
        launcher = root / "RUNNER.COM"
        source = args.ack_source / "tests/occam/dos-runner.s"
        ack = args.sdk / "bin/ack"
        env = dict(os.environ, ACKDIR=str(args.sdk), SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy")
        env.pop("ACKFE", None)  # Use the SDK's installed frontend descriptor on both C89 routes.
        checked([ack, "-mmsdos86", "-o", launcher, source], root, env)
        code, out, err = execute([args.dosbox, "-version"], root, env)
        version = next((s for s in (out + err).decode().splitlines()
                        if s.startswith("DOSBox-X version ")), None)
        if code not in (0, 1) or not version:
            raise ValueError("expected DOSBox-X for 8086, 80186 and 286 CPU selection")
        report["dosbox_version"] = version
        report["tool_sha256"] = {name: digest(path) for name, path in (
            ("logoc", args.logoc), ("ack", ack), ("external_em", args.ack_source / "scripts/external-em.py"),
            ("dosbox_x", args.dosbox), ("launcher_source", source), ("launcher_com", launcher))}
        manifest = args.sdk / "SOURCE.json"
        if manifest.is_file():
            identity = json.loads(manifest.read_text(encoding="utf-8"))
            report["sdk"] = {key: identity[key] for key in ("repository", "revision", "sourceTree", "host")}
        for stem, expected in (("compact-console", SUCCESS), ("compact-range-failure", RANGE_FAILURE)):
            work = root / stem
            work.mkdir()
            image, case = build_case(args, work, stem, env)
            case["runs"] = [run_case(args.dosbox, launcher, image, cpu, expected, env)
                            for cpu in ("8086", "80186", "286")]
            report["cases"][stem] = case
    data = json.dumps(report, indent=2, sort_keys=True) + "\n"
    if args.report:
        args.report.write_text(data, encoding="ascii")
    else:
        sys.stdout.write(data)


if __name__ == "__main__":
    main()
