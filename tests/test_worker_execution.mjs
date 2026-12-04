// Copyright 2026 CrispStrobe contributors. MIT; see LICENSE.
// Actual Node thread + unchanged web/worker.mjs + compiled WASM integration.
// Browser networking, CSP, WorkerGlobalScope, DOM and pixels are separate gates.
import test from 'node:test';
import assert from 'node:assert/strict';
import {Worker} from 'node:worker_threads';
import {resolve} from 'node:path';
import {fileURLToPath, pathToFileURL} from 'node:url';

const sourceDir = resolve(process.env.PICO_LOGO_WEB_ROOT || fileURLToPath(new URL('../web/', import.meta.url)));
const {LogoBrowserSession} = await import(pathToFileURL(resolve(sourceDir, 'session.mjs')).href);

class ThreadWorker {
  constructor(options = {}) {
    this.listeners = new Map(); this.captured = []; this.messages = []; this.terminations = 0;
    this.thread = new Worker(new URL('./browser_worker_bridge.mjs', import.meta.url), {workerData: {sourceDir, ...options}});
    this.thread.on('message', data => {
      this.messages.push(structuredClone(data));
      for (const listener of [...(this.listeners.get('message') || [])]) listener({data});
    });
    for (const type of ['error', 'messageerror']) this.thread.on(type, error => {
      for (const listener of [...(this.listeners.get(type) || [])]) listener({message: error.message, preventDefault() {}});
    });
  }
  addEventListener(type, listener) {
    if (!this.listeners.has(type)) this.listeners.set(type, new Set());
    this.listeners.get(type).add(listener);
    if (type === 'message') this.captured.push(listener);
  }
  removeEventListener(type, listener) { this.listeners.get(type)?.delete(listener); }
  postMessage(message) { this.thread.postMessage(message); }
  terminate() { this.terminations++; this.exited = this.thread.terminate(); }
  late(data) { for (const listener of this.captured) listener({data}); }
}

function host(t, limits = {}, bridgeOptions = {}) {
  const workers = [], events = [];
  const session = new LogoBrowserSession({limits: {maxPolls: 0, maxElapsedMs: 0, timeoutMs: 8000, initTimeoutMs: 8000, ...limits},
    workerFactory() { const worker = new ThreadWorker(bridgeOptions); workers.push(worker); return worker; },
    onEvent(event) { events.push(event); }});
  t.after(async () => { session.dispose(); await Promise.all(workers.map(worker => worker.exited)); });
  const text = kind => events.filter(event => event.kind === kind).map(event => event.text).join('');
  async function run(source, input = '') {
    events.length = 0;
    const result = await session.run(source, {input});
    return {result, stdout: text('stdout'), stderr: text('stderr'), events: structuredClone(events)};
  }
  return {session, workers, events, run, text};
}
async function begun(worker) {
  const deadline = Date.now() + 7000;
  while (!worker.messages.some(message => message.type === 'begin')) {
    assert.ok(Date.now() < deadline, 'actual native begin must arrive');
    await new Promise(resolve => setTimeout(resolve, 5));
  }
  return worker.messages.find(message => message.type === 'begin');
}

test('actual worker glue executes arithmetic, resets globals, reports errors and reuses native IDs', {timeout: 15000}, async t => {
  const h = host(t);
  const first = await h.run('make "secret 42\nprint :secret\n');
  assert.equal(first.result.status, 'ok'); assert.equal(first.stdout, '42\n'); assert.equal(first.result.nativeRunId, '0:1');
  const second = await h.run('print name? "secret\n');
  assert.equal(second.stdout, 'false\n'); assert.equal(second.result.nativeRunId, '0:2');
  const failed = await h.run('notaprocedure\nprint 7\n');
  assert.equal(failed.result.status, 'error'); assert.equal(failed.stdout, ''); assert.notEqual(failed.stderr, '');
  const recovered = await h.run('print sum 20 22\n');
  assert.equal(recovered.stdout, '42\n'); assert.equal(recovered.result.nativeRunId, '0:4');
  assert.equal(h.workers.length, 1);
});

test('actual worker captures supplied input before asynchronous initialization', {timeout: 15000}, async t => {
  const h = host(t), options = {input: 'original\n'};
  const pending = h.session.run('print readword\n', options); options.input = 'changed\n';
  assert.equal((await pending).status, 'ok'); assert.equal(h.text('stdout'), 'original\n');
  assert.equal((await h.run('print readword\n', 'new\n')).stdout, 'new\n');
});

for (const [name, limits, source, reason] of [
  ['console', {outputBytes: 10}, 'forever [type "abcdefghij]\n', 'native-budget'],
  ['turtle', {turtleEvents: 5}, 'forever [forward 1 right 1]\n', 'turtle-events'],
  ['message count', {maxMessages: 3, batchEvents: 1}, 'forever [type "abcdefghij]\n', 'message-count'],
  ['message bytes', {maxMessageBytes: 4096, batchBytes: 512}, 'forever [type "abcdefghij]\n', 'message-bytes'],
]) test('actual worker bounds ' + name + ' independently', {timeout: 15000}, async t => {
  const h = host(t, limits), observed = await h.run(source);
  assert.equal(observed.result.status, 'limit'); assert.equal(observed.result.reason, reason);
  if (name === 'console') { assert.equal(observed.stdout, 'abcdefghij'); assert.equal(observed.result.deliveredOutputBytes, 10); }
  if (name === 'turtle') { assert.equal(observed.stdout, ''); assert.equal(observed.result.turtleEvents, 5); assert.equal(observed.result.deliveredTurtleEvents, 5); }
  const messages = h.workers[0].messages.filter(message => ['begin', 'events', 'result'].includes(message.type));
  assert.ok(messages.length <= h.session.limits.maxMessages);
  assert.ok(messages.reduce((sum, message) => sum + Buffer.byteLength(JSON.stringify(message)), 0) <= h.session.limits.maxMessageBytes);
});

test('real empty infinite loops stop after native begin and restart before cancellation is awaited', {timeout: 15000}, async t => {
  const h = host(t);
  for (const source of ['forever []\n', 'catch "error [forever []]\n']) {
    const pending = h.session.run(source), worker = h.workers.at(-1);
    const priorBegins = worker.messages.filter(message => message.type === 'begin').length;
    const deadline = Date.now() + 7000;
    while (worker.messages.filter(message => message.type === 'begin').length <= priorBegins) {
      assert.ok(Date.now() < deadline, 'new native begin'); await new Promise(resolve => setTimeout(resolve, 5));
    }
    assert.equal(h.session.stop(), true); assert.equal(worker.terminations, 1);
    const restarted = h.session.run('print 7\n');
    assert.equal((await pending).reason, 'stopped'); assert.equal((await restarted).status, 'ok');
    assert.ok(h.text('stdout').endsWith('7\n'));
  }
});

test('disposing a running actual worker retires it exactly once', {timeout: 15000}, async t => {
  const h = host(t), pending = h.session.run('forever []\n');
  await begun(h.workers[0]); h.session.dispose(); h.session.dispose();
  assert.equal((await pending).reason, 'disposed'); assert.equal(h.workers[0].terminations, 1);
  await assert.rejects(h.session.run('print 1\n'), /disposed/);
});

test('Stop during actual thread initialization permits immediate replacement', {timeout: 15000}, async t => {
  const h = host(t), pending = h.session.run('forever []\n');
  assert.equal(h.session.stop(), true); assert.equal(h.workers[0].terminations, 1);
  const restarted = h.session.run('print 8\n');
  assert.equal((await pending).reason, 'stopped'); assert.equal((await restarted).status, 'ok');
  assert.equal(h.text('stdout'), '8\n'); assert.equal(h.workers.length, 2);
});

test('captured callbacks from a retired actual worker cannot affect its replacement', {timeout: 15000}, async t => {
  const h = host(t), first = h.session.run('forever []\n'), retired = h.workers[0];
  const oldBegin = await begun(retired); h.session.stop();
  const replacement = h.session.run('forever []\n'); assert.equal((await first).reason, 'stopped');
  const newBegin = await begun(h.workers[1]), rejected = h.session.diagnostics.rejectedMessages;
  for (const begin of [oldBegin, newBegin]) retired.late({...begin, type: 'events', sequence: 1,
    events: [{kind: 'stdout', text: 'STALE', bytes: 5}]});
  assert.equal(h.session.diagnostics.rejectedMessages, rejected + 2); assert.equal(h.text('stdout'), '');
  assert.equal(h.session.stop(), true); assert.equal((await replacement).reason, 'stopped');
  assert.equal((await h.run('print 9\n')).stdout, '9\n');
});

test('actual worker reports a missing runtime file as a package load error', {timeout: 15000}, async t => {
  const h = host(t, {}, {missingFiles: ['runtime/pico-logo.wasm']});
  const observed = await h.run('print 1\n');
  assert.equal(observed.result.status, 'error'); assert.equal(observed.result.reason, 'package-load');
  assert.match(observed.result.message, /pico-logo.wasm.*missing/); assert.equal(h.workers[0].terminations, 1);
});
