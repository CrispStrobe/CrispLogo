// Copyright 2026 CrispStrobe contributors. MIT; see LICENSE.
import assert from 'node:assert/strict';
import {execFileSync, spawnSync} from 'node:child_process';
import {mkdtemp, readFile, rm, writeFile} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {join, resolve} from 'node:path';
import {test} from 'node:test';
import {fileURLToPath, pathToFileURL} from 'node:url';
import {assertTurtleTrace} from './wrap_checks.mjs';
import {assertStartupGeometry, assertStartupTrace} from './startup_checks.mjs';

// Recover the native binary32 values printed with %.9g before measuring error.
const sinTolerance = 2 ** -24;
function compareSinTrace(actual, expected) {
    assert.equal(actual.length, expected.length);
    let maximumDelta = 0;
    for (let i = 0; i < expected.length; i++) {
        assert.deepEqual(Object.keys(actual[i]).sort(), Object.keys(expected[i]).sort());
        for (const [field, value] of Object.entries(expected[i])) {
            if (['x1', 'y1', 'x2', 'y2', 'heading'].includes(field)) {
                const delta = Math.abs(actual[i][field] - Math.fround(value));
                assert.ok(delta <= sinTolerance, `SIN event ${i} ${field}: ${delta} > ${sinTolerance}`);
                maximumDelta = Math.max(maximumDelta, delta);
            } else assert.equal(actual[i][field], value);
        }
    }
    return maximumDelta;
}

const wasmDir = resolve(process.env.LOGOC_WASM_DIR ?? 'build-logoc-wasm');
const nativeCompiler = resolve(process.env.LOGOC_NATIVE ?? 'build-host/logoc');
const {compileLogo} = await import(pathToFileURL(join(wasmDir, 'compile-logo.mjs')));

for (const [profile, filename, fixture, invocation = ''] of [
    ['c89', 'compact-console.lgo', 'fixtures/compiler/compact-console.lgo'],
    ['c99', 'square.lgo', '../web/examples/square.lgo'],
    ['c99', 'pfs-parent.lgo', 'fixtures/compiler/pfs-parent.lgo'],
    ['c99', 'pfs-ext.lgo', 'fixtures/compiler/pfs-ext.lgo'],
    ['c99', 'pfs-mime.lgo', 'fixtures/compiler/pfs-mime.lgo'],
    ['c99', 'bar-word.lgo', 'fixtures/compiler/bar-word.lgo'],
    ['c99', 'pfs-page.lgo', 'fixtures/compiler/pfs-page.lgo'],
    ['c99', 'pfs-head.lgo', 'fixtures/compiler/pfs-head.lgo'],
    ['c99', 'list-lput.lgo', 'fixtures/compiler/list-lput.lgo'],
    ['c99', 'http-element.lgo', 'fixtures/compiler/http-element.lgo'],
    ['c99', 'http-element-boundary.lgo', 'fixtures/compiler/http-element-boundary.lgo'],
    ['c99', 'pfs-parentlink.lgo', 'fixtures/compiler/pfs-parentlink.lgo'],
    ['c99', 'pfs-script.lgo', 'fixtures/compiler/pfs-script.lgo'],
    ['c99', 'utf8-word.lgo', 'fixtures/compiler/utf8-word.lgo'],
    ['c99', 'pfs-rows.lgo', 'fixtures/compiler/pfs-rows.lgo'],
    ['c99', 'page-literal-boundary.lgo', 'fixtures/compiler/page-literal-boundary.lgo'],
    ['c99', 'word-member.lgo', 'fixtures/compiler/word-member.lgo'],
    ['js', 'semantics.lgo', 'fixtures/compiler/semantics.lgo'],
    ['js', 'parcel.lgo', '../logo/games/parcel'],
    ['js', 'stars-palette.lgo', 'fixtures/compiler/stars-palette.lgo'],
    ['js', 'stars-setpos.lgo', 'fixtures/compiler/stars-setpos.lgo'],
    ['js', 'stars-random.lgo', 'fixtures/compiler/stars-random.lgo'],
    ['js', 'wrap-viewport.lgo', 'fixtures/compiler/wrap-viewport.lgo'],
    ['js', 'stars.lgo', '../logo/samples/stars', '\n(rerandom 42)\nstars\n'],
    ['js', 'startup-sin.lgo', 'fixtures/compiler/startup-sin.lgo'],
    ['js', 'startup-remainder.lgo', 'fixtures/compiler/startup-remainder.lgo'],
    ['js', 'startup-while.lgo', 'fixtures/compiler/startup-while.lgo'],
    ['js', 'startup-before.lgo', 'fixtures/compiler/startup-before.lgo'],
    ['js', 'startup-first.lgo', 'fixtures/compiler/startup-first.lgo'],
    ['js', 'startup-reverse.lgo', 'fixtures/compiler/startup-reverse.lgo'],
    ['js', 'startup-fput.lgo', 'fixtures/compiler/startup-fput.lgo'],
    ['js', 'startup-butfirst.lgo', 'fixtures/compiler/startup-butfirst.lgo'],
    ['js', 'startup-sort.lgo', 'fixtures/compiler/startup-sort.lgo'],
    ['js', 'startup-drawing.lgo', 'fixtures/compiler/startup-drawing.lgo'],
    ['js', 'startup.lgo', '../logo/startup'],
    ['js', 'startup-sin-angles.lgo', 'fixtures/compiler/startup-sin-angles.lgo'],
    ['js', 'startup-int.lgo', 'fixtures/compiler/startup-int.lgo'],
    ['js', 'startup-abs.lgo', 'fixtures/compiler/startup-abs.lgo']
]) {
    test(`${profile} worker and native compiler emit identical source for ${filename}`, async t => {
        const work = await mkdtemp(join(tmpdir(), 'logo-compiler-test-'));
        t.after(() => rm(work, {recursive: true, force: true}));
        const source = await readFile(new URL(fixture, import.meta.url), 'utf8') + invocation;
        await writeFile(join(work, filename), source);
        const output = profile === 'js' ? 'program.mjs' : 'program.c';
        execFileSync(nativeCompiler, ['--target', profile, filename, '-o', output], {cwd: work});
        const generated = await compileLogo(source, {profile, filename});
        assert.equal(generated, await readFile(join(work, output), 'utf8'));
        if (['pfs-head.lgo', 'list-lput.lgo', 'http-element.lgo', 'http-element-boundary.lgo', 'pfs-parentlink.lgo',
            'pfs-script.lgo', 'utf8-word.lgo', 'pfs-rows.lgo'].includes(filename)) {
            await writeFile(join(work, 'packaged.c'), generated);
            execFileSync(process.env.CC || 'cc', ['-std=c99', 'packaged.c', '-lm', '-o', 'packaged'], {cwd: work});
            assert.deepEqual(execFileSync(join(work, 'packaged')), await readFile(new URL(
                'fixtures/compiler/' + filename.replace('.lgo', '.stdout'), import.meta.url)));
        }
        if (['startup-int.lgo', 'startup-abs.lgo', 'startup-sin.lgo', 'startup-remainder.lgo', 'startup-while.lgo', 'startup-before.lgo', 'startup-first.lgo', 'startup-reverse.lgo', 'startup-fput.lgo', 'startup-sin-angles.lgo',
            'startup-butfirst.lgo', 'startup-sort.lgo', 'startup-drawing.lgo',
            'stars-palette.lgo', 'stars-setpos.lgo', 'stars-random.lgo', 'wrap-viewport.lgo', 'stars.lgo'].includes(filename)) {
            const viewport = filename === 'wrap-viewport.lgo' ? {width: 320, height: 320} : undefined;
            let nativeEvents;
            if (['startup-sin-angles.lgo', 'startup-drawing.lgo', 'wrap-viewport.lgo', 'stars.lgo'].includes(filename)) {
                execFileSync(nativeCompiler, ['--target', 'c99', filename, '-o', 'oracle.c'], {cwd: work});
                const traceHost = fileURLToPath(new URL('fixtures/compiler/stars-trace-host.c', import.meta.url));
                const binary = join(work, 'oracle');
                execFileSync(process.env.CC || 'cc', ['-std=c99', '-DLOGO_NO_MAIN', '-include', 'oracle.c',
                    traceHost, '-lm', '-o', binary], {cwd: work});
                const args = viewport ? ['full-trace', '320', '320'] : ['full-trace'];
                nativeEvents = execFileSync(binary, args, {cwd: work, encoding: 'utf8'})
                    .trimEnd().split('\n').map(line => JSON.parse(line));
                if (filename === 'startup-sin-angles.lgo') assert.equal(nativeEvents.length, 453);
            }
            if (['startup-while.lgo', 'startup-before.lgo', 'startup-first.lgo', 'startup-reverse.lgo', 'startup-fput.lgo',
                'startup-butfirst.lgo', 'startup-sort.lgo'].includes(filename)) {
                execFileSync(nativeCompiler, ['--target', 'c99', filename, '-o', 'oracle.c'], {cwd: work});
                const binary = join(work, 'oracle');
                execFileSync(process.env.CC || 'cc', ['-std=c99', 'oracle.c', '-lm', '-o', binary], {cwd: work});
                assert.equal(execFileSync(binary, {encoding: 'utf8'}), await readFile(new URL(
                    'fixtures/compiler/' + filename.replace('.lgo', '.stdout'), import.meta.url), 'utf8'));
            }
            await writeFile(join(work, 'packaged.mjs'), generated);
            const {runLogo} = await import(pathToFileURL(join(work, 'packaged.mjs')));
            for (let replay = 0; replay < 2; replay++) {
                let stdout = '';
                const events = [], diagnostics = [];
                const status = runLogo({viewport, write: text => { stdout += text; },
                    randomU32: () => assert.fail('Seeded RANDOM requested host entropy'),
                    turtle: event => events.push(event), diagnostic: event => diagnostics.push(event)});
                assert.equal(status, 0);
                assert.deepEqual(diagnostics, []);
                if (nativeEvents) {
                    assert.equal(stdout, '');
                    const sin = filename === 'startup-sin-angles.lgo';
                    const startup = filename === 'startup-drawing.lgo';
                    const compare = sin ? compareSinTrace : startup ? assertStartupTrace : assertTurtleTrace;
                    if (startup) {
                        assertStartupGeometry(nativeEvents);
                        assertStartupGeometry(events);
                    }
                    console.log(JSON.stringify({fixture: filename, replay, events: events.length,
                        maximumDelta: compare(events, nativeEvents), tolerance: sin ? sinTolerance : startup ? 0.0002 : 0.0001}));
                } else if (filename.startsWith('startup-') || filename === 'stars-random.lgo') {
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

test('packaged complete startup preserves cancellation, rejection and authored helper diagnostics', async t => {
    const work = await mkdtemp(join(tmpdir(), 'logo-packaged-startup-drawing-'));
    t.after(() => rm(work, {recursive: true, force: true}));
    const source = await readFile(new URL('fixtures/compiler/startup-drawing.lgo', import.meta.url), 'utf8');
    const filename = 'startup-drawing.lgo';
    await writeFile(join(work, 'drawing.mjs'), await compileLogo(source, {profile: 'js', filename}));
    const {runLogo} = await import(pathToFileURL(join(work, 'drawing.mjs')));
    for (const action of ['cancel', 'reject', 'fresh', 'fresh']) {
        const events = [], diagnostics = [];
        let text = '', strokes = 0;
        const status = runLogo({write: part => { text += part; },
            turtle: event => { events.push(event); if (event.kind === 'line') strokes++;
                return !(action === 'reject' && event.kind === 'line'); },
            cancelled: () => action === 'cancel' && strokes === 3,
            diagnostic: error => diagnostics.push(error)});
        assert.equal(text, '');
        if (action === 'fresh') {
            assert.deepEqual([status, diagnostics], [0, []]);
            assertStartupGeometry(events);
        } else {
            const cancelled = action === 'cancel';
            assert.deepEqual([status, strokes, diagnostics], [cancelled ? 2 : 1, cancelled ? 3 : 1, [{
                file: filename, line: 9, column: cancelled ? 3 : 35,
                message: cancelled ? 'Stopped!' : 'Turtle host rejected event in arc.walk',
            }]]);
        }
    }
    const startup = await readFile(new URL('../logo/startup', import.meta.url), 'utf8');
    await writeFile(join(work, 'failure.mjs'), await compileLogo(startup + '\narcr 12 [bad]\n',
        {profile: 'js', filename: 'startup-error.lgo'}));
    const {runLogo: fail} = await import(pathToFileURL(join(work, 'failure.mjs')));
    const diagnostics = [];
    assert.equal(fail({diagnostic: error => diagnostics.push(error)}), 1);
    assert.deepEqual(diagnostics, [{file: 'startup-error.lgo', line: 6, column: 31,
        message: "abs doesn't like [bad] as input in arc.walk"}]);
});

test('packaged JavaScript preserves numeric, word, loop, palette and SETPOS runtime diagnostics', async t => {
    const work = await mkdtemp(join(tmpdir(), 'logo-packaged-diagnostics-'));
    t.after(() => rm(work, {recursive: true, force: true}));
    for (const [name, instruction, column, message, definition = ''] of [
        ['int', 'print InT [blue]', 9, "InT doesn't like [blue] as input in probe"],
        ['abs', 'print AbS [blue]', 9, "AbS doesn't like [blue] as input in probe"],
        ['sin', 'print SiN [blue]', 9, "SiN doesn't like [blue] as input in probe"],
        ['remainder', 'print ReMaInDeR 2 [blue]', 9, "ReMaInDeR doesn't like [blue] as input in probe"],
        ['remainder-zero', 'print ReMaInDeR 3 -0.75', 9, "Can't divide by zero in probe"],
        ['before', 'print BeFoRe? [blue] [gold]', 9, "BeFoRe? doesn't like [blue] as input in probe"],
        ['before-right', 'print BeFoReP "a [gold]', 9, "BeFoReP doesn't like [gold] as input in probe"],
        ['first-list', 'print FiRsT []', 9, 'Too few items in [] in probe'],
        ['first-word', 'print FiRsT "', 9, 'Too few items in  in probe'],
        ['butfirst-list', 'print BuTfIrSt []', 9, "BuTfIrSt doesn't like [] as input in probe"],
        ['butfirst-word', 'print bF "', 9, "bF doesn't like  as input in probe"],
        ['fput-container', 'print FpUt "blue "gold', 9, "FpUt doesn't like gold as input in probe"],
        ['fput-number-container', 'print FpUt [blue] 7', 9, "FpUt doesn't like 7 as input in probe"],
        ['while', 'WhIlE [1] [print "unreachable]', 3, 'while is not true or false in probe'],
        ['while-no-output', 'WhIlE [empty] []', 3, 'while is not true or false in probe',
            'to empty\n  stop\nend\n'],
        ['while-nested-no-output', 'WhIlE [not empty] []', 14, "empty didn't output in probe",
            'to empty\n  stop\nend\n'],
        ['random', 'print RaNdOm 0.5', 9, "RaNdOm doesn't like 0.5 as input in probe"],
        ['rerandom', '(ReRaNdOm "blue)', 4, "ReRaNdOm doesn't like blue as input in probe"],
        ['setpos', 'SeTpOs [blue 2]', 3, "SeTpOs doesn't like [blue 2] as input in probe"],
        ['setpos-short', 'setpos [1]', 3, "Too few items in [1] in probe"],
        ['setpos-bounds', 'setpos [1e99 0]', 3, "Turtle out of bounds in probe"],
        ['background', 'SeTbG 255', 3, "SeTbG doesn't like 255 as input in probe"],
        ['pen', 'SeTpC 65536', 3, "SeTpC doesn't like 65536 as input in probe"]
    ]) {
        const filename = name + '-failure.lgo';
        const source = definition + 'to probe\n  ' + instruction + '\nend\nprobe\n';
        const line = definition.split('\n').length + 1;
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
            assert.deepEqual(diagnostics, [{file: filename, line, column, message}]);
        }
    }
});

test('packaged REVERSE preserves runtime bytes, authored errors and the shared staging bound', async t => {
    const work = await mkdtemp(join(tmpdir(), 'logo-packaged-reverse-'));
    t.after(() => rm(work, {recursive: true, force: true}));
    const nested = (count, expression) => '(reverse '.repeat(count) + expression + ')'.repeat(count);
    const input = new Uint8Array([0x81, 0xff, 1, 65, 13, 10, 10]);
    for (const [name, source, expected] of [
        ['bytes', 'repeat 3 [make "value reverse readword print wordp :value print listp :value print :value]\n',
            {status: 0, text: 'true\nfalse\nA\x01\xff\x81\ntrue\nfalse\n\nfalse\ntrue\n\n', diagnostics: []}],
        ['unset', 'to probe\n  local "unset\n  print ReVeRsE :unset\nend\nprobe\n',
            {status: 1, text: '', diagnostics: [{file: 'unset.lgo', line: 3, column: 9,
                message: "ReVeRsE doesn't like  as input in probe"}]}],
        ['staging', 'to inside\n  output ' + nested(5, '"abcd') + '\nend\n' +
            'to outside\n  print ' + nested(4, 'inside') + '\nend\noutside\n',
            {status: 1, text: '', diagnostics: [{file: 'staging.lgo', line: 2, column: 47,
                message: 'Too many nested operations in inside'}]}],
    ]) {
        const filename = name + '.lgo';
        await writeFile(join(work, filename), source);
        execFileSync(nativeCompiler, ['--target', 'js', filename, '-o', 'native.mjs'], {cwd: work});
        const generated = await compileLogo(source, {profile: 'js', filename});
        assert.equal(generated, await readFile(join(work, 'native.mjs'), 'utf8'));
        await writeFile(join(work, name + '.mjs'), generated);
        const {runLogo} = await import(pathToFileURL(join(work, name + '.mjs')));
        for (let replay = 0; replay < 2; replay++) {
            let offset = 0, text = '';
            const diagnostics = [];
            const status = runLogo({write: part => { text += part; },
                readByte: () => offset < input.length ? input[offset++] : -1,
                diagnostic: event => diagnostics.push(event)});
            assert.deepEqual({status, text, diagnostics}, expected);
        }
    }
});

test('packaged FPUT preserves owned bytes, ordered effects and the shared staging bound', async t => {
    const work = await mkdtemp(join(tmpdir(), 'logo-packaged-fput-'));
    t.after(() => rm(work, {recursive: true, force: true}));
    const nested = (count, expression) => '(fput "x '.repeat(count) + expression + ')'.repeat(count);
    const staged = count => 'to inside\n  output ' + nested(count, '[]') + '\nend\n' +
        'to outside\n  print ' + nested(4, 'inside') + '\n  print ' + nested(4, 'inside') + '\nend\noutside\n';
    const tooDeep = staged(5);
    const cases = [
        ['bytes', 'make "held fput readword [tail]\nprint readword\nprint :held\n',
            {status: 0, text: 'changed\n\x81\xff\x01A tail\n', diagnostics: []},
            new Uint8Array([0x81, 0xff, 1, 65, 13, 10, ...Buffer.from('changed\n')])],
        ['effects', 'to seen :label :value\n  print :label\n  output :value\nend\n' +
            'to probe\n  print FpUt seen "left "first seen "right "bad\nend\nprobe\n',
            {status: 1, text: 'left\nright\n', diagnostics: [{file: 'effects.lgo', line: 6, column: 9,
                message: "FpUt doesn't like bad as input in probe"}]}],
        ['unset', 'to probe\n  local "unset\n  print FpUt :unset []\nend\nprobe\n',
            {status: 1, text: '', diagnostics: [{file: 'unset.lgo', line: 3, column: 9,
                message: "FpUt doesn't like  as input in probe"}]}],
        ['staging-limit', staged(4),
            {status: 0, text: 'x x x x x x x x\nx x x x x x x x\n', diagnostics: []}],
        ['staging-overflow', tooDeep,
            {status: 1, text: '', diagnostics: [{file: 'staging-overflow.lgo', line: 2,
                column: tooDeep.split('\n')[1].lastIndexOf('fput ') + 1,
                message: 'Too many nested operations in inside'}]}],
    ];
    for (const [name, source, expected, input = new Uint8Array()] of cases) {
        const filename = name + '.lgo';
        await writeFile(join(work, filename), source);
        execFileSync(nativeCompiler, ['--target', 'c99', filename, '-o', 'oracle.c'], {cwd: work});
        execFileSync(process.env.CC || 'cc', ['-std=c99', 'oracle.c', '-lm', '-o', 'oracle'], {cwd: work});
        const oracle = spawnSync(join(work, 'oracle'), {input, encoding: 'latin1', timeout: 10000});
        const stderr = expected.diagnostics.map(({file, line, column, message}) =>
            `${file}:${line}:${column}: ${message}\n`).join('');
        assert.deepEqual([oracle.status, oracle.stdout, oracle.stderr], [expected.status, expected.text, stderr]);
        execFileSync(nativeCompiler, ['--target', 'js', filename, '-o', 'native.mjs'], {cwd: work});
        const generated = await compileLogo(source, {profile: 'js', filename});
        assert.equal(generated, await readFile(join(work, 'native.mjs'), 'utf8'));
        await writeFile(join(work, name + '.mjs'), generated);
        const {runLogo} = await import(pathToFileURL(join(work, name + '.mjs')));
        for (let replay = 0; replay < 2; replay++) {
            let offset = 0, text = '';
            const diagnostics = [];
            const status = runLogo({write: part => { text += part; },
                readByte: () => offset < input.length ? input[offset++] : -1,
                diagnostic: event => diagnostics.push(event)});
            assert.deepEqual({status, text, diagnostics}, expected);
        }
    }
});

test('packaged BUTFIRST preserves owned bytes, authored errors and shared staged inputs', async t => {
    const work = await mkdtemp(join(tmpdir(), 'logo-packaged-butfirst-'));
    t.after(() => rm(work, {recursive: true, force: true}));
    const nested = (count, expression) => '(butfirst '.repeat(count) + expression + ')'.repeat(count);
    const staged = count => 'to inside\n  output ' + nested(count, '"abcdefghijklmnop') + '\nend\n' +
        'to outside\n  print ' + nested(4, 'inside') + '\n  print ' + nested(4, 'inside') + '\nend\noutside\n';
    const tooDeep = staged(5);
    for (const [name, source, expected, input = new Uint8Array()] of [
        ['bytes', 'make "original readword\nmake "held bF :original\nprint readword\nprint :held\nprint :original\n',
            {status: 0, text: 'later\nx\xff\n\x80x\xff\n', diagnostics: []},
            new Uint8Array([0x80, 120, 0xff, 10, ...Buffer.from('later\n')])],
        ['unset', 'to probe\n  local "unset\n  print bF :unset\nend\nprobe\n',
            {status: 1, text: '', diagnostics: [{file: 'unset.lgo', line: 3, column: 9,
                message: "bF doesn't like  as input in probe"}]}],
        ['staging-limit', staged(4), {status: 0, text: 'ijklmnop\nijklmnop\n', diagnostics: []}],
        ['staging-overflow', tooDeep,
            {status: 1, text: '', diagnostics: [{file: 'staging-overflow.lgo', line: 2,
                column: tooDeep.split('\n')[1].lastIndexOf('butfirst ') + 1,
                message: 'Too many nested operations in inside'}]}],
    ]) {
        const filename = name + '.lgo';
        await writeFile(join(work, filename), source);
        execFileSync(nativeCompiler, ['--target', 'c99', filename, '-o', 'oracle.c'], {cwd: work});
        execFileSync(process.env.CC || 'cc', ['-std=c99', 'oracle.c', '-lm', '-o', 'oracle'], {cwd: work});
        const oracle = spawnSync(join(work, 'oracle'), {input, encoding: 'latin1', timeout: 10000});
        const stderr = expected.diagnostics.map(({file, line, column, message}) =>
            `${file}:${line}:${column}: ${message}\n`).join('');
        assert.deepEqual([oracle.status, oracle.stdout, oracle.stderr], [expected.status, expected.text, stderr]);
        execFileSync(nativeCompiler, ['--target', 'js', filename, '-o', 'native.mjs'], {cwd: work});
        const generated = await compileLogo(source, {profile: 'js', filename});
        assert.equal(generated, await readFile(join(work, 'native.mjs'), 'utf8'));
        await writeFile(join(work, name + '.mjs'), generated);
        const {runLogo} = await import(pathToFileURL(join(work, name + '.mjs')));
        for (let replay = 0; replay < 2; replay++) {
            let offset = 0, text = '';
            const diagnostics = [];
            const status = runLogo({write: part => { text += part; },
                readByte: () => offset < input.length ? input[offset++] : -1,
                diagnostic: event => diagnostics.push(event)});
            assert.deepEqual({status, text, diagnostics}, expected);
        }
    }
});

test('packaged rich-C99 reporter refusals preserve the target boundary and previous output', async t => {
    const work = await mkdtemp(join(tmpdir(), 'logo-packaged-lput-'));
    t.after(() => rm(work, {recursive: true, force: true}));
    for (const [filename, source] of [
        ['lput-refusal.lgo', 'print LpUt "tail [head]\n'],
        ['http-element-refusal.lgo', 'print Http.Element "p "text\n'],
    ]) {
        await writeFile(join(work, filename), source);
        for (const profile of ['js', 'c89']) {
            await writeFile(join(work, 'previous'), 'previous successful output\n');
            const native = spawnSync(nativeCompiler, ['--target', profile, filename, '-o', 'previous'],
                {cwd: work, encoding: 'utf8', timeout: 10000});
            assert.equal(native.status, 1, native.stderr);
            assert.ok(native.stderr.startsWith(filename + ':1:7:'), native.stderr);
            assert.equal(await readFile(join(work, 'previous'), 'utf8'), 'previous successful output\n');
            await assert.rejects(compileLogo(source, {profile, filename}), {message: native.stderr.trim()});
        }
    }
});

test('packaged empty WHILE polls for cancellation and reuses the same module after failure', async t => {
    const work = await mkdtemp(join(tmpdir(), 'logo-packaged-while-'));
    t.after(() => rm(work, {recursive: true, force: true}));
    const filename = 'while-input.lgo';
    const source = 'make "condition readword\nwhile [:condition] []\nprint "done\n';
    await writeFile(join(work, 'while.mjs'), await compileLogo(source, {profile: 'js', filename}));
    const {runLogo} = await import(pathToFileURL(join(work, 'while.mjs')));
    const observe = input => {
        let text = '', offset = 0, polls = 0;
        const diagnostics = [];
        const status = runLogo({write: part => { text += part; },
            readByte: () => offset < input.length ? input.charCodeAt(offset++) : -1,
            cancelled: () => ++polls === 100,
            diagnostic: event => diagnostics.push(event)});
        return {status, text, diagnostics};
    };
    for (let replay = 0; replay < 2; replay++) {
        assert.deepEqual(observe('true\n'), {status: 2, text: '', diagnostics: [
            {file: filename, line: 2, column: 1, message: 'Stopped!'}
        ]});
        assert.deepEqual(observe('blue\n'), {status: 1, text: '', diagnostics: [
            {file: filename, line: 2, column: 1, message: 'while is not true or false'}
        ]});
        assert.deepEqual(observe('FaLsE\n'), {status: 0, text: 'done\n', diagnostics: []});
    }
});


test('packaged RANDOM restores host entropy and reports host refusal at the authored call', async t => {
    const work = await mkdtemp(join(tmpdir(), 'logo-packaged-random-'));
    t.after(() => rm(work, {recursive: true, force: true}));
    const filename = 'random-host.lgo';
    const source = 'print RaNdOm 10\n(rerandom 42)\nprint random 1000\n';
    await writeFile(join(work, 'random.mjs'), await compileLogo(source, {profile: 'js', filename}));
    const {runLogo} = await import(pathToFileURL(join(work, 'random.mjs')));
    const observe = randomU32 => {
        let text = '', draws = 0;
        const diagnostics = [];
        const status = runLogo({write: part => { text += part; },
            randomU32: randomU32 && (() => { draws++; return randomU32(); }),
            diagnostic: event => diagnostics.push(event)});
        return {status, text, draws, diagnostics};
    };
    assert.deepEqual(observe(undefined), {status: 1, text: '', draws: 0,
        diagnostics: [{file: filename, line: 1, column: 7, message: 'Random host unavailable'}]});
    for (const invalid of [false, -1, 1.5, 4294967296, NaN, Infinity, '1', 1n, Promise.resolve(1)]) {
        assert.deepEqual(observe(() => invalid), {status: 1, text: '', draws: 1,
            diagnostics: [{file: filename, line: 1, column: 7, message: 'Random host rejected draw'}]});
    }
    assert.deepEqual(observe(() => { throw new Error('Entropy provider unavailable'); }),
        {status: 1, text: '', draws: 1, diagnostics: [
            {file: filename, line: 1, column: 7, message: 'Random host rejected draw'}
        ]});
    for (const word of [0x89abcdef, 0x12345678, 0xffffffff]) {
        assert.deepEqual(observe(() => word), {status: 0,
            text: (word % 10) + '\n' + (0xc2f57bd6 % 1000) + '\n', draws: 1, diagnostics: []});
    }
});

test('diagnostics retain the authored source position and a new run can compile', async () => {
    await assert.rejects(compileLogo('print 1\nunknown_command\n', {filename: 'lesson.lgo'}), /lesson\.lgo:2:1:/);
    await assert.rejects(compileLogo('print 1\nprint\0 2\n'), /editor\.lgo:2:6: NUL byte/);
    await assert.rejects(compileLogo('forward 10', {profile: 'c89'}), /editor\.lgo:1:1:/);
    assert.match(await compileLogo('print 42', {profile: 'c89'}), /42/);
});

test('quoted bar word bounds and profile refusals match the native compiler', async t => {
    const work = await mkdtemp(join(tmpdir(), 'logo-packaged-bar-'));
    t.after(() => rm(work, {recursive: true, force: true}));
    for (const [profile, source] of [
        ['c99', 'print "|unclosed\n'],
        ['c99', 'print "|a||b|\n'],
        ['c99', 'print "|a\\b|\n'],
        ['c99', 'print "|control\tbyte|\n'],
        ['c99', 'print "|' + '…'.repeat(80) + 'x|\n'],
        ['c99', 'print "|' + 'x'.repeat(241) + '|\n'],
        ['c99', 'print "' + 'x'.repeat(128) + '\n'],
        ['c99', 'print ["|a b|]\n'],
        ['c89', 'print "|007|\n'],
        ['js', 'print "|007|\n'],
        ['c89', 'print "|ä|\n'],
        ['js', 'print "|ä|\n'],
        ['c89', 'print "|' + 'x'.repeat(240) + '|\n'],
        ['js', 'print "|' + 'x'.repeat(240) + '|\n'],
        ['js', 'to unused\n  print "|' + 'x'.repeat(240) + '|\nend\nprint "ok\n'],
    ]) {
        const filename = 'bar-failure.lgo';
        await writeFile(join(work, filename), source);
        await writeFile(join(work, 'previous.c'), 'previous successful output\n');
        const native = spawnSync(nativeCompiler, ['--target', profile, filename, '-o', 'previous.c'],
            {cwd: work, encoding: 'utf8', timeout: 10000});
        assert.equal(native.status, 1, native.stderr);
        assert.equal(await readFile(join(work, 'previous.c'), 'utf8'), 'previous successful output\n');
        await assert.rejects(compileLogo(source, {profile, filename}), {message: native.stderr.trim()});
    }
    for (const length of [127, 128, 240]) {
        const source = 'print "|' + 'z'.repeat(length) + '|\n';
        await writeFile(join(work, 'limit.lgo'), source);
        execFileSync(nativeCompiler, ['--target', 'c99', 'limit.lgo', '-o', 'limit.c'], {cwd: work});
        assert.equal(await compileLogo(source, {profile: 'c99', filename: 'limit.lgo'}),
            await readFile(join(work, 'limit.c'), 'utf8'));
        execFileSync(process.env.CC || 'cc', ['-std=c99', 'limit.c', '-lm', '-o', 'limit'], {cwd: work});
        assert.equal(execFileSync(join(work, 'limit'), {encoding: 'utf8'}), 'z'.repeat(length) + '\n');
    }
    for (const payload of ['ä'.repeat(63) + 'x', 'ä'.repeat(64), '…'.repeat(80), '😀'.repeat(60)]) {
        const source = 'print "|' + payload + '|\nprint count "|' + payload + '|\n';
        await writeFile(join(work, 'utf8-limit.lgo'), source);
        execFileSync(nativeCompiler, ['--target', 'c99', 'utf8-limit.lgo', '-o', 'limit.c'], {cwd: work});
        assert.equal(await compileLogo(source, {profile: 'c99', filename: 'utf8-limit.lgo'}),
            await readFile(join(work, 'limit.c'), 'utf8'));
        execFileSync(process.env.CC || 'cc', ['-std=c99', 'limit.c', '-lm', '-o', 'limit'], {cwd: work});
        assert.equal(execFileSync(join(work, 'limit'), {encoding: 'utf8'}),
            payload + '\n' + Buffer.byteLength(payload) + '\n');
    }
});

test('quoted bar word arena accepts its exact budget and rejects overflow without replacing output', async t => {
    const work = await mkdtemp(join(tmpdir(), 'logo-packaged-bar-arena-'));
    t.after(() => rm(work, {recursive: true, force: true}));
    // Only payloads beyond 127 bytes consume the 4,096-byte arena, including
    // one NUL each: sixteen times 241 plus 240 leaves exactly zero bytes.
    const full = ('print "|' + 'a'.repeat(240) + '|\n').repeat(16) +
        'print "|' + 'b'.repeat(239) + '|\n';
    const filename = 'arena.lgo';
    await writeFile(join(work, filename), full);
    execFileSync(nativeCompiler, ['--target', 'c99', filename, '-o', 'previous.c'], {cwd: work});
    const previous = await readFile(join(work, 'previous.c'), 'utf8');
    assert.equal(await compileLogo(full, {profile: 'c99', filename}), previous);
    const overflow = full + 'print "|' + 'c'.repeat(128) + '|\n';
    await writeFile(join(work, filename), overflow);
    const native = spawnSync(nativeCompiler, ['--target', 'c99', filename, '-o', 'previous.c'],
        {cwd: work, encoding: 'utf8', timeout: 10000});
    assert.equal(native.status, 1, native.stderr);
    assert.equal(native.stderr, 'arena.lgo:18:7: compiler quoted bar word storage exhausted ("|' +
        'c'.repeat(128) + '|)\n');
    assert.equal(await readFile(join(work, 'previous.c'), 'utf8'), previous);
    await assert.rejects(compileLogo(overflow, {profile: 'c99', filename}), {message: native.stderr.trim()});
    assert.equal(await compileLogo(full, {profile: 'c99', filename}), previous);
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
