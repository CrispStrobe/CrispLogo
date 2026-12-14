#!/usr/bin/env python3
"""Independent CL11.17 semantic vectors; all artifacts stay in this scratch tree."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys


def sha(data):
    return hashlib.sha256(data).hexdigest()


def cases():
    out = []

    def add(name, source, expected=b'', status=0, error='', stdin=b''):
        out.append(dict(name=name, source=source.encode('ascii') if isinstance(source, str) else source,
                        expected=expected.encode('latin1') if isinstance(expected, str) else expected,
                        status=status, error=error, stdin=stdin))

    add('empty-shapes', '''print http.element "a []
print http.element " []
print (http.element " " " " )
print http.element "| | "| |
print http.element "x [[] [a []] []]
print http.element "x (list " [] (list [] " ) " )
''', '<a></a>\n<></>\n< =></>\n< > </ >\n<x>[] [a []] []</x>\n<x> [] [[] ] </x>\n')
    add('raw-and-numeric-words', '''print (http.element "007 "0003 "1n0 "-0)
print http.element "x [007 -0 1n0]
print http.element "x (list 7 1.25)
print (http.element "x "|<raw>&| "k "|a=b| "k "|<q>"v|)
print http.element "b http.element "a "|raw<&>|
''', '<007 1n0=-0>0003</007>\n<x>007 -0 1n0</x>\n<x>7 1.25</x>\n<x k=a=b k=<q>"v><raw>&</x>\n<b><a>raw<&></a></b>\n')
    names = [(f'k{i}', f'v{i}') for i in range(1, 8)]
    add('seven-attribute-pairs', 'print (http.element "t "x ' +
        ' '.join('"' + k + ' "' + v for k, v in names) + ')\n',
        '<t' + ''.join(' ' + k + '=' + v for k, v in names) + '>x</t>\n')

    prefix = 'to seen :label :value\n  print :label\n  output :value\nend\n'
    for name, expr, printed, error in [
        ('zero-inputs', '(HtTp.ElEmEnT)', '', 'Not enough inputs to HtTp.ElEmEnT'),
        ('one-invalid-input', '(HtTp.ElEmEnT seen "tag 1)', 'tag\n', 'Not enough inputs to HtTp.ElEmEnT'),
        ('tag-before-content-and-odd', '(HtTp.ElEmEnT seen "tag 1 seen "body 2 seen "name [])',
         'tag\nbody\nname\n', "HtTp.ElEmEnT doesn't like 1 as input"),
        ('content-before-odd', '(HtTp.ElEmEnT seen "tag "t seen "body 2 seen "name [])',
         'tag\nbody\nname\n', "HtTp.ElEmEnT doesn't like 2 as input"),
        ('odd-before-attribute-type', '(HtTp.ElEmEnT seen "tag "t seen "body "x seen "name [])',
         'tag\nbody\nname\n', 'Not enough inputs to HtTp.ElEmEnT'),
        ('attribute-name-before-value', '(HtTp.ElEmEnT seen "tag "t seen "body "x seen "name [] seen "value 2)',
         'tag\nbody\nname\nvalue\n', "HtTp.ElEmEnT doesn't like [] as input"),
        ('numeric-attribute-value', '(HtTp.ElEmEnT "t "x "k seen "value 2)',
         'value\n', "HtTp.ElEmEnT doesn't like 2 as input"),
        ('unset-tag', '(HtTp.ElEmEnT :unset [] "k "v)', '', "HtTp.ElEmEnT doesn't like  as input"),
        ('unset-content', '(HtTp.ElEmEnT "t :unset "k "v)', '', "HtTp.ElEmEnT doesn't like  as input"),
        ('unset-attribute', '(HtTp.ElEmEnT "t [] "k :unset)', '', "HtTp.ElEmEnT doesn't like  as input"),
    ]:
        add(name, prefix + 'to probe\n  local "unset\n  print ' + expr + '\nend\nprobe\n',
            printed, 1, error + ' in probe')

    add('attribute-validation-before-overflow',
        'print (HtTp.ElEmEnT readword " "k 2)\n', b'', 1,
        "HtTp.ElEmEnT doesn't like 2 as input", b'x' * 125 + b'\n')
    for name, source, word, expected in [
        ('body-255', 'print HtTp.ElEmEnT "x readword\n', b'c' * 248, b'<x>' + b'c' * 248 + b'</x>\n'),
        ('empty-tag-255', 'print HtTp.ElEmEnT " readword\n', b'c' * 250, b'<>' + b'c' * 250 + b'</>\n'),
        ('tag-255', 'print HtTp.ElEmEnT readword []\n', b't' * 125, b'<' + b't' * 125 + b'></' + b't' * 125 + b'>\n'),
        ('attribute-255', 'print (HtTp.ElEmEnT "x [] "k readword)\n', b'v' * 245,
         b'<x k=' + b'v' * 245 + b'></x>\n'),
        ('list-body-255', 'print HtTp.ElEmEnT "x (list readword [])\n', b'l' * 245,
         b'<x>' + b'l' * 245 + b' []</x>\n'),
        ('empty-word-spacing-255', 'print HtTp.ElEmEnT "x (list readword " )\n', b'l' * 247,
         b'<x>' + b'l' * 247 + b' </x>\n'),
    ]:
        assert len(expected) == 256, name
        add(name, source, expected, stdin=word + b'\n')
        if name != 'tag-255':
            add(name.replace('255', '256'), source, b'', 1,
                'File HtTp.ElEmEnT is too big', word + b'x\n')
    add('tag-256', 'print HtTp.ElEmEnT readword "x\n', b'', 1,
        'File HtTp.ElEmEnT is too big', b't' * 125 + b'\n')

    add('blank-tag', 'print http.element readword []\n', '<></>\n', stdin=b'\n')
    add('eof-tag', 'print http.element readword []\n', b'', 1,
        "http.element doesn't like [] as input")
    add('blank-and-eof-body', 'print http.element "x readword\nprint http.element "x readword\n',
        '<x></x>\n<x></x>\n', stdin=b'\n')
    byte_values = bytes(b for b in range(1, 256) if b not in (10, 13))
    add('all-non-line-ending-bytes', 'repeat 253 [print http.element "x readword]\n',
        b''.join(b'<x>' + bytes([b]) + b'</x>\n' for b in byte_values),
        stdin=b''.join(bytes([b, 10]) for b in byte_values))
    add('all-word-inputs-retain-bytes',
        'make "tag readword\nmake "body readword\nmake "key readword\nmake "value readword\n'
        'make "held (http.element :tag :body :key :value)\n'
        'repeat 200 [make "trash lput repcount []]\nprint :held\n',
        b'<\xff \x81==\xfe><&>\x80 \t&<"</\xff>\n',
        stdin=b'\xff\n\x80 \t&<"\n\x81=\n\xfe><&\n')

    def nested(n, inner):
        return '(HtTp.ElEmEnT " ' * n + inner + ')' * n

    for n in (4, 5):
        src = 'to inner\n  output ' + nested(n, '"z') + '\nend\n' + \
              'to outer\n  output ' + nested(4, 'inner') + '\nend\nprint outer\n'
        if n == 4:
            add('shared-staging-eight', src, '<>' * 8 + 'z' + '</>' * 8 + '\n')
        else:
            add('shared-staging-nine', src, b'', 1, 'Too many nested operations in inner')
    add('owned-temporaries-and-collection', '''to churn :value
  repeat 300 [make "trash list word "junk repcount []]
  output :value
end
make "saved (http.element "x (list (http.element "a "hello) (list [] (http.element "b "world))) "data churn "kept)
repeat 300 [make "trash list word "junk repcount []]
print :saved
''', '<x data=kept><a>hello</a> [[] <b>world</b>]</x>\n')
    return out


def run(command, cwd, stdin=b'', env=None):
    p = subprocess.run([str(x) for x in command], cwd=cwd, input=stdin,
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                       env=env, timeout=30)
    return dict(command=[str(x) for x in command], cwd=str(cwd), status=p.returncode,
                stdout_latin1=p.stdout.decode('latin1'), stderr_latin1=p.stderr.decode('latin1'),
                stdout_sha256=sha(p.stdout), stderr_sha256=sha(p.stderr))


def matches(result, case):
    if result['status'] != case['status'] or result['stdout_latin1'].encode('latin1') != case['expected']:
        return False
    error = result['stderr_latin1']
    return error.endswith(': ' + case['error'] + '\n') if case['error'] else error == ''


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--root', type=Path, required=True)
    parser.add_argument('--native', action='store_true')
    parser.add_argument('--cc', default='cc')
    args = parser.parse_args()
    scratch = Path(__file__).resolve().parent
    oracle = args.root / 'build-host/logo'
    compiler = args.root / 'build-host/logoc'
    report = dict(oracle=str(oracle), oracle_sha256=sha(oracle.read_bytes()),
                  compiler=str(compiler), compiler_sha256=sha(compiler.read_bytes()),
                  source_files={str(p.relative_to(args.root)): sha(p.read_bytes())
                                for p in (args.root / 'compiler').glob('*') if p.is_file()},
                  selected_oracle='Default host; no auxiliary blob region; effective word result limit 255 bytes',
                  cases=[], passed=True)
    for case in cases():
        cwd = scratch / case['name']
        cwd.mkdir(exist_ok=True)
        source = cwd / 'probe.lgo'
        source.write_bytes(case['source'])
        (cwd / 'probe.stdin').write_bytes(case['stdin'])
        (cwd / 'expected.stdout').write_bytes(case['expected'])
        entry = dict(name=case['name'], source_sha256=sha(case['source']), stdin_sha256=sha(case['stdin']),
                     expected_status=case['status'], expected_stdout_latin1=case['expected'].decode('latin1'),
                     expected_error=case['error'])
        entry['oracle'] = run([oracle, source], cwd, case['stdin'])
        entry['oracle_matches'] = matches(entry['oracle'], case)
        entry['passed'] = entry['oracle_matches']
        if args.native:
            generated, executable = cwd / 'probe.c', cwd / 'probe'
            entry['compile'] = run([compiler, source, '-o', generated], cwd)
            if entry['compile']['status'] == 0:
                entry['generated_sha256'] = sha(generated.read_bytes())
                entry['build'] = run([args.cc, '-std=c99', '-pedantic-errors', '-Wall', '-Wextra', '-Werror',
                                      '-O2', '-DLOGO_LIST_HEAP_BYTES=4096', generated, '-lm', '-o', executable], cwd)
                if entry['build']['status'] == 0:
                    entry['native'] = run([executable], cwd, case['stdin'], env={**os.environ, 'PATH': ''})
                    entry['native_matches'] = matches(entry['native'], case)
                    entry['passed'] = entry['passed'] and entry['native_matches']
                else:
                    entry['passed'] = False
            else:
                entry['passed'] = False
        report['cases'].append(entry)
        report['passed'] = report['passed'] and entry['passed']
        print(case['name'], 'PASS' if entry['passed'] else 'FAIL')
    report['cases_count'] = len(report['cases'])
    output = scratch / ('independent-native.json' if args.native else 'independent-oracle.json')
    output.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(output, 'PASS' if report['passed'] else 'FAIL')
    return 0 if report['passed'] else 1


if __name__ == '__main__':
    sys.exit(main())
