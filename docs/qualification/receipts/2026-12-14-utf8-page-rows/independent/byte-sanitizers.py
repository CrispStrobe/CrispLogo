#!/usr/bin/env python3
"""Focused exact-byte/sanitizer replay for the CL11.18 FIRST/ITEM correction."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import time


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def run(command, cwd, prefix, *, env=None):
    start = time.monotonic()
    result = subprocess.run([str(x) for x in command], cwd=cwd,
                            stdin=subprocess.DEVNULL, capture_output=True,
                            timeout=60, env=env)
    prefix.with_suffix('.stdout.bin').write_bytes(result.stdout)
    prefix.with_suffix('.stderr.bin').write_bytes(result.stderr)
    return result, {
        'command': [str(x) for x in command], 'cwd': str(cwd),
        'exit_status': result.returncode, 'seconds': round(time.monotonic() - start, 3),
        'stdout_bytes': len(result.stdout), 'stdout_sha256': sha256(result.stdout),
        'stderr_bytes': len(result.stderr), 'stderr_sha256': sha256(result.stderr),
        'stdout_file': str(prefix.with_suffix('.stdout.bin')),
        'stderr_file': str(prefix.with_suffix('.stderr.bin')),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo', type=Path, required=True)
    parser.add_argument('--compiler', type=Path, required=True)
    parser.add_argument('--oracle', type=Path, required=True)
    parser.add_argument('--source-ref', required=True)
    parser.add_argument('--cc', default='cc')
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    repo, compiler, oracle, out = (p.resolve() for p in
                                 (args.repo, args.compiler, args.oracle, args.out))
    cc = Path(shutil.which(args.cc)).resolve()
    out.mkdir(parents=True, exist_ok=True)

    def git(*command):
        return subprocess.check_output(['git', *command], cwd=repo).decode().strip()

    source_commit = git('rev-parse', args.source_ref + '^{commit}')
    source_tree = git('rev-parse', args.source_ref + '^{tree}')
    local_commit, local_tree = git('rev-parse', 'HEAD'), git('rev-parse', 'HEAD^{tree}')
    assert local_tree == source_tree, (local_tree, source_tree)
    compiler_hash = sha256(compiler.read_bytes())
    report = {
        'purpose': 'Focused B130/CL11.18 byte selection and page ownership checks; not a full suite or fuzz campaign.',
        'source_commit': source_commit, 'source_tree': source_tree,
        'local_commit': local_commit, 'local_tree': local_tree,
        'compiler': str(compiler), 'compiler_sha256': compiler_hash,
        'oracle': str(oracle), 'oracle_sha256': sha256(oracle.read_bytes()),
        'cc': str(cc),
        'cc_version': subprocess.check_output([str(cc), '--version']).decode().splitlines()[0],
        'script_sha256': sha256(Path(__file__).read_bytes()),
        'heap_limit_bytes': 4096,
        'cases': [], 'configurations': [], 'runs': [],
    }

    cases = []
    for name in ('utf8-word', 'pfs-script'):
        base = 'tests/fixtures/compiler/' + name
        source = (repo / (base + '.lgo')).read_bytes()
        expected = (repo / (base + '.stdout')).read_bytes()
        # Prove these exact test inputs/transcripts belong to the requested tree.
        assert source == subprocess.check_output(['git', 'show', source_commit + ':' + base + '.lgo'], cwd=repo)
        assert expected == subprocess.check_output(['git', 'show', source_commit + ':' + base + '.stdout'], cwd=repo)
        cases.append((name, source, expected))
    long_word = b'\xc3\xa9' * 120
    cases.extend([
        ('bare-first', b'print first "|\xc3\xa4|\n', b'\xc3\n'),
        ('bare-item', b'print item 2 "|\xc3\xa4|\n', b'\xa4\n'),
        ('long-first', b'print first "|' + long_word + b'|\n', b'\xc3\n'),
        ('long-item', b'make "s "|' + long_word + b'|\nprint item 240 :s\n', b'\xa9\n'),
    ])

    failed = False
    for name, source, expected in cases:
        directory = out / name
        directory.mkdir(exist_ok=True)
        path, generated = directory / 'input.lgo', directory / 'generated.c'
        path.write_bytes(source)
        (directory / 'expected.stdout.bin').write_bytes(expected)
        oracle_result, oracle_receipt = run([oracle, path], directory, directory / 'interpreter')
        compiled, compile_receipt = run([compiler, path, '-o', generated], directory, directory / 'logoc')
        admitted = compiled.returncode == 0 and generated.is_file()
        matches = oracle_result.returncode == 0 and oracle_result.stdout == expected and not oracle_result.stderr
        record = {
            'name': name, 'source_sha256': sha256(source),
            'maximum_physical_line_bytes': max(map(len, source.splitlines())),
            'expected_stdout_bytes': len(expected), 'expected_stdout_sha256': sha256(expected),
            'oracle': oracle_receipt, 'oracle_matches_expected': matches,
            'logoc': compile_receipt,
        }
        failed |= not admitted or not matches
        if admitted:
            emitted = generated.read_bytes()
            record.update({
                'generated_sha256': sha256(emitted),
                'defines_readword': b'#define LOGO_READWORD 1\n' in emitted,
                'defines_bounded_heap': b'#define LOGO_COMPUTED_LISTS 1\n' in emitted,
            })
            failed |= record['defines_readword'] or not record['defines_bounded_heap']
        report['cases'].append(record)

    common = ['-std=c99', '-pedantic-errors', '-Wall', '-Wextra', '-Werror',
              '-O1', '-g1', '-DLOGO_LIST_HEAP_BYTES=4096',
              '-fno-sanitize-recover=all', '-fno-omit-frame-pointer']
    environment = {
        'UBSAN_OPTIONS': 'halt_on_error=1:print_stacktrace=1',
        'ASAN_OPTIONS': 'detect_leaks=1:halt_on_error=1:abort_on_error=1',
    }
    for sanitizers in ('undefined,bounds', 'address,undefined,bounds'):
        for char_mode in ('signed', 'unsigned'):
            label = ('asan-ubsan-bounds' if sanitizers.startswith('address') else 'ubsan-bounds') + '-' + char_mode
            flags = common + ['-fsanitize=' + sanitizers, '-f' + char_mode + '-char']
            report['configurations'].append({'name': label, 'flags': flags, 'environment': environment})
            for name, _, expected in cases:
                directory = out / name
                generated, executable = directory / 'generated.c', directory / label
                if not generated.exists():
                    continue
                built, build_receipt = run([cc, *flags, generated, '-lm', '-o', executable],
                                           directory, directory / (label + '-build'))
                record = {'case': name, 'configuration': label, 'build': build_receipt}
                if built.returncode == 0:
                    record['executable_sha256'] = sha256(executable.read_bytes())
                    result, run_receipt = run([executable], directory, directory / (label + '-run'),
                                              env={**os.environ, **environment})
                    record.update({'execution': run_receipt,
                                   'matches_exact_stdout': result.stdout == expected,
                                   'passed': result.returncode == 0 and result.stdout == expected and not result.stderr})
                    executable.unlink()
                else:
                    record['passed'] = False
                report['runs'].append(record)
                failed |= not record['passed']
                print(label, name, 'PASS' if record['passed'] else 'FAIL', flush=True)

    report['compiler_unchanged'] = compiler_hash == sha256(compiler.read_bytes())
    report['passed_runs'] = sum(record['passed'] for record in report['runs'])
    report['expected_runs'] = len(cases) * len(report['configurations'])
    report['passed'] = (not failed and report['compiler_unchanged'] and
                        report['passed_runs'] == report['expected_runs'])
    (out.parent / 'byte-sanitizers.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({key: report[key] for key in ('passed', 'passed_runs', 'expected_runs',
                                                  'compiler_sha256', 'source_commit', 'source_tree')}, indent=2))
    return 0 if report['passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
