// Copyright 2026 CrispStrobe contributors. MIT; see LICENSE.
import assert from 'node:assert/strict';
import {execFileSync, spawnSync} from 'node:child_process';
import {createHash} from 'node:crypto';
import {mkdtemp, readFile, rm, writeFile} from 'node:fs/promises';
import {createServer} from 'node:http';
import {tmpdir} from 'node:os';
import {join, resolve} from 'node:path';
import {parseArgs} from 'node:util';

const {values} = parseArgs({options: {
    engine: {type: 'string', default: 'chromium'}, browser: {type: 'string'}
}});
assert.ok(['chromium', 'firefox', 'webkit'].includes(values.engine), 'Choose a supported browser engine');
const playwright = await import(process.env.PLAYWRIGHT_MODULE || 'playwright');
const wasmDir = resolve(process.env.LOGOC_WASM_DIR || 'build-logoc-wasm');
const compiler = resolve(process.env.LOGOC_NATIVE || 'build-host/logoc');
const cases = [
    {profile: 'c89', filename: 'compact-console.lgo', result: 'c89Sha256', path: './fixtures/compiler/compact-console.lgo'},
    {profile: 'c99', filename: 'square.lgo', result: 'c99Sha256', path: '../web/examples/square.lgo'},
    {profile: 'c99', filename: 'pfs-parent.lgo', result: 'pfsParentC99Sha256', path: './fixtures/compiler/pfs-parent.lgo'},
    {profile: 'c99', filename: 'pfs-ext.lgo', result: 'pfsExtC99Sha256', path: './fixtures/compiler/pfs-ext.lgo'},
    {profile: 'c99', filename: 'pfs-mime.lgo', result: 'pfsMimeC99Sha256', path: './fixtures/compiler/pfs-mime.lgo'},
    {profile: 'c99', filename: 'bar-word.lgo', result: 'barWordC99Sha256', path: './fixtures/compiler/bar-word.lgo'},
    {profile: 'c99', filename: 'pfs-page.lgo', result: 'pfsPageC99Sha256', path: './fixtures/compiler/pfs-page.lgo'},
    {profile: 'c99', filename: 'pfs-head.lgo', result: 'pfsHeadC99Sha256', path: './fixtures/compiler/pfs-head.lgo'},
    {profile: 'c99', filename: 'list-lput.lgo', result: 'listLputC99Sha256', path: './fixtures/compiler/list-lput.lgo'},
    {profile: 'c99', filename: 'http-element.lgo', result: 'httpElementC99Sha256', path: './fixtures/compiler/http-element.lgo'},
    {profile: 'c99', filename: 'http-element-boundary.lgo', result: 'httpElementBoundaryC99Sha256', path: './fixtures/compiler/http-element-boundary.lgo'},
    {profile: 'c99', filename: 'pfs-parentlink.lgo', result: 'pfsParentlinkC99Sha256', path: './fixtures/compiler/pfs-parentlink.lgo'},
    {profile: 'c99', filename: 'pfs-script.lgo', result: 'pfsScriptC99Sha256', path: './fixtures/compiler/pfs-script.lgo'},
    {profile: 'c99', filename: 'utf8-word.lgo', result: 'utf8WordC99Sha256', path: './fixtures/compiler/utf8-word.lgo'},
    {profile: 'c99', filename: 'pfs-rows.lgo', result: 'pfsRowsC99Sha256', path: './fixtures/compiler/pfs-rows.lgo'},
    {profile: 'c99', filename: 'page-literal-boundary.lgo', result: 'pageLiteralBoundaryC99Sha256', path: './fixtures/compiler/page-literal-boundary.lgo'},
    {profile: 'c99', filename: 'word-member.lgo', result: 'wordMemberC99Sha256', path: './fixtures/compiler/word-member.lgo'},
    {profile: 'c99', filename: 'stars.lgo', result: 'starsC99Sha256', path: '../logo/samples/stars', invocation: '\n(rerandom 42)\nstars\n'},
    {profile: 'js', filename: 'stars.lgo', result: 'starsJsSha256', path: '../logo/samples/stars', invocation: '\n(rerandom 42)\nstars\n'},
    {profile: 'js', filename: 'wrap-viewport.lgo', result: 'wrapJsSha256', path: './fixtures/compiler/wrap-viewport.lgo'},
    {profile: 'js', filename: 'semantics.lgo', result: 'jsSha256', path: './fixtures/compiler/semantics.lgo'},
    {profile: 'js', filename: 'squares.lgo', result: 'squaresJsSha256', path: '../examples/compiler/squares.lgo'},
    {profile: 'c99', filename: 'startup.lgo', result: 'startupC99Sha256', path: '../logo/startup'},
    {profile: 'js', filename: 'startup.lgo', result: 'startupJsSha256', path: '../logo/startup'},
    {profile: 'js', filename: 'computed-lists.lgo', result: 'computedListsJsSha256', path: './fixtures/compiler/computed-lists.lgo'},
    {profile: 'js', filename: 'parcel.lgo', result: 'parcelJsSha256', path: '../logo/games/parcel'},
    {profile: 'js', filename: 'fullscreen.lgo', result: 'fullscreenJsSha256', path: './fixtures/compiler/stars-fullscreen.lgo'},
    {profile: 'js', filename: 'window.lgo', result: 'windowJsSha256', path: './fixtures/compiler/stars-window.lgo'},
    {profile: 'js', filename: 'stars-palette.lgo', result: 'paletteJsSha256', path: './fixtures/compiler/stars-palette.lgo'},
    {profile: 'js', filename: 'stars-setpos.lgo', result: 'setposJsSha256', path: './fixtures/compiler/stars-setpos.lgo'},
    {profile: 'js', filename: 'stars-random.lgo', result: 'randomJsSha256', path: './fixtures/compiler/stars-random.lgo'},
    {profile: 'js', filename: 'startup-sin.lgo', result: 'sinJsSha256', path: './fixtures/compiler/startup-sin.lgo'},
    {profile: 'js', filename: 'startup-remainder.lgo', result: 'remainderJsSha256', path: './fixtures/compiler/startup-remainder.lgo'},
    {profile: 'js', filename: 'startup-while.lgo', result: 'whileJsSha256', path: './fixtures/compiler/startup-while.lgo'},
    {profile: 'js', filename: 'startup-before.lgo', result: 'beforeJsSha256', path: './fixtures/compiler/startup-before.lgo'},
    {profile: 'js', filename: 'startup-first.lgo', result: 'firstJsSha256', path: './fixtures/compiler/startup-first.lgo'},
    {profile: 'js', filename: 'startup-reverse.lgo', result: 'reverseJsSha256', path: './fixtures/compiler/startup-reverse.lgo'},
    {profile: 'js', filename: 'startup-fput.lgo', result: 'fputJsSha256', path: './fixtures/compiler/startup-fput.lgo'},
    {profile: 'js', filename: 'startup-butfirst.lgo', result: 'butfirstJsSha256', path: './fixtures/compiler/startup-butfirst.lgo'},
    {profile: 'js', filename: 'startup-sort.lgo', result: 'sortJsSha256', path: './fixtures/compiler/startup-sort.lgo'},
    {profile: 'js', filename: 'startup-drawing.lgo', result: 'startupDrawingJsSha256', path: './fixtures/compiler/startup-drawing.lgo'},
    {profile: 'js', filename: 'startup-sin-angles.lgo', result: 'sinAnglesJsSha256', path: './fixtures/compiler/startup-sin-angles.lgo'},
    {profile: 'js', filename: 'startup-int.lgo', result: 'intJsSha256', path: './fixtures/compiler/startup-int.lgo'},
    {profile: 'js', filename: 'startup-abs.lgo', result: 'absJsSha256', path: './fixtures/compiler/startup-abs.lgo'}
];
const failures = [
    {profile: 'c99', filename: 'page-overflow.lgo',
        source: 'print "before\n  print "|' + 'x'.repeat(241) + '|\n'},
    {profile: 'c99', filename: 'utf8-overflow.lgo',
        source: 'print "before\n  print "|' + '…'.repeat(80) + 'x|\n'},
    {profile: 'c99', filename: 'utf8-delimiter.lgo', source: 'print "|ä|suffix\n'},
    {profile: 'js', filename: 'utf8-javascript.lgo', source: 'print "|…|\n'},
    {profile: 'c89', filename: 'utf8-compact.lgo', source: 'print "|…|\n'},
    {profile: 'c99', filename: 'page-arena.lgo',
        source: ('print "|' + 'x'.repeat(240) + '|\n').repeat(16) +
            'print "|' + 'y'.repeat(239) + '|\nprint "|' + 'z'.repeat(128) + '|\n'},
    {profile: 'c89', filename: 'page-compact.lgo', source: 'print "|' + 'x'.repeat(240) + '|\n'},
    {profile: 'js', filename: 'page-javascript.lgo', source: 'print "|' + 'x'.repeat(240) + '|\n'},
    {profile: 'js', filename: 'lput-javascript.lgo', source: 'print LpUt "tail [head]\n'},
    {profile: 'c89', filename: 'lput-compact.lgo', source: 'print LpUt "tail [head]\n'},
];
const expected = {};
const expectedDiagnostics = {};
const work = await mkdtemp(join(tmpdir(), 'logo-browser-compiler-'));
try {
    for (const testCase of cases) {
        const path = new URL(testCase.path, import.meta.url);
        testCase.source = await readFile(path, 'utf8') + (testCase.invocation || '');
        // Use the same authored filename on both hosts.
        await writeFile(join(work, testCase.filename), testCase.source);
        execFileSync(compiler, ['--target', testCase.profile, testCase.filename, '-o', 'program.c'], {cwd: work});
        expected[testCase.result] = createHash('sha256').update(await readFile(join(work, 'program.c'))).digest('hex');
    }
    for (const {profile, filename, source} of failures) {
        await writeFile(join(work, filename), source);
        const result = spawnSync(compiler, ['--target', profile, filename, '-o', 'program.c'],
            {cwd: work, encoding: 'utf8', timeout: 10000});
        assert.equal(result.status, 1, result.stderr);
        expectedDiagnostics[filename] = result.stderr.trim();
    }
} finally {
    await rm(work, {recursive: true, force: true});
}

// Load the test as an ordinary module, so page and worker scripts both obey the response policy.
async function exercise({cases, failures}) {
    const {compileLogo} = await import('./compile-logo.mjs');
    if (location.pathname.startsWith('/denied/')) {
        await compileLogo('print 42');
        return 'compiled despite policy';
    }
    const hashes = {};
    const compilerError = await compileLogo('print 1\nunknown_command\n', {filename: 'edit.lgo'})
        .then(() => '', error => error.message);
    const diagnostics = {};
    for (const {profile, filename, source} of failures) {
        diagnostics[filename] = await compileLogo(source, {profile, filename})
            .then(() => null, error => error.message);
    }
    for (const {source, profile, filename, result} of cases) {
        const generated = await compileLogo(source, {profile, filename});
        const bytes = new TextEncoder().encode(generated);
        const digest = new Uint8Array(await crypto.subtle.digest('SHA-256', bytes));
        hashes[result] = Array.from(digest, byte => byte.toString(16).padStart(2, '0')).join('');
    }
    return {compilerError, hashes, diagnostics};
}

const assets = new Map([
    ['', ['text/html', '<!doctype html><title>Compiler check</title><output></output><script type="module" src="./exercise.mjs"></script>']],
    ['exercise.mjs', ['text/javascript',
        '(' + exercise.toString() + ')(' + JSON.stringify({cases, failures}) + ').then(value => ({value}), ' +
        'error => ({error: error.message})).then(result => document.querySelector("output").textContent = JSON.stringify(result));']]
]);
for (const file of ['compile-logo.mjs', 'compiler-worker.mjs', 'logoc.mjs', 'logoc.wasm']) {
    assets.set(file, [file.endsWith('.wasm') ? 'application/wasm' : 'text/javascript', await readFile(join(wasmDir, file))]);
}
const server = createServer((request, response) => {
    const [, mode, file] = request.url.split('/');
    const asset = ['allowed', 'denied'].includes(mode) && assets.get(file);
    const wasm = mode === 'allowed' ? " 'wasm-unsafe-eval'" : '';
    response.writeHead(asset ? 200 : 404, {
        'Content-Type': asset?.[0] || 'text/plain',
        'Content-Security-Policy': "default-src 'none'; script-src 'self'" + wasm + "; worker-src 'self'; connect-src 'self'",
        'Cache-Control': 'no-store'
    });
    response.end(asset?.[1]);
});
const browser = await playwright[values.engine].launch({headless: true, executablePath: values.browser});
try {
    await new Promise((resolve, reject) => server.once('error', reject).listen(0, '127.0.0.1', resolve));
    const page = await browser.newPage();
    const origin = 'http://127.0.0.1:' + server.address().port;
    async function run(mode) {
        await page.goto(origin + '/' + mode + '/');
        const output = page.locator('output:not(:empty)');
        await output.waitFor({state: 'attached', timeout: 30000});
        return JSON.parse(await output.textContent());
    }
    const allowed = await run('allowed');
    assert.ok(allowed.value, allowed.error);
    assert.deepEqual(allowed.value.hashes, expected, 'browser exports must match native output byte for byte');
    assert.deepEqual(allowed.value.diagnostics, expectedDiagnostics, 'browser literal refusals must match native diagnostics');
    assert.match(allowed.value.compilerError, /edit\.lgo:2:1:/);
    const denied = await run('denied');
    assert.match(denied.error || '', /wasm|webassembly|content security policy/i, 'removing wasm-unsafe-eval must block compilation');
    process.stdout.write(JSON.stringify({engine: values.engine, version: browser.version(),
        ...expected, authoredDiagnostic: allowed.value.compilerError,
        literalDiagnostics: allowed.value.diagnostics,
        blockedWithoutWasmPermission: true}) + '\n');
} finally {
    await browser.close();
    server.close();
}
