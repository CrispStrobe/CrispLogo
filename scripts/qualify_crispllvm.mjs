#!/usr/bin/env node
// Copyright 2026 CrispStrobe contributors. MIT; see LICENSE.
// Current logoc -> C99 -> released CrispLLVM -> Node/WASI, with a native oracle.
// This qualifies compiled applications; it does not qualify a browser UI.
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { spawnSync } from 'node:child_process';
import { mkdtempSync, mkdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { isMainThread, parentPort, Worker, workerData } from 'node:worker_threads';

const ROOT = fileURLToPath(new URL('../', import.meta.url));
const digest = bytes => createHash('sha256').update(bytes).digest('hex');
const read = path => readFileSync(join(ROOT, path), 'utf8');
const observation = result => ({
    stdout: Buffer.from(result.stdout ?? '').toString('latin1'),
    stderr: Buffer.from(result.stderr ?? '').toString('latin1'),
    exitCode: result.status,
});

function execute(command, args, cwd, input = '') {
    const result = spawnSync(command, args, { cwd, input, timeout: 20000, maxBuffer: 1024 * 1024 });
    if (result.error || result.signal) throw result.error || new Error(`${command}: ${result.signal}`);
    return observation(result);
}

function runWasm(adapterUrl, bytes, stdin) {
    return new Promise((resolve, reject) => {
        const worker = new Worker(new URL(import.meta.url), { workerData: { adapterUrl, bytes, stdin } });
        let settled = false;
        const finish = (error, value) => {
            if (settled) return;
            settled = true;
            clearTimeout(timer);
            void worker.terminate();
            if (error) reject(error);
            else resolve(value);
        };
        const timer = setTimeout(() => finish(new Error('WASI run exceeded 20 seconds')), 20000);
        worker.once('message', value => finish(value.error ? new Error(value.error) : null, value));
        worker.once('error', error => finish(error));
        worker.once('messageerror', error => finish(error));
        worker.once('exit', code => finish(new Error(`WASI worker exited without a result (${code})`)));
    });
}

async function openPackage(directory, pin) {
    const manifestBytes = readFileSync(join(directory, 'manifest.json'));
    assert.equal(digest(manifestBytes), pin, 'CrispLLVM manifest does not match --manifest-sha256');
    const manifest = JSON.parse(manifestBytes);
    assert.equal(manifest.schema, 'crispllvm-package/1');
    const stdin = manifest.targets?.['wasm32-wasi-console']?.stdin;
    assert.equal(stdin?.mode, 'buffered', 'The package must advertise buffered WASI stdin');
    assert.ok(Number.isInteger(stdin.maxBytes) && stdin.maxBytes >= 256,
        'The package input limit must admit the longest required input');
    // Verify the whole inventory before importing any adapter dependency.
    const paths = new Set();
    for (const file of manifest.files) {
        assert.match(file.path, /^(?!\/)(?!.*(?:^|\/)\.\.?(?:\/|$))[A-Za-z0-9_+./-]+$/);
        assert.ok(!paths.has(file.path), 'duplicate package member');
        paths.add(file.path);
        const bytes = readFileSync(join(directory, file.path));
        assert.equal(bytes.length, file.bytes, `${file.path}: size mismatch`);
        assert.equal(digest(bytes), file.sha256, `${file.path}: digest mismatch`);
    }
    assert.ok(paths.has('crispllvm-adapter.js'), 'missing adapter');
    const adapterUrl = pathToFileURL(join(directory, 'crispllvm-adapter.js')).href;
    const adapter = await import(adapterUrl);
    assert.equal(adapter.ADAPTER_VERSION, manifest.adapter);
    const toolchain = await adapter.loadPackage(manifest, {
        readBytes: path => new Uint8Array(readFileSync(join(directory, path))),
        importFactory: path => import(pathToFileURL(join(directory, path)).href),
    });
    return { manifest, adapter, adapterUrl, toolchain };
}

function cases() {
    const fixture = path => read(`tests/fixtures/compiler/${path}`);
    const bytes = path => readFileSync(join(ROOT, 'tests/fixtures/compiler', path));
    const parcel = read('logo/games/parcel');
    const inputProgram = 'print word "chosen: readword\n';
    const parentlink = fixture('pfs-parentlink.lgo').split('\nprint count', 1)[0] +
        '\nprint pfs.parentlink readword\n';
    const parentAtLimit = '/' + 'a'.repeat(200);
    const rowHelpers = fixture('pfs-rows.lgo').split('\n; Qualification vectors\n', 1)[0];
    const rowBoundaries = JSON.parse(fixture('pfs-rows-boundaries.json'));
    return [
        { name: 'semantics', source: fixture('semantics.lgo'), stdout: '5\n90\n0\n-1\n120\n9\n3\ndone\n' },
        { name: 'computed-lists', source: fixture('computed-lists.lgo'), stdout: fixture('computed-lists.stdout') },
        { name: 'word-member', source: fixture('word-member.lgo'), stdout: fixture('word-member.stdout') },
        { name: 'pfs-parent', source: fixture('pfs-parent.lgo'), stdout: fixture('pfs-parent.stdout') },
        { name: 'pfs-ext', source: fixture('pfs-ext.lgo'), stdout: fixture('pfs-ext.stdout') },
        { name: 'pfs-mime', source: fixture('pfs-mime.lgo'), stdout: fixture('pfs-mime.stdout') },
        { name: 'bar-word', source: fixture('bar-word.lgo'), stdout: fixture('bar-word.stdout') },
        { name: 'pfs-page', source: fixture('pfs-page.lgo'), stdout: fixture('pfs-page.stdout') },
        { name: 'pfs-head', source: fixture('pfs-head.lgo'), stdout: fixture('pfs-head.stdout') },
        { name: 'list-lput', source: fixture('list-lput.lgo'), stdout: fixture('list-lput.stdout') },
        { name: 'http-element', source: fixture('http-element.lgo'), stdout: fixture('http-element.stdout') },
        { name: 'http-element-boundary', source: fixture('http-element-boundary.lgo'), stdout: fixture('http-element-boundary.stdout') },
        { name: 'pfs-parentlink', source: fixture('pfs-parentlink.lgo'), stdout: fixture('pfs-parentlink.stdout') },
        { name: 'pfs-script', source: fixture('pfs-script.lgo'), stdout: bytes('pfs-script.stdout') },
        { name: 'utf8-word', source: fixture('utf8-word.lgo'), stdout: bytes('utf8-word.stdout') },
        { name: 'pfs-rows', source: fixture('pfs-rows.lgo'), stdout: bytes('pfs-rows.stdout') },
        ...rowBoundaries.map(test => ({
            name: test.name, source: rowHelpers + '\n' + test.tail, stdin: test.stdin,
            stdout: test.stdout, exitCode: test.status,
            stderr: test.diagnostic ? `${test.name}.lgo:${test.diagnostic.line}:${test.diagnostic.column}: ${test.diagnostic.cause}\n` : '',
        })),
        { name: 'http-element-odd', source: 'print (HtTp.ElEmEnT "a "x "href)\n', stdout: '',
            stderr: 'http-element-odd.lgo:1:8: Not enough inputs to HtTp.ElEmEnT\n', exitCode: 1 },
        { name: 'http-element-number', source: 'print Http.Element "a 7\n', stdout: '',
            stderr: "http-element-number.lgo:1:7: Http.Element doesn't like 7 as input\n", exitCode: 1 },
        { name: 'http-element-overflow', source: 'print Http.Element "p readword\n', stdin: 'x'.repeat(249) + '\n', stdout: '',
            stderr: 'http-element-overflow.lgo:1:7: File Http.Element is too big\n', exitCode: 1 },
        { name: 'pfs-parentlink-boundary', source: parentlink, stdin: parentAtLimit + '/child\n',
            stdout: '<nav class=toolbar><a href=' + parentAtLimit + '>Parent directory</a></nav>\n' },
        { name: 'pfs-parentlink-overflow', source: parentlink, stdin: parentAtLimit + 'a/child\n', stdout: '',
            stderr: 'pfs-parentlink-overflow.lgo:16:13: Out of space in pfs.parentlink\n', exitCode: 1 },
        { name: 'http-element-cancel', source: fixture('http-element-cancel.lgo'),
            host: fixture('crispllvm-cancel-host.c'), stdout: 'cancelled\nrestarted\n' },
        { name: 'lput-container', source: 'to probe\n  print LpUt [blue] "bad\nend\nprobe\n',
            stdout: '', stderr: "lput-container.lgo:2:9: LpUt doesn't like bad as input in probe\n", exitCode: 1 },
        { name: 'page-literal-boundary', source: fixture('page-literal-boundary.lgo'), stdout: fixture('page-literal-boundary.stdout') },
        { name: 'pfs-ext-depth', source: fixture('pfs-ext-depth.lgo'), stdout: 'start\n',
            stderr: 'pfs-ext-depth.lgo:6:6: Too many nested operations in pfs.ext\n', exitCode: 1 },
        { name: 'pfs-ext-cancel', source: fixture('pfs-ext-cancel.lgo'),
            host: fixture('crispllvm-cancel-host.c'), stdout: 'cancelled\nrestarted\n' },
        ...JSON.parse(fixture('parcel-transcripts.json')).map(test => ({
            ...test, name: `parcel-${test.name}`, source: parcel,
        })),
        { name: 'input-original', source: inputProgram, stdin: 'blue\n', stdout: 'chosen:blue\n' },
        { name: 'input-changed', source: inputProgram, stdin: 'gold\n', stdout: 'chosen:gold\n' },
        { name: 'source-changed', source: 'print word "reply: readword\n', stdin: 'gold\n', stdout: 'reply:gold\n' },
        { name: 'located-error', source: 'print "before\nprint 1 / 0\n', stdout: 'before\n',
            stderr: "located-error.lgo:2:9: Can't divide by zero\n", exitCode: 1 },
        { name: 'input-too-long', source: 'print "ready\nprint readword\n', stdin: 'x'.repeat(256),
            stdout: 'ready\n', stderr: 'input-too-long.lgo:2:7: READWORD input exceeds 255 bytes\n', exitCode: 1 },
        { name: 'input-nul', source: 'print "ready\nprint readword\n', stdin: new Uint8Array([97, 0, 98, 10]),
            stdout: 'ready\n', stderr: 'input-nul.lgo:2:7: READWORD input contains a NUL byte\n', exitCode: 1 },
        { name: 'square-callbacks', source: read('web/examples/square.lgo'),
            host: read('tests/fixtures/compiler/crispllvm-square-host.c'),
            stdout: 'clear\nline 0 0 0 80\nline 0 80 80 80\nline 80 80 80 0\nline 80 0 0 0\nSquare complete\n' },
        { name: 'cancel-restart', source: 'print "start\nrepeat 300 []\nprint "done\n',
            host: read('tests/fixtures/compiler/crispllvm-cancel-host.c'), stdout: 'cancelled\nrestarted\n' },
    ];
}

async function main() {
    const argv = process.argv.slice(2);
    const options = {};
    for (let i = 0; i < argv.length; i += 2) {
        assert.ok(['--compiler', '--package', '--manifest-sha256', '--report', '--cc'].includes(argv[i]),
            `unknown option: ${argv[i]}`);
        assert.ok(argv[i + 1] && !argv[i + 1].startsWith('--'), `missing value for ${argv[i]}`);
        assert.ok(!(argv[i] in options), `duplicate option: ${argv[i]}`);
        options[argv[i]] = argv[i + 1];
    }
    for (const key of ['--compiler', '--package', '--manifest-sha256', '--report']) {
        assert.ok(options[key], `required: ${key}`);
    }
    const compiler = resolve(options['--compiler']);
    const directory = resolve(options['--package']);
    const pin = options['--manifest-sha256'];
    assert.match(pin, /^[a-f0-9]{64}$/, 'expected a SHA-256 manifest pin');
    const reportPath = resolve(options['--report']);
    const cc = options['--cc'] || 'cc';
    // A failed package admission must not leave a previous passing receipt.
    rmSync(reportPath, { force: true });
    const { manifest, adapter, adapterUrl, toolchain } = await openPackage(directory, pin);
    const revision = execute('git', ['rev-parse', 'HEAD'], ROOT);
    assert.equal(revision.exitCode, 0, revision.stderr);
    const report = {
        schema: 'crisplogo-crispllvm-qualification/1',
        environment: 'Node/WASI; generated C99 applications',
        package: manifest.version, adapter: manifest.adapter, manifestSha256: pin,
        packageSourceRevision: manifest.inputs.sourceRevision,
        logocSha256: digest(readFileSync(compiler)),
        sourceRevision: revision.stdout.trim(),
        qualificationSha256: digest(readFileSync(fileURLToPath(import.meta.url))),
        nativeCompiler: execute(cc, ['--version'], ROOT).stdout.split('\n')[0],
        node: process.version, nodeOptions: process.execArgv,
        host: { platform: process.platform, arch: process.arch },
        pass: false, results: [],
    };
    const work = mkdtempSync(join(tmpdir(), 'crisplogo-crispllvm-'));
    try {
        for (const test of cases()) {
            const result = { name: test.name, sourceSha256: digest(test.source), pass: false };
            report.results.push(result);
            try {
                const cwd = join(work, test.name);
                mkdirSync(cwd);
                const sourceName = `${test.name}.lgo`;
                writeFileSync(join(cwd, sourceName), test.source);
                const generated = execute(compiler, [sourceName, '-o', 'program.c'], cwd);
                assert.equal(generated.exitCode, 0, generated.stderr);
                const files = { 'program.c': readFileSync(join(cwd, 'program.c'), 'utf8') };
                const unit = test.host ? 'host.c' : 'program.c';
                if (test.host) {
                    files[unit] = test.host;
                    writeFileSync(join(cwd, unit), test.host);
                    result.hostSha256 = digest(test.host);
                }
                result.generatedCSha256 = digest(files['program.c']);
                const nativeBuild = execute(cc, ['-std=c99', '-O2', unit, '-lm', '-o', 'native'], cwd);
                assert.equal(nativeBuild.exitCode, 0, nativeBuild.stderr);
                const input = test.stdin ?? '';
                result.stdinSha256 = digest(typeof input === 'string' ? Buffer.from(input) : input);
                result.native = execute(join(cwd, 'native'), [], cwd, input);
                // Native and WASI observations retain every output byte as
                // Latin-1. Encode text expectations as UTF-8 and preserve raw
                // fixture buffers, including deliberately split-byte words.
                const expected = { stdout: Buffer.from(test.stdout).toString('latin1'),
                    stderr: Buffer.from(test.stderr ?? '').toString('latin1'), exitCode: test.exitCode ?? 0 };
                assert.deepEqual(result.native, expected, 'native result differs from the required observation');
                const built = await adapter.buildProject(toolchain, {
                    target: 'wasm32-wasi-console', opt: '-O2', files, units: [unit], exports: [],
                });
                assert.ok(built.ok, built.log);
                result.wasmSha256 = digest(built.artifact);
                result.wasmBytes = built.artifact.length;
                const wasm = await runWasm(adapterUrl, built.artifact, input);
                assert.equal(wasm.truncated, false, 'WASI output was truncated');
                result.wasm = { stdout: wasm.stdout, stderr: wasm.stderr, exitCode: wasm.exitCode };
                assert.deepEqual(result.wasm, expected, 'WASI result differs from the required observation');
                result.pass = true;
            } catch (error) {
                result.error = error.message;
            }
            console.log(`${result.pass ? 'PASS' : 'FAIL'} ${test.name}${result.error ? ': ' + result.error : ''}`);
        }
        // A compiler refusal is also required, so unsupported dynamic code never
        // silently becomes a successful, empty Wasm program.
        const source = 'make "commands [print 7]\nrun :commands\n';
        writeFileSync(join(work, 'unsupported.lgo'), source);
        const previousOutput = 'previous application\n';
        writeFileSync(join(work, 'unsupported.c'), previousOutput);
        const refused = execute(compiler, ['unsupported.lgo', '-o', 'unsupported.c'], work);
        const rejection = { name: 'dynamic-run-refused', sourceSha256: digest(source),
            previousOutputPreserved: readFileSync(join(work, 'unsupported.c'), 'utf8') === previousOutput,
            compiler: refused };
        rejection.pass = refused.exitCode === 1 && refused.stdout === '' &&
            refused.stderr === 'unsupported.lgo:2:1: unsupported or unknown procedure (run)\n' &&
            rejection.previousOutputPreserved;
        report.results.push(rejection);
        console.log(`${rejection.pass ? 'PASS' : 'FAIL'} ${rejection.name}`);
        report.passed = report.results.filter(result => result.pass).length;
        report.total = report.results.length;
        report.pass = report.passed === report.total;
    } finally {
        rmSync(work, { recursive: true, force: true });
        mkdirSync(dirname(reportPath), { recursive: true });
        writeFileSync(reportPath, JSON.stringify(report, null, 2) + '\n');
    }
    console.log(`CrispLogo / CrispLLVM ${manifest.version}: ${report.passed}/${report.total} required checks passed`);
    process.exitCode = report.pass ? 0 : 1;
}

if (isMainThread) {
    main().catch(error => { console.error(error.message); process.exitCode = 1; });
} else {
    try {
        const { runWasiConsole } = await import(workerData.adapterUrl);
        parentPort.postMessage(await runWasiConsole(workerData.bytes, {
            stdin: workerData.stdin, stdoutEncoding: 'latin1',
        }));
    } catch (error) {
        parentPort.postMessage({ error: error.message });
    }
}
