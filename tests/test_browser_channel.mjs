import test from 'node:test';
import assert from 'node:assert/strict';
import {RunChannel, normalizeLimits, validNativeId, nextNativeId, wireBytes} from '../web/protocol.mjs';

const output = text => ({kind: 'stdout', text, bytes: Buffer.byteLength(text, 'utf8')});

function channel(options = {}) {
    const limits = normalizeLimits(options);
    const sent = [];
    const owner = new RunChannel(limits,
        {generation: 17, requestId: 23, nativeRunId: null},
        message => sent.push(structuredClone(message)));
    owner.begin('0:1');
    return {owner, limits, sent};
}

function assertBounded({limits, sent}) {
    assert.ok(sent.length <= limits.maxMessages, 'every posted control/event counts');
    const serialized = sent.map(message => Buffer.byteLength(JSON.stringify(message), 'utf8'));
    assert.ok(serialized.reduce((sum, size) => sum + size, 0) <= limits.maxMessageBytes,
        'aggregate serialized bytes include controls and JSON escaping');
    assert.equal(sent[0].type, 'begin');
    assert.equal(sent.at(-1).type, 'result');
    for (const [sequence, message] of sent.entries()) {
        assert.equal(message.protocol, 1);
        assert.equal(message.generation, 17);
        assert.equal(message.requestId, 23);
        assert.equal(message.nativeRunId, '0:1');
        assert.equal(message.sequence, sequence);
        if (message.type === 'events') {
            assert.ok(message.events.length <= limits.batchEvents);
            assert.ok(serialized[sequence] <= limits.batchBytes);
        }
    }
}

test('limit validation refuses unknown, nonintegral and out-of-range values', () => {
    for (const limits of [null, [], {imaginary: 1}, {maxMessages: 2},
        {maxMessageBytes: 4095}, {batchBytes: 511}, {outputBytes: 0},
        {turtleEvents: 0}, {sourceBytes: 0}, {inputBytes: -1},
        {timeoutMs: 1.5}, {initTimeoutMs: 0}, {maxPolls: Infinity}]) {
        assert.throws(() => normalizeLimits(limits));
    }
    const limits = normalizeLimits({inputBytes: 0, timeoutMs: 0, maxPolls: 0, maxElapsedMs: 0});
    assert.equal(limits.inputBytes, 0);
    assert.equal(limits.timeoutMs, 0);
    assert.ok(Object.isFrozen(limits));
});

test('native identities use canonical uint64 halves and roll over without precision loss', () => {
    for (const id of [null, 1, '', '0:0', '00:1', '0:01', '-1:1', '1.0:2',
        '4294967296:1', '1:4294967296', '1e2:1', ' 0:1']) assert.equal(validNativeId(id), false);
    assert.equal(validNativeId('0:1'), true);
    assert.equal(validNativeId('4294967295:4294967295'), true);
    assert.equal(nextNativeId('0:4294967295'), '1:0');
    assert.equal(nextNativeId('4294967295:4294967294'), '4294967295:4294967295');
    assert.throws(() => nextNativeId('4294967295:4294967295'), /exhausted/i);
});

test('ordinary batches retain source order and every envelope identity', () => {
    const state = channel({batchEvents: 2});
    for (const text of ['one', 'two', 'three', 'four', 'five']) assert.equal(state.owner.append(output(text)), true);
    state.owner.finish({status: 'ok', nativeStatus: 0});
    assert.deepEqual(state.sent.filter(message => message.type === 'events').map(message => message.events.length), [2, 2, 1]);
    assert.deepEqual(state.sent.flatMap(message => message.events || []).map(event => event.text),
        ['one', 'two', 'three', 'four', 'five']);
    assert.equal(state.sent.at(-1).result.status, 'ok');
    assertBounded(state);
});

test('wire accounting includes UTF-8 bytes and JSON escapes', () => {
    const message = {text: '\u0000\n"\\é€😀'};
    assert.equal(wireBytes(message), Buffer.byteLength(JSON.stringify(message), 'utf8'));
    assert.ok(wireBytes(message) > Buffer.byteLength(message.text, 'utf8'));
});

test('batch byte limit flushes before a second individually legal event', () => {
    const state = channel({batchBytes: 512, batchEvents: 32});
    for (let i = 0; i < 3; i++) assert.equal(state.owner.append(output('x'.repeat(200))), true);
    state.owner.finish({status: 'ok'});
    assert.deepEqual(state.sent.filter(message => message.type === 'events').map(message => message.events.length), [1, 1, 1]);
    assert.equal(state.sent.at(-1).result.status, 'ok');
    assertBounded(state);
});

test('message-count saturation still reserves exactly one terminal result', () => {
    const state = channel({maxMessages: 3, batchEvents: 1});
    assert.equal(state.owner.append(output('first')), true);
    assert.equal(state.owner.append(output('second')), false);
    assert.equal(state.owner.append(output('third')), false, 'budget failure remains latched');
    state.owner.finish({status: 'ok'});
    assert.deepEqual(state.sent.map(message => message.type), ['begin', 'events', 'result']);
    assert.equal(state.sent.at(-1).result.status, 'limit');
    assert.equal(state.sent.at(-1).result.reason, 'message-count');
    assert.equal(state.sent.flatMap(message => message.events || []).map(event => event.text).join(''), 'first');
    assertBounded(state);
});

test('serialized-byte saturation reserves a larger terminal result independently of count', () => {
    const state = channel({maxMessageBytes: 4096, batchBytes: 1024, batchEvents: 1});
    let refused = false;
    for (let i = 0; i < 30; i++) {
        if (!state.owner.append(output('é"\\\n'.repeat(35)))) { refused = true; break; }
    }
    assert.equal(refused, true);
    state.owner.finish({status: 'ok', message: 'detail'.repeat(150)});
    assert.equal(state.sent.at(-1).result.status, 'limit');
    assert.equal(state.sent.at(-1).result.reason, 'message-bytes');
    assert.ok(state.sent.length < state.limits.maxMessages);
    assertBounded(state);
});

test('an oversized event is refused and cannot consume the terminal reservation', () => {
    const state = channel({batchBytes: 512});
    assert.equal(state.owner.append(output('x'.repeat(512))), false);
    state.owner.finish({status: 'ok'});
    assert.deepEqual(state.sent.map(message => message.type), ['begin', 'result']);
    assert.equal(state.sent.at(-1).result.status, 'limit');
    assert.equal(state.sent.at(-1).result.reason, 'event-size');
    assertBounded(state);
});

test('oversized terminal metadata fails closed instead of posting past the reservation', () => {
    const state = channel({maxMessageBytes: 4096});
    assert.throws(() => state.owner.finish({status: 'error', message: 'x'.repeat(2048)}), /reserved budget/i);
    assert.equal(state.sent.length, 1);
});

test('combined byte, count and batch boundaries stay bounded across capacity choices', () => {
    let combinations = 0;
    for (const maxMessages of [3, 5, 16]) {
        for (const maxMessageBytes of [4096, 8192]) {
            for (const batchEvents of [1, 2, 8]) {
                for (const batchBytes of [512, 1024, 8192]) {
                    const state = channel({maxMessages, maxMessageBytes, batchEvents, batchBytes});
                    let produced = '';
                    for (let i = 0; i < 200; i++) {
                        const text = i % 2 ? 'é\\\n"'.repeat(20) : '😀'.repeat(20);
                        produced += text;
                        if (!state.owner.append(output(text))) break;
                    }
                    state.owner.finish({status: 'ok'});
                    assertBounded(state);
                    const delivered = state.sent.flatMap(message => message.events || []).map(event => event.text).join('');
                    assert.ok(produced.startsWith(delivered), 'only an ordered prefix may be delivered');
                    combinations++;
                }
            }
        }
    }
    assert.equal(combinations, 54);
});
