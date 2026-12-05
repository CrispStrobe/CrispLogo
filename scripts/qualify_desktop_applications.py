#!/usr/bin/env python3
"""Prepare a portable C99 corpus, or build and replay it on a desktop target."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import threading
import xml.etree.ElementTree as ET
import zipfile

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / 'docs/qualification/receipts/2026-12-04-mit-source/pico-logo-example-sources.zip'
FIXTURES = ROOT / 'tests/fixtures/compiler'
SVG_HOST = ROOT / 'examples/compiler/svg_host.c'
FLAGS = ['-std=c99', '-pedantic-errors', '-Wall', '-Wextra', '-Werror', '-O2']


def digest(data):
    return hashlib.sha256(data).hexdigest()


def sources():
    with zipfile.ZipFile(ARCHIVE) as reviewed:
        return {
            'hello': reviewed.read('samples/hello'),
            'squares': (ROOT / 'examples/compiler/squares.lgo').read_bytes(),
            # Same source and error position as tests/test_compiled_wasm.py.
            'runtime-error': b'print "before\nprint 1 / 0\nprint "after\n',
            'parcel': reviewed.read('games/parcel'),
        }


def write_report(path, data):
    path.write_text(json.dumps(data, indent=2, sort_keys=True) + '\n', encoding='ascii')


def prepare(compiler, output):
    programs = {}
    with tempfile.TemporaryDirectory(prefix='desktop Logo sources ') as directory:
        work = Path(directory)
        for name, source in sources().items():
            filename = name + '.lgo'
            (work / filename).write_bytes(source)
            generated = output / (name + '.c')
            subprocess.run([compiler, filename, '-o', generated], cwd=work, check=True, timeout=30)
            programs[name] = {'source': filename, 'source_sha256': digest(source),
                              'c_sha256': digest(generated.read_bytes())}
    manifest = output / 'manifest.json'
    write_report(manifest, {'compiler_sha256': digest(compiler.read_bytes()), 'programs': programs})
    print('manifest.json SHA-256', digest(manifest.read_bytes()))


def verify_inputs(inputs, expected_digest):
    fixtures = sources()
    expected_files = {name + '.c' for name in fixtures} | {'manifest.json'}
    files = list(inputs.iterdir())
    if ({p.name for p in files} != expected_files or
            any(p.is_symlink() or not p.is_file() for p in files)):
        raise ValueError(f'unexpected or missing prepared inputs in {inputs}')
    manifest_bytes = (inputs / 'manifest.json').read_bytes()
    manifest_sha = digest(manifest_bytes)
    if expected_digest is not None and manifest_sha != expected_digest:
        raise ValueError(f'prepared manifest differs from expected SHA-256: {manifest_sha}')
    manifest = json.loads(manifest_bytes)
    if set(manifest['programs']) != set(fixtures):
        raise ValueError('prepared manifest has an unexpected fixture set')
    for name, source in fixtures.items():
        expected = {'source': name + '.lgo', 'source_sha256': digest(source),
                    'c_sha256': digest((inputs / (name + '.c')).read_bytes())}
        if manifest['programs'][name] != expected:
            raise ValueError(f'{name}: source or generated C differs from manifest')
    return manifest, manifest_sha


def check_drawing(svg):
    expected = json.loads((FIXTURES / 'squares-trace.json').read_bytes())['segments']
    ns = '{http://www.w3.org/2000/svg}'
    root = ET.fromstring(svg)
    if (root.tag != ns + 'svg' or root.get('viewBox') != '0 0 640 480' or len(root) != 1 or
            root[0].tag != ns + 'g' or root[0].get('transform') != 'translate(320 240) scale(1 -1)' or
            len(root[0]) != len(expected)):
        raise ValueError('invalid fractional turtle SVG viewport, group or segment count')
    for line, ideal in zip(root[0], expected):
        actual = [float(line.attrib[k]) for k in ('x1', 'y1', 'x2', 'y2')]
        if line.tag != ns + 'line' or not all(math.isclose(a, b, rel_tol=0, abs_tol=0.0001)
                                             for a, b in zip(actual, ideal)):
            raise ValueError(f'fractional turtle segment {actual} differs from {ideal}')


def replay(executable, label, stdin, status, stdout, stderr):
    result = subprocess.run([executable], cwd=executable.parent, input=stdin.encode('ascii'),
                            capture_output=True, timeout=10)
    if result.returncode != status or result.stderr != stderr.encode('ascii'):
        raise ValueError(f'{label}: status {result.returncode}, stderr {result.stderr!r}')
    if stdout is None:
        check_drawing(result.stdout)
    elif result.stdout != stdout.encode('ascii'):
        raise ValueError(f'{label}: unexpected stdout {result.stdout!r}')
    return {'case': label, 'stdin': stdin, 'status': result.returncode,
            'stdout': result.stdout.decode('ascii'), 'stderr': result.stderr.decode('ascii')}


def replay_live_parcel(executable, case):
    replies = [word + '\r\n' for word in case['stdin'].splitlines()]
    exchanges = []
    with subprocess.Popen([executable], cwd=executable.parent, stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE) as child:
        # Blocking pipe reads work on Windows too. Reap a child that waits for
        # input before flushing its prompt, including on a failed comparison.
        timeout = threading.Timer(10, child.kill)
        timeout.start()
        try:
            for line in case['stdout'].splitlines(keepends=True):
                actual = child.stdout.readline()
                if actual != line.encode('ascii'):
                    raise ValueError(f'live parcel: expected {line!r}, received {actual!r}')
                if line.startswith('Parcel weight '):
                    if len(exchanges) >= len(replies):
                        raise ValueError('live parcel: unexpected extra prompt')
                    reply = replies[len(exchanges)]
                    child.stdin.write(reply.encode('ascii'))
                    child.stdin.flush()
                    exchanges.append({'prompt': line, 'reply': reply})
                    if len(exchanges) == len(replies):
                        child.stdin.close()
            extra, error = child.stdout.read(), child.stderr.read()
            status = child.wait()
            if len(exchanges) != len(replies) or extra or error or status:
                raise ValueError(f'live parcel: status {status}, extra stdout {extra!r}, stderr {error!r}')
        finally:
            timeout.cancel()
            timeout.join()
            if child.poll() is None:
                child.kill()
    return {'case': 'parcel-live-crlf', 'exchanges': exchanges, 'status': status,
            'stdout': case['stdout'], 'stderr': ''}


def run_applications(inputs, cc, output, expected_digest):
    manifest, manifest_sha = verify_inputs(inputs, expected_digest)
    version = subprocess.check_output([cc, '--version'], text=True, timeout=10)
    if 'clang' not in version.lower():
        raise ValueError(f'expected Clang, found {version.splitlines()[0]}')
    flags = FLAGS
    if sys.platform == 'darwin':
        sdk = subprocess.check_output(['xcrun', '--sdk', 'macosx', '--show-sdk-path'],
                                      text=True, timeout=10).strip()
        flags = [*FLAGS, '-isysroot', sdk]
    destination = output / 'relocated applications'
    destination.mkdir()
    programs = {}
    suffix = '.exe' if sys.platform == 'win32' else ''
    with tempfile.TemporaryDirectory(prefix='desktop Logo compilation ') as directory:
        for name in manifest['programs']:
            generated = inputs / (name + '.c')
            units = [generated]
            if name == 'squares':
                units = ['-DLOGO_NO_MAIN', '-include', generated, SVG_HOST]
            binary = Path(directory) / (name + suffix)
            subprocess.run([cc, *flags, *units, '-lm', '-o', binary], cwd=directory,
                           check=True, timeout=90)
            installed = destination / binary.name
            shutil.move(binary, installed)
            programs[name] = {'binary': str(installed.relative_to(output)),
                              'binary_sha256': digest(installed.read_bytes()),
                              **manifest['programs'][name]}
    observations = [
        replay(destination / ('hello' + suffix), 'hello', '', 0, 'Hello from Pico Logo\n', ''),
        replay(destination / ('runtime-error' + suffix), 'runtime-error', '', 1, 'before\n',
               "runtime-error.lgo:2:9: Can't divide by zero\n"),
        replay(destination / ('squares' + suffix), 'squares', '', 0, None, ''),
    ]
    parcel = destination / ('parcel' + suffix)
    for case in json.loads((FIXTURES / 'parcel-transcripts.json').read_bytes()):
        observations.append(replay(parcel, 'parcel-' + case['name'], case['stdin'], 0, case['stdout'], ''))
        if case['name'] == 'balanced':
            observations.append(replay_live_parcel(parcel, case))
        if case['name'] == 'invalid':
            # Text-mode stdin on the Windows CRT treats this byte as EOF.
            observations.append(replay(parcel, 'parcel-control-z', '\x1a\n', 0, case['stdout'], ''))
    write_report(output / 'report.json', {
        'cc': cc, 'cc_version': version.splitlines()[0], 'cflags': flags,
        'manifest_sha256': manifest_sha, 'compiler_sha256': manifest['compiler_sha256'],
        'svg_host_sha256': digest(SVG_HOST.read_bytes()), 'programs': programs,
        'observations': observations,
    })


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    build = commands.add_parser('prepare')
    build.add_argument('--compiler', type=Path, required=True)
    execute = commands.add_parser('run')
    execute.add_argument('--inputs', type=Path, required=True)
    execute.add_argument('--cc', required=True)
    execute.add_argument('--manifest-sha256', help='verify the manifest against the producer job digest')
    for command in (build, execute):
        command.add_argument('--output', type=Path, required=True, help='new or empty output directory')
    args = parser.parse_args()
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    if any(output.iterdir()):
        parser.error(f'output directory must be empty: {output}')
    if args.command == 'prepare':
        prepare(args.compiler.resolve(), output)
    else:
        cc = shutil.which(args.cc)
        if cc is None:
            parser.error(f'cannot find compiler: {args.cc}')
        run_applications(args.inputs.resolve(), str(Path(cc).absolute()), output, args.manifest_sha256)


if __name__ == '__main__':
    main()
