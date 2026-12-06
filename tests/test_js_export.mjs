// Copyright 2026 CrispLogo contributors. MIT; see LICENSE.
import assert from 'node:assert/strict';
import {spawnSync} from 'node:child_process';
import {mkdtempSync, mkdirSync, readFileSync, readdirSync, renameSync, rmSync, writeFileSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import test from 'node:test';
import {fileURLToPath, pathToFileURL} from 'node:url';

const root = fileURLToPath(new URL('../', import.meta.url));
const compiler = join(root, 'build-host/logoc');
const oracle = join(root, 'build-host/logo');
const board = join(root, 'build-tests/tests/wrap_oracle');
const fixture = path => readFileSync(join(root, path), 'utf8');

function processResult(binary, args, options = {}) {
  const result = spawnSync(binary, args, {timeout: 10000, encoding: 'utf8', ...options});
  if (result.error) throw result.error;
  assert.equal(result.signal, null);
  return result;
}

function workspace(t) {
  const cwd = mkdtempSync(join(tmpdir(), 'Logo JS '));
  t.after(() => rmSync(cwd, {recursive: true, force: true}));
  return cwd;
}

function compile(cwd, name = 'program.lgo') {
  return processResult(compiler, ['--target', 'js', name, '-o', 'app.mjs'], {cwd});
}

async function application(t, source, filename = 'program.lgo') {
  const cwd = workspace(t);
  writeFileSync(join(cwd, filename), source);
  const built = compile(cwd, filename);
  assert.equal(built.status, 0, built.stderr);
  const bytes = readFileSync(join(cwd, 'app.mjs'));
  assert.ok(bytes.includes(fixture('LICENSE').trim()), 'generated module carries the project MIT notice');
  assert.equal(compile(cwd, filename).status, 0);
  assert.deepEqual(readFileSync(join(cwd, 'app.mjs')), bytes);
  const destination = join(cwd, 'moved ü');
  mkdirSync(destination);
  renameSync(join(cwd, 'app.mjs'), join(destination, 'app.mjs'));
  rmSync(join(cwd, filename));
  const exported = await import(pathToFileURL(join(destination, 'app.mjs')));
  assert.equal(exported.run, exported.runLogo, 'existing browser download hosts can import run');
  return exported.runLogo;
}

function observe(runLogo, extra = {}) {
  let output = '';
  const diagnostics = [], events = [];
  const status = runLogo({
    write(text) { output += text; },
    diagnostic(error) { diagnostics.push(error); },
    turtle(event) { events.push(event); },
    ...extra,
  });
  return {output, diagnostics, events, status};
}

async function compareConsole(t, source, expected) {
  const interpreted = processResult(oracle, ['--batch'], {input: source});
  assert.equal(interpreted.status, 0, interpreted.stderr);
  if (expected !== undefined) assert.equal(interpreted.stdout, expected);
  const runLogo = await application(t, source);
  for (let i = 0; i < 2; i++) {
    const run = observe(runLogo);
    assert.deepEqual([run.status, run.diagnostics, run.output], [0, [], interpreted.stdout]);
  }
}

test('console semantics in the interpreter and two fresh runs of a relocated module', async t => {
  await compareConsole(t, fixture('tests/fixtures/compiler/semantics.lgo'),
    '5\n90\n0\n-1\n120\n9\n3\ndone\n');
});

test('Logo float spelling and a numeric word used both as text and number', async t => {
  await compareConsole(t, [
    'print "007', 'print sum "007 2', 'print quotient 1 3',
    'print 0.00001', 'print 1000000', 'print -0', 'print sum "1n3 0',
    'print sum "1.25e2 0', 'print 12345.67', 'print difference 16777216 16777215',
  ].join('\n') + '\n');
});

test('the fractional square produces the interpreter framebuffer and seven ordered edges', async t => {
  const source = fixture('examples/compiler/squares.lgo');
  const expected = JSON.parse(fixture('tests/fixtures/compiler/squares-trace.json'));
  const {events, status, diagnostics} = observe(await application(t, source));
  assert.deepEqual([status, diagnostics], [0, []]);
  const lines = events.filter(e => e.kind === 'line');
  assert.equal(lines.length, expected.segments.length);
  function close(actual, wanted) {
    assert.ok(Math.abs(actual - wanted) < 0.0001, `${actual} differs from ${wanted}`);
  }
  lines.forEach((e, i) => [e.x1, e.y1, e.x2, e.y2].forEach((x, j) => close(x, expected.segments[i][j])));
  const pose = events.at(-1);
  assert.equal(pose.kind, 'pose');
  [pose.x2, pose.y2, pose.heading].forEach((x, i) => close(x, expected.pose[i]));
  assert.equal(pose.pen_down, expected.pen_down);

  const ink = events => events.split('\n').filter(row => row.startsWith('ink '));
  const reference = processResult(board, [], {input: source});
  const strokes = lines.map(e => ['line', e.x1, e.y1, e.x2, e.y2, e.pen_colour].join(' '));
  const rendered = processResult(board, ['--raster'], {input: strokes.join('\n') + '\n'});
  assert.deepEqual([reference.status, rendered.status], [0, 0]);
  assert.ok(ink(reference.stdout).length > 0);
  assert.deepEqual(ink(rendered.stdout), ink(reference.stdout));
});

test('CS FS and FULLSCREEN emit the same ordered turtle state as generated C99', async t => {
  const cwd = workspace(t);
  const source = fixture('tests/fixtures/compiler/stars-fullscreen.lgo') +
    'pu ht fd 11 rt 90 fullscreen\n';
  writeFileSync(join(cwd, 'stars.lgo'), source);
  const generated = processResult(compiler, ['stars.lgo', '-o', 'stars.c'], {cwd});
  assert.equal(generated.status, 0, generated.stderr);
  const binary = join(cwd, 'stars');
  const linked = processResult(process.env.CC || 'cc', ['-std=c99', '-DLOGO_NO_MAIN',
    '-include', 'stars.c', join(root, 'tests/fixtures/compiler/stars-trace-host.c'),
    '-lm', '-o', binary], {cwd});
  assert.equal(linked.status, 0, linked.stderr);
  const reference = processResult(binary, ['full-trace'], {cwd});
  assert.equal(reference.status, 0, reference.stderr);
  const events = reference.stdout.trimEnd().split('\n').map(row => JSON.parse(row));
  assert.deepEqual(events.map(e => e.kind),
    ['clear', 'pose', 'pose', 'fullscreen', 'pose', 'pose', 'pose', 'fullscreen']);

  const runLogo = await application(t, source, 'stars.lgo');
  const rejected = observe(runLogo, {turtle: e => e.kind !== 'fullscreen'});
  assert.equal(rejected.status, 1);
  assert.deepEqual(rejected.diagnostics, [{file: 'stars.lgo', line: 2, column: 6,
    message: 'Turtle host rejected event in stars.display'}]);
  assert.deepEqual(observe(runLogo), {output: '', diagnostics: [], events, status: 0});
});

test('FULLSCREEN without a turtle host reports its source position', async t => {
  const runLogo = await application(t, 'print "before\n  fullscreen\nprint "after\n');
  assert.deepEqual(observe(runLogo, {turtle: undefined}), {
    output: 'before\n', events: [], status: 1,
    diagnostics: [{file: 'program.lgo', line: 2, column: 3, message: 'Turtle host unavailable'}],
  });
});

test('a runtime failure retains the authored Unicode filename and byte column', async t => {
  const filename = 'dessin été.lgo';
  const source = 'print "before\n  print quotient 2 0\nprint "after\n';
  const run = observe(await application(t, source, filename));
  assert.equal(run.status, 1);
  assert.equal(run.output, 'before\n');
  assert.equal(run.diagnostics.length, 1);
  const {file, line, column, message} = run.diagnostics[0];
  assert.deepEqual([file, line, column], [filename, 2, 9]);
  assert.match(message, /zero/i);
});

test('a failed export preserves the last good file and removes temporary output', t => {
  const cwd = workspace(t);
  writeFileSync(join(cwd, 'program.lgo'), 'print "ok\n');
  assert.equal(compile(cwd).status, 0);
  const initial = readFileSync(join(cwd, 'app.mjs'));
  writeFileSync(join(cwd, 'program.lgo'), 'print "ok\n  print readword\n');
  const rejected = compile(cwd);
  assert.equal(rejected.status, 1);
  assert.match(rejected.stderr, /program\.lgo:2:9:/);
  assert.deepEqual(readFileSync(join(cwd, 'app.mjs')), initial);
  assert.deepEqual(readdirSync(cwd).sort(), ['app.mjs', 'program.lgo']);
});

test('the shipped Hello and Square sources run unchanged', async t => {
  await compareConsole(t, fixture('examples/portable/hello.lgo'), 'Hello from Pico Logo\n');
  const run = observe(await application(t, fixture('web/examples/square.lgo')));
  assert.deepEqual([run.status, run.diagnostics, run.output], [0, [], 'Square complete\n']);
  const edges = run.events.filter(e => e.kind === 'line');
  assert.equal(edges.length, 4);
  const expected = [[0, 0, 0, 80], [0, 80, 80, 80], [80, 80, 80, 0], [80, 0, 0, 0]];
  edges.forEach(({x1, y1, x2, y2}, i) => [x1, y1, x2, y2].forEach((v, j) => {
    assert.ok(Math.abs(v - expected[i][j]) < 0.0001);
  }));
  assert.equal(run.events.at(-1).visible, false);
});

test('literal lists retain nested words and compare structurally', async t => {
  await compareConsole(t, [
    'to echo.data :x', '  output :x', 'end',
    'make "kept echo.data [007 :name ["Word []] 1n2147483648]', 'print :kept',
    'print equalp [a [007]] [A [007]]', 'print equalp [a [007]] [A [7]]',
  ].join('\n') + '\n', '007 :name ["Word []] 1n2147483648\ntrue\nfalse\n');
});

test('ITEM selects words and sublists and preserves the interpreter’s numeric conversions', async t => {
  await compareConsole(t, fixture('tests/fixtures/compiler/item.lgo'),
    '2\n003\nblue [gold]\n\nO\n2\n6\ngold\ntrue\ntrue\nfalse\ntrue\n6\n');
  await compareConsole(t, [
    'make "label item 1 item 1 [[1n2147483648]]',
    'print :label', 'print numberp :label', 'print sum :label 2',
    'print sum item 2 "x7 1', 'print numberp item 2 "A.',
  ].join('\n') + '\n', '1n2147483648\ntrue\n2\n8\nfalse\n');
});

test('ITEM evaluates its index and collection once, from left to right', async t => {
  await compareConsole(t, [
    'to next.index', '  print "index', '  output 2', 'end',
    'to parcel.words', '  print "payload', '  output [red blue]', 'end',
    'print item next.index parcel.words',
  ].join('\n') + '\n', 'index\npayload\nblue\n');
});

test('ITEM reports the offending input at the authored call inside a procedure', async t => {
  for (const [inputs, cause] of [
    ['[] "ab', "ItEm doesn't like [] as input"],
    ['0.9 [a]', "ItEm doesn't like 0.9 as input"],
    ['"2147483648 [a]', "ItEm doesn't like 2147483648 as input"],
    ['product 1e35 1e35 "a', "ItEm doesn't like inf as input"],
    ['difference product 1e35 1e35 product 1e35 1e35 "a', "ItEm doesn't like nan as input"],
    ['2147483520 [a]', 'Too few items in []'],
    ['1 []', 'Too few items in []'],
    ['3 "AB', 'Too few items in AB'],
    ['3 12', 'Too few items in 12'],
    ['1 :unset', "ItEm doesn't like  as input"],
  ]) {
    const source = 'to probe\n  local "unset\n  print ItEm ' + inputs + '\nend\nprobe\n';
    const native = processResult(oracle, ['--batch'], {input: source});
    const result = observe(await application(t, source));
    const message = cause + ' in probe';
    assert.deepEqual([native.status, native.stdout, native.stderr], [1, '', '<stdin>:5: ' + message + '\n']);
    assert.deepEqual([result.status, result.output], [1, '']);
    assert.deepEqual(result.diagnostics, [{file: 'program.lgo', line: 3, column: 9, message}]);
  }
});

test('quoted numbers use the interpreter conversion at binary32 rounding boundaries', async t => {
  await compareConsole(t, [
    'print equalp sum "1.000000059604644775390625 0 1',
    'print equalp sum "1.0000000596046447753906250001 0 1',
    'print equalp sum "1n45 0 0',
    'print sum "10000000000000000000000000000000000000n60 0',
  ].join('\n') + '\n');
});

test('host cancellation, refusal and callback errors each leave the module reusable', async t => {
  const runLogo = await application(t, 'repeat 3 [print repcount]\n');
  let polls = 0;
  const stopped = observe(runLogo, {cancelled: () => ++polls === 3});
  assert.deepEqual([stopped.status, stopped.output, stopped.diagnostics[0].line], [2, '1\n', 1]);
  const rejected = observe(runLogo, {write: () => false});
  assert.deepEqual([rejected.status, rejected.diagnostics[0].message], [1, 'Output failed']);
  const sentinel = new Error('host failed');
  assert.throws(() => observe(runLogo, {write() { throw sentinel; }}), error => error === sentinel);
  assert.deepEqual(observe(runLogo), {output: '1\n2\n3\n', diagnostics: [], events: [], status: 0});
});

test('COUNT and type predicates agree with the interpreter for numbers, words and nested lists', async t => {
  await compareConsole(t, fixture('tests/fixtures/compiler/predicates.lgo'),
    '3\ntrue\n9\nfalse\ntrue\nfalse\ntrue\nfalse\ntrue\nfalse\ntrue\nfalse\n3\n4\ntrue\nfalse\ntrue\nfalse\n');
});

test('an unassigned local retains its distinct Logo type and authored diagnostic', async t => {
  const prefix = 'to inspect.value\n  local "x\n  print word? :x\n  print list? :x\n  print number? :x\n';
  for (const name of ['CoUnT', 'EmPtYp']) {
    const source = prefix + '  print ' + name + ' :x\nend\ninspect.value\n';
    const native = processResult(oracle, ['--batch'], {input: source});
    const result = observe(await application(t, source));
    assert.deepEqual([native.status, result.status, result.output], [1, 1, native.stdout]);
    assert.equal(result.output, 'false\nfalse\nfalse\n');
    const message = name + " doesn't like  as input in inspect.value";
    assert.ok(native.stderr.includes(message), native.stderr);
    assert.deepEqual(result.diagnostics, [{file: 'program.lgo', line: 6, column: 9, message}]);
  }
});

test('a reporter argument executes exactly once before COUNT inspects it', async t => {
  await compareConsole(t, 'to packet\nmake "calls :calls + 1\noutput [One [two three]]\nend\n' +
    'make "calls 0\nprint count packet\nprint :calls\n', '2\n1\n');
});
