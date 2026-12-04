import test from 'node:test';
import assert from 'node:assert/strict';
import {LogoBrowserSession} from '../web/session.mjs';

// This worker never executes Logo. It exercises the public owner contract and
// can deliver a captured callback even after removeEventListener/terminate,
// as if a browser delivery was already queued before retirement.
class FakeWorker {
    constructor(url, options) {
        this.url = url;
        this.options = options;
        this.sent = [];
        this.listeners = new Map();
        this.captured = new Map();
        this.terminations = 0;
    }
    addEventListener(type, listener) {
        if (!this.listeners.has(type)) this.listeners.set(type, new Set());
        if (!this.captured.has(type)) this.captured.set(type, new Set());
        this.listeners.get(type).add(listener);
        this.captured.get(type).add(listener);
    }
    removeEventListener(type, listener) {
        this.listeners.get(type)?.delete(listener);
    }
    postMessage(message) {
        this.sent.push(structuredClone(message));
    }
    terminate() {
        this.terminations++;
    }
    emit(message) {
        for (const listener of [...(this.listeners.get('message') || [])]) {
            listener({data: structuredClone(message)});
        }
    }
    late(message) {
        for (const listener of [...(this.captured.get('message') || [])]) {
            listener({data: structuredClone(message)});
        }
    }
    fail(message = 'deliberate worker load failure') {
        for (const listener of [...(this.listeners.get('error') || [])]) {
            listener({message, preventDefault() {}});
        }
    }
}

const turn = () => new Promise(resolve => setImmediate(resolve));
async function eventually(predicate, description) {
    for (let i = 0; i < 100; i++) {
        if (predicate()) return;
        await turn();
    }
    assert.ok(predicate(), description);
}

function harness(t, limits = {}, observers = {}) {
    const workers = [], events = [], states = [];
    const session = new LogoBrowserSession({
        workerFactory: (url, options) => {
            const worker = new FakeWorker(url, options);
            workers.push(worker);
            return worker;
        },
        limits: {initTimeoutMs: 1000, timeoutMs: 1000, ...limits},
        onEvent: event => { events.push(event); observers.onEvent?.(event, session); },
        onState: state => { states.push(state); observers.onState?.(state, session); }
    });
    t.after(() => session.dispose());
    return {session, workers, events, states};
}

function ready(worker) {
    const init = worker.sent.find(message => message.type === 'init');
    assert.ok(init, 'owner sends initialization before source');
    worker.emit({type: 'ready', protocol: 1, generation: init.generation,
        requestId: 0, nativeRunId: null});
}

async function start(h, source = 'print 1', options = {}) {
    const promise = h.session.run(source, options);
    // Attach early so an implementation failure is reported by the test rather
    // than as an unrelated process-level unhandled rejection.
    promise.catch(() => {});
    await eventually(() => h.workers.length > 0, 'worker created');
    const worker = h.workers.at(-1);
    if (!worker.sent.some(message => message.type === 'run')) ready(worker);
    await eventually(() => worker.sent.some(message => message.type === 'run'),
        'source dispatched after ready');
    const run = worker.sent.filter(message => message.type === 'run').at(-1);
    return {promise, worker, run};
}

function frame(run, type, sequence, nativeRunId = '0:1', extra = {}) {
    return {type, protocol: 1, generation: run.generation,
        requestId: run.requestId, nativeRunId, sequence, ...extra};
}
function begin(active, nativeRunId = '0:1') {
    active.worker.emit(frame(active.run, 'begin', 0, nativeRunId));
}
function complete(active, nativeRunId = '0:1', sequence = 1, status = 'ok') {
    active.worker.emit(frame(active.run, 'result', sequence, nativeRunId,
        {result: {status, nativeStatus: status === 'ok' ? 0 : 1}}));
}
function stdout(active, text, sequence = 1, nativeRunId = '0:1') {
    active.worker.emit(frame(active.run, 'events', sequence, nativeRunId,
        {events: [{kind: 'stdout', text, bytes: new TextEncoder().encode(text).length}]}));
}

test('source waits for ready; ordinary output and success belong to the run', async t => {
    const h = harness(t);
    const promise = h.session.run('print :name', {input: 'Ada\n'});
    promise.catch(() => {});
    await eventually(() => h.workers.length === 1, 'worker created');
    const worker = h.workers[0];
    assert.equal(worker.sent.filter(message => message.type === 'run').length, 0);
    ready(worker);
    await eventually(() => worker.sent.some(message => message.type === 'run'), 'run sent');
    const active = {promise, worker, run: worker.sent.find(message => message.type === 'run')};
    assert.equal(active.run.source, 'print :name');
    assert.equal(active.run.input, 'Ada\n');
    begin(active);
    stdout(active, 'Ada\n');
    complete(active, '0:1', 2);
    assert.equal((await promise).status, 'ok');
    assert.equal(h.events.filter(event => event.kind === 'stdout').map(event => event.text).join(''), 'Ada\n');
    assert.equal(h.session.stop(), false);
});

test('second run is refused while the owner awaits readiness', async t => {
    const h = harness(t);
    const first = h.session.run('forever []');
    await assert.rejects(h.session.run('print 2'), /busy|active|running|progress/i);
    assert.equal(h.session.stop(), true);
    assert.equal((await first).status, 'cancelled');
});

test('Stop before ready terminates synchronously and permits immediate replacement', async t => {
    const h = harness(t);
    const first = h.session.run('forever []');
    await eventually(() => h.workers.length === 1, 'first worker created');
    const retired = h.workers[0];
    const oldInit = retired.sent.find(message => message.type === 'init');
    assert.equal(h.session.stop(), true);
    assert.equal(retired.terminations, 1, 'termination occurs before stop returns');
    assert.equal(h.session.stop(), false, 'repeated Stop has no active run');
    const replacementPromise = h.session.run('print 2');
    replacementPromise.catch(() => {});
    const firstResult = await first;
    assert.equal(firstResult.status, 'cancelled');
    assert.equal(firstResult.reason, 'stopped');
    await eventually(() => h.workers.length === 2, 'replacement worker created');
    const rejectedBefore = h.session.diagnostics.rejectedMessages;
    retired.late({type: 'ready', protocol: 1, generation: oldInit.generation,
        requestId: 0, nativeRunId: null});
    assert.ok(h.session.diagnostics.rejectedMessages > rejectedBefore);
    const worker = h.workers[1];
    ready(worker);
    await eventually(() => worker.sent.some(message => message.type === 'run'), 'replacement dispatched');
    const active = {promise: replacementPromise, worker,
        run: worker.sent.find(message => message.type === 'run')};
    begin(active);
    stdout(active, '2\n');
    complete(active, '0:1', 2);
    assert.equal((await replacementPromise).status, 'ok');
    assert.equal(h.events.filter(event => event.kind === 'stdout').map(event => event.text).join(''), '2\n');
});

test('Stop during execution ignores even a forged current envelope from the retired owner', async t => {
    const h = harness(t);
    const first = await start(h, 'forever []');
    begin(first);
    assert.equal(h.session.stop(), true);
    assert.equal(first.worker.terminations, 1);
    assert.equal((await first.promise).reason, 'stopped');
    const second = await start(h, 'print 3');
    assert.notEqual(first.run.generation, second.run.generation);
    begin(second);
    const before = h.session.diagnostics.rejectedMessages;
    first.worker.late(frame(second.run, 'events', 1, '0:1',
        {events: [{kind: 'stdout', text: 'STALE', bytes: 5}]}));
    first.worker.late(frame(second.run, 'result', 1, '0:1',
        {result: {status: 'error', nativeStatus: 1}}));
    assert.ok(h.session.diagnostics.rejectedMessages >= before + 2);
    assert.equal(h.events.length, 0);
    stdout(second, '3\n');
    complete(second, '0:1', 2);
    assert.equal((await second.promise).status, 'ok');
});

test('normal completion reuses a worker and rejects previous request and native IDs', async t => {
    const h = harness(t);
    const first = await start(h, 'print 1');
    begin(first);
    complete(first);
    assert.equal((await first.promise).status, 'ok');
    const previousCount = first.worker.sent.filter(message => message.type === 'run').length;
    const secondPromise = h.session.run('print 2');
    secondPromise.catch(() => {});
    await eventually(() => first.worker.sent.filter(message => message.type === 'run').length > previousCount,
        'second source dispatched');
    const second = {promise: secondPromise, worker: first.worker,
        run: first.worker.sent.filter(message => message.type === 'run').at(-1)};
    assert.equal(h.workers.length, 1, 'normal runs reuse the initialized worker');
    assert.equal(second.run.generation, first.run.generation);
    assert.notEqual(second.run.requestId, first.run.requestId);
    begin(second, '0:2');
    const before = h.session.diagnostics.rejectedMessages;
    stdout(first, 'OLD REQUEST', 1, '0:1');
    stdout(second, 'OLD NATIVE', 1, '0:1');
    assert.ok(h.session.diagnostics.rejectedMessages >= before + 2);
    assert.equal(h.events.length, 0);
    stdout(second, '2\n', 1, '0:2');
    complete(second, '0:2', 2);
    assert.equal((await secondPromise).status, 'ok');
});

test('duplicate and out-of-order sequences cannot publish output', async t => {
    const h = harness(t);
    const active = await start(h);
    begin(active);
    stdout(active, 'first', 1);
    const before = h.session.diagnostics.rejectedMessages;
    stdout(active, 'duplicate', 1);
    stdout(active, 'future', 4);
    assert.ok(h.session.diagnostics.rejectedMessages >= before + 2);
    assert.equal(h.events.filter(event => event.kind === 'stdout').map(event => event.text).join(''), 'first');
    complete(active, '0:1', 2);
    assert.equal((await active.promise).status, 'ok');
});

test('dispose retires an active worker once, refuses late output and permanently rejects run', async t => {
    const h = harness(t);
    const active = await start(h, 'forever []');
    begin(active);
    h.session.dispose();
    assert.equal(active.worker.terminations, 1);
    const result = await active.promise;
    assert.equal(result.status, 'cancelled');
    assert.equal(result.reason, 'disposed');
    h.session.dispose();
    assert.equal(active.worker.terminations, 1, 'dispose is idempotent');
    assert.equal(h.session.state, 'disposed');
    active.worker.late(frame(active.run, 'events', 1, '0:1',
        {events: [{kind: 'stdout', text: 'LATE', bytes: 4}]}));
    assert.equal(h.events.length, 0);
    assert.equal(h.session.stop(), false);
    await assert.rejects(h.session.run('print 1'), /disposed/i);
});

test('dispose before ready settles the pending run and prevents late startup', async t => {
    const h = harness(t);
    const pending = h.session.run('print 1');
    await eventually(() => h.workers.length === 1, 'worker created');
    const worker = h.workers[0];
    const init = worker.sent.find(message => message.type === 'init');
    h.session.dispose();
    assert.equal((await pending).reason, 'disposed');
    worker.late({type: 'ready', protocol: 1, generation: init.generation,
        requestId: 0, nativeRunId: null});
    assert.equal(worker.sent.filter(message => message.type === 'run').length, 0);
});

test('invalid input is rejected before execution and limits count UTF-8 bytes', async t => {
    const h = harness(t, {sourceBytes: 4, inputBytes: 2});
    for (const value of [null, 42, {}, ['print 1']]) {
        await assert.rejects(h.session.run(value));
    }
    await assert.rejects(h.session.run('ééé'));
    await assert.rejects(h.session.run('pr 1', {input: '€'}));
    await assert.rejects(h.session.run('pr 1', {input: 3}));
    assert.equal(h.events.length, 0);
    assert.equal(h.workers.flatMap(worker => worker.sent).filter(message => message.type === 'run').length, 0);
});

test('worker initialization errors settle the owner and retire its worker', async t => {
    const h = harness(t);
    const pending = h.session.run('print 1');
    await eventually(() => h.workers.length === 1, 'worker created');
    h.workers[0].fail();
    const result = await pending;
    assert.equal(result.status, 'error');
    assert.equal(result.reason, 'worker-error');
    assert.equal(h.workers[0].terminations, 1);
    assert.equal(h.session.stop(), false);
});

test('initialization deadline settles and terminates an unresponsive worker', {timeout: 2000}, async t => {
    const h = harness(t, {initTimeoutMs: 20});
    const result = await h.session.run('print 1');
    assert.equal(result.status, 'error');
    assert.equal(result.reason, 'startup-timeout');
    assert.equal(h.workers[0].terminations, 1);
    assert.equal(h.session.stop(), false);
});

test('parent execution deadline terminates a worker that sends no completion', {timeout: 2000}, async t => {
    const h = harness(t, {timeoutMs: 20});
    const active = await start(h, 'forever []');
    begin(active);
    const result = await active.promise;
    assert.ok(['limit', 'cancelled', 'error'].includes(result.status));
    assert.equal(active.worker.terminations, 1);
    assert.equal(h.session.stop(), false);
});

test('console budget counts aggregate UTF-8 bytes separately from message capacity', async t => {
    const h = harness(t, {outputBytes: 3});
    const active = await start(h);
    begin(active);
    stdout(active, 'é', 1);
    stdout(active, 'é', 2);
    const result = await active.promise;
    assert.equal(result.status, 'limit');
    assert.equal(result.reason, 'parent-output-budget');
    assert.equal(active.worker.terminations, 1);
    assert.equal(h.events.map(event => event.text).join(''), 'é');
});

test('turtle budget applies even when no console bytes are produced', async t => {
    const h = harness(t, {turtleEvents: 1});
    const active = await start(h, 'repeat 100 [fd 1]');
    begin(active);
    const event = {kind: 'turtle', event: {type: 'line', x1: 0, y1: 0, x2: 1,
        y2: 0, colour: 0, width: 1, pen: 1}};
    active.worker.emit(frame(active.run, 'events', 1, '0:1', {events: [event]}));
    active.worker.emit(frame(active.run, 'events', 2, '0:1', {events: [event]}));
    const result = await active.promise;
    assert.equal(result.status, 'limit');
    assert.equal(result.reason, 'parent-turtle-budget');
    assert.equal(active.worker.terminations, 1);
    assert.equal(h.events.length, 1);
    assert.equal(h.events[0].kind, 'turtle');
});

test('message count limits many individually small valid envelopes', async t => {
    const h = harness(t, {maxMessages: 3});
    const active = await start(h);
    begin(active);
    stdout(active, 'a', 1);
    stdout(active, 'b', 2);
    stdout(active, 'c', 3);
    const result = await active.promise;
    assert.equal(result.status, 'limit');
    assert.equal(result.reason, 'parent-message-budget');
    assert.equal(active.worker.terminations, 1);
    assert.equal(h.events.map(event => event.text).join(''), 'ab');
});

test('wire-byte budget aggregates valid batches independently of console limit', async t => {
    const h = harness(t, {maxMessageBytes: 4096, batchBytes: 2048});
    const active = await start(h);
    begin(active);
    for (let sequence = 1; sequence <= 8; sequence++) stdout(active, 'x'.repeat(512), sequence);
    const result = await active.promise;
    assert.equal(result.status, 'limit');
    assert.equal(result.reason, 'parent-message-budget');
    assert.equal(active.worker.terminations, 1);
    assert.ok(h.events.length > 0 && h.events.length < 8);
    assert.ok(h.events.every(event => event.text.length === 512));
});

test('misreported UTF-8 event bytes are malformed rather than free output', async t => {
    const h = harness(t);
    const active = await start(h);
    begin(active);
    active.worker.emit(frame(active.run, 'events', 1, '0:1',
        {events: [{kind: 'stdout', text: '€', bytes: 1}]}));
    const result = await active.promise;
    assert.equal(result.status, 'error');
    assert.equal(result.reason, 'invalid-event');
    assert.equal(active.worker.terminations, 1);
    assert.equal(h.events.length, 0);
});

test('an oversized event-count batch is refused before any event delivery', async t => {
    const h = harness(t, {batchEvents: 1});
    const active = await start(h);
    begin(active);
    active.worker.emit(frame(active.run, 'events', 1, '0:1',
        {events: [{kind: 'stdout', text: 'a', bytes: 1}, {kind: 'stdout', text: 'b', bytes: 1}]}));
    const result = await active.promise;
    assert.equal(result.status, 'error');
    assert.equal(result.reason, 'invalid-event-batch');
    assert.equal(active.worker.terminations, 1);
    assert.equal(h.events.length, 0);
});

test('an oversized wire batch is malformed even below the total queue budget', async t => {
    const h = harness(t, {batchBytes: 512});
    const active = await start(h);
    begin(active);
    stdout(active, 'x'.repeat(512), 1);
    const result = await active.promise;
    assert.equal(result.status, 'error');
    assert.equal(result.reason, 'invalid-event-batch');
    assert.equal(active.worker.terminations, 1);
    assert.equal(h.events.length, 0);
});

for (const state of ['loading', 'running']) {
    for (const action of ['stop', 'dispose']) {
        test(action + ' inside the ' + state + ' observer prevents source dispatch', async t => {
            const h = harness(t, {}, {onState: (next, session) => {
                if (next === state) session[action]();
            }});
            const pending = h.session.run('forever []');
            await eventually(() => h.workers.length === 1, 'worker created');
            if (state === 'running') ready(h.workers[0]);
            const result = await pending;
            assert.equal(result.status, 'cancelled');
            assert.equal(result.reason, action === 'stop' ? 'stopped' : 'disposed');
            assert.equal(h.workers[0].terminations, 1);
            assert.equal(h.workers[0].sent.filter(message => message.type === 'run').length, 0);
            assert.equal(h.session.state, action === 'stop' ? 'idle' : 'disposed');
        });
    }
}

test('a failed native worker result retires the worker and the next run restarts immediately', async t => {
    const h = harness(t);
    const failed = await start(h);
    begin(failed);
    failed.worker.emit(frame(failed.run, 'result', 1, '0:1', {result: {
        status: 'error', nativeStatus: 5, reason: 'worker-exception', retireWorker: true
    }}));
    const result = await failed.promise;
    assert.equal(result.status, 'error');
    assert.equal(failed.worker.terminations, 1, 'failed worker must not be reused');
    const restarted = await start(h, 'print 7');
    assert.equal(h.workers.length, 2);
    assert.notEqual(restarted.run.generation, failed.run.generation);
    begin(restarted);
    stdout(restarted, '7\n');
    complete(restarted, '0:1', 2);
    assert.equal((await restarted.promise).status, 'ok');
    assert.equal(h.events.map(event => event.text).join(''), '7\n');
});

test('an exception from a retired event callback cannot terminate its replacement run', async t => {
    let replacementPromise;
    let replaced = false;
    const h = harness(t, {}, {onEvent: (_event, session) => {
        if (replaced) return;
        replaced = true;
        session.stop();
        replacementPromise = session.run('print 2');
        replacementPromise.catch(() => {});
        throw new Error('callback from the retired first run');
    }});
    const first = await start(h);
    begin(first);
    stdout(first, 'first');
    assert.equal((await first.promise).reason, 'stopped');
    assert.equal(h.workers.length, 2);
    const worker = h.workers[1];
    assert.equal(worker.terminations, 0, 'old callback exception belongs to the retired run');
    ready(worker);
    await eventually(() => worker.sent.some(message => message.type === 'run'), 'replacement dispatched');
    const replacement = {promise: replacementPromise, worker,
        run: worker.sent.find(message => message.type === 'run')};
    begin(replacement);
    stdout(replacement, '2\n');
    complete(replacement, '0:1', 2);
    assert.equal((await replacementPromise).status, 'ok');
    assert.equal(h.events.map(event => event.text).join(''), 'first2\n');
});
