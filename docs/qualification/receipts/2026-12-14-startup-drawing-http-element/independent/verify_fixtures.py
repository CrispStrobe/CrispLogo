#!/usr/bin/env python3
"""Independently specify markup transcripts and verify unchanged archived helpers."""
import json
import os
from pathlib import Path
import sys
import zipfile
from independent_probe import run, sha

root = Path(sys.argv[1]).resolve()
scratch = Path(__file__).resolve().parent
fixture_root = root / 'tests/fixtures/compiler'
compiler = root / 'build-host/logoc'
oracle = root / 'build-host/logo'
report = {'compiler_sha256': sha(compiler.read_bytes()), 'oracle_sha256': sha(oracle.read_bytes()),
          'fixtures': {}, 'helper_boundaries': [], 'passed': True}

# Each line is derived from the fixture's expressions and raw-markup contract,
# without loading its checked-in .stdout as the oracle.
http_expected = b'\n'.join([
    b'<h1>Hi</h1>',
    b'<h1>Pico Logo Turtle</h1>',
    b'<a href=/a>Parent directory</a>',
    b'<p><a href=/left>left</a></p>',
    b'<odd name data key=two words title=say "hi"><b>& raw</b></odd name>',
    b'<007 id=001>009</007>',
    b'<></>',
    b'< =></>',
    b'<p>a [b c] [] "007 001</p>',
    b'<p> x </p>',
    b'<p>7 -2.5</p>',
    b'<x a=0 b=1 c=2 d=3 e=4 f=5 g=6>y</x>',
    b'<i>x</i>suffix',
    b'<tag id=008>007 [nested 3]</tag>',
    b'ABCD',
    b'<b>007</b>',
    b'<a>old</a> tail',
    b'<a>old</a>',
]) + b'\n'


def parent(path):
    head = path[:path.rfind('/') + 1]
    return head[:-1] if len(head) > 1 else '/'


def navigation(path):
    if path == '/':
        return ''
    return '<nav class=toolbar><a href=' + parent(path) + '>Parent directory</a></nav>'


parent_expected = '0\n\n'
parent_expected += ''.join(navigation(path) + '\n' for path in
                           ['/a', '/a/b', '/a/b/', 'foo/bar', '', '//', '/a//b', '/a/b//'])
parent_expected += '1\n' + (navigation('/sd/one') + '\n') * 2
parent_expected += (navigation('/alpha/beta') + '\n') * 2
parent_expected = parent_expected.encode('ascii')

archive_path = root / 'docs/qualification/receipts/2026-12-04-mit-source/pico-logo-example-sources.zip'
with zipfile.ZipFile(archive_path) as archive:
    original = archive.read('pfs')
assert original == (root / 'logo/pfs').read_bytes()
helpers = []
for name in ['pfs.trim', 'pfs.parent', 'pfs.parentlink']:
    start = original.index(('to ' + name + ' ').encode('ascii'))
    helper, end, _ = original[start:].partition(b'\nend\n')
    assert end
    helpers.append(helper + end)
report['archived_helpers'] = [{'name': name, 'sha256': sha(helper),
                                'bytes': len(helper),
                                'unchanged_in_fixture': helper in (fixture_root / 'pfs-parentlink.lgo').read_bytes()}
                               for name, helper in zip(['pfs.trim', 'pfs.parent', 'pfs.parentlink'], helpers)]
assert all(x['unchanged_in_fixture'] for x in report['archived_helpers'])


def qualify(name, source, expected, stdin=b'', status=0, error=''):
    cwd = scratch / name
    cwd.mkdir(exist_ok=True)
    path, generated, executable = cwd / 'probe.lgo', cwd / 'probe.c', cwd / 'probe'
    path.write_bytes(source)
    (cwd / 'probe.stdin').write_bytes(stdin)
    (cwd / 'expected.stdout').write_bytes(expected)
    item = {'source_sha256': sha(source), 'expected_sha256': sha(expected),
            'expected_status': status, 'expected_error': error,
            'expected_stdout_latin1': expected.decode('latin1')}
    item['oracle'] = run([oracle, path], cwd, stdin)
    item['compile'] = run([compiler, path, '-o', generated], cwd)
    assert item['compile']['status'] == 0, item
    item['generated_sha256'] = sha(generated.read_bytes())
    item['build'] = run(['cc', '-std=c99', '-pedantic-errors', '-Wall', '-Wextra', '-Werror',
                         '-O2', '-DLOGO_LIST_HEAP_BYTES=4096', generated, '-lm', '-o', executable], cwd)
    assert item['build']['status'] == 0, item
    item['native'] = run([executable], cwd, stdin, env={**os.environ, 'PATH': ''})
    item['passed'] = all(x['status'] == status and x['stdout_latin1'].encode('latin1') == expected and
                         (x['stderr_latin1'].endswith(': ' + error + '\n') if error else not x['stderr_latin1'])
                         for x in [item['oracle'], item['native']])
    return item


for name, expected in [('http-element', http_expected), ('pfs-parentlink', parent_expected)]:
    source = (fixture_root / (name + '.lgo')).read_bytes()
    item = qualify('fixture-' + name, source, expected)
    item['independent_expected_matches_checked_in'] = expected == (fixture_root / (name + '.stdout')).read_bytes()
    item['passed'] &= item['independent_expected_matches_checked_in']
    report['fixtures'][name] = item
    report['passed'] &= item['passed']

helper_source = b'\n'.join(helpers)
for parent_length in [201, 202]:
    path = '/' + 'p' * (parent_length - 1) + '/child'
    expected = (navigation(path) + '\n').encode('ascii') if parent_length == 201 else b''
    assert len(navigation(path)) == 54 + parent_length
    item = qualify('parent-boundary-' + str(parent_length),
                   helper_source + b'print pfs.parentlink readword\n', expected,
                   path.encode('ascii') + b'\n', 0 if parent_length == 201 else 1,
                   '' if parent_length == 201 else 'Out of space in pfs.parentlink')
    item['parent_path_bytes'] = parent_length
    item['navigation_word_bytes'] = 54 + parent_length
    report['helper_boundaries'].append(item)
    report['passed'] &= item['passed']

(scratch / 'fixture-review.json').write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps({'passed': report['passed'],
                  'fixtures': {name: item['passed'] for name, item in report['fixtures'].items()},
                  'helper_boundaries': {item['parent_path_bytes']: item['passed'] for item in report['helper_boundaries']}}))
sys.exit(0 if report['passed'] else 1)
