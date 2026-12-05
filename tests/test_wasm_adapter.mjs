// Copyright 2026 CrispStrobe contributors. MIT; see LICENSE.
// Actual compiled-module checks. No mocked interpreter or npm dependency.
// Build first, then: node --test tests/test_wasm_adapter.mjs
// PICO_LOGO_RUNTIME may point to a relocated runtime directory.
import test from 'node:test';
import {checkPleFixtures} from './ple_fixtures.mjs';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {join} from 'node:path';
import {fileURLToPath, pathToFileURL} from 'node:url';

const runtime = process.env.PICO_LOGO_RUNTIME ||
  fileURLToPath(new URL('../web/runtime/', import.meta.url));
const factory = (await import(pathToFileURL(join(runtime, 'pico-logo.mjs')).href)).default;
const wasmBinary = new Uint8Array(await readFile(join(runtime, 'pico-logo.wasm')));
const encoder = new TextEncoder();
const defaults = {outputBytes: 65536, maxPolls: 1000000, maxElapsedMs: 2000, turtleEvents: 4096};

async function host(t, options = {}) {
  const limits = {...defaults, ...options};
  let active;
  const runs = [];
  const module = await factory({
    wasmBinary,
    logoBegin(nativeRunId) {
      assert.equal(active, undefined, 'begin must own a new run');
      active = {nativeRunId, stdout: [], stderr: [], turtle: [], result: null};
      runs.push(active);
    },
    logoWrite(nativeRunId, kind, bytes) {
      assert.equal(nativeRunId, active.nativeRunId, 'console output must carry the active native run ID');
      assert.ok(kind === 'stdout' || kind === 'stderr');
      active[kind].push(Buffer.from(bytes)); // callback bytes are borrowed
      return true;
    },
    logoTurtle(nativeRunId, event) {
      assert.equal(nativeRunId, active.nativeRunId, 'turtle output must carry the active native run ID');
      active.turtle.push({...event});
      return true;
    },
    logoEnd(result) {
      assert.equal(result.nativeRunId, active.nativeRunId, 'result must retire the same native run');
      assert.equal(active.result, null);
      active.result = {...result};
    },
    print() { throw new Error('untagged native stdout'); },
    printErr() {},
  });
  assert.equal(module.HEAPU8.length, 33554432, 'fixed 32 MiB linear memory');
  assert.equal(module._logo_wasm_create(limits.outputBytes, limits.maxPolls,
    limits.maxElapsedMs, limits.turtleEvents), 1);
  let destroyed = false;
  function destroy() {
    if (destroyed) return;
    assert.equal(module._logo_wasm_destroy(), 1);
    destroyed = true;
  }
  t.after(destroy);
  function allocate(text) {
    const bytes = encoder.encode(text);
    const pointer = module._malloc(bytes.length + 1);
    assert.ok(pointer, 'source/input allocation must succeed');
    module.HEAPU8.set(bytes, pointer);
    module.HEAPU8[pointer + bytes.length] = 0;
    return {pointer, length: bytes.length};
  }
  function run(source, input = '') {
    assert.equal(destroyed, false);
    const sourceAllocation = allocate(source);
    const inputAllocation = allocate(input);
    try {
      const status = module._logo_wasm_eval(sourceAllocation.pointer, sourceAllocation.length,
        inputAllocation.pointer, inputAllocation.length);
      assert.ok(active?.result, 'accepted native eval must emit its result');
      assert.equal(status, active.result.status);
      const completed = {
        ...active, stdout: Buffer.concat(active.stdout).toString('utf8'),
        stderr: Buffer.concat(active.stderr).toString('utf8'),
      };
      active = undefined;
      return completed;
    } finally {
      module._free(sourceAllocation.pointer);
      module._free(inputAllocation.pointer);
    }
  }
  return {module, run, destroy, runs};
}

test('actual WASM arithmetic, serial IDs and fresh language state', async t => {
  const h = await host(t);
  const a = h.run('make "answer 42\nprint :answer\n');
  assert.equal(a.result.status, 0);
  assert.equal(a.stdout, '42\n');
  assert.equal(a.stderr, '');
  assert.equal(a.nativeRunId, '0:1');
  const b = h.run('print name? "answer\nprint sum 20 22\n');
  assert.equal(b.result.status, 0);
  assert.equal(b.stdout, 'false\n42\n');
  assert.equal(b.nativeRunId, '0:2');
  assert.equal(b.result.inputLimit, false);
});

test('compiler design semantics on the actual WASM interpreter', async t => {
  const source = await readFile(new URL('fixtures/compiler/semantics.lgo', import.meta.url), 'utf8');
  const h = await host(t);
  const run = h.run(source);
  assert.equal(run.result.status, 0);
  assert.equal(run.stderr, '');
  assert.equal(run.stdout, '5\n90\n0\n-1\n120\n9\n3\ndone\n');
});

test('compiler square fixture agrees with the interpreter turtle', async t => {
  const h = await host(t);
  const source = await readFile(new URL('../examples/compiler/squares.lgo', import.meta.url), 'utf8');
  const expected = JSON.parse(await readFile(new URL('fixtures/compiler/squares-trace.json', import.meta.url), 'utf8'));
  const result = h.run(source);
  assert.equal(result.result.status, 0, result.stderr);
  const lines = result.turtle.filter(event => event.type === 'line');
  assert.equal(lines.length, expected.segments.length);
  lines.forEach((line, i) => {
    ['x1', 'y1', 'x2', 'y2'].forEach((key, j) =>
      assert.ok(Math.abs(line[key] - expected.segments[i][j]) < 0.0001, key + ' edge ' + i));
    assert.equal(line.pen, 1);
  });
  const pose = result.turtle.filter(event => event.type === 'turtle').at(-1);
  ['x', 'y', 'heading'].forEach((key, i) =>
    assert.ok(Math.abs(pose[key] - expected.pose[i]) < 0.0001, key));
});

test('clear restores home while preserving pen and visibility in the compiler fixture', async t => {
  const h = await host(t);
  const fixture = JSON.parse(await readFile(new URL('fixtures/compiler/turtle-reset.json', import.meta.url), 'utf8'));
  const run = h.run(fixture.instructions.join('\n') + '\n');
  assert.equal(run.result.status, 0, run.stderr);
  assert.equal(run.stdout, '');
  const events = run.turtle.map(e => {
    if (e.type === 'clear') return ['clear'];
    if (e.type === 'line') return ['line', e.x1, e.y1, e.x2, e.y2];
    if (e.type === 'turtle') return ['pose', e.x, e.y, e.heading, e.visible];
    assert.fail('unexpected turtle event ' + e.type);
  });
  // The interpreter starts the device before executing the first Logo instruction.
  assert.deepEqual(events, [['clear'], ['pose', 0, 0, 0, true], ...fixture.events]);
});

test('native source errors fail fast, then a later run succeeds', async t => {
  const h = await host(t);
  for (const source of [
    'notaprocedure\nprint 7\n',
    'print quotient 1 0\nprint 7\n',
    'repeat 4 [forward 1\n',
    'to unfinished :x\nprint :x\n',
  ]) {
    const result = h.run(source);
    assert.equal(result.result.status, 1, source);
    assert.equal(result.stdout, '');
    assert.notEqual(result.stderr, '');
  }
  assert.equal(h.run('print 9').stdout, '9\n');
});

test('bare TO fails on the title line and the next WASM run accepts a definition', async t => {
  const h = await host(t);
  const rejected = h.run('print 7\nto\nend\npo "end\n');
  assert.equal(rejected.result.status, 1);
  assert.equal(rejected.stdout, '7\n');
  assert.match(rejected.stderr, /:2: Not enough inputs to to\n/);
  const recovered = h.run('to twice :x\noutput :x * 2\nend\nprint twice 21\n');
  assert.equal(recovered.result.status, 0);
  assert.equal(recovered.stdout, '42\n');
});

test('native square edges and pen-up gap have independent coordinates', async t => {
  const h = await host(t);
  const square = h.run('repeat 4 [forward 40 right 90]\n');
  assert.equal(square.result.status, 0);
  const lines = square.turtle.filter(event => event.type === 'line');
  assert.equal(lines.length, 4);
  const expected = [[0, 0, 0, 40], [0, 40, 40, 40], [40, 40, 40, 0], [40, 0, 0, 0]];
  lines.forEach((line, i) => {
    ['x1', 'y1', 'x2', 'y2'].forEach((key, j) =>
      assert.ok(Math.abs(line[key] - expected[i][j]) < 0.0001, key + ' edge ' + i));
    assert.equal(line.colour, 0xffffff);
    assert.equal(line.width, 1);
    assert.equal(line.pen, 1);
  });
  const gap = h.run('forward 20 penup forward 10 pendown forward 20\n');
  assert.equal(gap.result.status, 0);
  const segments = gap.turtle.filter(event => event.type === 'line');
  assert.equal(segments.length, 2);
  assert.deepEqual(segments.map(line => [line.y1, line.y2]), [[0, 20], [30, 50]]);
  assert.ok(gap.turtle.every(event => event.x === undefined || event.x === 0));
});

test('graphics outside the browser profile fail even through RUN', async t => {
  const h = await host(t);
  for (const command of [
    'wrap', 'fence', 'tell 1', 'penreverse', 'penerase', 'dot [0 0]',
    'setpalette 1 [1 2 3]', 'restorepalette', 'setpc 255', 'setpc -1', 'setpc 1.5',
  ]) {
    const result = h.run('run [' + command + ']\nprint 7\n');
    assert.equal(result.result.status, 1, command);
    assert.equal(result.stdout, '', command);
    assert.notEqual(result.stderr, '', command);
  }
  const colour = h.run('setpc 248 forward 1\n');
  assert.equal(colour.result.status, 0);
  assert.equal(colour.turtle.find(event => event.type === 'line').colour, 0xff0000);
});

test('out-of-profile coordinate is a source error before delivery', async t => {
  const h = await host(t);
  const result = h.run('setpos [2000000000 0]\n');
  assert.equal(result.result.status, 1);
  assert.equal(result.turtle.filter(event => event.type === 'line').length, 0);
  assert.equal(h.run('print 7').stdout, '7\n');
});

test('bounded supplied input, overlong-line refusal, and reset', async t => {
  const h = await host(t);
  const a = h.run('print readword\n', 'separate\n');
  assert.equal(a.stdout, 'separate\n');
  assert.equal(a.result.status, 0);
  const b = h.run('print readword\nprint 7\n', 'x'.repeat(2048) + '\n');
  assert.equal(b.result.status, 2); // native latched stop, typed adapter limit
  assert.equal(b.result.inputLimit, true);
  assert.equal(b.stdout, '');
  const c = h.run('print readword\n', 'new\n');
  assert.equal(c.result.status, 0);
  assert.equal(c.result.inputLimit, false);
  assert.equal(c.stdout, 'new\n');
});

test('READWORD enforces the atom limit in bytes and preserves the next line', async t => {
  const h = await host(t);
  const maximum = 'é'.repeat(127) + 'x';
  const accepted = h.run('print readword\nprint word? readword\nprint list? readword\n', maximum + '\r\n\n');
  assert.equal(accepted.result.status, 0);
  assert.equal(accepted.stdout, maximum + '\ntrue\ntrue\n');
  assert.equal(accepted.stderr, '');

  for (const word of ['é'.repeat(128), 'x'.repeat(257), 'x'.repeat(1023)]) {
    const failed = h.run('print "before\nprint readword\nprint "after\n', word);
    assert.equal(failed.result.status, 1);
    assert.equal(failed.result.inputLimit, false);
    assert.equal(failed.stdout, 'before\n');
    assert.equal(failed.stderr, '<browser>:2: READWORD input exceeds 255 bytes\n');
  }

  const caught = h.run('catch "error [print readword]\nprint readword\n', 'x'.repeat(256) + '\r\nnext');
  assert.equal(caught.result.status, 0);
  assert.equal(caught.stdout, 'next\n');
  assert.equal(caught.stderr, '');
});

test('length-counted Wasm input rejects NUL and resumes after the malformed line', async t => {
  const h = await host(t);
  for (const reader of ['readword', 'readlist']) {
    const input = 'a\0b\r\nnext value\n';
    const failed = h.run('print "before\nprint ' + reader + '\nprint "after\n', input);
    assert.equal(failed.result.status, 1);
    assert.equal(failed.stdout, 'before\n');
    assert.equal(failed.stderr, '<browser>:2: NUL byte in text input\n');

    const caught = h.run('catch "error [print ' + reader + ']\nprint first error\nprint readword\n', input);
    assert.equal(caught.result.status, 0);
    assert.equal(caught.stdout, '75\nnext value\n');
    assert.equal(caught.stderr, '');
  }
});

test('console-byte budget is independent of turtle delivery', async t => {
  const h = await host(t, {outputBytes: 10, maxPolls: 0, maxElapsedMs: 0});
  const result = h.run('forever [type "abcdefghij]\n');
  assert.equal(result.result.status, 3);
  assert.equal(result.stdout, 'abcdefghij');
  assert.equal(result.result.outputBytes, 10);
  assert.equal(result.result.turtleLimit, false);
});

test('turtle-event budget stops drawing independently of output bytes', async t => {
  const h = await host(t, {turtleEvents: 5, maxPolls: 0, maxElapsedMs: 0});
  const result = h.run('forever [forward 1 right 1]\n');
  assert.equal(result.result.status, 2); // native cancellation is latched
  assert.equal(result.result.turtleLimit, true);
  assert.equal(result.result.turtleEvents, 5);
  assert.equal(result.turtle.length, 5);
  assert.equal(result.result.outputBytes, 0);
  assert.equal(h.run('print 9').stdout, '9\n');
});

test('empty loops reach the cooperative poll budget', async t => {
  const h = await host(t, {maxPolls: 1000, maxElapsedMs: 0});
  const result = h.run('forever []\n');
  assert.equal(result.result.status, 3);
  assert.equal(result.stdout, '');
  assert.equal(h.run('print 9').stdout, '9\n');
});

test('WAIT observes native elapsed budget inside its synchronous host callback', async t => {
  const h = await host(t, {maxPolls: 0, maxElapsedMs: 20});
  const result = h.run('wait 120\n');
  assert.equal(result.result.status, 3);
  assert.equal(result.stdout, '');
});

test('no storage capability leaks a previous run or filesystem', async t => {
  const h = await host(t);
  const open = h.run('open "record\n');
  assert.equal(open.result.status, 1);
  const exists = h.run('print file? "record\n');
  assert.equal(exists.result.status, 0);
  assert.equal(exists.stdout, 'false\n');
  assert.equal(h.run('load "record\n').result.status, 1);
});

test('bounded heap allocation fails without growing or corrupting later execution', async t => {
  const h = await host(t);
  assert.equal(h.module._malloc(40 * 1024 * 1024), 0);
  assert.equal(h.module.HEAPU8.length, 33554432);
  assert.equal(h.run('print 42').stdout, '42\n');
  h.destroy();
  assert.equal(h.module._logo_wasm_eval(0, 0, 0, 0), 6);
});

test('pinned PLE fixtures through the compiled WASM session', async t => {
  const h = await host(t);
  await checkPleFixtures(t, (_path, bytes) => {
    const result = h.run(bytes.toString('utf8'));
    return {status: result.result.status, stdout: result.stdout, stderr: result.stderr, sourceLabel: '<browser>'};
  });
});
