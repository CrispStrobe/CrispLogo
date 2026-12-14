// Copyright 2026 CrispLogo contributors. MIT; see LICENSE.
import assert from 'node:assert/strict';
import {spawnSync} from 'node:child_process';
import {mkdtempSync, mkdirSync, readFileSync, readdirSync, renameSync, rmSync, writeFileSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import test from 'node:test';
import {fileURLToPath, pathToFileURL} from 'node:url';
import {assertTurtleTrace} from './wrap_checks.mjs';
import {assertStartupGeometry, assertStartupTrace, splitStartupDrawings,
  startupDrawings, startupInvocation, startupVertex} from './startup_checks.mjs';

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

function c99TurtleRun(t, source, filename = 'stars.lgo', viewport) {
  const cwd = workspace(t);
  writeFileSync(join(cwd, filename), source);
  const generated = processResult(compiler, [filename, '-o', 'stars.c'], {cwd});
  assert.equal(generated.status, 0, generated.stderr);
  const binary = join(cwd, 'stars');
  const linked = processResult(process.env.CC || 'cc', ['-std=c99', '-DLOGO_NO_MAIN',
    '-include', 'stars.c', join(root, 'tests/fixtures/compiler/stars-trace-host.c'),
    '-lm', '-o', binary], {cwd});
  assert.equal(linked.status, 0, linked.stderr);
  const args = ['full-trace'];
  if (viewport) args.push(String(viewport.width), String(viewport.height));
  return processResult(binary, args, {cwd});
}

function c99TurtleTrace(t, source, viewport) {
  const reference = c99TurtleRun(t, source, 'stars.lgo', viewport);
  assert.equal(reference.status, 0, reference.stderr);
  return reference.stdout.trimEnd().split('\n').map(row => {
    const event = JSON.parse(row);
    // The host prints nine significant digits, enough to recover each C float.
    for (const field of ['x1', 'y1', 'x2', 'y2', 'heading']) event[field] = Math.fround(event[field]);
    return event;
  });
}

function c99Console(t, source, input, options = {}) {
  const cwd = workspace(t);
  writeFileSync(join(cwd, 'program.lgo'), source);
  const generated = processResult(compiler, ['program.lgo', '-o', 'program.c'], {cwd});
  assert.equal(generated.status, 0, generated.stderr);
  const executable = join(cwd, 'program');
  const linked = processResult(process.env.CC || 'cc',
    ['-std=c99', '-pedantic-errors', 'program.c', '-lm', '-o', executable], {cwd});
  assert.equal(linked.status, 0, linked.stderr);
  return processResult(executable, [], {cwd, input, ...options});
}

test('Stars palette state and event order match C99 and the interpreter framebuffer', async t => {
  const source = fixture('tests/fixtures/compiler/stars-palette.lgo');
  const events = c99TurtleTrace(t, source);
  assert.deepEqual(events.filter(e => e.kind === 'line').map(e => [e.pen_colour, e.bg_colour]),
    [[255, 248], [249, 248], [0, 250], [0, 250], [255, 250], [249, 250]]);
  assert.deepEqual(events.filter(e => e.kind === 'pen' || e.kind === 'background')
    .map(e => [e.kind, e.pen_colour, e.bg_colour]),
    [['background', 254, 248], ['pen', 255, 248], ['pen', 249, 248],
      ['background', 249, 250], ['pen', 0, 250], ['pen', 0, 250], ['pen', 255, 250],
      ['pen', 249, 250]]);
  const runLogo = await application(t, source, 'stars.lgo');
  for (let i = 0; i < 2; i++)
    assert.deepEqual(observe(runLogo), {output: '', diagnostics: [], events, status: 0});

  // Use the board's independent rasterizer to compare the interpreter's
  // pixels with emitted stroke indices, including CLEARSCREEN after SETPC.
  const ink = text => text.split('\n').filter(row => row.startsWith('ink '));
  const reference = processResult(board, [], {input: source});
  const strokes = events.filter(e => e.kind === 'line' || e.kind === 'clear')
    .map(e => e.kind === 'clear' ? 'clear' :
      ['line', e.x1, e.y1, e.x2, e.y2, e.pen_colour].join(' '));
  const rendered = processResult(board, ['--raster'], {input: strokes.join('\n') + '\n'});
  assert.deepEqual([reference.status, rendered.status], [0, 0]);
  assert.ok(ink(reference.stdout).length > 0);
  assert.deepEqual(ink(rendered.stdout), ink(reference.stdout));
});

test('Stars SETPOS preserves C99 event order and interpreter pixels with pen-up gaps', async t => {
  const source = fixture('tests/fixtures/compiler/stars-setpos.lgo');
  const events = c99TurtleTrace(t, source);
  assert.deepEqual(events.filter(e => e.kind === 'line').map(e => [e.x1, e.y1, e.x2, e.y2]),
    [[-12.5, 9.25, 4.5, -6.75], [4.5, -6.75, 8, 2], [7, -2.5, 10.25, 3.5]]);
  const runLogo = await application(t, source, 'stars.lgo');
  for (let i = 0; i < 2; i++)
    assert.deepEqual(observe(runLogo), {output: '', diagnostics: [], events, status: 0});

  const ink = text => text.split('\n').filter(row => row.startsWith('ink '));
  const reference = processResult(board, [], {input: source});
  const strokes = events.filter(e => e.kind === 'line' || e.kind === 'clear')
    .map(e => e.kind === 'clear' ? 'clear' :
      ['line', e.x1, e.y1, e.x2, e.y2, e.pen_colour].join(' '));
  const rendered = processResult(board, ['--raster'], {input: strokes.join('\n') + '\n'});
  assert.deepEqual([reference.status, rendered.status], [0, 0]);
  assert.ok(ink(reference.stdout).length > 0);
  assert.deepEqual(ink(rendered.stdout), ink(reference.stdout));
});

test('SETPOS rounds coordinates to binary32, keeps signed zero and ignores unused list tails', async t => {
  const source = 'setpos se "16777217 "-16777217\n' +
    'setpos [1000000001 -1000000001 [unused] nope]\n' +
    'setpos se "1.25e1 "-1n1\n' +
    'setpos [-0 0]\n';
  const events = c99TurtleTrace(t, source);
  assert.deepEqual(events.filter(e => e.kind === 'line').map(e => [e.x2, e.y2]),
    [[16777216, -16777216], [1000000000, -1000000000], [12.5, -0.1], [-0, 0]]
      .map(row => row.map(Math.fround)));
  const runLogo = await application(t, source);
  for (let replay = 0; replay < 2; replay++)
    assert.deepEqual(observe(runLogo), {status: 0, output: '', diagnostics: [], events});
});

test('SETPOS validates the first two list items before requiring a turtle host', async t => {
  for (const value of ['"hello', '"', '[]', '[1]', '[oops]', '[oops 2]',
    '[1 oops]', '[[1] 2]', '[1 [2]]', '[inf 0]', '[0 nan]']) {
    const source = 'to probe\n  print "before\n  SeTpOs ' + value +
      '\n  print "after\nend\nprobe\n';
    const native = c99Console(t, source);
    assert.deepEqual([native.status, native.stdout], [1, 'before\n']);
    const message = native.stderr.replace(/^program\.lgo:3:3: /, '').trimEnd();
    assert.match(message, /^(SeTpOs doesn't like .* as input|Too few items in .*) in probe$/);
    const interpreted = processResult(oracle, ['--batch'], {input: source});
    assert.deepEqual([interpreted.status, interpreted.stdout, interpreted.stderr],
      [1, 'before\n', '<stdin>:6: ' + message + '\n']);
    const runLogo = await application(t, source);
    for (const extra of [{}, {turtle: undefined}]) {
      assert.deepEqual(observe(runLogo, extra), {status: 1, output: 'before\n', events: [],
        diagnostics: [{file: 'program.lgo', line: 3, column: 3, message}]});
    }
  }
});

test('SETPOS bounds and nonfinite coordinates match C99 with missing-host precedence', async t => {
  for (const value of ['[1e99 0]', '[-1e99 0]', '[0 1e99]', '[0 -1e99]',
    '[1000000064 0]', '[0 -1000000064]']) {
    const source = 'to probe\n  SeTpOs ' + value + '\nend\nprobe\n';
    const native = c99TurtleRun(t, source, 'program.lgo');
    assert.deepEqual([native.status, native.stdout, native.stderr],
      [1, '', 'program.lgo:2:3: Turtle out of bounds in probe\n']);
    const noHost = c99Console(t, source);
    assert.deepEqual([noHost.status, noHost.stdout, noHost.stderr],
      [1, '', 'program.lgo:2:3: Turtle host unavailable in probe\n']);
    const runLogo = await application(t, source);
    for (const [extra, message] of [[{}, 'Turtle out of bounds in probe'],
      [{turtle: undefined}, 'Turtle host unavailable in probe']]) {
      assert.deepEqual(observe(runLogo, extra), {status: 1, output: '', events: [],
        diagnostics: [{file: 'program.lgo', line: 2, column: 3, message}]});
    }
  }
});

test('SETPOS reports computed nonfinite list words using the C99 and interpreter conversion', async t => {
  for (const expression of ['product 1e35 1e35',
    'difference product 1e35 1e35 product 1e35 1e35']) {
    const source = 'to probe\n  setpos list ' + expression + ' 0\nend\nprobe\n';
    const native = c99Console(t, source);
    assert.equal(native.status, 1);
    const message = native.stderr.replace(/^program\.lgo:2:3: /, '').trimEnd();
    assert.match(message, /^setpos doesn't like \[.* 0\] as input in probe$/);
    const interpreted = processResult(oracle, ['--batch'], {input: source});
    assert.deepEqual([interpreted.status, interpreted.stdout, interpreted.stderr],
      [1, '', '<stdin>:4: ' + message + '\n']);
    assert.deepEqual(observe(await application(t, source)), {status: 1, output: '', events: [],
      diagnostics: [{file: 'program.lgo', line: 2, column: 3, message}]});
  }
});

test('SETPOS evaluates coordinate reporters once and restarts after either event is rejected', async t => {
  const source = 'to coordinate :value\n  print :value\n  output :value\nend\n' +
    'to position\n  output (sentence coordinate 3.5 coordinate -2.25 coordinate 99)\nend\n' +
    'to draw\n  SeTpOs position\n  fd 1\nend\ndraw\n';
  const native = c99TurtleRun(t, source, 'program.lgo');
  assert.deepEqual([native.status, native.stderr], [0, '3.5\n-2.25\n99\n']);
  const events = native.stdout.trimEnd().split('\n').map(row => JSON.parse(row));
  assert.deepEqual(events.map(e => e.kind), ['line', 'pose', 'line', 'pose']);
  const runLogo = await application(t, source);
  for (const rejectedKind of ['line', 'pose']) {
    const delivered = [];
    const result = observe(runLogo, {turtle: event => {
      delivered.push(event);
      return event.kind !== rejectedKind;
    }});
    assert.deepEqual(result, {status: 1, output: '3.5\n-2.25\n99\n', events: [],
      diagnostics: [{file: 'program.lgo', line: 9, column: 3,
        message: 'Turtle host rejected event in draw'}]});
    assert.deepEqual(delivered, events.slice(0, rejectedKind === 'line' ? 1 : 2));
    assert.deepEqual(observe(runLogo), {status: 0, output: '3.5\n-2.25\n99\n', diagnostics: [], events});
  }
  assert.deepEqual(observe(runLogo, {turtle: undefined}), {status: 1, output: '3.5\n-2.25\n99\n', events: [],
    diagnostics: [{file: 'program.lgo', line: 9, column: 3,
      message: 'Turtle host unavailable in draw'}]});
});

test('palette errors precede missing-host errors and retain the authored alias', async t => {
  for (const [command, value, interpreterDefined] of [
    ['SeTbG', '255', true], ['setbackground', '-0.5', true],
    ['setbg', '254.5', true], ['SeTpC', '-1', false],
    ['setpencolor', '65536', false], ['setpc', 'product 1e35 1e35', false],
    ['setpc', 'difference product 1e35 1e35 product 1e35 1e35', false],
    ['setbg', '[blue]', true], ['setpc', '"blue', true],
  ]) {
    const source = 'to probe\n  print "before\n  ' + command + ' ' + value +
      '\n  print "after\nend\nprobe\n';
    const native = c99Console(t, source);
    assert.deepEqual([native.status, native.stdout], [1, 'before\n']);
    const message = native.stderr.replace(/^program\.lgo:3:3: /, '').trimEnd();
    assert.match(message, new RegExp('^' + command + " doesn't like .+ as input in probe$"));
    if (interpreterDefined) {
      const interpreted = processResult(oracle, ['--batch'], {input: source});
      assert.deepEqual([interpreted.status, interpreted.stdout, interpreted.stderr],
        [1, 'before\n', '<stdin>:6: ' + message + '\n']);
    }
    const runLogo = await application(t, source);
    for (const extra of [{}, {turtle: undefined}]) {
      assert.deepEqual(observe(runLogo, extra), {status: 1, output: 'before\n', events: [],
        diagnostics: [{file: 'program.lgo', line: 3, column: 3, message}]});
    }
  }
});

test('palette inputs run once and a rejected event leaves the module reusable', async t => {
  const source = 'to colour\n  print "input\n  output 249.9\nend\n' +
    'to draw\n  setpencolor colour\n  fd 1\nend\ndraw\n';
  const runLogo = await application(t, source);
  const rejected = observe(runLogo, {turtle: () => false});
  assert.deepEqual(rejected, {status: 1, output: 'input\n', events: [], diagnostics: [
    {file: 'program.lgo', line: 6, column: 3, message: 'Turtle host rejected event in draw'}]});
  const completed = observe(runLogo);
  assert.deepEqual([completed.status, completed.output, completed.diagnostics], [0, 'input\n', []]);
  assert.deepEqual(completed.events.map(e => [e.kind, e.pen_colour, e.bg_colour]),
    [['pen', 249, 255], ['line', 249, 255], ['pose', 249, 255]]);
  assert.deepEqual(observe(runLogo, {turtle: undefined}), {status: 1, output: 'input\n', events: [],
    diagnostics: [{file: 'program.lgo', line: 6, column: 3, message: 'Turtle host unavailable in draw'}]});
});

test('startup INT matches binary32 truncation, nonfinite values and input effects in C99', async t => {
  const source = fixture('tests/fixtures/compiler/startup-int.lgo');
  const expected = fixture('tests/fixtures/compiler/startup-int.stdout');
  await compareConsole(t, source, expected);
  const native = c99Console(t, source);
  assert.deepEqual([native.status, native.stderr, native.stdout], [0, '', expected]);
});

test('INT truncates runtime words after binary32 rounding without integer-width narrowing', async t => {
  const inputs = ['-3.75', '1.99999999', '16777217', '2147483648',
    '-2147483649', '3.40282347e38', '-0.5', '1n45'];
  const source = 'repeat ' + inputs.length + ' [print int readword]\n';
  const input = inputs.join('\n');
  const cwd = workspace(t);
  writeFileSync(join(cwd, 'program.lgo'), source);
  const interpreted = processResult(oracle, ['program.lgo'], {cwd, input});
  const native = c99Console(t, source, input);
  assert.deepEqual([native.status, native.stderr, native.stdout], [0, '', interpreted.stdout]);
  assert.deepEqual([interpreted.status, interpreted.stderr], [0, '']);
  const run = observe(await application(t, source), {readByte: byteReader(Buffer.from(input))});
  assert.deepEqual([run.status, run.diagnostics, run.output], [0, [], interpreted.stdout]);
});

test('INT invalid inputs keep their authored location after one effectful reporter call', async t => {
  for (const input of ['"hello', '"inf', '"nan', '"', '[]', ':unset']) {
    const source = 'to seen :x\n  print "seen\n  output :x\nend\n' +
      'to probe\n  local "unset\n  print sum int seen 3.75 InT seen ' + input +
      '\nend\nprobe\n';
    const interpreted = processResult(oracle, ['--batch'], {input: source});
    const native = c99Console(t, source);
    assert.deepEqual([native.status, native.stdout], [1, 'seen\nseen\n']);
    const message = native.stderr.replace(/^program\.lgo:7:27: /, '').trimEnd();
    assert.match(message, /^InT doesn't like .* as input in probe$/);
    assert.deepEqual([interpreted.status, interpreted.stdout, interpreted.stderr],
      [1, 'seen\nseen\n', '<stdin>:9: ' + message + '\n']);
    assert.deepEqual(observe(await application(t, source)), {status: 1, output: 'seen\nseen\n', events: [],
      diagnostics: [{file: 'program.lgo', line: 7, column: 27, message}]});
  }
});

test('parenthesized INT shares the interpreter staging limit and releases completed inputs', async t => {
  const nested = (count, expression) => '(int '.repeat(count) + expression + ')'.repeat(count);
  const source = depth => 'to inside\n  output ' + nested(depth, '-3.75') + '\nend\n' +
    'to outside\n  print ' + nested(4, 'inside') + '\nend\nrepeat 2 [outside]\n';
  await compareConsole(t, source(4), '-3\n-3\n');
  const native = c99Console(t, source(4));
  assert.deepEqual([native.status, native.stderr, native.stdout], [0, '', '-3\n-3\n']);
  const overflowing = source(5);
  const interpreted = processResult(oracle, ['--batch'], {input: overflowing});
  assert.equal(interpreted.status, 1);
  assert.match(interpreted.stderr, /Too many nested operations in inside/);
  const run = observe(await application(t, overflowing));
  assert.deepEqual(run, {status: 1, output: '', events: [], diagnostics: [{
    file: 'program.lgo', line: 2, column: overflowing.split('\n')[1].lastIndexOf('int ') + 1,
    message: 'Too many nested operations in inside',
  }]});
});

test('startup ABS matches binary32 magnitude, nonfinite values and input effects in C99', async t => {
  const source = fixture('tests/fixtures/compiler/startup-abs.lgo');
  const expected = fixture('tests/fixtures/compiler/startup-abs.stdout');
  await compareConsole(t, source, expected);
  const native = c99Console(t, source);
  assert.deepEqual([native.status, native.stderr, native.stdout], [0, '', expected]);
});

test('ABS takes the magnitude of runtime words after binary32 rounding without integer-width narrowing', async t => {
  const inputs = ['-3.75', '1.99999999', '16777217', '2147483648',
    '-2147483649', '3.40282347e38', '-0.5', '1n45'];
  const source = 'repeat ' + inputs.length + ' [print abs readword]\n';
  const input = inputs.join('\n');
  const cwd = workspace(t);
  writeFileSync(join(cwd, 'program.lgo'), source);
  const interpreted = processResult(oracle, ['program.lgo'], {cwd, input});
  const native = c99Console(t, source, input);
  assert.deepEqual([native.status, native.stderr, native.stdout], [0, '', interpreted.stdout]);
  assert.deepEqual([interpreted.status, interpreted.stderr], [0, '']);
  const run = observe(await application(t, source), {readByte: byteReader(Buffer.from(input))});
  assert.deepEqual([run.status, run.diagnostics, run.output], [0, [], interpreted.stdout]);
});

test('ABS invalid inputs keep their authored location after one effectful reporter call', async t => {
  for (const input of ['"hello', '"inf', '"nan', '"', '[]', ':unset']) {
    const source = 'to seen :x\n  print "seen\n  output :x\nend\n' +
      'to probe\n  local "unset\n  print sum abs seen 3.75 AbS seen ' + input +
      '\nend\nprobe\n';
    const interpreted = processResult(oracle, ['--batch'], {input: source});
    const native = c99Console(t, source);
    assert.deepEqual([native.status, native.stdout], [1, 'seen\nseen\n']);
    const message = native.stderr.replace(/^program\.lgo:7:27: /, '').trimEnd();
    assert.match(message, /^AbS doesn't like .* as input in probe$/);
    assert.deepEqual([interpreted.status, interpreted.stdout, interpreted.stderr],
      [1, 'seen\nseen\n', '<stdin>:9: ' + message + '\n']);
    assert.deepEqual(observe(await application(t, source)), {status: 1, output: 'seen\nseen\n', events: [],
      diagnostics: [{file: 'program.lgo', line: 7, column: 27, message}]});
  }
});

test('parenthesized ABS shares the interpreter staging limit and releases completed inputs', async t => {
  const nested = (count, expression) => '(abs '.repeat(count) + expression + ')'.repeat(count);
  const source = depth => 'to inside\n  output ' + nested(depth, '-3.75') + '\nend\n' +
    'to outside\n  print ' + nested(4, 'inside') + '\nend\nrepeat 2 [outside]\n';
  await compareConsole(t, source(4), '3.75\n3.75\n');
  const native = c99Console(t, source(4));
  assert.deepEqual([native.status, native.stderr, native.stdout], [0, '', '3.75\n3.75\n']);
  const overflowing = source(5);
  const interpreted = processResult(oracle, ['--batch'], {input: overflowing});
  assert.equal(interpreted.status, 1);
  assert.match(interpreted.stderr, /Too many nested operations in inside/);
  const run = observe(await application(t, overflowing));
  assert.deepEqual(run, {status: 1, output: '', events: [], diagnostics: [{
    file: 'program.lgo', line: 2, column: overflowing.split('\n')[1].lastIndexOf('abs ') + 1,
    message: 'Too many nested operations in inside',
  }]});
});


test('seeded Stars coordinates match the interpreter and C99 in repeated relocated modules', async t => {
  const source = fixture('tests/fixtures/compiler/stars-random.lgo');
  const expected = fixture('tests/fixtures/compiler/stars-random.stdout');
  await compareConsole(t, source, expected);
  const native = c99Console(t, source);
  assert.deepEqual([native.status, native.stderr, native.stdout], [0, '', expected]);
  const run = await application(t, source);
  assert.equal(observe(run, {randomU32() { throw new Error('seeded code used host entropy'); }}).output, expected);
});

test('RERANDOM preserves fixed PCG32 vectors, numeric words and finite seed wrapping', async t => {
  // Independent full-width vectors already checked by the interpreter's C tests.
  const vectors = [
    ['0', [0xe823a24e, 0x7a7ecbd9, 0x89fd6c06, 0xae646aa8]],
    ['42', [0xc2f57bd6, 0x6b07c4a9, 0x72b7b29b, 0x44215383]],
    ['2147483648', [0x73b79d0a, 0xa7e4eef9, 0x2262475f, 0x4b6ea139]],
    ['-1', [0x64c7a822, 0x46134030, 0x23dd6c91, 0x56bb945e]],
  ];
  for (const [seed, draws] of vectors) {
    const source = '(rerandom ' + seed + ')\nrepeat 4 [print random 65521]\n';
    const expected = draws.map(value => value % 65521).join('\n') + '\n';
    await compareConsole(t, source, expected);
    const native = c99Console(t, source);
    assert.deepEqual([native.status, native.stderr, native.stdout], [0, '', expected]);
  }
  for (const [spelling, seed] of [['"042.875', 42], ['-1.9', -1],
      ['4294967295', 0], ['-4294967296', 0], ['1e30', 0], ['-0', 0]]) {
    const source = '(rerandom ' + spelling + ')\nrepeat 16 [print random "01000]\n';
    const reference = c99Console(t, '(rerandom ' + seed + ')\nrepeat 16 [print random 1000]\n');
    assert.equal(reference.status, 0, reference.stderr);
    await compareConsole(t, source, reference.stdout);
    const native = c99Console(t, source);
    assert.deepEqual([native.status, native.stderr, native.stdout], [0, '', reference.stdout]);
  }
});

test('RANDOM truncates bounds after binary32 conversion and consumes even unit-bound draws', async t => {
  const source = '(rerandom 42)\nprint random 1\nprint random "1.99\n' +
    'print random 65521\nprint random 2147483520\n';
  const native = c99Console(t, source);
  assert.equal(native.status, 0, native.stderr);
  assert.ok(native.stdout.startsWith('0\n0\n' + (0x72b7b29b % 65521) + '\n'));
  await compareConsole(t, source, native.stdout);
  // A near-limit result rounds back to the bound, exactly as a C float does.
  const run = observe(await application(t, 'print equalp random 2147483520 2147483520\n'),
    {randomU32: () => 2147483519});
  assert.deepEqual([run.status, run.diagnostics, run.output], [0, [], 'true\n']);
});

test('host entropy, seeded transitions and fresh runs preserve the C99 contract', async t => {
  const source = 'print random 99\n(rerandom -1)\nprint random 1000\n' +
    'rerandom\nprint random "0100\n';
  const native = c99TurtleRun(t, source, 'program.lgo');
  const expected = (0x89abcdef % 99) + '\n306\n22\n';
  assert.deepEqual([native.status, native.stdout, native.stderr], [0, '', expected]);
  const runLogo = await application(t, source);
  for (const draw of [0x89abcdef, 0xffffffff, 0x80000000, 0]) {
    let calls = 0;
    const run = observe(runLogo, {randomU32() { calls++; return draw; }});
    assert.deepEqual([run.status, run.diagnostics, run.output, calls],
      [0, [], (draw % 99) + '\n306\n22\n', 1]);
  }
  const missing = observe(runLogo);
  assert.deepEqual(missing, {status: 1, output: '', events: [], diagnostics: [{
    file: 'program.lgo', line: 1, column: 7, message: 'Random host unavailable',
  }]});
  for (const draw of [false, undefined, null, -1, 0.5, 4294967296, NaN, Infinity, '7', 7n, Promise.resolve(7)]) {
    const run = observe(runLogo, {randomU32: () => draw});
    assert.deepEqual(run, {status: 1, output: '', events: [], diagnostics: [{
      file: 'program.lgo', line: 1, column: 7, message: 'Random host rejected draw',
    }]});
  }
  const thrown = observe(runLogo, {randomU32() { throw new Error('device refused'); }});
  assert.deepEqual(thrown, {status: 1, output: '', events: [], diagnostics: [{
    file: 'program.lgo', line: 1, column: 7, message: 'Random host rejected draw',
  }]});
  assert.equal(observe(runLogo, {randomU32: () => 0x89abcdef}).output, expected);
});

test('random bounds and seeds preserve one-time input effects and authored errors', async t => {
  const ordinary = ['"blue', '"inf', '"nan', '"', '[]'];
  for (const command of [false, true]) {
    const invalid = ordinary.concat(command ? [] : ['0', '-1', '0.5', '2147483647']);
    // Native C99 defines nonfinite/out-of-range rejection; the interpreter's
    // RANDOM cast is not an oracle for those undefined integer conversions.
    invalid.push('product 3e38 2', 'difference product 3e38 2 product 3e38 2');
    for (const input of invalid) {
      const instruction = command ? '(ReRaNdOm seen ' + input + ' )' : 'print RaNdOm seen ' + input;
      const source = 'to seen :value\n  print "seen\n  output :value\nend\n' +
        'to probe\n  ' + instruction + '\nend\nprobe\n';
      const native = c99Console(t, source);
      assert.deepEqual([native.status, native.stdout], [1, 'seen\n']);
      const match = /^program\.lgo:6:(\d+): (.+)\n$/.exec(native.stderr);
      assert.ok(match, native.stderr);
      assert.equal(Number(match[1]), command ? 4 : 9);
      assert.match(match[2], command ? /^ReRaNdOm doesn't like .* as input in probe$/ :
        /^RaNdOm doesn't like .* as input in probe$/);
      let calls = 0;
      const run = observe(await application(t, source), {randomU32() { calls++; return 0; }});
      assert.deepEqual(run, {status: 1, output: 'seen\n', events: [], diagnostics: [{
        file: 'program.lgo', line: 6, column: command ? 4 : 9, message: match[2],
      }]});
      assert.equal(calls, 0, 'validation must precede entropy');
      if (ordinary.includes(input) || ['0', '-1', '0.5'].includes(input)) {
        const interpreted = processResult(oracle, ['--batch'], {input: source});
        assert.deepEqual([interpreted.status, interpreted.stdout, interpreted.stderr],
          [1, 'seen\n', '<stdin>:8: ' + match[2] + '\n']);
      }
    }
  }
});

test('RANDOM and RERANDOM evaluate effectful inputs in source order only once', async t => {
  const source = 'to bound :n\n  print :n\n  output :n\nend\n' +
    'to reseed :n\n  print "seed\n  output :n\nend\n' +
    '(rerandom reseed 42)\nprint list random bound 7 random bound 13\n' +
    '(rerandom reseed -1)\nprint random bound 1000\n';
  const expected = 'seed\n7\n13\n4 7\nseed\n1000\n306\n';
  await compareConsole(t, source, expected);
  const native = c99Console(t, source);
  assert.deepEqual([native.status, native.stderr, native.stdout], [0, '', expected]);
});

test('parenthesized random inputs retain the shared staging bound and release completed calls', async t => {
  const nested = (count, value) => '(random sum 1 '.repeat(count) + value + ')'.repeat(count);
  const source = depth => 'to seedvalue\n  output ' + nested(depth, '100000') + '\nend\n' +
    'to reset\n  (rerandom seedvalue)\n  print random 1000\nend\nrerandom\nrepeat 2 [reset]\n';
  const valid = source(7);
  const native = c99Console(t, valid);
  assert.equal(native.status, 0, native.stderr);
  await compareConsole(t, valid, native.stdout);
  await compareConsole(t, 'to reset\n  (rerandom)\n  print random 1000\nend\nrepeat 2 [reset]\n', '422\n422\n');
  const overflowing = source(8);
  const failed = c99Console(t, overflowing);
  assert.equal(failed.status, 1);
  assert.match(failed.stderr, /Too many nested operations in seedvalue/);
  const interpreted = processResult(oracle, ['--batch'], {input: overflowing});
  assert.equal(interpreted.status, 1);
  assert.match(interpreted.stderr, /Too many nested operations in seedvalue/);
  const run = observe(await application(t, overflowing));
  assert.deepEqual(run, {status: 1, output: '', events: [], diagnostics: [{
    file: 'program.lgo', line: 2, column: overflowing.split('\n')[1].lastIndexOf('random ') + 1,
    message: 'Too many nested operations in seedvalue',
  }]});
});

test('RANDOM reads numeric words and resets seeded state after a failed run', async t => {
  const inputs = ['42.875', '01000', '-1.9', '65521', '4294967295', '1.99',
    '-4294967296', '2147483520', '1e30', '10', '2147483648', '97'];
  const source = 'repeat 6 [(rerandom readword) print random readword]\n';
  const input = inputs.join('\n');
  const cwd = workspace(t);
  writeFileSync(join(cwd, 'program.lgo'), source);
  const interpreted = processResult(oracle, ['program.lgo'], {cwd, input});
  const native = c99Console(t, source, input);
  assert.deepEqual([native.status, native.stderr, native.stdout], [0, '', interpreted.stdout]);
  assert.deepEqual([interpreted.status, interpreted.stderr], [0, '']);
  const run = observe(await application(t, source), {readByte: byteReader(Buffer.from(input))});
  assert.deepEqual([run.status, run.diagnostics, run.output], [0, [], native.stdout]);

  const failureSource = 'print random 10\n(rerandom 42)\nprint random 0\n';
  const failed = await application(t, failureSource);
  for (const draw of [7, 3]) {
    let calls = 0;
    const result = observe(failed, {randomU32() { calls++; return draw; }});
    assert.deepEqual(result, {status: 1, output: draw + '\n', events: [], diagnostics: [{
      file: 'program.lgo', line: 3, column: 7, message: "random doesn't like 0 as input",
    }]});
    assert.equal(calls, 1);
  }
});

test('every relocated JavaScript runtime carries the translated PCG implementation notice', t => {
  const cwd = workspace(t);
  for (const source of ['print "hello\n', 'rerandom\nprint random 10\n']) {
    writeFileSync(join(cwd, 'program.lgo'), source);
    const built = compile(cwd);
    assert.equal(built.status, 0, built.stderr);
    const generated = readFileSync(join(cwd, 'app.mjs'));
    assert.ok(generated.includes(fixture('third_party/pcg/LICENSE-MIT.txt')));
    assert.ok(generated.includes("Copyright 2014-2019 Melissa O'Neill and the PCG Project contributors."));
  }
});

test('startup SIN matches the native chord expression, nonfinite results and input effects', async t => {
  const source = fixture('tests/fixtures/compiler/startup-sin.lgo');
  const expected = fixture('tests/fixtures/compiler/startup-sin.stdout');
  await compareConsole(t, source, expected);
  const native = c99Console(t, source);
  assert.deepEqual([native.status, native.stderr, native.stdout], [0, '', expected]);
});

test('SIN preserves degree conversion across quadrant, large and binary32 boundary angles', async t => {
  const source = fixture('tests/fixtures/compiler/startup-sin-angles.lgo');
  const native = c99TurtleTrace(t, source);
  const runLogo = await application(t, source);
  // One ULP at the largest magnitudes below one; compare raw f32 distances
  // before PRINT's six-significant-digit spelling can conceal math differences.
  const tolerance = 2 ** -24;
  let maximumDelta = 0;
  assert.equal(native.length, 1 + 2 * 226);
  for (let replay = 0; replay < 2; replay++) {
    const run = observe(runLogo);
    assert.deepEqual([run.status, run.diagnostics, run.output], [0, [], '']);
    assert.equal(run.events.length, native.length);
    run.events.forEach((event, i) => {
      const expected = native[i];
      for (const field of Object.keys(expected)) {
        if (['x1', 'y1', 'x2', 'y2', 'heading'].includes(field)) {
          const delta = Math.abs(event[field] - expected[field]);
          maximumDelta = Math.max(maximumDelta, delta);
          assert.ok(delta <= tolerance, 'SIN event ' + i + ' ' + field + ': ' +
            event[field] + ' differs from native ' + expected[field]);
        } else {
          assert.equal(event[field], expected[field], 'SIN event ' + i + ' ' + field);
        }
      }
    });
  }
  t.diagnostic('SIN raw C99 comparison: 226 angles, two runs, maximum absolute delta ' +
    maximumDelta + ', tolerance ' + tolerance);
});

test('SIN runtime numeric words agree with interpreter and C99 after binary32 rounding', async t => {
  const inputs = ['-3.75', '0', '-0', '30', '90', '180', '270', '360', '-720',
    '89.9999999', '90.000004', '16777217', '-2147483649',
    '3.40282347e38', '-1e35', '1n45'];
  const source = 'repeat ' + inputs.length + ' [print sin readword]\n';
  const input = inputs.join('\n');
  const cwd = workspace(t);
  writeFileSync(join(cwd, 'program.lgo'), source);
  const interpreted = processResult(oracle, ['program.lgo'], {cwd, input});
  const native = c99Console(t, source, input);
  assert.deepEqual([native.status, native.stderr, native.stdout], [0, '', interpreted.stdout]);
  assert.deepEqual([interpreted.status, interpreted.stderr], [0, '']);
  const run = observe(await application(t, source), {readByte: byteReader(Buffer.from(input))});
  assert.deepEqual([run.status, run.diagnostics], [0, []]);
  const actual = run.output.trimEnd().split('\n');
  const expected = interpreted.stdout.trimEnd().split('\n');
  assert.equal(actual.length, inputs.length);
  assert.equal(expected.length, inputs.length);
  let maximumDelta = 0;
  for (let i = 0; i < inputs.length; i++) {
    const number = word => Number(word.replace('n', 'e-'));
    const delta = Math.abs(number(actual[i]) - number(expected[i]));
    maximumDelta = Math.max(maximumDelta, delta);
    // PRINT exposes six significant digits; raw binary32 has the stricter
    // 2^-24 native oracle check above, independently of this spelling bound.
    assert.ok(delta <= 0.000001, inputs[i] + ': ' + actual[i] + ' != ' + expected[i]);
  }
  t.diagnostic('SIN numeric-word console comparison: maximum absolute delta ' + maximumDelta);
});

test('SIN keeps negative zero through raw turtle distance evaluation', async t => {
  const source = 'pu setpos [-0 -0] fd sin -0\n';
  const expected = c99TurtleTrace(t, source);
  const run = observe(await application(t, source));
  assert.deepEqual([run.status, run.diagnostics], [0, []]);
  assert.deepEqual(run.events, expected);
  assert.ok(Object.is(expected.at(-1).y2, -0), 'native SIN(-0) preserves its sign');
  assert.ok(Object.is(run.events.at(-1).y2, -0), 'JavaScript SIN(-0) preserves its sign');
});

test('SIN invalid inputs keep their authored location after one effectful reporter call', async t => {
  for (const input of ['"hello', '"inf', '"nan', '"', '[]', ':unset']) {
    const source = 'to seen :x\n  print "seen\n  output :x\nend\n' +
      'to probe\n  local "unset\n  print sum sin seen 30 SiN seen ' + input +
      '\nend\nprobe\n';
    const column = source.split('\n')[6].indexOf('SiN') + 1;
    const interpreted = processResult(oracle, ['--batch'], {input: source});
    const native = c99Console(t, source);
    assert.deepEqual([native.status, native.stdout], [1, 'seen\nseen\n']);
    const prefix = 'program.lgo:7:' + column + ': ';
    assert.ok(native.stderr.startsWith(prefix), native.stderr);
    const message = native.stderr.slice(prefix.length).trimEnd();
    assert.match(message, /^SiN doesn't like .* as input in probe$/);
    assert.deepEqual([interpreted.status, interpreted.stdout, interpreted.stderr],
      [1, 'seen\nseen\n', '<stdin>:9: ' + message + '\n']);
    assert.deepEqual(observe(await application(t, source)), {status: 1, output: 'seen\nseen\n', events: [],
      diagnostics: [{file: 'program.lgo', line: 7, column, message}]});
  }
});

test('parenthesized SIN shares the interpreter staging limit and releases completed inputs', async t => {
  const nested = (count, expression) => '(sin '.repeat(count) + expression + ')'.repeat(count);
  const source = depth => 'to inside\n  output ' + nested(depth, '0') + '\nend\n' +
    'to outside\n  print ' + nested(4, 'inside') + '\nend\nrepeat 2 [outside]\n';
  await compareConsole(t, source(4), '0\n0\n');
  const native = c99Console(t, source(4));
  assert.deepEqual([native.status, native.stderr, native.stdout], [0, '', '0\n0\n']);
  const overflowing = source(5);
  const interpreted = processResult(oracle, ['--batch'], {input: overflowing});
  assert.equal(interpreted.status, 1);
  assert.match(interpreted.stderr, /Too many nested operations in inside/);
  const run = observe(await application(t, overflowing));
  assert.deepEqual(run, {status: 1, output: '', events: [], diagnostics: [{
    file: 'program.lgo', line: 2, column: overflowing.split('\n')[1].lastIndexOf('sin ') + 1,
    message: 'Too many nested operations in inside',
  }]});
});

test('startup REMAINDER matches interpreter and C99 signed binary32 truncation', async t => {
  const source = fixture('tests/fixtures/compiler/startup-remainder.lgo');
  const expected = fixture('tests/fixtures/compiler/startup-remainder.stdout');
  await compareConsole(t, source, expected);
  const native = c99Console(t, source);
  assert.deepEqual([native.status, native.stderr, native.stdout], [0, '', expected]);
});

test('REMAINDER converts runtime words and handles finite binary32 boundary operands', async t => {
  const pairs = [['3.40282347e38', '7'], ['-3.40282347e38', '7'],
    ['16777217', '3'], ['-2147483649', '-3'], ['9', '4294967296'],
    ['1.99999999', '2'], ['-0', '3'], ['1n45', '2']];
  const source = 'repeat ' + pairs.length + ' [print remainder readword readword]\n';
  const input = pairs.flat().join('\n') + '\n';
  const cwd = workspace(t);
  writeFileSync(join(cwd, 'program.lgo'), source);
  const interpreted = processResult(oracle, ['program.lgo'], {cwd, input});
  assert.deepEqual([interpreted.status, interpreted.stderr], [0, '']);
  const native = c99Console(t, source, input);
  assert.deepEqual([native.status, native.stderr, native.stdout], [0, '', interpreted.stdout]);
  const runLogo = await application(t, source);
  for (let replay = 0; replay < 2; replay++) {
    const run = observe(runLogo, {readByte: byteReader(Buffer.from(input))});
    assert.deepEqual([run.status, run.diagnostics, run.output], [0, [], interpreted.stdout]);
  }
});

test('REMAINDER reports authored errors after both inputs execute exactly once', async t => {
  for (const [a, b, message] of [
    ['[blue]', '2', "ReMaInDeR doesn't like [blue] as input"],
    ['2', '"x', "ReMaInDeR doesn't like x as input"],
    ['"1e999', '0', "ReMaInDeR doesn't like 1e999 as input"],
    ['2', '"1e999', "ReMaInDeR doesn't like 1e999 as input"],
    ['1e30 * 1e30', '"x', "ReMaInDeR doesn't like inf as input"],
    ['0 - (1e30 * 1e30)', '0', "ReMaInDeR doesn't like -inf as input"],
    ['0 * (1e30 * 1e30)', '[blue]', "ReMaInDeR doesn't like nan as input"],
    ['2', '1e30 * 1e30', "ReMaInDeR doesn't like inf as input"],
    ['2', '0 - (1e30 * 1e30)', "ReMaInDeR doesn't like -inf as input"],
    ['2', '0 * (1e30 * 1e30)', "ReMaInDeR doesn't like nan as input"],
    ['3', '-0.75', "Can't divide by zero"],
    ['-3', '0', "Can't divide by zero"],
  ]) {
    const source = 'to seen :x\n  print "seen\n  output :x\nend\n' +
      'to probe\n  print (ReMaInDeR seen ' + a + ' seen ' + b + ')\nend\nprobe\n';
    const native = c99Console(t, source);
    const column = source.split('\n')[5].indexOf('ReMaInDeR') + 1;
    const diagnostic = message + ' in probe';
    assert.deepEqual([native.status, native.stdout, native.stderr],
      [1, 'seen\nseen\n', 'program.lgo:6:' + column + ': ' + diagnostic + '\n']);
    const interpreted = processResult(oracle, ['--batch'], {input: source});
    assert.deepEqual([interpreted.status, interpreted.stdout], [1, 'seen\nseen\n']);
    assert.ok(interpreted.stderr.includes(diagnostic), interpreted.stderr);
    const runLogo = await application(t, source);
    for (let replay = 0; replay < 2; replay++) {
      assert.deepEqual(observe(runLogo), {status: 1, output: 'seen\nseen\n', events: [],
        diagnostics: [{file: 'program.lgo', line: 6, column, message: diagnostic}]});
    }
  }
});

test('REMAINDER normalizes negative exact multiples to positive zero in raw turtle events', async t => {
  const source = 'pu setpos [-0 -0] fd remainder -6 3\n';
  const expected = c99TurtleTrace(t, source);
  const run = observe(await application(t, source));
  assert.deepEqual([run.status, run.diagnostics, run.events], [0, [], expected]);
  assert.ok(Object.is(run.events.at(-1).y2, 0));
});

test('parenthesized REMAINDER shares the staging limit and releases completed inputs', async t => {
  const nested = (count, expression) => '(remainder '.repeat(count) + expression + ' 7)'.repeat(count);
  const source = depth => 'to inside\n  output ' + nested(depth, '-3.75') + '\nend\n' +
    'to outside\n  print ' + nested(4, 'inside') + '\nend\nrepeat 2 [outside]\n';
  await compareConsole(t, source(4), '-3\n-3\n');
  const native = c99Console(t, source(4));
  assert.deepEqual([native.status, native.stderr, native.stdout], [0, '', '-3\n-3\n']);
  const overflowing = source(5);
  const interpreted = processResult(oracle, ['--batch'], {input: overflowing});
  assert.equal(interpreted.status, 1);
  assert.match(interpreted.stderr, /Too many nested operations in inside/);
  const run = observe(await application(t, overflowing));
  assert.deepEqual(run, {status: 1, output: '', events: [], diagnostics: [{
    file: 'program.lgo', line: 2, column: overflowing.split('\n')[1].lastIndexOf('remainder ') + 1,
    message: 'Too many nested operations in inside',
  }]});
});

test('WHILE matches the interpreter and C99 through dynamic scopes, nested loops and procedure exits', async t => {
  const source = fixture('tests/fixtures/compiler/startup-while.lgo');
  const expected = fixture('tests/fixtures/compiler/startup-while.stdout');
  await compareConsole(t, source, expected);
  const native = c99Console(t, source);
  assert.deepEqual([native.status, native.stderr, native.stdout], [0, '', expected]);
});

test('WHILE predicates inherit the enclosing REPCOUNT and reevaluate after the final body', async t => {
  const source = [
    'to permitted', '  print se "predicate repcount', '  output :tries < 1', 'end',
    'to one', '  localmake "tries 0',
    '  while [permitted] [print se "body repcount make "tries :tries + 1]', 'end',
    'repeat 2 [one print repcount]', 'print repcount',
  ].join('\n') + '\n';
  const expected = 'predicate 1\nbody 1\npredicate 1\n1\n' +
    'predicate 2\nbody 2\npredicate 2\n2\n-1\n';
  await compareConsole(t, source, expected);
  const native = c99Console(t, source);
  assert.deepEqual([native.status, native.stderr, native.stdout], [0, '', expected]);
});

test('WHILE consumes each runtime predicate and body input once and preserves the final false effect', async t => {
  const source = [
    'to permit', '  make "checks :checks + 1', '  print :checks', '  output readword', 'end',
    'make "checks 0', 'while [permit] [print readword]', 'print :checks', 'print readword',
  ].join('\n') + '\n';
  const input = 'true\nOne\ntRuE\nTwo\nfalse\ntail\n';
  const expected = '1\nOne\n2\nTwo\n3\n3\ntail\n';
  const cwd = workspace(t);
  writeFileSync(join(cwd, 'program.lgo'), source);
  const interpreted = processResult(oracle, ['program.lgo'], {cwd, input});
  const native = c99Console(t, source, input);
  for (const result of [interpreted, native])
    assert.deepEqual([result.status, result.stderr, result.stdout], [0, '', expected]);
  const runLogo = await application(t, source);
  for (let replay = 0; replay < 2; replay++) {
    const result = observe(runLogo, {readByte: byteReader(Buffer.from(input))});
    assert.deepEqual(result, {status: 0, output: expected, diagnostics: [], events: []});
  }
});

test('WHILE rejects non-Boolean predicates at the loop after one effectful reporter call', async t => {
  for (const input of ['0', '1', '"truex', '"', '[]', '[true]', ':unset',
    'product 1e30 1e30', '0 * (1e30 * 1e30)']) {
    const source = 'to seen :x\n  print "seen\n  output :x\nend\n' +
      'to probe\n  local "unset\n  WhIlE [seen ' + input + '] [print "unreachable]\nend\nprobe\n';
    const message = 'while is not true or false in probe';
    const interpreted = processResult(oracle, ['--batch'], {input: source});
    const native = c99Console(t, source);
    assert.deepEqual([interpreted.status, interpreted.stdout, interpreted.stderr],
      [1, 'seen\n', '<stdin>:9: ' + message + '\n']);
    assert.deepEqual([native.status, native.stdout, native.stderr],
      [1, 'seen\n', 'program.lgo:7:3: ' + message + '\n']);
    const runLogo = await application(t, source);
    for (let replay = 0; replay < 2; replay++)
      assert.deepEqual(observe(runLogo), {status: 1, output: 'seen\n', events: [],
        diagnostics: [{file: 'program.lgo', line: 7, column: 3, message}]});
  }
});

test('WHILE keeps predicate failures at their expression and diagnoses a missing root result at the loop', async t => {
  for (const [definition, predicate, line, column, message] of [
    ['to check\n  output quotient 1 0\nend\n', 'check', 2, 10, "Can't divide by zero in check"],
    ['to check\n  stop\nend\n', 'check', 5, 3, 'while is not true or false in probe'],
  ]) {
    const source = definition + 'to probe\n  while [' + predicate + '] [print "unreachable]\nend\nprobe\n';
    const interpreted = processResult(oracle, ['--batch'], {input: source});
    const native = c99Console(t, source);
    assert.deepEqual([interpreted.status, interpreted.stdout], [1, '']);
    assert.ok(interpreted.stderr.includes(message), interpreted.stderr);
    assert.deepEqual([native.status, native.stdout, native.stderr],
      [1, '', 'program.lgo:' + line + ':' + column + ': ' + message + '\n']);
    assert.deepEqual(observe(await application(t, source)), {status: 1, output: '', events: [],
      diagnostics: [{file: 'program.lgo', line, column, message}]});
  }
});

test('WHILE does not relax the compiled required-output check for a nested predicate input', async t => {
  const source = 'to check\n  print "checked\n  stop\nend\n' +
    'to probe\n  while [not check] [print "unreachable]\nend\nprobe\n';
  const interpreted = processResult(oracle, ['--batch'], {input: source});
  assert.deepEqual([interpreted.status, interpreted.stdout, interpreted.stderr],
    [1, 'checked\n', '<stdin>:8: while is not true or false in probe\n']);
  // The compiled profile requires an output from a procedure used as a
  // reporter input. Suppressing WHILE's root check must not suppress this
  // existing stricter diagnostic for the input to NOT.
  const message = "check didn't output in probe";
  const native = c99Console(t, source);
  assert.deepEqual([native.status, native.stdout, native.stderr],
    [1, 'checked\n', 'program.lgo:6:14: ' + message + '\n']);
  assert.deepEqual(observe(await application(t, source)), {status: 1, output: 'checked\n', events: [],
    diagnostics: [{file: 'program.lgo', line: 6, column: 14, message}]});
});

test('empty WHILE polls before the predicate and a cancelled or rejected run can finish on restart', async t => {
  const source = 'print "start\n  WhIlE [true] []\nprint "unreachable\n';
  const runLogo = await application(t, source);
  for (let attempt = 0; attempt < 2; ++attempt) {
    let polls = 0;
    const result = observe(runLogo, {cancelled: () => ++polls === 5});
    assert.equal(polls, 5);
    assert.deepEqual(result, {status: 2, output: 'start\n', events: [],
      diagnostics: [{file: 'program.lgo', line: 2, column: 3, message: 'Stopped!'}]});
  }

  const finite = await application(t, 'print "start\nmake "n 0\n' +
    '  while [:n < 20] [make "n :n + 1]\nprint :n\n');
  let polls = 0;
  const cancelled = observe(finite, {cancelled: () => ++polls === 5});
  assert.deepEqual(cancelled, {status: 2, output: 'start\n', events: [],
    diagnostics: [{file: 'program.lgo', line: 3, column: 3, message: 'Stopped!'}]});
  const refused = observe(finite, {write: () => false});
  assert.deepEqual(refused, {status: 1, output: '', events: [],
    diagnostics: [{file: 'program.lgo', line: 1, column: 1, message: 'Output failed'}]});
  assert.deepEqual(observe(finite), {status: 0, output: 'start\n20\n', events: [], diagnostics: []});
});

test('WHILE cancellation precedes predicate input and a Boolean failure allows a successful fresh run', async t => {
  const runLogo = await application(t, '  while [readword] [print "body]\nprint "done\n');
  let reads = 0, polls = 0;
  assert.deepEqual(observe(runLogo, {cancelled: () => ++polls === 2, readByte() { ++reads; return 10; }}),
    {status: 2, output: '', events: [], diagnostics: [
      {file: 'program.lgo', line: 1, column: 3, message: 'Stopped!'}]});
  assert.equal(polls, 2, 'the first poll starts the run; the second enters WHILE');
  assert.equal(reads, 0, 'cancellation must prevent predicate input effects');
  assert.deepEqual(observe(runLogo, {readByte: byteReader(Buffer.from('invalid\n'))}),
    {status: 1, output: '', events: [], diagnostics: [
      {file: 'program.lgo', line: 1, column: 3, message: 'while is not true or false'}]});
  for (let replay = 0; replay < 2; replay++)
    assert.deepEqual(observe(runLogo, {readByte: byteReader(Buffer.from('true\nfalse\n'))}),
      {status: 0, output: 'body\ndone\n', events: [], diagnostics: []});
});

test('WHILE keeps literal-block refusals atomic and rejects an empty or multi-expression predicate', t => {
  const cwd = workspace(t);
  writeFileSync(join(cwd, 'program.lgo'), 'print "ok\n');
  assert.equal(compile(cwd).status, 0);
  const previous = readFileSync(join(cwd, 'app.mjs'));
  for (const [source, column, message] of [
    ['while :condition []\n', 7, 'expected a literal WHILE predicate'],
    ['while [] []\n', 8, 'expected an expression'],
    ['while [true false] []\n', 13, 'expected a single expression in the WHILE predicate'],
    ['while [true] :body\n', 14, 'expected a literal instruction block'],
  ]) {
    writeFileSync(join(cwd, 'program.lgo'), source);
    const result = compile(cwd);
    assert.equal(result.status, 1);
    assert.ok(result.stderr.startsWith('program.lgo:1:' + column + ': '), result.stderr);
    assert.ok(result.stderr.includes(message), result.stderr);
    assert.deepEqual(readFileSync(join(cwd, 'app.mjs')), previous);
  }
});

test('BEFORE? and BEFOREP match interpreter and C99 word ordering and input effects', async t => {
  const source = fixture('tests/fixtures/compiler/startup-before.lgo');
  const expected = fixture('tests/fixtures/compiler/startup-before.stdout');
  await compareConsole(t, source, expected);
  const native = c99Console(t, source);
  assert.deepEqual([native.status, native.stderr, native.stdout], [0, '', expected]);
});

test('BEFOREP compares complete runtime byte words without numeric or case folding', async t => {
  const pairs = [['', ''], ['', 'a'], ['a', ''], ['007', '02'], ['1e999', '2'],
    ['\x80', '\xff'], ['\xff', 'z'], ['A'.repeat(255), 'A'.repeat(254) + 'B']];
  const source = 'repeat ' + pairs.length + ' [print beforep readword readword]\n';
  const input = Buffer.from(pairs.flat().join('\n') + '\n', 'latin1');
  const expected = 'false\ntrue\nfalse\ntrue\ntrue\ntrue\nfalse\ntrue\n';
  const cwd = workspace(t);
  writeFileSync(join(cwd, 'program.lgo'), source);
  const interpreted = processResult(oracle, ['program.lgo'], {cwd, input});
  assert.deepEqual([interpreted.status, interpreted.stderr, interpreted.stdout], [0, '', expected]);
  const native = c99Console(t, source, input);
  assert.deepEqual([native.status, native.stderr, native.stdout], [0, '', expected]);
  const runLogo = await application(t, source);
  for (let replay = 0; replay < 2; replay++) {
    const run = observe(runLogo, {readByte: byteReader(input)});
    assert.deepEqual([run.status, run.diagnostics, run.output], [0, [], expected]);
  }
});

test('BEFOREP validates the left word first after both effectful inputs run once', async t => {
  for (const [left, right, value] of [
    ['[blue]', '[gold]', '[blue]'], ['[blue]', '"a', '[blue]'],
    ['"a', '[gold]', '[gold]'], ['[]', '[]', '[]'],
  ]) {
    const source = 'to seen :label :value\n  print :label\n  output :value\nend\n' +
      'to probe\n  print (BeFoReP seen "left ' + left + ' seen "right ' + right + ')\nend\nprobe\n';
    const message = "BeFoReP doesn't like " + value + ' as input in probe';
    const native = c99Console(t, source);
    assert.deepEqual([native.status, native.stdout, native.stderr],
      [1, 'left\nright\n', 'program.lgo:6:10: ' + message + '\n']);
    const interpreted = processResult(oracle, ['--batch'], {input: source});
    assert.deepEqual([interpreted.status, interpreted.stdout], [1, 'left\nright\n']);
    assert.ok(interpreted.stderr.includes(message), interpreted.stderr);
    const runLogo = await application(t, source, 'edited ü.lgo');
    for (let replay = 0; replay < 2; replay++) {
      assert.deepEqual(observe(runLogo), {status: 1, output: 'left\nright\n', events: [],
        diagnostics: [{file: 'edited ü.lgo', line: 6, column: 10, message}]});
    }
  }
});

test('BEFORE? preserves unassigned locals and an input failure before word validation', async t => {
  for (const [instruction, column, message, printed] of [
    ['print BeFoRe? :unset [blue]', 9, "BeFoRe? doesn't like  as input", ''],
    ['print BeFoRe? "a :unset', 9, "BeFoRe? doesn't like  as input", ''],
    ['print BeFoRe? [blue] quotient 1 0', 24, "Can't divide by zero", ''],
  ]) {
    const source = 'to empty\n  print "called\nend\nto probe\n  local "unset\n  ' + instruction + '\nend\nprobe\n';
    const native = c99Console(t, source);
    assert.deepEqual([native.status, native.stdout, native.stderr],
      [1, printed, 'program.lgo:6:' + column + ': ' + message + ' in probe\n']);
    const interpreted = processResult(oracle, ['--batch'], {input: source});
    assert.deepEqual([interpreted.status, interpreted.stdout], [1, printed]);
    assert.ok(interpreted.stderr.includes(message), interpreted.stderr);
    assert.deepEqual(observe(await application(t, source)), {status: 1, output: printed, events: [],
      diagnostics: [{file: 'program.lgo', line: 6, column, message: message + ' in probe'}]});
  }
});

test('BEFORE? retains the compiled required-output check at an empty input procedure', async t => {
  const source = 'to empty\n  print "called\nend\nto probe\n  print BeFoRe? [blue] empty\nend\nprobe\n';
  // Like other compiled reporters, BEFORE? requires a result before validating
  // either word. This preserves the existing C99 strict required-output contract.
  const native = c99Console(t, source);
  assert.deepEqual([native.status, native.stdout, native.stderr],
    [1, 'called\n', "program.lgo:5:24: empty didn't output in probe\n"]);
  assert.deepEqual(observe(await application(t, source)), {status: 1, output: 'called\n', events: [],
    diagnostics: [{file: 'program.lgo', line: 5, column: 24, message: "empty didn't output in probe"}]});
});

test('parenthesized BEFOREP shares the staging bound across calls and releases inputs', async t => {
  const nested = (count, expression) => '(beforep '.repeat(count) + expression + ' "z)'.repeat(count);
  const source = depth => 'to inside\n  output ' + nested(depth, '"a') + '\nend\n' +
    'to outside\n  print ' + nested(4, 'inside') + '\nend\nrepeat 2 [outside]\n';
  await compareConsole(t, source(4), 'true\ntrue\n');
  const native = c99Console(t, source(4));
  assert.deepEqual([native.status, native.stderr, native.stdout], [0, '', 'true\ntrue\n']);
  const overflowing = source(5);
  const interpreted = processResult(oracle, ['--batch'], {input: overflowing});
  assert.equal(interpreted.status, 1);
  assert.match(interpreted.stderr, /Too many nested operations in inside/);
  const column = overflowing.split('\n')[1].lastIndexOf('beforep ') + 1;
  const failure = c99Console(t, overflowing);
  assert.deepEqual([failure.status, failure.stdout, failure.stderr],
    [1, '', 'program.lgo:2:' + column + ': Too many nested operations in inside\n']);
  assert.deepEqual(observe(await application(t, overflowing)), {status: 1, output: '', events: [], diagnostics: [{
    file: 'program.lgo', line: 2, column, message: 'Too many nested operations in inside',
  }]});
});

test('FIRST matches interpreter and C99 word spelling, list shape, ownership and input effects', async t => {
  const source = fixture('tests/fixtures/compiler/startup-first.lgo');
  const expected = fixture('tests/fixtures/compiler/startup-first.stdout');
  await compareConsole(t, source, expected);
  const native = c99Console(t, source);
  assert.deepEqual([native.status, native.stderr, native.stdout], [0, '', expected]);
});

test('FIRST retains the first byte of runtime words after subsequent input', async t => {
  const pairs = [['AbCd', 'one'], ['007', 'two'], ['+2', 'three'], ['-1.25', 'four'],
    ['1e999', 'five'], ['\tvalue', 'six'], ['\x80word', 'seven'], ['\xffword', 'eight'],
    ['a'.repeat(255), 'nine']];
  const source = 'repeat ' + pairs.length + ' [make "held first readword print readword print :held]\n';
  const input = Buffer.from(pairs.flat().join('\n') + '\n', 'latin1');
  const expected = 'one\nA\ntwo\n0\nthree\n+\nfour\n-\nfive\n1\nsix\n\t\nseven\n\x80\neight\n\xff\nnine\na\n';
  const cwd = workspace(t);
  writeFileSync(join(cwd, 'program.lgo'), source);
  const interpreted = processResult(oracle, ['program.lgo'], {cwd, input, encoding: 'latin1'});
  assert.deepEqual([interpreted.status, interpreted.stderr, interpreted.stdout], [0, '', expected]);
  const native = c99Console(t, source, input, {encoding: 'latin1'});
  assert.deepEqual([native.status, native.stderr, native.stdout], [0, '', expected]);
  const runLogo = await application(t, source);
  for (let replay = 0; replay < 2; replay++) {
    const run = observe(runLogo, {readByte: byteReader(input)});
    assert.deepEqual([run.status, run.diagnostics, run.output], [0, [], expected]);
  }
});

test('FIRST reports empty words, lists and unassigned locals after one effectful input', async t => {
  for (const [value, cause] of [
    ['"', 'Too few items in '], ['[]', 'Too few items in []'],
    ['(list)', 'Too few items in []'], ['(sentence)', 'Too few items in []'],
    [':unset', "FiRsT doesn't like  as input"],
  ]) {
    const source = 'to seen :value\n  print "seen\n  output :value\nend\n' +
      'to probe\n  local "unset\n  print FiRsT seen ' + value + '\n  print "unreachable\nend\nprobe\n';
    const message = cause + ' in probe';
    const interpreted = processResult(oracle, ['--batch'], {input: source});
    assert.deepEqual([interpreted.status, interpreted.stdout, interpreted.stderr],
      [1, 'seen\n', '<stdin>:10: ' + message + '\n']);
    const native = c99Console(t, source);
    assert.deepEqual([native.status, native.stdout, native.stderr],
      [1, 'seen\n', 'program.lgo:7:9: ' + message + '\n']);
    const runLogo = await application(t, source, 'edited ü.lgo');
    for (let replay = 0; replay < 2; replay++) {
      assert.deepEqual(observe(runLogo), {status: 1, output: 'seen\n', events: [],
        diagnostics: [{file: 'edited ü.lgo', line: 7, column: 9, message}]});
    }
  }
});

test('FIRST retains nested input failure and required-output diagnostics', async t => {
  for (const [input, printed, message] of [
    ['quotient 1 0', '', "Can't divide by zero in probe"],
    ['empty', 'called\n', "empty didn't output in probe"],
  ]) {
    const source = 'to empty\n  print "called\nend\n' +
      'to probe\n  print FiRsT ' + input + '\n  print "unreachable\nend\nprobe\n';
    // Like BEFORE?, FIRST retains the existing C99 strict required-output
    // check. The interpreter can abandon a primitive after a command input.
    if (input !== 'empty') {
      const interpreted = processResult(oracle, ['--batch'], {input: source});
      assert.deepEqual([interpreted.status, interpreted.stdout], [1, printed]);
      assert.ok(interpreted.stderr.includes(message), interpreted.stderr);
    }
    const native = c99Console(t, source);
    assert.deepEqual([native.status, native.stdout, native.stderr],
      [1, printed, 'program.lgo:5:15: ' + message + '\n']);
    assert.deepEqual(observe(await application(t, source)), {status: 1, output: printed, events: [],
      diagnostics: [{file: 'program.lgo', line: 5, column: 15, message}]});
  }
});

test('FIRST distinguishes blank input and EOF, then restarts with a nonempty word', async t => {
  const source = 'to receive\n  print FiRsT readword\nend\nreceive\nprint "done\n';
  const runLogo = await application(t, source);
  const cwd = workspace(t);
  writeFileSync(join(cwd, 'program.lgo'), source);
  for (const [input, word] of [['\n', ''], ['', '[]']]) {
    const message = 'Too few items in ' + word + ' in receive';
    const interpreted = processResult(oracle, ['program.lgo'], {cwd, input});
    assert.deepEqual([interpreted.status, interpreted.stdout], [1, '']);
    assert.ok(interpreted.stderr.includes(message), interpreted.stderr);
    const native = c99Console(t, source, input);
    assert.deepEqual([native.status, native.stdout, native.stderr],
      [1, '', 'program.lgo:2:9: ' + message + '\n']);
    assert.deepEqual(observe(runLogo, {readByte: byteReader(Buffer.from(input))}),
      {status: 1, output: '', events: [],
        diagnostics: [{file: 'program.lgo', line: 2, column: 9, message}]});
    const fresh = observe(runLogo, {readByte: byteReader(Buffer.from('007\n'))});
    assert.deepEqual([fresh.status, fresh.diagnostics, fresh.output], [0, [], '0\ndone\n']);
  }
});

test('parenthesized FIRST shares the staging bound across calls and releases inputs', async t => {
  const nested = (count, expression) => '(first '.repeat(count) + expression + ')'.repeat(count);
  const source = depth => 'to inside\n  output ' + nested(depth, '"abcd') + '\nend\n' +
    'to outside\n  print ' + nested(4, 'inside') + '\nend\nrepeat 2 [outside]\n';
  await compareConsole(t, source(4), 'a\na\n');
  const native = c99Console(t, source(4));
  assert.deepEqual([native.status, native.stderr, native.stdout], [0, '', 'a\na\n']);
  const overflowing = source(5);
  const interpreted = processResult(oracle, ['--batch'], {input: overflowing});
  assert.equal(interpreted.status, 1);
  assert.match(interpreted.stderr, /Too many nested operations in inside/);
  const column = overflowing.split('\n')[1].lastIndexOf('first ') + 1;
  const failure = c99Console(t, overflowing);
  assert.deepEqual([failure.status, failure.stdout, failure.stderr],
    [1, '', 'program.lgo:2:' + column + ': Too many nested operations in inside\n']);
  assert.deepEqual(observe(await application(t, overflowing)), {status: 1, output: '', events: [], diagnostics: [{
    file: 'program.lgo', line: 2, column, message: 'Too many nested operations in inside',
  }]});
});

test('REVERSE matches interpreter and C99 spelling, outer list order, ownership and input effects', async t => {
  const source = fixture('tests/fixtures/compiler/startup-reverse.lgo');
  const expected = fixture('tests/fixtures/compiler/startup-reverse.stdout');
  await compareConsole(t, source, expected);
  const native = c99Console(t, source);
  assert.deepEqual([native.status, native.stderr, native.stdout], [0, '', expected]);
});

test('REVERSE preserves complete runtime byte words and their originals after subsequent input', async t => {
  const cases = [
    ['AbCd', 'one', 'dCbA'], ['007', 'two', '700'], ['+2', 'three', '2+'],
    ['-1.25', 'four', '52.1-'], ['1e999', 'five', '999e1'], ['\tvalue', 'six', 'eulav\t'],
    ['\x80word', 'seven', 'drow\x80'], ['\xffword', 'eight', 'drow\xff'],
    ['\x80x\xff', 'nine', '\xffx\x80'], ['a'.repeat(253) + 'Bc', 'ten', 'cB' + 'a'.repeat(253)],
  ];
  const source = 'repeat ' + cases.length + ' [make "original readword make "held reverse :original ' +
    'print readword print :held print :original]\n';
  const input = Buffer.from(cases.map(([word, label]) => word + '\n' + label + '\n').join(''), 'latin1');
  const expected = cases.map(([word, label, reversed]) => label + '\n' + reversed + '\n' + word + '\n').join('');
  const cwd = workspace(t);
  writeFileSync(join(cwd, 'program.lgo'), source);
  const interpreted = processResult(oracle, ['program.lgo'], {cwd, input, encoding: 'latin1'});
  assert.deepEqual([interpreted.status, interpreted.stderr, interpreted.stdout], [0, '', expected]);
  const native = c99Console(t, source, input, {encoding: 'latin1'});
  assert.deepEqual([native.status, native.stderr, native.stdout], [0, '', expected]);
  const runLogo = await application(t, source);
  for (let replay = 0; replay < 2; replay++) {
    const run = observe(runLogo, {readByte: byteReader(input)});
    assert.deepEqual([run.status, run.diagnostics, run.output], [0, [], expected]);
  }
});

test('REVERSE reports an unassigned local after evaluating its input once', async t => {
  const source = 'to seen :value\n  print "seen\n  output :value\nend\n' +
    'to probe\n  local "unset\n  print ReVeRsE seen :unset\n  print "unreachable\nend\nprobe\n';
  const message = "ReVeRsE doesn't like  as input in probe";
  const interpreted = processResult(oracle, ['--batch'], {input: source});
  assert.deepEqual([interpreted.status, interpreted.stdout, interpreted.stderr],
    [1, 'seen\n', '<stdin>:10: ' + message + '\n']);
  const native = c99Console(t, source);
  assert.deepEqual([native.status, native.stdout, native.stderr],
    [1, 'seen\n', 'program.lgo:7:9: ' + message + '\n']);
  const runLogo = await application(t, source, 'edited ü.lgo');
  for (let replay = 0; replay < 2; replay++) {
    assert.deepEqual(observe(runLogo), {status: 1, output: 'seen\n', events: [],
      diagnostics: [{file: 'edited ü.lgo', line: 7, column: 9, message}]});
  }
});

test('REVERSE retains nested input failure and required-output diagnostics', async t => {
  for (const [input, printed, message] of [
    ['quotient 1 0', '', "Can't divide by zero in probe"],
    ['empty', 'called\n', "empty didn't output in probe"],
  ]) {
    const source = 'to empty\n  print "called\nend\n' +
      'to probe\n  print ReVeRsE ' + input + '\n  print "unreachable\nend\nprobe\n';
    // Keep the compiled profile's required-output check for a command used
    // as a reporter input, as for FIRST and the other admitted reporters.
    if (input !== 'empty') {
      const interpreted = processResult(oracle, ['--batch'], {input: source});
      assert.deepEqual([interpreted.status, interpreted.stdout], [1, printed]);
      assert.ok(interpreted.stderr.includes(message), interpreted.stderr);
    }
    const native = c99Console(t, source);
    assert.deepEqual([native.status, native.stdout, native.stderr],
      [1, printed, 'program.lgo:5:17: ' + message + '\n']);
    assert.deepEqual(observe(await application(t, source)), {status: 1, output: printed, events: [],
      diagnostics: [{file: 'program.lgo', line: 5, column: 17, message}]});
  }
});

test('REVERSE retains the empty word or list distinction for blank input and EOF across fresh runs', async t => {
  const source = 'make "result reverse readword\nprint wordp :result\nprint listp :result\n' +
    'print count :result\nprint :result\n';
  const runLogo = await application(t, source);
  const cwd = workspace(t);
  writeFileSync(join(cwd, 'program.lgo'), source);
  for (const [input, expected] of [['\n', 'true\nfalse\n0\n\n'], ['', 'false\ntrue\n0\n\n'],
    ['007\n', 'true\nfalse\n3\n700\n']]) {
    const interpreted = processResult(oracle, ['program.lgo'], {cwd, input});
    assert.deepEqual([interpreted.status, interpreted.stderr, interpreted.stdout], [0, '', expected]);
    const native = c99Console(t, source, input);
    assert.deepEqual([native.status, native.stderr, native.stdout], [0, '', expected]);
    assert.deepEqual(observe(runLogo, {readByte: byteReader(Buffer.from(input))}),
      {status: 0, output: expected, events: [], diagnostics: []});
  }
});

test('parenthesized REVERSE shares the staging bound across calls and releases inputs', async t => {
  const nested = (count, expression) => '(reverse '.repeat(count) + expression + ')'.repeat(count);
  const source = depth => 'to inside\n  output ' + nested(depth, '"abcd') + '\nend\n' +
    'to outside\n  print ' + nested(4, 'inside') + '\nend\nrepeat 2 [outside]\n';
  await compareConsole(t, source(4), 'abcd\nabcd\n');
  const native = c99Console(t, source(4));
  assert.deepEqual([native.status, native.stderr, native.stdout], [0, '', 'abcd\nabcd\n']);
  const overflowing = source(5);
  const interpreted = processResult(oracle, ['--batch'], {input: overflowing});
  assert.equal(interpreted.status, 1);
  assert.match(interpreted.stderr, /Too many nested operations in inside/);
  const column = overflowing.split('\n')[1].lastIndexOf('reverse ') + 1;
  const failure = c99Console(t, overflowing);
  assert.deepEqual([failure.status, failure.stdout, failure.stderr],
    [1, '', 'program.lgo:2:' + column + ': Too many nested operations in inside\n']);
  assert.deepEqual(observe(await application(t, overflowing)), {status: 1, output: '', events: [], diagnostics: [{
    file: 'program.lgo', line: 2, column, message: 'Too many nested operations in inside',
  }]});
});

test('FPUT matches interpreter and C99 element spelling, nested structure, ownership and input order', async t => {
  const source = fixture('tests/fixtures/compiler/startup-fput.lgo');
  const expected = fixture('tests/fixtures/compiler/startup-fput.stdout');
  await compareConsole(t, source, expected);
  const native = c99Console(t, source);
  assert.deepEqual([native.status, native.stderr, native.stdout], [0, '', expected]);
});

test('FPUT retains runtime byte words after subsequent input and distinguishes blank input from EOF', async t => {
  const cases = [['007', 'one'], ['\x80x\xff', 'two'], ['\tvalue', 'three'],
    ['a'.repeat(253) + 'Bc', 'four'], ['', 'five']];
  const source = 'repeat ' + cases.length + ' [make "original readword make "held fput :original [tail] ' +
    'print readword print :held print :original]\n';
  const input = Buffer.from(cases.flat().join('\n') + '\n', 'latin1');
  const expected = cases.map(([word, label]) => label + '\n' + word + ' tail\n' + word + '\n').join('');
  const cwd = workspace(t);
  writeFileSync(join(cwd, 'program.lgo'), source);
  const interpreted = processResult(oracle, ['program.lgo'], {cwd, input, encoding: 'latin1'});
  assert.deepEqual([interpreted.status, interpreted.stderr, interpreted.stdout], [0, '', expected]);
  const native = c99Console(t, source, input, {encoding: 'latin1'});
  assert.deepEqual([native.status, native.stderr, native.stdout], [0, '', expected]);
  const runLogo = await application(t, source);
  for (let replay = 0; replay < 2; replay++) {
    const run = observe(runLogo, {readByte: byteReader(input)});
    assert.deepEqual([run.status, run.diagnostics, run.output], [0, [], expected]);
  }
  const emptySource = 'make "result fput readword []\nprint count :result\n' +
    'print wordp first :result\nprint listp first :result\nprint :result\n';
  const emptyRun = await application(t, emptySource);
  writeFileSync(join(cwd, 'program.lgo'), emptySource);
  for (const [bytes, output] of [['\n', '1\ntrue\nfalse\n\n'], ['', '1\nfalse\ntrue\n[]\n']]) {
    const reference = processResult(oracle, ['program.lgo'], {cwd, input: bytes});
    const compiled = c99Console(t, emptySource, bytes);
    assert.deepEqual([reference.status, reference.stderr, reference.stdout], [0, '', output]);
    assert.deepEqual([compiled.status, compiled.stderr, compiled.stdout], [0, '', output]);
    assert.deepEqual(observe(emptyRun, {readByte: byteReader(Buffer.from(bytes))}),
      {status: 0, output, events: [], diagnostics: []});
  }
});

test('FPUT validates the container first after evaluating both inputs exactly once', async t => {
  for (const [element, container, invalid] of [
    ['"head', '42', '42'], ['[]', '"tail', 'tail'], ['[nested]', '"', ''],
    [':unset', '42', '42'], [':unset', '[]', ''], ['"head', ':unset', ''],
  ]) {
    const source = 'to seen :label :value\n  print :label\n  output :value\nend\n' +
      'to probe\n  local "unset\n  print FpUt seen "left ' + element + ' seen "right ' + container +
      '\n  print "unreachable\nend\nprobe\n';
    const message = "FpUt doesn't like " + invalid + ' as input in probe';
    const interpreted = processResult(oracle, ['--batch'], {input: source});
    assert.deepEqual([interpreted.status, interpreted.stdout, interpreted.stderr],
      [1, 'left\nright\n', '<stdin>:10: ' + message + '\n']);
    const native = c99Console(t, source);
    assert.deepEqual([native.status, native.stdout, native.stderr],
      [1, 'left\nright\n', 'program.lgo:7:9: ' + message + '\n']);
    const runLogo = await application(t, source, 'edited ü.lgo');
    for (let replay = 0; replay < 2; replay++) {
      assert.deepEqual(observe(runLogo), {status: 1, output: 'left\nright\n', events: [],
        diagnostics: [{file: 'edited ü.lgo', line: 7, column: 9, message}]});
    }
  }
});

test('FPUT retains nested failures and required-output checks at the failed input', async t => {
  for (const [element, container, printed, cause, token] of [
    ['quotient 1 0', 'seen', '', "Can't divide by zero", 'quotient'],
    ['seen', 'quotient 1 0', 'seen\n', "Can't divide by zero", 'quotient'],
    ['empty', 'seen', 'called\n', "empty didn't output", 'empty'],
    ['seen', 'empty', 'seen\ncalled\n', "empty didn't output", 'empty'],
  ]) {
    const source = 'to seen\n  print "seen\n  output []\nend\n' +
      'to empty\n  print "called\nend\n' +
      'to probe\n  print FpUt ' + element + ' ' + container + '\n  print "unreachable\nend\nprobe\n';
    const message = cause + ' in probe';
    const column = source.split('\n')[8].indexOf(token) + 1;
    // Compiled expressions retain the established strict required-output rule.
    if (token !== 'empty') {
      const interpreted = processResult(oracle, ['--batch'], {input: source});
      assert.deepEqual([interpreted.status, interpreted.stdout], [1, printed]);
      assert.ok(interpreted.stderr.includes(message), interpreted.stderr);
    }
    const native = c99Console(t, source);
    assert.deepEqual([native.status, native.stdout, native.stderr],
      [1, printed, 'program.lgo:9:' + column + ': ' + message + '\n']);
    assert.deepEqual(observe(await application(t, source)), {status: 1, output: printed, events: [],
      diagnostics: [{file: 'program.lgo', line: 9, column, message}]});
  }
});

test('parenthesized FPUT shares the staging bound across calls and releases inputs', async t => {
  const nested = (count, expression) => '(fput "x '.repeat(count) + expression + ')'.repeat(count);
  const source = depth => 'to inside\n  output ' + nested(depth, '[]') + '\nend\n' +
    'to outside\n  print ' + nested(4, 'inside') + '\nend\nrepeat 2 [outside]\n';
  const expected = 'x x x x x x x x\nx x x x x x x x\n';
  await compareConsole(t, source(4), expected);
  const native = c99Console(t, source(4));
  assert.deepEqual([native.status, native.stderr, native.stdout], [0, '', expected]);
  const overflowing = source(5);
  const interpreted = processResult(oracle, ['--batch'], {input: overflowing});
  assert.equal(interpreted.status, 1);
  assert.match(interpreted.stderr, /Too many nested operations in inside/);
  const column = overflowing.split('\n')[1].lastIndexOf('fput ') + 1;
  const failure = c99Console(t, overflowing);
  assert.deepEqual([failure.status, failure.stdout, failure.stderr],
    [1, '', 'program.lgo:2:' + column + ': Too many nested operations in inside\n']);
  assert.deepEqual(observe(await application(t, overflowing)), {status: 1, output: '', events: [], diagnostics: [{
    file: 'program.lgo', line: 2, column, message: 'Too many nested operations in inside',
  }]});
});

test('FPUT preserves existing list depth and occurrence-cell bounds, including shared sublists', async t => {
  for (const [source, output, message] of [
    ['make "v []\nrepeat 63 [make "v fput :v []]\nprint count :v\nmake "v FpUt :v []\n',
      '1\n', 'Compiled list nesting limit exceeded'],
    ['make "v []\nrepeat 16 [make "v se fput "x :v :v]\nprint count :v\nmake "v FpUt "x :v\n',
      '65535\n', 'Out of space'],
    ['make "v [x]\nrepeat 15 [make "v fput :v :v]\nprint count :v\nmake "v FpUt :v :v\n',
      '16\n', 'Out of space'],
  ]) {
    const runLogo = await application(t, source);
    for (let replay = 0; replay < 2; replay++) {
      assert.deepEqual(observe(runLogo), {status: 1, output, events: [], diagnostics: [{
        file: 'program.lgo', line: 4, column: 9, message,
      }]});
    }
  }
});

test('BUTFIRST and BF match interpreter and C99 tail spelling, shape, ownership and input effects', async t => {
  const source = fixture('tests/fixtures/compiler/startup-butfirst.lgo');
  const expected = fixture('tests/fixtures/compiler/startup-butfirst.stdout');
  await compareConsole(t, source, expected);
  const native = c99Console(t, source);
  assert.deepEqual([native.status, native.stderr, native.stdout], [0, '', expected]);
});

test('BUTFIRST retains runtime byte tails and their originals after subsequent input', async t => {
  const cases = [
    ['AbCd', 'one', 'bCd'], ['007', 'two', '07'], ['+2', 'three', '2'],
    ['-1.25', 'four', '1.25'], ['1e999', 'five', 'e999'], ['\tvalue', 'six', 'value'],
    ['\x80word', 'seven', 'word'], ['\xffword', 'eight', 'word'],
    ['\x80x\xff', 'nine', 'x\xff'], ['a'.repeat(253) + 'Bc', 'ten', 'a'.repeat(252) + 'Bc'],
    ['Z', 'eleven', ''], ['\xc3\xa4', 'twelve', '\xa4'],
  ];
  const source = 'repeat ' + cases.length + ' [make "original readword make "held bF :original ' +
    'print readword print :held print :original]\n';
  const input = Buffer.from(cases.map(([word, label]) => word + '\n' + label + '\n').join(''), 'latin1');
  const expected = cases.map(([word, label, tail]) => label + '\n' + tail + '\n' + word + '\n').join('');
  const cwd = workspace(t);
  writeFileSync(join(cwd, 'program.lgo'), source);
  const interpreted = processResult(oracle, ['program.lgo'], {cwd, input, encoding: 'latin1'});
  assert.deepEqual([interpreted.status, interpreted.stderr, interpreted.stdout], [0, '', expected]);
  const native = c99Console(t, source, input, {encoding: 'latin1'});
  assert.deepEqual([native.status, native.stderr, native.stdout], [0, '', expected]);
  const runLogo = await application(t, source);
  for (let replay = 0; replay < 2; replay++) {
    const run = observe(runLogo, {readByte: byteReader(input)});
    assert.deepEqual([run.status, run.diagnostics, run.output], [0, [], expected]);
  }
});

test('BUTFIRST and BF reject empty words, lists and unassigned locals after one input effect', async t => {
  for (const spelling of ['BuTfIrSt', 'bF']) {
    for (const [value, invalid] of [['"', ''], ['[]', '[]'], ['(list)', '[]'],
      ['(sentence)', '[]'], [':unset', '']]) {
      const source = 'to seen :value\n  print "seen\n  output :value\nend\n' +
        'to probe\n  local "unset\n  print ' + spelling + ' seen ' + value +
        '\n  print "unreachable\nend\nprobe\n';
      const message = spelling + " doesn't like " + invalid + ' as input in probe';
      const interpreted = processResult(oracle, ['--batch'], {input: source});
      assert.deepEqual([interpreted.status, interpreted.stdout, interpreted.stderr],
        [1, 'seen\n', '<stdin>:10: ' + message + '\n']);
      const native = c99Console(t, source);
      assert.deepEqual([native.status, native.stdout, native.stderr],
        [1, 'seen\n', 'program.lgo:7:9: ' + message + '\n']);
      const runLogo = await application(t, source, 'edited ü.lgo');
      for (let replay = 0; replay < 2; replay++) {
        assert.deepEqual(observe(runLogo), {status: 1, output: 'seen\n', events: [],
          diagnostics: [{file: 'edited ü.lgo', line: 7, column: 9, message}]});
      }
    }
  }
});

test('BUTFIRST retains nested failures and required-output checks at the failed input', async t => {
  for (const [input, printed, cause] of [
    ['quotient 1 0', '', "Can't divide by zero"],
    ['empty', 'called\n', "empty didn't output"],
  ]) {
    const source = 'to empty\n  print "called\nend\n' +
      'to probe\n  print bF ' + input + '\n  print "unreachable\nend\nprobe\n';
    const message = cause + ' in probe';
    // Keep the compiled profile's required-output rule for procedure inputs.
    if (input !== 'empty') {
      const interpreted = processResult(oracle, ['--batch'], {input: source});
      assert.deepEqual([interpreted.status, interpreted.stdout], [1, printed]);
      assert.ok(interpreted.stderr.includes(message), interpreted.stderr);
    }
    const native = c99Console(t, source);
    assert.deepEqual([native.status, native.stdout, native.stderr],
      [1, printed, 'program.lgo:5:12: ' + message + '\n']);
    assert.deepEqual(observe(await application(t, source)), {status: 1, output: printed, events: [],
      diagnostics: [{file: 'program.lgo', line: 5, column: 12, message}]});
  }
});

test('BUTFIRST distinguishes blank input and EOF, then restarts with a nonempty word', async t => {
  const source = 'to receive\n  print BuTfIrSt readword\nend\nreceive\nprint "done\n';
  const runLogo = await application(t, source);
  const cwd = workspace(t);
  writeFileSync(join(cwd, 'program.lgo'), source);
  for (const [input, invalid] of [['\n', ''], ['\r\n', ''], ['', '[]']]) {
    const message = "BuTfIrSt doesn't like " + invalid + ' as input in receive';
    const interpreted = processResult(oracle, ['program.lgo'], {cwd, input});
    assert.deepEqual([interpreted.status, interpreted.stdout], [1, '']);
    assert.ok(interpreted.stderr.includes(message), interpreted.stderr);
    const native = c99Console(t, source, input);
    assert.deepEqual([native.status, native.stdout, native.stderr],
      [1, '', 'program.lgo:2:9: ' + message + '\n']);
    assert.deepEqual(observe(runLogo, {readByte: byteReader(Buffer.from(input))}),
      {status: 1, output: '', events: [],
        diagnostics: [{file: 'program.lgo', line: 2, column: 9, message}]});
    const fresh = observe(runLogo, {readByte: byteReader(Buffer.from('007\n'))});
    assert.deepEqual([fresh.status, fresh.diagnostics, fresh.output], [0, [], '07\ndone\n']);
  }
});

test('parenthesized BUTFIRST and BF share the staging bound across calls and release inputs', async t => {
  const nested = (count, expression, spelling) => ('(' + spelling + ' ').repeat(count) +
    expression + ')'.repeat(count);
  const source = depth => 'to inside\n  output ' + nested(depth, '"abcdefghij', 'bF') + '\nend\n' +
    'to outside\n  print ' + nested(4, 'inside', 'BuTfIrSt') + '\nend\nrepeat 2 [outside]\n';
  await compareConsole(t, source(4), 'ij\nij\n');
  const native = c99Console(t, source(4));
  assert.deepEqual([native.status, native.stderr, native.stdout], [0, '', 'ij\nij\n']);
  const overflowing = source(5);
  const interpreted = processResult(oracle, ['--batch'], {input: overflowing});
  assert.equal(interpreted.status, 1);
  assert.match(interpreted.stderr, /Too many nested operations in inside/);
  const column = overflowing.split('\n')[1].lastIndexOf('bF ') + 1;
  const failure = c99Console(t, overflowing);
  assert.deepEqual([failure.status, failure.stdout, failure.stderr],
    [1, '', 'program.lgo:2:' + column + ': Too many nested operations in inside\n']);
  const runLogo = await application(t, overflowing);
  for (let replay = 0; replay < 2; replay++) {
    assert.deepEqual(observe(runLogo), {status: 1, output: '', events: [], diagnostics: [{
      file: 'program.lgo', line: 2, column, message: 'Too many nested operations in inside',
    }]});
  }
});

test('BUTFIRST measures retained tails within the existing depth and occurrence-cell bounds', async t => {
  for (const [source, output, message] of [
    ['make "v []\nrepeat 63 [make "v fput :v []]\nmake "tail bf :v\n' +
      'repeat 63 [make "tail fput :tail []]\nprint count :tail\nprint count :v\n' +
      'make "tail FpUt :tail []\n', '1\n1\n', 'Compiled list nesting limit exceeded'],
    ['make "v []\nrepeat 16 [make "v se fput "x :v :v]\nmake "tail bf :v\n' +
      'print count fput "y :tail\nprint count :v\nmake "tail FpUt "z fput "y :tail\n',
      '65535\n65535\n', 'Out of space'],
    ['make "v [x]\nrepeat 15 [make "v fput :v :v]\nmake "tail bf :v\n' +
      'make "rebuilt fput :tail :tail\nprint count :rebuilt\nprint count :v\n' +
      'make "tail FpUt "z :rebuilt\n', '16\n16\n', 'Out of space'],
  ]) {
    const lines = source.trimEnd().split('\n');
    const line = lines.length, column = lines.at(-1).indexOf('FpUt') + 1;
    const runLogo = await application(t, source);
    for (let replay = 0; replay < 2; replay++) {
      assert.deepEqual(observe(runLogo), {status: 1, output, events: [], diagnostics: [{
        file: 'program.lgo', line, column, message,
      }]});
    }
  }
});

test('unchanged archived startup sorts independent ordering, duplicate and spelling vectors', async t => {
  const source = fixture('tests/fixtures/compiler/startup-sort.lgo');
  const expected = fixture('tests/fixtures/compiler/startup-sort.stdout');
  const archived = processResult('python3', ['-c',
    'import sys, zipfile; sys.stdout.buffer.write(zipfile.ZipFile(sys.argv[1]).read("startup"))',
    join(root, 'docs/qualification/receipts/2026-12-04-mit-source/pico-logo-example-sources.zip')]);
  assert.equal(archived.status, 0, archived.stderr);
  assert.equal(archived.stdout, fixture('logo/startup'));
  assert.equal(source.slice(0, archived.stdout.length), archived.stdout);
  assert.deepEqual(observe(await application(t, archived.stdout, 'startup')),
    {status: 0, output: '', events: [], diagnostics: []});
  await compareConsole(t, source, expected);
  const native = c99Console(t, source);
  assert.deepEqual([native.status, native.stderr, native.stdout], [0, '', expected]);
});

test('complete archived startup draws signed arcs, circles, zero sweeps and pen-up gaps', async t => {
  const source = fixture('tests/fixtures/compiler/startup-drawing.lgo');
  const startup = fixture('logo/startup');
  const archived = processResult('python3', ['-c',
    'import sys, zipfile; sys.stdout.buffer.write(zipfile.ZipFile(sys.argv[1]).read("startup"))',
    join(root, 'docs/qualification/receipts/2026-12-04-mit-source/pico-logo-example-sources.zip')]);
  assert.equal(archived.status, 0, archived.stderr);
  assert.equal(startup, archived.stdout);
  assert.equal(source, startup + startupInvocation);
  const native = c99TurtleTrace(t, source);
  const runLogo = await application(t, source, 'startup-drawing.lgo');
  let events;
  for (let replay = 0; replay < 2; replay++) {
    const run = observe(runLogo);
    assert.deepEqual([run.status, run.output, run.diagnostics], [0, '', []]);
    const nativeDelta = assertStartupTrace(run.events, native);
    const geometryDelta = assertStartupGeometry(run.events);
    assertStartupGeometry(native);
    console.log(JSON.stringify({fixture: 'startup-drawing', replay, events: run.events.length,
      strokes: run.events.filter(e => e.kind === 'line').length, nativeDelta, geometryDelta}));
    events = run.events;
  }

  // The existing interpreter mock records every stroke and each final WRAP
  // pose independently of either compiler backend.
  const interpreted = processResult(join(root, 'build-tests/tests/stars_oracle'), [], {input: source});
  assert.deepEqual([interpreted.status, interpreted.stderr], [0, '']);
  const recorded = interpreted.stdout.trimEnd().split('\n').filter(row => !row.startsWith('up ') && !row.startsWith('background '));
  const relevant = events.filter(e => ['clear', 'window', 'line', 'wrap'].includes(e.kind));
  assert.equal(recorded.length, relevant.length);
  relevant.forEach((event, i) => {
    const [kind, ...fields] = recorded[i].split(' ');
    assert.equal(event.kind, kind);
    if (kind === 'line') {
      fields.slice(0, 4).forEach((value, j) => assert.ok(
        Math.abs(event[['x1', 'y1', 'x2', 'y2'][j]] - Number(value)) <= 0.0002));
      assert.equal(Number(fields[4]), event.pen_colour);
    } else if (kind === 'wrap') {
      assert.ok(Math.abs(event.x2 - Number(fields[0])) <= 0.0002);
      assert.ok(Math.abs(event.y2 - Number(fields[1])) <= 0.0002);
      assert.ok(Math.abs(((event.heading - Number(fields[2])) % 360 + 540) % 360 - 180) <= 0.001);
      assert.deepEqual(fields.slice(3).map(Number),
        [event.pen_colour, event.bg_colour, Number(event.pen_down), Number(event.visible)]);
    }
  });

  // Compare each separate canvas, including empty zero-sweep canvases, so a
  // later CLEARSCREEN cannot hide an earlier drawing or pen-up regression.
  const ink = text => text.split('\n').filter(row => row.startsWith('ink '));
  splitStartupDrawings(events).forEach((group, i) => {
    const vector = startupDrawings[i];
    const reference = processResult(board, [], {input:
      startup + '\ncs setbg 0 pd st window\n' + vector.command + '\nwrap\n'});
    const strokes = group.filter(e => e.kind === 'line').map(e =>
      ['line', e.x1, e.y1, e.x2, e.y2, e.pen_colour].join(' '));
    const ideal = vector.penUp ? ['line 12 12 16 12 254'] :
      Array.from({length: vector.pieces}, (_, step) =>
        ['line', ...startupVertex(vector, step), ...startupVertex(vector, step + 1), 254].join(' '));
    for (const lines of [strokes, ideal]) {
      const rendered = processResult(board, ['--raster'], {input: lines.join('\n') + (lines.length ? '\n' : '')});
      assert.deepEqual([reference.status, rendered.status], [0, 0], vector.command);
      assert.deepEqual(ink(rendered.stdout), ink(reference.stdout), vector.command);
    }
    assert.equal(ink(reference.stdout).length > 0, vector.penUp || vector.pieces > 0, vector.command);
  });
});

test('archived startup cancellation, host rejection and authored errors leave fresh reruns intact', async t => {
  const startup = fixture('logo/startup');
  const source = fixture('tests/fixtures/compiler/startup-drawing.lgo');
  const runLogo = await application(t, source, 'startup-drawing.lgo');
  const forwardColumn = startup.split('\n')[8].indexOf('forward') + 1;
  // REPEAT polls cancellation at the next loop iteration, after finishing its body.
  const repeatColumn = startup.split('\n')[8].indexOf('repeat') + 1;
  let strokes = 0;
  const cancelled = observe(runLogo, {turtle: event => { if (event.kind === 'line') strokes++; },
    cancelled: () => strokes === 3});
  assert.deepEqual([cancelled.status, cancelled.output, strokes, cancelled.diagnostics], [2, '', 3, [{
    file: 'startup-drawing.lgo', line: 9, column: repeatColumn, message: 'Stopped!',
  }]]);
  const rejected = observe(runLogo, {turtle: event => event.kind !== 'line'});
  assert.deepEqual([rejected.status, rejected.output, rejected.diagnostics], [1, '', [{
    file: 'startup-drawing.lgo', line: 9, column: forwardColumn,
    message: 'Turtle host rejected event in arc.walk',
  }]]);
  for (let replay = 0; replay < 2; replay++) {
    const fresh = observe(runLogo);
    assert.deepEqual([fresh.status, fresh.output, fresh.diagnostics], [0, '', []]);
    assertStartupGeometry(fresh.events);
  }
  const failureSource = startup + '\narcr 12 [bad]\n';
  const message = "abs doesn't like [bad] as input in arc.walk";
  const failed = observe(await application(t, failureSource, 'startup-error.lgo'));
  assert.deepEqual(failed, {status: 1, output: '', events: [], diagnostics: [{
    file: 'startup-error.lgo', line: 6, column: startup.split('\n')[5].indexOf('abs') + 1, message,
  }]});
  const native = c99TurtleRun(t, failureSource, 'startup-error.lgo');
  const interpreted = processResult(oracle, ['--batch'], {input: failureSource});
  assert.ok(native.stderr.includes(':6:'));
  // The file interpreter reports the top-level invocation; both compiled
  // targets retain the primitive's authored position in the unchanged helper.
  assert.ok(interpreted.stderr.includes(':' + (startup.split('\n').length + 1) + ':'));
  for (const result of [native, interpreted]) {
    assert.equal(result.status, 1);
    assert.equal(result.stdout, '');
    assert.ok(result.stderr.includes(message), result.stderr);
  }
});

test('reviewed example archive admits unchanged startup and Stars', () => {
  const result = processResult('python3', [join(root, 'scripts/audit_compiler_examples.py'),
    '--compiler', compiler, '--target', 'js'], {cwd: root, timeout: 60000});
  assert.equal(result.status, 0, result.stderr);
  const rows = JSON.parse(result.stdout);
  assert.equal(rows.length, 11);
  const startup = rows.find(row => row.source === 'startup');
  assert.equal(startup?.admitted, true, result.stdout);
  const stars = rows.find(row => row.source === 'samples/stars');
  assert.equal(stars?.admitted, true, result.stdout);
  console.log('Reviewed JavaScript archive audit:\n' + result.stdout);
});

test('CS FS and FULLSCREEN emit the same ordered turtle state as generated C99', async t => {
  const source = fixture('tests/fixtures/compiler/stars-fullscreen.lgo') +
    'pu ht fd 11 rt 90 fullscreen\n';
  const events = c99TurtleTrace(t, source);
  assert.deepEqual(events.map(e => e.kind),
    ['clear', 'pose', 'pose', 'fullscreen', 'pose', 'pose', 'pose', 'fullscreen']);

  const runLogo = await application(t, source, 'stars.lgo');
  const rejected = observe(runLogo, {turtle: e => e.kind !== 'fullscreen'});
  assert.equal(rejected.status, 1);
  assert.deepEqual(rejected.diagnostics, [{file: 'stars.lgo', line: 2, column: 6,
    message: 'Turtle host rejected event in stars.display'}]);
  assert.deepEqual(observe(runLogo), {output: '', diagnostics: [], events, status: 0});
});

test('Stars WINDOW and an offscreen WINDOW preserve the complete C99 turtle trace', async t => {
  const source = fixture('tests/fixtures/compiler/stars-window.lgo') +
    'pu ht fd 640 rt 90 window lt 90 pd fd 25\n';
  const events = c99TurtleTrace(t, source);
  assert.deepEqual(events.map(e => e.kind),
    ['clear', 'pose', 'pose', 'fullscreen', 'window', 'pose', 'pose', 'pose', 'window',
      'pose', 'line', 'pose']);
  assert.deepEqual(events[8], {kind: 'window', x1: 0, y1: 640, x2: 0, y2: 640,
    heading: 90, pen_down: false, visible: false, pen_colour: 254, bg_colour: 255});
  const line = events.find(e => e.kind === 'line');
  assert.deepEqual([line.x1, line.y1, line.x2, line.y2], [0, 640, 0, 665]);

  const runLogo = await application(t, source, 'stars.lgo');
  const rejected = observe(runLogo, {turtle: e => e.kind !== 'window'});
  assert.equal(rejected.status, 1);
  assert.deepEqual(rejected.diagnostics, [{file: 'stars.lgo', line: 2, column: 9,
    message: 'Turtle host rejected event in stars.display'}]);
  assert.deepEqual(observe(runLogo), {output: '', diagnostics: [], events, status: 0});
});

test('WRAP preserves raw strokes, folded poses and the complete PicoCalc canvas', async t => {
  const source = fixture('tests/fixtures/compiler/wrap-viewport.lgo');
  const viewport = {width: 320, height: 320};
  const reference = c99TurtleTrace(t, source, viewport);
  const runLogo = await application(t, source);
  const {events, status, diagnostics, output} = observe(runLogo, {viewport});
  assert.deepEqual([status, diagnostics, output], [0, [], '']);
  assertTurtleTrace(events, reference);
  assert.deepEqual(observe(runLogo, {viewport}), {events, status, diagnostics, output});

  // Rasterize the JS vectors, including every boundary change, in screen.c.
  const commands = events.filter(e => ['line', 'wrap', 'window'].includes(e.kind))
    .map(e => e.kind === 'line' ? ['line', e.x1, e.y1, e.x2, e.y2, e.pen_colour].join(' ') : e.kind);
  const rendered = processResult(board, ['--raster'], {input: commands.join('\n')});
  const interpreted = processResult(board, [], {input: source});
  assert.deepEqual([rendered.status, rendered.stderr, interpreted.status, interpreted.stderr], [0, '', 0, '']);
  const ink = interpreted.stdout.split('\n').filter(row => row.startsWith('ink '));
  assert.ok(ink.includes('ink 212 0 319 23'), 'multi-crossing stroke fills a complete row');
  assert.deepEqual(rendered.stdout.trimEnd().split('\n'), ink);
});

test('archived Stars draws only on invocation and matches all interpreter strokes and pen-up moves', async t => {
  const definition = fixture('logo/samples/stars');
  assert.deepEqual(observe(await application(t, definition)),
    {events: [], diagnostics: [], output: '', status: 0});
  const source = definition + '\n(rerandom 42)\nstars\n';
  const runLogo = await application(t, source, 'stars.lgo');
  const run = observe(runLogo); // Its final WRAP makes no move and needs no viewport.
  assert.deepEqual([run.status, run.diagnostics, run.output], [0, [], '']);
  assertTurtleTrace(run.events, c99TurtleTrace(t, source));
  assert.deepEqual(observe(runLogo, {viewport: {width: 320, height: 320}}), run);
  const lines = run.events.filter(e => e.kind === 'line');
  const moves = run.events.filter(e => e.kind === 'pose' && !e.pen_down);
  const pens = run.events.filter(e => e.kind === 'pen');
  assert.deepEqual([lines.length, moves.length, pens.length, run.events.at(-1).kind], [250, 50, 50, 'wrap']);
  assert.deepEqual(moves.map((e, i) => [e.x2, e.y2, pens[i].pen_colour]),
    JSON.parse(fixture('tests/fixtures/compiler/stars-seed42.json')).placements);

  const device = processResult(join(root, 'build-tests/tests/stars_oracle'), [], {input: source});
  assert.deepEqual([device.status, device.stderr], [0, '']);
  const strokes = device.stdout.split('\n').filter(row => row.startsWith('line '));
  assert.equal(strokes.length, lines.length);
  for (const [i, line] of lines.entries()) {
    const [x1, y1, x2, y2, pen] = strokes[i].split(' ').slice(1).map(Number);
    assert.equal(line.pen_colour, pen);
    assert.ok(Math.max(Math.abs(line.x1 - x1), Math.abs(line.y1 - y1),
      Math.abs(line.x2 - x2), Math.abs(line.y2 - y2)) <= 0.0001, 'Stars stroke ' + i);
  }
});

test('WRAP uses odd integer centres and asymmetric edges, homing only offscreen WINDOW poses', async t => {
  const source = [
    'pu window rt 30 setpos [-2 1] wrap wrap',
    'window setpos [3 0] wrap',
    'rt 45 window setpos [0 -2] wrap',
    'window setpos [-2.25 0] wrap window setpos [0 1.25] wrap',
    'setpos [3 -2] wrap setpos [-7 4]',
    'pd setpos [8 -5] cs fs setpos [4 3]',
    'window fd 10',
  ].join('\n') + '\n';
  const viewport = {width: 5, height: 3};
  const events = c99TurtleTrace(t, source, viewport);
  assert.deepEqual(observe(await application(t, source), {viewport}),
    {events, status: 0, output: '', diagnostics: []});
});

test('large pen-up moves and signed zero retain binary32 behaviour across viewport sizes', async t => {
  const source = 'wrap pu setpos [1000000000 -1000000000]\n' +
    'setpos [-1000000000 1000000000] setpos [-0 0]\n' +
    'setpos [6.999999 -4.25] setpos [-6.25 3.25]\n';
  const runLogo = await application(t, source);
  for (const viewport of [{width: 13, height: 7}, {width: 1, height: 1}, {width: 65535, height: 65535}]) {
    const events = c99TurtleTrace(t, source, viewport);
    assert.deepEqual(observe(runLogo, {viewport}), {events, status: 0, output: '', diagnostics: []});
  }
});

test('a missing or invalid viewport fails at the first wrapped move before drawing', async t => {
  for (const [pen, move] of [['pd', 'FD 1'], ['pu', 'bk 1'], ['pd', 'setpos [1 0]'],
    ['pd', 'setpos [1000001024 0]']]) {
    const source = 'to draw\n  wrap window fd 2 wrap ' + pen + '\n  ' + move + '\nend\ndraw\nprint "after\n';
    const runLogo = await application(t, source);
    const reference = c99TurtleRun(t, source, 'program.lgo');
    const message = 'WRAP movement requires a turtle viewport in draw';
    assert.equal(reference.status, 1);
    assert.equal(reference.stderr, 'program.lgo:3:3: ' + message + '\n');
    const events = reference.stdout.trimEnd().split('\n').map(row => JSON.parse(row));
    assert.deepEqual(events.map(e => e.kind), ['wrap', 'window', 'line', 'pose', 'wrap']);
    for (const viewport of [undefined, null, {}, {width: 2}, {height: 2},
      ...[0, -1, 2.5, 65536, NaN, Infinity, '2', true, 2n].flatMap(value =>
        [{width: value, height: 2}, {width: 2, height: value}])]) {
      assert.deepEqual(observe(runLogo, {viewport}), {events, status: 1, output: '',
        diagnostics: [{file: 'program.lgo', line: 3, column: 3, message}]});
    }
  }
});

test('WRAP host rejection and loop cancellation stop in place and leave a fresh module run', async t => {
  const source = 'rt 30 pu setpos [9 0]\n  wrap\npd\n  repeat 2 [setpos [11 -5]]\nprint "done\n';
  const viewport = {width: 8, height: 6};
  const runLogo = await application(t, source);
  const events = c99TurtleTrace(t, source, viewport);
  assert.deepEqual(events.map(e => e.kind), ['pose', 'pose', 'wrap', 'pose', 'line', 'pose', 'line', 'pose']);
  for (const index of [2, 3, 4, 5]) {
    const delivered = [];
    const result = observe(runLogo, {viewport, turtle(e) { return delivered.push(e) !== index + 1; }});
    assert.deepEqual(delivered, events.slice(0, index + 1));
    assert.deepEqual(result, {status: 1, output: '', events: [], diagnostics: [
      {file: 'program.lgo', line: index < 4 ? 2 : 4, column: index < 4 ? 3 : 13,
        message: 'Turtle host rejected event'}]});
  }
  let polls = 0;
  assert.deepEqual(observe(runLogo, {viewport, cancelled: () => ++polls === 3}),
    {status: 2, output: '', events: events.slice(0, 6), diagnostics: [
      {file: 'program.lgo', line: 4, column: 3, message: 'Stopped!'}]});
  assert.deepEqual(observe(runLogo, {viewport}), {status: 0, output: 'done\n', events, diagnostics: []});
});

for (const mode of ['fullscreen', 'window', 'wrap']) {
  test(mode.toUpperCase() + ' without a turtle host reports its source position', async t => {
    const runLogo = await application(t, 'print "before\n  ' + mode + '\nprint "after\n');
    assert.deepEqual(observe(runLogo, {turtle: undefined}), {
      output: 'before\n', events: [], status: 1,
      diagnostics: [{file: 'program.lgo', line: 2, column: 3, message: 'Turtle host unavailable'}],
    });
  });
}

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
  writeFileSync(join(cwd, 'program.lgo'), 'print "ok\n  print butlast "ab\n');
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

test('computed LIST and SENTENCE run the same fixture in the interpreter, rich C99 and JavaScript', async t => {
  const source = fixture('tests/fixtures/compiler/computed-lists.lgo');
  const expected = fixture('tests/fixtures/compiler/computed-lists.stdout');
  await compareConsole(t, source, expected);

  const cwd = workspace(t);
  writeFileSync(join(cwd, 'computed.lgo'), source);
  const generated = processResult(compiler, ['computed.lgo', '-o', 'computed.c'], {cwd});
  assert.equal(generated.status, 0, generated.stderr);
  const executable = join(cwd, 'computed');
  const linked = processResult(process.env.CC || 'cc', ['-std=c99', 'computed.c', '-lm', '-o', executable], {cwd});
  assert.equal(linked.status, 0, linked.stderr);
  const native = processResult(executable, [], {cwd});
  assert.deepEqual([native.status, native.stderr, native.stdout], [0, '', expected]);
});

test('LIST and SE omit unassigned locals and preserve aliases after rebinding their source', async t => {
  await compareConsole(t, [
    'to inspect.local', '  local "blank', '  print (LiSt "before :blank "after)',
    '  print (Se "before :blank "after)', '  print count (list " :blank)', 'end', 'inspect.local',
    'make "parts (list "007 [red [blue]])', 'make "wrapped list :parts :parts',
    'make "joined sentence :parts :parts', 'make "parts []',
    'print :wrapped', 'print :joined', 'print item 1 item 2 :wrapped', 'print :parts',
  ].join('\n') + '\n', 'before after\nbefore after\n1\n' +
    '[007 [red [blue]]] [007 [red [blue]]]\n007 [red [blue]] 007 [red [blue]]\n007\n\n');
});

test('numeric list items retain their formatted spelling and convert back through ITEM', async t => {
  await compareConsole(t, [
    'make "values (list quotient 1 8 quotient 1 100000 1.234567)',
    'print :values', 'print sum item 1 :values item 1 :values',
    'make "tiny item 2 :values', 'print sum :tiny :tiny',
    'print equalp item 3 :values 1.234567',
    'make "big product 1e35 1e35', 'make "special (se :big difference :big :big)',
    'print :special', 'print numberp item 1 :special', 'print numberp item 2 :special',
  ].join('\n') + '\n', '0.125 1n5 1.23456\n0.25\n2n5\nfalse\ninf nan\nfalse\nfalse\n');
});

test('both list reporters accept sixteen explicit inputs and reject the seventeenth without replacing output', async t => {
  const words = Array.from({length: 16}, (_, i) => String(i + 1)).join(' ');
  for (const primitive of ['list', 'sEntence']) {
    const good = 'print (' + primitive + ' ' + words + ')\n';
    await compareConsole(t, good, words + '\n');
    const cwd = workspace(t);
    writeFileSync(join(cwd, 'program.lgo'), good);
    assert.equal(compile(cwd).status, 0);
    const previous = readFileSync(join(cwd, 'app.mjs'));
    const invalid = good.replace(')', ' 17)');
    writeFileSync(join(cwd, 'program.lgo'), invalid);
    const rejected = compile(cwd);
    assert.equal(rejected.status, 1);
    assert.ok(rejected.stderr.includes('program.lgo:1:' + (invalid.indexOf('17') + 1) + ':'), rejected.stderr);
    assert.match(rejected.stderr, /too many inputs/i);
    assert.deepEqual(readFileSync(join(cwd, 'app.mjs')), previous);
  }
});

test('explicit list calls share eight pending input frames across procedures', async t => {
  const nested = (count, expr) => '(se '.repeat(count) + expr + ')'.repeat(count);
  const program = count => [
    'to inside', '  output ' + nested(count, '"done'), 'end',
    'to outside', '  output ' + nested(4, 'inside'), 'end',
    'print (list outside)', 'print ' + nested(10, '"top'),
  ].join('\n') + '\n';
  await compareConsole(t, program(4), '[done]\ntop\n');
  const source = program(5);
  const native = processResult(oracle, ['--batch'], {input: source});
  const run = observe(await application(t, source));
  assert.deepEqual([native.status, native.stdout, run.status, run.output], [1, '', 1, '']);
  assert.match(native.stderr, /Too many nested operations in inside/);
  assert.deepEqual(run.diagnostics, [{
    file: 'program.lgo', line: 2, column: source.split('\n')[1].lastIndexOf('se ') + 1,
    message: 'Too many nested operations in inside',
  }]);
});

test('computed list depth, flat length and repeated sublists fail at the authored constructor', async t => {
  for (const [source, output, line, primitive, message] of [
    ['make "v []\nrepeat 63 [make "v (list :v)]\nprint count :v\nmake "v (list :v)\n',
      '1\n', 4, 'list', 'Compiled list nesting limit exceeded'],
    ['make "v [x]\nrepeat 15 [make "v se :v :v]\nprint count :v\nmake "v se :v :v\n',
      '32768\n', 4, 'se', 'Out of space'],
    ['make "v [x]\nrepeat 20 [make "v list :v :v]\nprint "unreachable\n',
      '', 2, 'list', 'Out of space'],
  ]) {
    const runLogo = await application(t, source);
    for (let attempt = 0; attempt < 2; attempt++) {
      const run = observe(runLogo);
      assert.deepEqual([run.status, run.output], [1, output]);
      assert.deepEqual(run.diagnostics, [{
        file: 'program.lgo', line, column: source.split('\n')[line - 1].indexOf(primitive) + 1, message,
      }]);
    }
  }
});

function byteReader(bytes) {
  let index = 0;
  return () => index < bytes.length ? bytes[index++] : -1;
}

test('MEMBER?, LOWERCASE and NOT preserve word, number and nested list semantics', async t => {
  await compareConsole(t, [
    'print member? "BLu "aBlueParcel', 'print memberp " "blue', 'print member? [b] "blue',
    'print member? [a [b]] [[A [B]] c]', 'print member? "001 [1 2]',
    'print member? 1 [001 2]', 'print member? 23 1234', 'print member? "01 1234',
    'print lowercase "AbC.123', 'print lowercase 1.25', 'print not "FaLsE',
    'print not member? lowercase "BLUE [gold blue]',
  ].join('\n') + '\n', 'true\nfalse\nfalse\ntrue\nfalse\ntrue\ntrue\nfalse\nabc.123\n1.25\ntrue\nfalse\n');
});

test('bad Parcel reporter inputs retain the authored spelling and location', async t => {
  for (const [expression, cause] of [
    ['NoT []', 'NoT is not true or false'],
    ['LoWeRcAsE [a]', "LoWeRcAsE doesn't like [a] as input"],
    ['MeMbErP "x :unset', "MeMbErP doesn't like  as input"],
  ]) {
    const source = 'to probe\n  local "unset\n  print ' + expression + '\nend\nprobe\n';
    const native = processResult(oracle, ['--batch'], {input: source});
    const run = observe(await application(t, source));
    const message = cause + ' in probe';
    assert.deepEqual([native.status, native.stdout, native.stderr], [1, '', '<stdin>:5: ' + message + '\n']);
    assert.deepEqual([run.status, run.output], [1, '']);
    assert.deepEqual(run.diagnostics, [{file: 'program.lgo', line: 3, column: 9, message}]);
  }
});

test('the unchanged archived Parcel game matches the interpreter in all four transcripts', async t => {
  const archive = join(root, 'docs/qualification/receipts/2026-12-04-mit-source/pico-logo-example-sources.zip');
  const shipped = processResult('unzip', ['-p', archive, 'games/parcel']);
  assert.equal(shipped.status, 0, shipped.stderr);
  const cwd = workspace(t);
  writeFileSync(join(cwd, 'parcel.lgo'), shipped.stdout);
  const runLogo = await application(t, shipped.stdout, 'parcel.lgo');
  const transcripts = JSON.parse(fixture('tests/fixtures/compiler/parcel-transcripts.json'));
  for (const {name, stdin, stdout} of transcripts) {
    const native = processResult(oracle, ['parcel.lgo'], {cwd, input: stdin});
    assert.deepEqual([native.status, native.stderr, native.stdout], [0, '', stdout], name);
    const result = observe(runLogo, {readByte: byteReader(Buffer.from(stdin))});
    assert.deepEqual([result.status, result.diagnostics, result.output], [0, [], stdout], name);
  }
});

test('READWORD distinguishes blank lines, byte words, and EOF on a reused module', async t => {
  const runLogo = await application(t, 'repeat 4 [make "v rw print word? :v print count :v print :v]\n');
  const raw = Buffer.from([13, 10, 128, 9, 255, 10, 65]);
  const run = observe(runLogo, {readByte: byteReader(raw)});
  assert.deepEqual([run.status, run.diagnostics], [0, []]);
  assert.deepEqual(Buffer.from(run.output, 'latin1'),
    Buffer.concat([Buffer.from('true\n0\n\ntrue\n3\n'), raw.subarray(2, 5),
      Buffer.from('\ntrue\n1\nA\nfalse\n0\n\n')]));
  assert.deepEqual(observe(runLogo), {status: 0, diagnostics: [], events: [], output: 'false\n0\n\n'.repeat(4)});
});

test('numbers read at runtime follow the interpreter at binary32 rounding boundaries', async t => {
  const inputs = ['1.000000059604644775390625', '1.0000000596046447753906250001',
    '+1.E-2', '.5', '1N45', '1n2147483648', '1e', '+.', '1n-3'];
  const source = 'repeat ' + inputs.length + ' [make "v rw print number? :v ' +
    'if number? :v [print equal? sum :v 0 1 print sum :v 0]]\n';
  const stdin = inputs.join('\n');
  const cwd = workspace(t);
  writeFileSync(join(cwd, 'numeric.lgo'), source);
  const native = processResult(oracle, ['numeric.lgo'], {cwd, input: stdin});
  assert.deepEqual([native.status, native.stderr], [0, '']);
  // The two nearby decimals print alike with six digits but compare differently.
  assert.ok(native.stdout.startsWith('true\ntrue\n1\ntrue\nfalse\n1\n'));
  const run = observe(await application(t, source), {readByte: byteReader(Buffer.from(stdin))});
  assert.deepEqual([run.status, run.diagnostics, run.output], [0, [], native.stdout]);
});

test('READWORD checks the input limit, invalid bytes and Stop at the authored reporter', async t => {
  const runLogo = await application(t, 'to receive\n  print ReAdWoRd\nend\nreceive\n');
  const max = 'a'.repeat(255);
  for (const input of [max, max + '\r\n']) {
    const result = observe(runLogo, {readByte: byteReader(Buffer.from(input))});
    assert.deepEqual([result.status, result.output, result.diagnostics], [0, max + '\n', []]);
  }
  for (const [bytes, message] of [
    [Buffer.from(max + 'b'), 'READWORD input exceeds 255 bytes'],
    [[65, 0], 'READWORD input contains a NUL byte'],
    [[-2], 'Input failed'], [[256], 'Input failed'], [[0.5], 'Input failed'],
  ]) {
    const result = observe(runLogo, {readByte: byteReader(bytes)});
    assert.deepEqual([result.status, result.output, result.diagnostics], [1, '', [{
      file: 'program.lgo', line: 2, column: 9, message: message + ' in receive',
    }]]);
  }
  const stopped = observe(runLogo, {readByte: () => -3});
  assert.deepEqual([stopped.status, stopped.output, stopped.diagnostics], [2, '', [{
    file: 'program.lgo', line: 2, column: 9, message: 'Stopped!',
  }]]);
  let interrupted = false;
  const duringRead = observe(runLogo, {readByte() { interrupted = true; return 65; }, cancelled: () => interrupted});
  assert.deepEqual(duringRead, stopped);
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

test('FOREVER restores the enclosing REPCOUNT and forwards it into called procedures', async t => {
  const source = [
    'to show.count', 'print repcount', 'end',
    'to count.twice', 'forever [', '  show.count', '  repeat 2 [show.count]',
    '  if repcount = 2 [stop]', ']', 'end',
    'to third.count', 'forever [if repcount = 3 [output repcount]]', 'end',
    'repeat 2 [count.twice show.count]', 'print third.count', 'print repcount',
  ].join('\n') + '\n';
  await compareConsole(t, source, '1\n1\n2\n2\n1\n2\n1\n1\n1\n2\n2\n1\n2\n2\n3\n-1\n');
});

test('empty FOREVER polls for cancellation and each invocation starts afresh', async t => {
  const runLogo = await application(t, 'print "start\nforever []\nprint "unreachable\n');
  for (let attempt = 0; attempt < 2; ++attempt) {
    let polls = 0;
    const run = observe(runLogo, {cancelled: () => ++polls === 5});
    assert.equal(polls, 5);
    assert.deepEqual([run.status, run.output, run.diagnostics], [2, 'start\n',
      [{file: 'program.lgo', line: 2, column: 1, message: 'Stopped!'}]]);
  }
});

test('FOREVER counter exhaustion is diagnosed only at the REPCOUNT read', async t => {
  // Lower only the emitted counter bound to exercise exhaustion without
  // executing two billion iterations. The nested loop must still start at 1.
  for (const reporter of ['print repcount', 'show.count']) {
    const cwd = workspace(t);
    const source = [
      'to show.count', '  print repcount', 'end',
      'to spin', 'forever [', '  make "steps :steps + 1',
      '  if :steps < 4 [show.count]', '  if :steps = 5 [repeat 2 [show.count]]',
      '  if :steps = 6 [' + reporter + ']', '  if :steps = 7 [stop]', ']', 'end',
      'make "steps 0', 'spin',
    ].join('\n') + '\n';
    writeFileSync(join(cwd, 'program.lgo'), source);
    const built = compile(cwd);
    assert.equal(built.status, 0, built.stderr);
    const path = join(cwd, 'app.mjs');
    const original = readFileSync(path, 'utf8');
    assert.equal(original.split(' < 2147483647 ?').length, 2);
    writeFileSync(path, original.replace(' < 2147483647 ?', ' < 3 ?'));
    const {runLogo} = await import(pathToFileURL(path));
    const result = observe(runLogo);
    const direct = reporter === 'print repcount';
    assert.deepEqual([result.status, result.output, result.diagnostics], [1, '1\n2\n3\n1\n2\n',
      [{file: 'program.lgo', line: direct ? 9 : 2, column: direct ? 24 : 9,
        message: 'REPCOUNT outside compiled integer range in ' + (direct ? 'spin' : 'show.count')}]]);
  }
});
