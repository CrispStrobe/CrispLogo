// Copyright 2026 CrispStrobe contributors. MIT; see LICENSE.
import assert from 'node:assert/strict';
import {execFileSync} from 'node:child_process';
import {copyFile, mkdtemp, readFile, rm} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {join, resolve} from 'node:path';
import {test} from 'node:test';
import {pathToFileURL} from 'node:url';

const wasmDir = resolve(process.env.LOGOC_WASM_DIR ?? 'build-logoc-wasm');
const nativeCompiler = resolve(process.env.LOGOC_NATIVE ?? 'build-host/logoc');
const {compileLogo} = await import(pathToFileURL(join(wasmDir, 'compile-logo.mjs')));

for (const [profile, filename, fixture] of [
    ['c89', 'compact-console.lgo', 'fixtures/compiler/compact-console.lgo'],
    ['c99', 'square.lgo', '../web/examples/square.lgo'],
    ['js', 'semantics.lgo', 'fixtures/compiler/semantics.lgo'],
    ['js', 'parcel.lgo', '../logo/games/parcel']
]) {
    test(`${profile} worker and native compiler emit identical source for ${filename}`, async t => {
        const work = await mkdtemp(join(tmpdir(), 'logo-compiler-test-'));
        t.after(() => rm(work, {recursive: true, force: true}));
        const source = new URL(fixture, import.meta.url);
        await copyFile(source, join(work, filename));
        const output = profile === 'js' ? 'program.mjs' : 'program.c';
        execFileSync(nativeCompiler, ['--target', profile, filename, '-o', output], {cwd: work});
        const generated = await compileLogo(await readFile(source, 'utf8'), {profile, filename});
        assert.equal(generated, await readFile(join(work, output), 'utf8'));
    });
}

test('diagnostics retain the authored source position and a new run can compile', async () => {
    await assert.rejects(compileLogo('print 1\nunknown_command\n', {filename: 'lesson.lgo'}), /lesson\.lgo:2:1:/);
    await assert.rejects(compileLogo('print 1\nprint\0 2\n'), /editor\.lgo:2:6: NUL byte/);
    await assert.rejects(compileLogo('forward 10', {profile: 'c89'}), /editor\.lgo:1:1:/);
    assert.match(await compileLogo('print 42', {profile: 'c89'}), /42/);
});

test('cancellation and deadlines retire the worker before a fresh job', async () => {
    await assert.rejects(compileLogo('print 1', {signal: AbortSignal.abort()}), {name: 'AbortError'});
    const controller = new AbortController();
    const abort = setTimeout(() => controller.abort(), 5);
    try {
        await assert.rejects(compileLogo('print 1', {signal: controller.signal}), {name: 'AbortError'});
    } finally {
        clearTimeout(abort);
    }
    await assert.rejects(compileLogo('print 1', {timeoutMs: 1}), {name: 'TimeoutError'});
    assert.match(await compileLogo('print 42', {profile: 'c89'}), /c_num\(42L\)/);
});

test('invalid inputs are rejected before creating a worker', async () => {
    await assert.rejects(compileLogo(42), TypeError);
    await assert.rejects(compileLogo('ä'.repeat(1024 * 512 + 1)), /exceeds 1 MiB/);
    await assert.rejects(compileLogo('print 1', {filename: '../outside.lgo'}), TypeError);
    await assert.rejects(compileLogo('print 1', {profile: 'dos'}), RangeError);
    await assert.rejects(compileLogo('print 1', {signal: {aborted: false}}), TypeError);
});
