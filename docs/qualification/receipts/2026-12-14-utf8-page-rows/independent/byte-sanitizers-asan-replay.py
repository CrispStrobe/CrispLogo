#!/usr/bin/env python3
"""Replay only ASan after the initial LeakSanitizer/ptrace environment refusal."""

import copy
import importlib.util
import json
import os
from pathlib import Path


base = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('byte_sanitizers', base / 'byte-sanitizers.py')
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)
previous_path = base / 'byte-sanitizers-lsan-attempt.json'
previous = json.loads(previous_path.read_text())
assert runner.sha256(Path(previous['compiler']).read_bytes()) == previous['compiler_sha256']
report = copy.deepcopy(previous)
report['runs'] = [row for row in previous['runs'] if not row['configuration'].startswith('asan-')]
assert len(report['runs']) == 12 and all(row['passed'] for row in report['runs'])
environment = {'UBSAN_OPTIONS': 'halt_on_error=1:print_stacktrace=1',
               'ASAN_OPTIONS': 'detect_leaks=0:halt_on_error=1:abort_on_error=1'}
for config in report['configurations']:
    if config['name'].startswith('asan-'):
        config['environment'] = environment
for previous_run in previous['runs']:
    if not previous_run['configuration'].startswith('asan-'):
        continue
    case = next(row for row in previous['cases'] if row['name'] == previous_run['case'])
    original_directory = Path(previous_run['build']['cwd'])
    expected = (original_directory / 'expected.stdout.bin').read_bytes()
    generated = original_directory / 'generated.c'
    assert runner.sha256(generated.read_bytes()) == case['generated_sha256']
    directory = base / 'byte-sanitizers-asan' / previous_run['case'] / previous_run['configuration']
    directory.mkdir(parents=True, exist_ok=True)
    executable = directory / 'application'
    command = previous_run['build']['command'][:-1] + [str(executable)]
    built, build_receipt = runner.run(command, directory, directory / 'build')
    row = {'case': previous_run['case'], 'configuration': previous_run['configuration'],
           'build': build_receipt, 'passed': False}
    if built.returncode == 0:
        row['executable_sha256'] = runner.sha256(executable.read_bytes())
        result, receipt = runner.run([executable], directory, directory / 'run',
                                     env={**os.environ, **environment})
        row.update({'execution': receipt, 'matches_exact_stdout': result.stdout == expected,
                    'passed': result.returncode == 0 and result.stdout == expected and not result.stderr})
        executable.unlink()
    report['runs'].append(row)
    print(row['configuration'], row['case'], 'PASS' if row['passed'] else 'FAIL', flush=True)

report['replay_script_sha256'] = runner.sha256(Path(__file__).read_bytes())
report['initial_attempt_report'] = str(previous_path)
report['initial_attempt_report_sha256'] = runner.sha256(previous_path.read_bytes())
report['leak_sanitizer_coverage'] = {
    'established': False,
    'reason': 'All initial ASan runs hit LeakSanitizer fatal refusal: LeakSanitizer does not work under ptrace.',
    'replay': 'Only leak detection is disabled; AddressSanitizer, UBSan and bounds instrumentation remain enabled.',
}
report['compiler_unchanged'] = runner.sha256(Path(previous['compiler']).read_bytes()) == previous['compiler_sha256']
report['passed_runs'] = sum(row['passed'] for row in report['runs'])
report['passed'] = report['compiler_unchanged'] and report['passed_runs'] == report['expected_runs']
(base / 'byte-sanitizers.json').write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps({key: report[key] for key in ('passed', 'passed_runs', 'expected_runs', 'compiler_sha256')}, indent=2))
raise SystemExit(0 if report['passed'] else 1)
