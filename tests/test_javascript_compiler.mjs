// Copyright 2026 Pico Logo fork contributors. See LICENSE (MIT).
import assert from 'node:assert/strict';
import {spawnSync} from 'node:child_process';
import {mkdtemp, mkdir, readFile, readdir, rename, rm, writeFile} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import path from 'node:path';
import test from 'node:test';
import {fileURLToPath, pathToFileURL} from 'node:url';

const root = fileURLToPath(new URL('../', import.meta.url));
const compiler = path.resolve(process.env.LOGOC || path.join(root, 'build-host/logoc'));
const oracle = path.resolve(process.env.LOGO || path.join(root, 'build-host/logo'));

function invoke(binary, args, cwd) {
  const result = spawnSync(binary, args, {cwd, encoding: 'utf8', timeout: 10000});
  if (result.error) throw result.error;
  return result;
}

async function workspace(t, source) {
  const cwd = await mkdtemp(path.join(tmpdir(), 'Logo JS '));
  t.after(() => rm(cwd, {recursive: true, force: true}));
  const filename = 'drawing ü.lgo';
  await writeFile(path.join(cwd, filename), source);
  return {cwd, filename, compile: () => invoke(compiler, ['--target', 'js', filename, '-o', 'program.mjs'], cwd)};
}

async function generate(t, source) {
  const {cwd, filename, compile} = await workspace(t, source);
  const original = invoke(oracle, [filename], cwd);
  const result = compile();
  assert.equal(result.status, 0, result.stderr);
  const moved = path.join(cwd, 'relocated');
  await mkdir(moved);
  const modulePath = path.join(moved, 'only the app.mjs');
  await rename(path.join(cwd, 'program.mjs'), modulePath);
  await rm(path.join(cwd, filename));
  const {run} = await import(pathToFileURL(modulePath));
  return {run, original, filename};
}

function record(run, extra = {}) {
  const events = [], errors = [];
  let stdout = '';
  const status = run({
    write: text => { stdout += text; },
    turtle: event => events.push(event),
    diagnostic: error => errors.push(error),
    ...extra,
  });
  return {status, stdout, errors, events};
}

test('standalone module and native file interpreter agree on console semantics', async t => {
  for (const [fixture, expected] of [
    ['semantics.lgo', '5\n90\n0\n-1\n120\n9\n3\ndone\n'],
    ['compact-console.lgo', '5\n40\n007\n9\ndone\n'],
  ]) {
    const source = await readFile(path.join(root, 'tests/fixtures/compiler', fixture));
    const {run, original} = await generate(t, source);
    assert.equal(original.status, 0, original.stderr);
    assert.equal(original.stdout, expected);
    const result = {status: 0, stdout: expected, errors: [], events: []};
    assert.deepEqual(record(run), result);
    assert.deepEqual(record(run), result);
  }
});

test('nested repeats restore the caller counter after OUTPUT and STOP', async t => {
  const source = 'to inner\nrepeat 2 [output repcount]\nend\n' +
    'to skip\nrepeat 3 [stop]\nend\n' +
    'repeat 3 [print inner skip print repcount]\nprint repcount\n';
  const {run, original} = await generate(t, source);
  assert.equal(original.status, 0, original.stderr);
  assert.equal(original.stdout, '1\n1\n1\n2\n1\n3\n-1\n');
  assert.equal(record(run).stdout, original.stdout);
});

test('fractional drawing matches seven ordered strokes and the final pose', async t => {
  const {run} = await generate(t, await readFile(path.join(root, 'examples/compiler/squares.lgo')));
  const expected = JSON.parse(await readFile(path.join(root, 'tests/fixtures/compiler/squares-trace.json')));
  const {status, events} = record(run);
  assert.equal(status, 0);
  const close = (actual, wanted) => wanted.forEach((v, i) => assert.ok(Math.abs(actual[i] - v) < 0.0001));
  const lines = events.filter(e => e.kind === 'line');
  assert.equal(lines.length, expected.segments.length);
  lines.forEach(({x1, y1, x2, y2}, i) => close([x1, y1, x2, y2], expected.segments[i]));
  const pose = events.at(-1);
  assert.equal(pose.kind, 'pose');
  close([pose.x2, pose.y2, pose.heading], expected.pose);
  assert.equal(pose.pen_down, expected.pen_down);
});

test('authored filename and operator survive relocation and an earlier PRINT', async t => {
  const {run, original, filename} = await generate(t, 'print "before\nprint 1 / 0\nprint 9\n');
  assert.equal(original.status, 1);
  const {status, stdout, errors} = record(run);
  assert.equal(status, 1);
  assert.equal(stdout, 'before\n');
  assert.equal(stdout, original.stdout);
  assert.equal(errors.length, 1);
  const {file, line, column, message} = errors[0];
  assert.deepEqual([file, line, column, message], [filename, 2, 9, "Can't divide by zero"]);
});

test('the compiler refuses an unsupported operation in an unused procedure and preserves prior output', async t => {
  const {compile, cwd} = await workspace(t, 'to unused\n  print readword\nend\nprint 42\n');
  await writeFile(path.join(cwd, 'program.mjs'), 'previous build');
  const rejected = compile();
  assert.equal(rejected.status, 1);
  assert.match(rejected.stderr, /drawing ü\.lgo:2:9:/);
  assert.equal(await readFile(path.join(cwd, 'program.mjs'), 'utf8'), 'previous build');
  assert.deepEqual((await readdir(cwd)).sort(), ['drawing ü.lgo', 'program.mjs']);
});

test('a host can cancel a repeat and run the same module again', async t => {
  const {run} = await generate(t, 'repeat 500 []\nprint 42\n');
  let polls = 0;
  assert.equal(record(run, {cancelled: () => ++polls === 20}).status, 2);
  assert.equal(record(run).stdout, '42\n');
});
