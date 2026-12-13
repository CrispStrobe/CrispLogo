// Copyright 2026 CrispStrobe contributors. MIT; see LICENSE.
import assert from 'node:assert/strict';
import {execFileSync} from 'node:child_process';
import {copyFile, mkdtemp, readFile, rm, writeFile} from 'node:fs/promises';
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
    ['js', 'parcel.lgo', '../logo/games/parcel'],
    ['js', 'stars-palette.lgo', 'fixtures/compiler/stars-palette.lgo'],
    ['js', 'stars-setpos.lgo', 'fixtures/compiler/stars-setpos.lgo'],
    ['js', 'startup-int.lgo', 'fixtures/compiler/startup-int.lgo'],
    ['js', 'startup-abs.lgo', 'fixtures/compiler/startup-abs.lgo']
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
        if (['startup-int.lgo', 'startup-abs.lgo', 'stars-palette.lgo', 'stars-setpos.lgo'].includes(filename)) {
            await writeFile(join(work, 'packaged.mjs'), generated);
            const {runLogo} = await import(pathToFileURL(join(work, 'packaged.mjs')));
            for (let replay = 0; replay < 2; replay++) {
                let stdout = '';
                const events = [], diagnostics = [];
                const status = runLogo({write: text => { stdout += text; },
                    turtle: event => events.push(event), diagnostic: event => diagnostics.push(event)});
                assert.equal(status, 0);
                assert.deepEqual(diagnostics, []);
                if (filename.startsWith('startup-')) {
                    assert.equal(stdout, await readFile(new URL('fixtures/compiler/' + filename.replace('.lgo', '.stdout'), import.meta.url), 'utf8'));
                    assert.deepEqual(events, []);
                } else if (filename === 'stars-setpos.lgo') {
                    assert.equal(stdout, '');
                    assert.deepEqual(events.filter(event => event.kind === 'line').map(event =>
                        [event.x1, event.y1, event.x2, event.y2]),
                    [[-12.5, 9.25, 4.5, -6.75], [4.5, -6.75, 8, 2], [7, -2.5, 10.25, 3.5]]);
                    assert.deepEqual([events.at(-1).x2, events.at(-1).y2], [10.25, 3.5]);
                } else {
                    assert.equal(stdout, '');
                    assert.deepEqual(events.filter(event => event.kind === 'line').map(event =>
                        [event.pen_colour, event.bg_colour]),
                    [[255, 248], [249, 248], [0, 250], [0, 250], [255, 250], [249, 250]]);
                    assert.deepEqual([events[0].pen_colour, events[0].bg_colour], [254, 255]);
                }
            }
        }
    });
}

test('packaged JavaScript preserves numeric, palette and SETPOS runtime diagnostics', async t => {
    const work = await mkdtemp(join(tmpdir(), 'logo-packaged-diagnostics-'));
    t.after(() => rm(work, {recursive: true, force: true}));
    for (const [name, instruction, column, message] of [
        ['int', 'print InT [blue]', 9, "InT doesn't like [blue] as input in probe"],
        ['abs', 'print AbS [blue]', 9, "AbS doesn't like [blue] as input in probe"],
        ['setpos', 'SeTpOs [blue 2]', 3, "SeTpOs doesn't like [blue 2] as input in probe"],
        ['setpos-short', 'setpos [1]', 3, "Too few items in [1] in probe"],
        ['setpos-bounds', 'setpos [1e99 0]', 3, "Turtle out of bounds in probe"],
        ['background', 'SeTbG 255', 3, "SeTbG doesn't like 255 as input in probe"],
        ['pen', 'SeTpC 65536', 3, "SeTpC doesn't like 65536 as input in probe"]
    ]) {
        const filename = name + '-failure.lgo';
        const source = 'to probe\n  ' + instruction + '\nend\nprobe\n';
        const generated = await compileLogo(source, {profile: 'js', filename});
        const module = join(work, name + '.mjs');
        await writeFile(module, generated);
        const {runLogo} = await import(pathToFileURL(module));
        for (let replay = 0; replay < 2; replay++) {
            const diagnostics = [], events = [];
            let stdout = '';
            assert.equal(runLogo({write: text => { stdout += text; },
                diagnostic: event => diagnostics.push(event), turtle: event => events.push(event)}), 1);
            assert.equal(stdout, '');
            assert.deepEqual(events, []);
            assert.deepEqual(diagnostics, [{file: filename, line: 2, column, message}]);
        }
    }
});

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
