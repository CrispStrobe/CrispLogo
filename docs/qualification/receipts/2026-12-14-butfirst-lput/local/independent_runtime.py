#!/usr/bin/env python3
"""Independent tail/append semantic corpora, using interpreter and older-C laws."""
import argparse, base64, hashlib, json, os, random, subprocess, tempfile
from datetime import datetime, timezone
from pathlib import Path
from zipfile import ZipFile

sha = lambda data: hashlib.sha256(data).hexdigest()

def run(command, cwd, data=b''):
    p = subprocess.run(command, cwd=cwd, input=data, capture_output=True, timeout=120,
                       env={**os.environ, 'ASAN_OPTIONS': 'detect_leaks=0:abort_on_error=1'})
    assert (p.returncode, p.stderr) == (0, b''), (command, p.returncode, p.stderr)
    return p.stdout

def literal(items):
    return '[' + ' '.join(literal(x) if isinstance(x, list) else x for x in items) + ']'

def printed(items):
    return ' '.join('[' + printed(x) + ']' if isinstance(x, list) else x for x in items)

def nested(rng, depth=0):
    words = ['007', '07', 'Blue', 'true', 'false', '-0', '1n3', '2', 'Zebra', 'a']
    return [nested(rng, depth+1) if depth < 3 and rng.randrange(3) == 0 else rng.choice(words)
            for _ in range(rng.randrange(4))]

def check(a, name, source, expected, rows, *, baseline=None, data=b''):
    with tempfile.TemporaryDirectory(prefix='tail-lput-runtime-') as tmp:
        work = Path(tmp); source = source.encode(); expected = expected if isinstance(expected, bytes) else expected.encode()
        path = work / (name + '.lgo'); path.write_bytes(source)
        outputs = {'interpreter': run([a.oracle, str(path)], work, data)}
        for label, compiler, contents in [('baseline', a.baseline, baseline.encode() if baseline else source), ('candidate', a.compiler, source)]:
            (work / (label + '.lgo')).write_bytes(contents)
            run([compiler, '--target', 'c99', label + '.lgo', '-o', label + '.c'], work)
            run(['cc', '-std=c99', '-pedantic-errors', '-Wall', '-Wextra', '-Werror', '-O1',
                 '-fsanitize=address,undefined', '-fno-omit-frame-pointer', '-DLOGO_LIST_HEAP_BYTES=4096',
                 label + '.c', '-lm', '-o', str(work / label)], work)
            outputs[label + '_c99_asan_ubsan_4k'] = run([str(work / label)], work, data)
        if a.stage == 'js':
            run([a.compiler, '--target', 'js', path.name, '-o', 'app.mjs'], work)
            (work / 'input').write_bytes(data)
            (work / 'run.mjs').write_text("import {runLogo} from './app.mjs';import {readFileSync} from 'node:fs';const input=readFileSync('input'),rows=[];for(let i=0;i<3;i++){let at=0,text='';const diagnostics=[];const status=runLogo({write:x=>{text+=x},readByte:()=>at<input.length?input[at++]:-1,diagnostic:x=>diagnostics.push(x)});rows.push({status,diagnostics,output:Buffer.from(text,'latin1').toString('base64')});}console.log(JSON.stringify(rows));")
            for i, row in enumerate(json.loads(run(['node', 'run.mjs'], work))):
                assert (row['status'], row['diagnostics']) == (0, []), row
                outputs['js_replay_' + str(i+1)] = base64.b64decode(row['output'])
        for label, output in outputs.items():
            assert output == expected, (name, label, output, expected)
        row = dict(name=name, source_sha256=sha(source), expected_sha256=sha(expected),
                   lines=expected.count(b'\n'), input_bytes=len(data),
                   outputs={key:sha(value) for key,value in outputs.items()})
        rows.append(row)
        evidence = Path(a.output).parent / 'independent-corpus'; evidence.mkdir(exist_ok=True)
        (evidence / (name + '.lgo')).write_bytes(source); (evidence / (name + '.stdout')).write_bytes(expected)
        if baseline: (evidence / (name + '-baseline.lgo')).write_text(baseline)
        if data: (evidence / (name + '.stdin')).write_bytes(data)

def js(a, rows):
    rng = random.Random(20261214)
    lines = ['to tail.kept :value', '  output (bF :value)', 'end']; expected = []
    words = [('"A','A'), ('"007','007'), ('"-0','-0'), ('"1n2147483648','1n2147483648'),
             ('first [007]','007'), ('first reverse [123]','123'), ('"BLUE','BLUE'), ('"true','true'),
             ('"1e-3','1e-3'), ('"Case.Mix','Case.Mix'), ('007','7'), ('-42','-42'),
             ('-0','0'), ('quotient 1 4','0.25')]
    for expr, word in words:
        lines += ['make "original '+expr, 'make "held tail.kept :original',
                  'repeat 24 [make "garbage list "unused repcount]', 'print :held', 'print :original']
        expected += [word[1:], word]
    for _ in range(24):
        items = nested(rng) or [[]]
        lines += ['make "original '+literal(items), 'make "held tail.kept sentence :original []',
                  'repeat 24 [make "garbage list [unused] repcount]', 'print :held',
                  'print :original', 'print bf fput [new [head]] :original']
        expected += [printed(items[1:]), printed(items), printed(items)]
    check(a, 'tail-values', '\n'.join(lines)+'\n', '\n'.join(expected)+'\n', rows)
    archive = Path(a.repo) / 'docs/qualification/receipts/2026-12-04-mit-source/pico-logo-example-sources.zip'
    with ZipFile(archive) as bundle: startup = bundle.read('startup').decode()
    rng = random.Random(16511)
    words = ['007','07','7','10','2','Apple','apple','Z','z','a','A']
    vectors = [words, words[::-1], ['007']*8, [], ['2','10','2','007']]
    vectors += [[rng.choice(words) for _ in range(rng.randrange(10))] for _ in range(31)]
    lines = []; expected = []
    for items in vectors:
        lines += ['make "input '+literal(items), 'print sort.into :input [10 Apple blue]',
                  'print :input', 'print sort.into :input []']
        expected += [' '.join(sorted(items+['10','Apple','blue'])), ' '.join(items), ' '.join(sorted(items))]
    check(a, 'startup-sort-vectors', startup+'\n'+'\n'.join(lines)+'\n', '\n'.join(expected)+'\n', rows)
    payload = bytes(x for x in range(1,256) if x not in (10,13))
    source = 'make "original readword\nmake "held (Bf :original)\nmake "trash readword\n'
    source += 'repeat 100 [make "garbage list "discard repcount]\nprint :held\nprint :original\n'
    source += 'print count :held\nprint wordp :held\nprint listp :held\n'
    check(a, 'tail-all-byte-values', source, payload[1:]+b'\n'+payload+b'\n252\ntrue\nfalse\n', rows,
          data=payload+b'\noverwrite\n')

def c99(a, rows):
    rng = random.Random(20261611)
    helper = 'to append.kept :value :original\n  output (LpUt :value :original)\nend\n'
    old_helper = 'to append.kept :value :original\n  output reverse fput :value reverse :original\nend\n'
    choices = [('"',''), ('"007','007'), ('007','7'), ('-0','0'), ('-13.25','-13.25'),
               ('quotient 1 8','0.125'), ('[]',[]), ('[007 [Blue []] 1n3]',['007',['Blue',[]],'1n3']),
               ('fput "007 (list [] [x])',['007',[],['x']]), ('(word "00 "7)','007'),
               ('(list "007 [Blue])',['007',['Blue']])]
    lines = []; expected = []
    for i in range(44):
        expr, value = choices[i%len(choices)]; original = nested(rng); appended = original+[value]
        lines += ['make "value '+expr, 'make "original sentence '+literal(original)+' []',
                  'make "held append.kept :value :original', 'print :held', 'print :original',
                  'make "value list [replacement] [discard]', 'make "original sentence [changed] []',
                  'repeat 24 [make "garbage list [noise] word "x repcount]', 'print :held']
        expected += [printed(appended), printed(original), printed(appended)]
    body = '\n'.join(lines)+'\n'
    check(a, 'lput-owned-values', helper+body, '\n'.join(expected)+'\n', rows, baseline=old_helper+body)
    payload = bytes(x for x in range(1,256) if x not in (10,13))
    body = 'make "value readword\nmake "original sentence [head] []\nmake "held append.kept :value :original\n'
    body += 'make "value readword\nmake "original []\nrepeat 100 [make "garbage word "x repcount]\n'
    body += 'print :held\nprint count item 2 :held\nprint wordp item 2 :held\n'
    check(a, 'lput-all-byte-values', helper+body, b'head '+payload+b'\n253\ntrue\n', rows,
          baseline=old_helper+body, data=payload+b'\noverwrite\n')

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('repo','compiler','baseline','oracle','output'): parser.add_argument('--'+name, required=True)
    parser.add_argument('--stage', choices=('js','c99'), required=True)
    args = parser.parse_args(); observations = []
    (js if args.stage=='js' else c99)(args, observations)
    sources = ['js_emit.c','js_runtime.mjs'] if args.stage=='js' else ['compiler.h','frontend.c','emit.c','sequence_runtime.h']
    report = dict(timestamp_utc=datetime.now(timezone.utc).isoformat(), stage=args.stage,
                  compiler_sha256=sha(Path(args.compiler).read_bytes()), baseline_sha256=sha(Path(args.baseline).read_bytes()),
                  interpreter_sha256=sha(Path(args.oracle).read_bytes()),
                  source_hashes={name:sha((Path(args.repo)/'compiler'/name).read_bytes()) for name in sources},
                  checks=observations, total_lines=sum(row['lines'] for row in observations), passed=True)
    Path(args.output).write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({key:report[key] for key in ('stage','total_lines','passed')}))
