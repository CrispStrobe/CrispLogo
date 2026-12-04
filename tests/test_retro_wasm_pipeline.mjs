// Copyright 2026 CrispStrobe contributors. MIT; see LICENSE.
import assert from 'node:assert/strict';
import {execFile} from 'node:child_process';
import {createHash} from 'node:crypto';
import {mkdtemp, readFile, rm, writeFile} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {join, resolve} from 'node:path';
import {test} from 'node:test';
import {pathToFileURL} from 'node:url';
import {promisify} from 'node:util';

const wasmDir = resolve(process.env.LOGOC_WASM_DIR ?? 'build-logoc-wasm');
assert.ok(process.env.BRICKWRIGHT_TREE, 'Set BRICKWRIGHT_TREE to a checkout with its locked dependencies installed');
const app = resolve(process.env.BRICKWRIGHT_TREE, 'overlay/scratch-gui');
const ack = join(app, 'static/ack-wasm-cpm');
const lib = join(app, 'src/lib/bw-debug');
const load = path => import(pathToFileURL(path));

const {compileLogo} = await load(join(wasmDir, 'compile-logo.mjs'));
const {createCompiler} = await load(join(ack, 'ack.mjs'));
const {createCpmRunner} = await load(join(ack, 'cpm.mjs'));
const {createEmRunner} = await load(join(ack, 'em.mjs'));
const {runCpmProgram} = await load(join(lib, 'cpm-compile.js'));
const {runDosProgram} = await load(join(lib, 'dos-compile.js'));
const {createI8086DosBench} = await load(join(lib, 'i8086-dos-bench.js'));
const decode = new TextDecoder();
const transcript = '5\n40\n007\n9\ndone\n';
const errorMessage = 'compact-range-failure.lgo:4:7: numeric word outside compact range -32767..32767';

async function build(filename) {
    const source = await readFile(new URL(`fixtures/compiler/${filename}`, import.meta.url), 'utf8');
    return compileLogo(source, {profile: 'c89', filename});
}

async function link(target, generatedC) {
    const compiler = createCompiler({timeoutMs: 120000});
    try {
        const {artifact} = await compiler.compile({language: 'c', target, files: {'program.c': generatedC}});
        return artifact;
    } finally {
        compiler.dispose();
    }
}

function expectBench(result, target) {
    assert.equal(result.terminated, true, `${target} must return to the loader`);
    assert.equal(result.exhausted, false);
    assert.equal(result.exitCode, 0);
    assert.equal(result.screen.replaceAll('\r', ''), transcript);
}

test('compact Logo runs under both 8080 and Z80 CP/M', async () => {
    const artifact = await link('cpm', await build('compact-console.lgo'));
    const runner = createCpmRunner();
    try {
        const result = await runner.run({artifact});
        assert.equal(result.exitCode, 0);
        assert.equal(decode.decode(result.stdout).replaceAll('\r', ''), transcript);
        assert.equal(decode.decode(result.stderr), '');
    } finally {
        runner.dispose();
    }
    expectBench(await runCpmProgram({bytes: artifact, maxSteps: 2000000}), 'Z80 CP/M');
});

test('compact Logo runs on the Brickwright 8086 DOS bench', async () => {
    const artifact = await link('msdos86', await build('compact-console.lgo'));
    expectBench(await runDosProgram({bytes: artifact, maxSteps: 2000000}), '8086 DOS');
});

test('compact Logo boots from a PC floppy without DOS services', async () => {
    const artifact = await link('pc86', await build('compact-console.lgo'));
    assert.ok(artifact.length <= 360 * 1024);
    const floppy = new Uint8Array(360 * 1024);
    floppy.set(artifact);
    let stdout = '';
    const bench = await createI8086DosBench({bytes: floppy, format: 'disk', onChar: char => { stdout += char; }});
    const service = bench.dos.service.bind(bench.dos);
    bench.dos.service = () => {
        const interrupt = service();
        assert.notEqual(interrupt, 0x20);
        assert.notEqual(interrupt, 0x21);
        return interrupt;
    };
    for (let steps = 0; steps < 250000 && !stdout.includes('Halted.'); steps++) bench.step();
    assert.match(stdout.replaceAll('\r', ''), /Running\.\n5\n40\n007\n9\ndone\n\nHalted\./);
    assert.deepEqual(bench.screenText().slice(3, 8), transcript.trimEnd().split('\n'));
});

for (const target of ['em22', 'em44']) {
    test(`compact Logo runs through ${target}`, async () => {
        const artifact = await link(target, await build('compact-console.lgo'));
        const runner = createEmRunner();
        try {
            const result = await runner.run({artifact});
            assert.equal(result.exitCode, 0);
            assert.equal(decode.decode(result.stdout), transcript);
            assert.equal(decode.decode(result.stderr), '');
        } finally {
            runner.dispose();
        }
    });
}

test('compact execution reports the authored range failure on the DOS bench', async () => {
    const artifact = await link('msdos86', await build('compact-range-failure.lgo'));
    const result = await runDosProgram({bytes: artifact, maxSteps: 2000000});
    assert.equal(result.terminated, true);
    assert.equal(result.exitCode, 1);
    assert.equal(result.screen.replaceAll('\r', ''), `before\n${errorMessage}\n`);
});

// newc preserves the console device in the archive without creating one on the host.
function cpioEntry(name, mode, bytes = Buffer.alloc(0), major = 0, minor = 0) {
    const fields = [0, mode, 0, 0, 1, 0, bytes.length, 0, 0, major, minor, name.length + 1, 0];
    const header = Buffer.from(`070701${fields.map(number => number.toString(16).padStart(8, '0')).join('')}${name}\0`);
    return Buffer.concat([header, Buffer.alloc((4 - header.length % 4) % 4), bytes, Buffer.alloc((4 - bytes.length % 4) % 4)]);
}

const linuxKernel = process.env.LOGOC_LINUX386_KERNEL;
test('compact Logo runs under Linux/i386 in QEMU', {
    skip: !linuxKernel && 'Set LOGOC_LINUX386_KERNEL to the pinned Debian installer kernel'
}, async t => {
    const kernel = resolve(linuxKernel);
    const hash = createHash('sha256').update(await readFile(kernel)).digest('hex');
    assert.equal(hash, 'c77cd9c37609b8b1b1cdfbb91b644a44d606d3d75da8656a0c79635be0b89c21', 'Debian kernel identity');
    const work = await mkdtemp(join(tmpdir(), 'logo-linux386-test-'));
    t.after(() => rm(work, {recursive: true, force: true}));
    const artifact = await link('linux386', await build('compact-console.lgo'));
    const initramfs = join(work, 'initramfs.cpio');
    await writeFile(initramfs, Buffer.concat([
        cpioEntry('dev', 0o40755),
        cpioEntry('dev/console', 0o20600, undefined, 5, 1),
        cpioEntry('init', 0o100755, artifact),
        cpioEntry('TRAILER!!!', 0)
    ]));
    const {stdout} = await promisify(execFile)(process.env.QEMU_SYSTEM_I386 ?? 'qemu-system-i386', [
        '-machine', 'pc', '-accel', 'tcg,thread=multi', '-cpu', 'qemu32', '-m', '256', '-nic', 'none',
        '-display', 'none', '-serial', 'stdio', '-monitor', 'none', '-no-reboot',
        '-kernel', kernel, '-initrd', initramfs, '-append',
        'console=ttyS0,115200 earlyprintk=serial rdinit=/init panic=1 edd=off nokaslr acpi=off pci=off ' +
            'noisapnp random.trust_cpu=on mitigations=off'
    ], {timeout: 120000});
    const serial = stdout.replaceAll('\r', '');
    assert.ok(serial.includes(transcript), 'Logo transcript is missing');
    assert.match(serial, /Attempted to kill init! exitcode=0x00000000/);
});
