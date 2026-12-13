// Copyright 2026 CrispLogo contributors. MIT. Run at the repository root.
// Optional arguments are archives from independent clean builds of the pinned source.
import assert from 'node:assert/strict';
import {execFileSync, spawnSync} from 'node:child_process';
import {createHash} from 'node:crypto';
import {existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, unlinkSync, writeFileSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join, resolve} from 'node:path';
import {pathToFileURL} from 'node:url';

const sha256 = data => createHash('sha256').update(data).digest('hex');
const receipts = 'docs/qualification/receipts';
const archive = join(receipts, '2026-12-14-js-wrap/package/logoc-browser.tar.gz');
const examples = join(receipts, '2026-12-04-mit-source/pico-logo-example-sources.zip');
const compiler = resolve(process.env.LOGOC_NATIVE ?? 'build-host/logoc');
const verify = path => execFileSync('python3', ['scripts/package_logoc_browser.py', 'verify', path]);
const bytes = readFileSync(archive);
assert.equal(sha256(bytes), '88bf429e81934f06b697db532e70a0248025dd131dcd482ccfc70e15edda7061');
assert.equal(sha256(readFileSync(examples)), '00b2899c94de48cd295b294b287e5a8d55510a7fe7ba0bbd2d1608a5011fe130');
verify(archive);
for (const candidate of process.argv.slice(2)) {
    assert.ok(readFileSync(candidate).equals(bytes), 'Different archive: ' + candidate);
}
const dir = mkdtempSync(join(tmpdir(), 'CrispLogo λ '));
try {
    const pkg = join(dir, 'relocated compiler');
    mkdirSync(pkg);
    execFileSync('tar', ['-xzf', archive, '-C', pkg]);
    verify(pkg);
    const {compileLogo} = await import(pathToFileURL(join(pkg, 'compiler/compile-logo.mjs')));
    const manifest = JSON.parse(readFileSync(join(pkg, 'manifest.json'), 'utf8'));
    const sources = JSON.parse(execFileSync('python3', ['-c', [
        'import json, sys, zipfile',
        'with zipfile.ZipFile(sys.argv[1]) as z:',
        '    print(json.dumps({n: z.read(n).decode() for n in sorted(z.namelist()) if n != "LICENSE"}))'
    ].join('\n'), examples], {encoding: 'utf8'}));
    assert.equal(Object.keys(sources).length, 11);
    const results = [];
    for (const [source, text] of Object.entries(sources)) {
        // The worker accepts a basename only. Give the native compiler the identical name.
        const filename = source.replaceAll('/', '-') + '.lgo';
        writeFileSync(join(dir, filename), text, {flag: 'wx'});
        for (const profile of ['c89', 'c99', 'js']) {
            const output = profile === 'js' ? 'program.mjs' : 'program.c';
            const file = join(dir, output);
            const native = spawnSync(compiler, ['--target', profile, filename, '-o', output],
                {cwd: dir, encoding: 'utf8', timeout: 10000});
            if (native.error) throw native.error;
            if (native.status === 0) {
                const generated = await compileLogo(text, {filename, profile});
                assert.deepEqual(Buffer.from(generated), readFileSync(file));
                results.push({source, filename, profile, outputSHA256: sha256(generated)});
                unlinkSync(file);
            } else {
                assert.equal(native.status, 1);
                assert.equal(existsSync(file), false);
                const diagnostic = native.stderr.trimEnd();
                assert.ok(diagnostic.startsWith(filename + ':'));
                assert.match(diagnostic, /:\d+:\d+: /);
                await assert.rejects(compileLogo(text, {filename, profile}), {message: diagnostic});
                results.push({source, filename, profile, diagnostic});
            }
        }
    }
    console.log(JSON.stringify({source: manifest.source, archiveSHA256: sha256(bytes),
        examplesSHA256: sha256(readFileSync(examples)), results}, null, 2));
} finally {
    rmSync(dir, {recursive: true, force: true});
}
