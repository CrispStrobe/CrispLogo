// Admission failures must not leave a passing receipt or execute unchecked code.
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { existsSync, mkdtempSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import test from 'node:test';

const script = fileURLToPath(new URL('../scripts/qualify_crispllvm.mjs', import.meta.url));
const digest = value => createHash('sha256').update(value).digest('hex');

function fixture(t, { mode = 'buffered', tamper = false, wrongPin = false } = {}) {
    const directory = mkdtempSync(join(tmpdir(), 'logo-package-admission-'));
    t.after(() => rmSync(directory, { recursive: true, force: true }));
    const adapter = 'throw new Error("unchecked adapter executed");\n';
    const manifest = JSON.stringify({
        schema: 'crispllvm-package/1',
        targets: { 'wasm32-wasi-console': { stdin: { mode, maxBytes: 1048576 } } },
        files: [{ path: 'crispllvm-adapter.js', bytes: Buffer.byteLength(adapter), sha256: digest(adapter) }],
    });
    writeFileSync(join(directory, 'manifest.json'), manifest);
    writeFileSync(join(directory, 'crispllvm-adapter.js'), tamper ? adapter.replace('unchecked', 'untrusted') : adapter);
    const report = join(directory, 'receipt.json');
    writeFileSync(report, '{"pass":true}\n');
    const result = spawnSync(process.execPath, [script,
        '--compiler', process.execPath, '--package', directory,
        '--manifest-sha256', wrongPin ? '0'.repeat(64) : digest(manifest),
        '--report', report,
    ], { encoding: 'utf8', timeout: 5000 });
    assert.equal(result.error, undefined);
    assert.equal(result.signal, null);
    assert.equal(result.status, 1);
    assert.equal(result.stdout, '');
    assert.doesNotMatch(result.stderr, /unchecked adapter executed|untrusted adapter executed/);
    assert.equal(existsSync(report), false, 'a stale passing receipt survived the failed run');
    return result.stderr;
}

test('a different manifest pin rejects the package and removes an old receipt', t => {
    assert.match(fixture(t, { wrongPin: true }), /manifest does not match/);
});

test('a package without buffered input is rejected before loading its adapter', t => {
    assert.match(fixture(t, { mode: 'live' }), /must advertise buffered WASI stdin/);
});

test('a changed adapter cannot execute under an otherwise matching manifest', t => {
    assert.match(fixture(t, { tamper: true }), /crispllvm-adapter.js: digest mismatch/);
});
